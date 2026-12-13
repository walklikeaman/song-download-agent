"""Run Picard on copies; accept only verified tags without changing audio."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unicodedata

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / 'Music Archive'
PICARD = Path('/Applications/MusicBrainz Picard.app/Contents/MacOS/picard-run')


def probe(path):
    data = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)]))
    audio = next(s for s in data['streams'] if s['codec_type'] == 'audio')
    tags = {k.lower(): v for k, v in data['format'].get('tags', {}).items()}
    return tags, (audio['codec_name'], audio['sample_rate'], audio.get('bits_per_raw_sample')), sum(s.get('disposition', {}).get('attached_pic', 0) for s in data['streams'])


def digest(path):
    return subprocess.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(path), '-map', '0:a:0', '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-']).decode().strip()


def normalize(value):
    return re.sub(r'[^\w]+', ' ', unicodedata.normalize('NFKC', value).casefold()).strip()


def album_base(value):
    return normalize(re.sub(r'\s*\((?:deluxe(?: edition)?|expanded(?: edition)?)\)', '', value, flags=re.I))


def process(paths):
    ARCHIVE.mkdir(exist_ok=True)
    with (ARCHIVE / '.picard.lock').open('a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('Picard processing already active', flush=True)
            return
        state_path = ARCHIVE / 'picard-state.json'
        state = json.loads(state_path.read_text()) if state_path.exists() else {}
        with tempfile.TemporaryDirectory(prefix='.picard-', dir=ARCHIVE) as tmp:
            stage = Path(tmp)
            config = stage / 'picard.ini'
            config.write_text('[setting]\nrename_files=false\nmove_files=false\nclear_existing_tags=false\npreserve_tags=lyrics\nsave_images_to_tags=false\nembed_only_one_front_image=true\n')
            candidates = []
            for original in paths:
                original = original.resolve()
                fingerprint = hashlib.sha256(original.read_bytes()).hexdigest()
                if state.get(str(original), {}).get('fingerprint') == fingerprint:
                    continue
                copy = stage / (str(len(candidates)) + '.flac')
                shutil.copy2(original, copy)
                candidates.append((original, copy, fingerprint, probe(original), digest(original)))
            if not candidates:
                return
            env = {**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}
            with (ARCHIVE / 'picard-run.log').open('a') as log:
                subprocess.run([str(PICARD), '-d', '-s', '-N', '-P', '-M', '-c', str(config), '-e', 'LOAD ' + str(stage), '-e', 'CLUSTER', '-e', 'LOOKUP all', '-e', 'SAVE_MATCHED', '-e', 'QUIT force'], env=env, stdout=log, stderr=subprocess.STDOUT, timeout=180, check=True)
            for original, copy, fingerprint, before, audio_hash in candidates:
                tags, audio, covers = probe(copy)
                old_tags, old_audio, old_covers = before
                matched = bool(tags.get('musicbrainz_trackid') and tags.get('musicbrainz_albumid'))
                identity = normalize(tags.get('title', '')) == normalize(old_tags.get('title', '')) and normalize(tags.get('artist', '')) == normalize(old_tags.get('artist', '')) and album_base(tags.get('album', '')) == album_base(old_tags.get('album', ''))
                intact = audio == old_audio and covers >= old_covers and tags.get('lyrics', '') == old_tags.get('lyrics', '') and digest(copy) == audio_hash
                unchanged = hashlib.sha256(original.read_bytes()).hexdigest() == fingerprint
                status = 'unmatched'
                if matched and identity and intact and unchanged:
                    copy.replace(original)
                    fingerprint = hashlib.sha256(original.read_bytes()).hexdigest()
                    status = 'tagged'
                elif matched:
                    status = 'review'
                state[str(original)] = {'status': status, 'fingerprint': fingerprint}
                print(f'Picard {status}: {old_tags.get("artist")} — {old_tags.get("title")}', flush=True)
            temporary = state_path.with_suffix('.tmp')
            temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2))
            temporary.replace(state_path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('files', nargs='*', type=Path)
    args = parser.parse_args()
    paths = args.files or [p for p in ARCHIVE.rglob('*.flac') if not any(x.startswith('.') for x in p.relative_to(ARCHIVE).parts)]
    for offset in range(0, len(paths), 5):
        try:
            process(paths[offset:offset + 5])
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print(f'Picard deferred, originals retained: {error}', flush=True)
