"""Decode saved FLAC audio and cache integrity checks without modifying files."""
import json,pathlib,subprocess,fcntl
from run_batches import ARCHIVE,write_json
with (ARCHIVE/'.integrity.lock').open('a+') as lock:
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:raise SystemExit(0)
 output=ARCHIVE/'audio-integrity.json';state=json.loads(output.read_text()) if output.exists() else {}
 for path in sorted(ARCHIVE.rglob('*.flac')):
  if any(p.startswith('.') for p in path.relative_to(ARCHIVE).parts):continue
  stat=path.stat();stamp=[stat.st_size,stat.st_mtime_ns];key=str(path)
  if state.get(key,{}).get('stamp')==stamp:continue
  result=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),'-map','0:a:0','-f','null','-'],capture_output=True,text=True,timeout=300)
  state[key]={'stamp':stamp,'status':'ok' if result.returncode==0 else 'error','error':result.stderr[:1500]}
  write_json(output,state)
  print(state[key]['status']+': '+str(path.relative_to(ARCHIVE)),flush=True)
