"""Fill missing lyrics only when catalog identity and duration match."""
import json
import re
import subprocess
import time
import unicodedata
from pathlib import Path
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent / "Music Archive"


def normalize(value):
    return re.sub(r"[^\w]+", " ", unicodedata.normalize("NFKC", value).casefold()).strip()


def main():
    state_path = ROOT / "lyrics-state.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    for path in sorted(ROOT.rglob("*.flac")):
        if any(part.startswith(".") for part in path.relative_to(ROOT).parts):
            continue
        if state.get(str(path), {}).get("status") in ("embedded", "not_found", "instrumental"):
            continue
        metadata = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_format", "-of", "json", str(path)
        ]))["format"]
        tags = {key.lower(): value for key, value in metadata.get("tags", {}).items()}
        if tags.get("lyrics", "").strip():
            continue
        title, artist = tags.get("title", ""), tags.get("artist", "")
        duration = float(metadata["duration"])
        try:
            query = urlencode({"track_name": title, "artist_name": artist})
            with urlopen("https://lrclib.net/api/search?" + query, timeout=15) as response:
                hits = json.load(response)
            matches = [hit for hit in hits
                       if normalize(hit.get("trackName", "")) == normalize(title)
                       and normalize(hit.get("artistName", "")) == normalize(artist)
                       and abs(float(hit.get("duration", 0)) - duration) <= 2]
            hit = next((item for item in matches if item.get("plainLyrics")), None)
            if hit:
                temporary = path.with_name("." + path.stem + ".lyrics.flac")
                try:
                    subprocess.run([
                        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
                        "-map", "0", "-c", "copy", "-metadata", "LYRICS=" + hit["plainLyrics"],
                        "-n", str(temporary),
                    ], check=True)
                    subprocess.run(["ffprobe", "-v", "error", str(temporary)], check=True)
                    temporary.replace(path)
                finally:
                    temporary.unlink(missing_ok=True)
                state[str(path)] = {"status": "embedded", "source": "LRCLib", "id": hit["id"]}
                print(f"Lyrics added: {artist} — {title}", flush=True)
            else:
                status = "instrumental" if any(item.get("instrumental") for item in matches) else "not_found"
                state[str(path)] = {"status": status}
        except (URLError, ValueError, KeyError, subprocess.CalledProcessError) as error:
            state[str(path)] = {"status": "error", "message": str(error)}
        temp = state_path.with_suffix(".tmp")
        temp.write_text(json.dumps(state, ensure_ascii=False, indent=2))
        temp.replace(state_path)
        time.sleep(1)


if __name__ == "__main__":
    main()
