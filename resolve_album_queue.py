"""Recheck unresolved releases against album editions with matching durations."""
import json
import re
import time
from pathlib import Path
from urllib.parse import urlencode
from run_batches import ARCHIVE, fetch, normalize, write_json


def album_base(value):
    return normalize(re.sub(
        r"\s*\((?:deluxe(?: edition)?|expanded edition|bonus track version|special edition)\)",
        "", value, flags=re.I,
    ))


def main():
    queue = json.loads((ARCHIVE / "current-liked.json").read_text())
    state = json.loads((ARCHIVE / "queue-state.json").read_text())
    metadata = {item["uri"]: item for item in json.loads(
        (ARCHIVE / "review-metadata.json").read_text()
    )}
    cache = json.loads((ARCHIVE / "album-cache.json").read_text())
    resolved = 0
    for track in queue["tracks"]:
        key = track["uri"].split(":")[-1]
        record = state.get(key, {})
        if record.get("status") not in ("needs_album_review", "single_or_ep"):
            continue
        entity = metadata.get(track["uri"], {})
        duration = int(entity.get("playback", {}).get("duration_ms", "0")) / 1000
        if not duration:
            continue
        try:
            result = fetch("https://api.deezer.com/search/track?" + urlencode({
                "q": track["artist"] + " " + track["track"], "limit": 100,
            }))
            candidates = {}
            for item in result.get("data", []):
                if (normalize(item["title"]) != normalize(track["track"])
                    or normalize(item["artist"]["name"]) != normalize(track["artist"])
                    or abs(item["duration"] - duration) > 2):
                    continue
                album_id = str(item["album"]["id"])
                if album_id not in cache:
                    cache[album_id] = fetch("https://api.deezer.com/album/" + album_id)
                album = cache[album_id]
                if album.get("record_type") == "album":
                    candidates[album["title"]] = (item, album)
            same_album = {name: pair for name, pair in candidates.items()
                          if album_base(name) == album_base(track["album"])}
            options = same_album or candidates
            if len(options) != 1:
                record["album_candidates"] = sorted(options)
                continue
            item, album = next(iter(options.values()))
            old_album = track["album"]
            track["original_album"] = old_album
            track["album"] = album["title"]
            state[key] = {**track, "status": "ready", "catalog_album": album["link"],
                          "duration_verified": True, "sources": [item["link"]]}
            resolved += 1
            print(f"Album resolved: {track['artist']} — {track['track']} → {album['title']}", flush=True)
        except (OSError, ValueError, KeyError) as error:
            record["review_error"] = str(error)
        finally:
            write_json(ARCHIVE / "queue-state.json", state)
            write_json(ARCHIVE / "current-liked.json", queue)
            write_json(ARCHIVE / "album-cache.json", cache)
        time.sleep(1)
    print(f"Resolved {resolved} album editions", flush=True)


if __name__ == "__main__":
    main()
