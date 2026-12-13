"""Inspect saved audio and write a local archive report."""
import json
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

root = Path(__file__).resolve().parent / "Music Archive"
sources = {}
for name in ("perfecth-sources.json", "ready-sources.json"):
    path = root / name
    if path.exists():
        sources.update(json.loads(path.read_text()))
records = {}
history = root / "downloads.jsonl"
if history.exists():
    for line in history.read_text().splitlines():
        record = json.loads(line)
        records[record["id"]] = record

lines = [
    "# Music archive",
    "",
    "Updated " + datetime.now(ZoneInfo("Asia/Jerusalem")).isoformat(timespec="seconds"),
    "",
    "| Artist | Album | Track | Format | Resolution | Cover | Lyrics | Source | File |",
    "|---|---|---|---|---|---|---|---|---|",
]
def escape(value):
    return str(value).replace("|", "\\|").replace("\n", " ")

count = 0
for path in sorted(root.rglob("*.flac")):
    if any(part.startswith(".") for part in path.relative_to(root).parts):
        continue
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ]))
    audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
    tags = {k.lower(): v for k, v in info["format"].get("tags", {}).items()}
    source = records.get(path.stem, {}).get("source") or sources.get(path.stem, "")
    service = records.get(path.stem, {}).get("service", "Lucida (session history)")
    fields = [
        tags.get("artist", ""), tags.get("album", ""), tags.get("title", path.stem),
        audio["codec_name"].upper(),
        f'{audio.get("bits_per_raw_sample", "?")} bit / {int(audio["sample_rate"])/1000:g} kHz',
        "Yes" if any(s.get("disposition", {}).get("attached_pic") for s in info["streams"]) else "Missing",
        "Yes" if tags.get("lyrics", "").strip() else "Missing",
        f"[{escape(service)}]({source})" if source else "Unrecorded",
        f"[file](<{path}>)",
    ]
    lines.append("| " + " | ".join(escape(v) for v in fields) + " |")
    count += 1
state_path = root / "queue-state.json"
if state_path.exists():
    state = json.loads(state_path.read_text())
    counts = {}
    for record in state.values():
        status = record["status"]
        counts[status] = counts.get(status, 0) + 1
    lines.extend(["", "## Queue", ""])
    lines.extend(f"- {status}: {total}" for status, total in sorted(counts.items()))
    review = [record for record in state.values()
              if record["status"] in ("single_or_ep", "needs_album_review")]
    if review:
        lines.extend(["", "## Releases awaiting album verification", ""])
        lines.extend(
            f"- {escape(record['artist'])} — {escape(record['track'])} "
            f"({escape(record.get('album', ''))})"
            for record in review
        )
(root / "report.md").write_text("\n".join(lines) + "\n")
print(f"{count} files inspected. Report: {root / 'report.md'}")
