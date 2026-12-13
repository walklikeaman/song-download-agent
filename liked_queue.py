"""Build a local Lucida queue from Spotify's Your Library.json export."""
import argparse
import html
import json
import re
from pathlib import Path
from urllib.parse import urlencode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    library = json.loads(args.library.read_text(encoding="utf-8-sig"))
    rows = []
    seen = set()
    for track in library["tracks"]:
        match = re.fullmatch(r"spotify:track:([A-Za-z0-9]{22})", track.get("uri") or "")
        if not match or match[1] in seen:
            continue
        seen.add(match[1])
        spotify_url = f"https://open.spotify.com/track/{match[1]}"
        url = "https://lucida.to/?" + urlencode({"url": spotify_url, "country": "auto"})
        label = html.escape(f"{track['artist']} — {track['track']}")
        rows.append(f'<li><a href="{html.escape(url)}" target="_blank" rel="noopener">{label}</a></li>')

    with args.output.open("x", encoding="utf-8") as output:
        output.write(
            '<!doctype html><html lang="en"><meta charset="utf-8">'
            '<title>Liked Songs download queue</title>'
            f'<h1>Liked Songs ({len(rows)})</h1><ol>\n'
            + "\n".join(rows)
            + "\n</ol></html>\n"
        )
    print(f"Queued {len(rows)} tracks in {args.output}")


if __name__ == "__main__":
    main()
