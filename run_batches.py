"""Resolve the Spotify queue, verify album editions, and download in batches."""
import fcntl
import json
import re
import subprocess
import sys
import time
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlparse, parse_qs
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "Music Archive"


def normalize(value):
    value = unicodedata.normalize("NFKC", str(value)).casefold()
    return re.sub(r"[^\w]+", " ", value).strip()


def fetch(url, as_json=True):
    request = Request(url, headers={"User-Agent": "SongArchive/1.0"})
    with urlopen(request, timeout=30) as response:
        body = response.read().decode("utf-8")
    return json.loads(body) if as_json else body


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2))
    temporary.replace(path)


class PlatformLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attributes):
        if tag != "a":
            return
        url = dict(attributes).get("href", "")
        parsed = urlparse(url)
        if parsed.scheme != "https":
            return
        if parsed.hostname in ("tidal.com", "listen.tidal.com"):
            if re.fullmatch(r"/(?:browse/)?track/\d+", parsed.path):
                self.links.append("https://tidal.com" + parsed.path)
        elif parsed.hostname == "music.amazon.com":
            track = parse_qs(parsed.query).get("trackAsin", [None])[0]
            if track and re.fullmatch(r"[A-Z0-9]{10}", track):
                self.links.append("https://music.amazon.com/tracks/" + track)
            elif re.fullmatch(r"/tracks/[A-Z0-9]{10}", parsed.path):
                self.links.append(url)
        elif parsed.hostname in ("open.qobuz.com", "play.qobuz.com", "www.deezer.com"):
            if re.fullmatch(r"/(?:[a-z]{2}/)?track/\d+", parsed.path):
                self.links.append(url)


def album_match(track, album_cache):
    query = track["artist"] + " " + track["track"]
    result = fetch("https://api.deezer.com/search/track?" + urlencode({"q": query, "limit": 25}))
    if "error" in result:
        raise RuntimeError("Deezer catalog returned an error")
    matches = [
        item for item in result.get("data", [])
        if normalize(item["title"]) == normalize(track["track"])
        and normalize(item["artist"]["name"]) == normalize(track["artist"])
        and normalize(item["album"]["title"]) == normalize(track.get("album", ""))
    ]
    if not matches:
        return None, None
    item = matches[0]
    album_id = str(item["album"]["id"])
    if album_id not in album_cache:
        album_cache[album_id] = fetch("https://api.deezer.com/album/" + album_id)
    album = album_cache[album_id]
    if "error" in album:
        raise RuntimeError("Deezer album lookup failed")
    return item, album


def source_links(track, item, known):
    track_id = track["uri"].split(":")[-1]
    links = list(known.get(track_id, []))
    error = None
    try:
        parser = PlatformLinks()
        parser.feed(fetch("https://song.link/s/" + quote(track_id), as_json=False))
        links.extend(parser.links)
    except (URLError, TimeoutError, ValueError) as failure:
        error = str(failure)
    if item.get("link"):
        links.append(item["link"])
    return list(dict.fromkeys(links)), error


def downloaded_ids():
    return {path.stem for path in ARCHIVE.rglob("*.flac")
            if not any(part.startswith(".") for part in path.relative_to(ARCHIVE).parts)}


def run_batch(batch, sources):
    write_json(ARCHIVE / "active-batch.json", {"tracks": batch})
    write_json(ARCHIVE / "batch-sources.json", sources)
    with (ARCHIVE / "download-run.log").open("a") as log:
        result = subprocess.run([
            "node", str(ROOT / "download_queue.mjs"),
            str(ARCHIVE / "active-batch.json"), str(ARCHIVE),
            str(ARCHIVE / "batch-sources.json"),
        ], stdout=log, stderr=subprocess.STDOUT)
    saved = downloaded_ids()
    print(f"Batch complete. Saved {sum(t['uri'].split(':')[-1] in saved for t in batch)}"
          f"/{len(batch)} tracks. Archive total {len(saved)}.", flush=True)
    if result.returncode not in (0, 1):
        raise RuntimeError(f"Downloader exited with {result.returncode}")
    files = [path for path in ARCHIVE.rglob('*.flac')
             if path.stem in {t['uri'].split(':')[-1] for t in batch}
             and not any(part.startswith('.') for part in path.relative_to(ARCHIVE).parts)]
    if files:
        with (ARCHIVE / 'picard-postprocess.log').open('a') as log:
            tagging = subprocess.run([sys.executable, str(ROOT / 'picard_postprocess.py'),
                                      *map(str, files)], stdout=log, stderr=subprocess.STDOUT)
        if tagging.returncode:
            print('Picard processing deferred; original downloaded files retained.', flush=True)


def main():
    ARCHIVE.mkdir(exist_ok=True)
    with (ARCHIVE / ".batch.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Another batch runner is already active")
        fetch("http://127.0.0.1:9222/json/version")
        tracks = json.loads((ARCHIVE / "current-liked.json").read_text())["tracks"]
        known = {}
        for name in ("source-links.json", "perfecth-sources.json", "ready-sources.json", "foo-sources.json"):
            path = ARCHIVE / name
            if path.exists():
                for key, value in json.loads(path.read_text()).items():
                    known.setdefault(key, []).extend(value if isinstance(value, list) else [value])
        state_path = ARCHIVE / "queue-state.json"
        state = json.loads(state_path.read_text()) if state_path.exists() else {}
        cache_path = ARCHIVE / "album-cache.json"
        albums = json.loads(cache_path.read_text()) if cache_path.exists() else {}
        for key, record in state.items():
            if record.get("sources"):
                known.setdefault(key, []).extend(record["sources"])
        known = {key: list(dict.fromkeys(links)) for key, links in known.items()}
        saved = downloaded_ids()
        batch = []
        for track in tracks:
            track_id = track["uri"].split(":")[-1]
            if track_id in saved:
                state[track_id] = {**track, "status": "saved"}
                continue
            previous = state.get(track_id, {})
            if previous.get("status") in ("needs_album_review", "single_or_ep", "duplicate_covered", "duplicate_alias"):
                continue
            if previous.get("status") == "attempted":
                continue
            try:
                if (previous.get("spotify_album_verified") or previous.get("catalog_album_verified") or previous.get("single_approved")):
                    links, warning = source_links(track, {}, known)
                    if not links:
                        raise RuntimeError("No source links for verified Spotify album")
                    known[track_id] = links
                    state[track_id] = {**previous, **track, "status": "ready",
                                       "sources": links, "source_warning": warning}
                    batch.append(track)
                    print(f"Queued verified Spotify album: {track['artist']} — {track['track']}", flush=True)
                    item, album = None, None
                else:
                    item, album = album_match(track, albums)
                if (previous.get("spotify_album_verified") or previous.get("catalog_album_verified") or previous.get("single_approved")):
                    pass
                elif not item:
                    state[track_id] = {**track, "status": "needs_album_review"}
                elif album.get("record_type") not in ("album", "ep"):
                    state[track_id] = {**track, "status": "single_or_ep",
                                       "catalog_type": album.get("record_type")}
                else:
                    links, warning = source_links(track, item, known)
                    known[track_id] = links
                    state[track_id] = {**previous, **track, "status": "ready", "sources": links,
                                       "catalog_album": album["link"], "source_warning": warning}
                    batch.append(track)
                    print(f"Queued {track['artist']} — {track['track']} ({len(links)} sources)", flush=True)
            except (URLError, TimeoutError, ValueError, KeyError, RuntimeError) as failure:
                state[track_id] = {**track, "status": "lookup_failed", "error": str(failure)}
                print(f"Lookup failed: {track['artist']} — {track['track']}: {failure}", flush=True)
            write_json(state_path, state)
            write_json(cache_path, albums)
            if len(batch) >= 5:
                run_batch(batch, known)
                saved = downloaded_ids()
                for entry in batch:
                    key = entry["uri"].split(":")[-1]
                    state[key]["status"] = "saved" if key in saved else "attempted"
                write_json(state_path, state)
                batch.clear()
            time.sleep(1)
        if batch:
            run_batch(batch, known)
            saved = downloaded_ids()
            for entry in batch:
                key = entry["uri"].split(":")[-1]
                state[key]["status"] = "saved" if key in saved else "attempted"
        write_json(state_path, state)
        write_json(ARCHIVE / "source-links.json", known)
        counts = {}
        for record in state.values():
            counts[record["status"]] = counts.get(record["status"], 0) + 1
        print("Queue pass complete. " + json.dumps(counts), flush=True)


if __name__ == "__main__":
    main()
