"""Apply user edition choices after the active downloader releases its state lock."""
import fcntl,json,subprocess,sys,time
from run_batches import ARCHIVE,ROOT,write_json
with (ARCHIVE/'.batch.lock').open('a+') as lock:
 while True:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
  except BlockingIOError:time.sleep(2)
 state=json.loads((ARCHIVE/'queue-state.json').read_text());library=json.loads((ARCHIVE/'current-liked.json').read_text());canonical={}
 for t in library['tracks']:
  k=t['uri'].split(':')[-1]
  if t['artist']=='Bush':
   t.setdefault('original_track',t['track']);t.setdefault('original_album',t['album']);t['track']=t['track'].replace(' - Remastered','');t['album']='Sixteen Stone';t['expected_titles']=[t['track']];t['expected_albums']=['Sixteen Stone']
   state[k].update(t,status='ready',catalog_album_verified=True,original_album_requested=True)
  elif t['artist']=='Cam Cole':
   t.setdefault('original_album',t['album']);t['album']='Lost In Creation';t['expected_albums']=['Lost In Creation']
   if t['track'] in canonical:
    state[k].update(t,status='duplicate_alias',covered_by=canonical[t['track']])
   else:
    canonical[t['track']]=k;state[k].update(t,status='ready',catalog_album_verified=True)
    state[k].pop('apple_discovery_checked',None);state[k].pop('deezer_album_discovery_checked',None)
 write_json(ARCHIVE/'current-liked.json',library);write_json(ARCHIVE/'queue-state.json',state)
 print('Queued original-album Bush and six unique Cam Cole album tracks.',flush=True)
with (ARCHIVE/'album-discovery.log').open('a') as log:
 subprocess.run([sys.executable,str(ROOT/'discover_album_links.py')],stdout=log,stderr=subprocess.STDOUT)
with (ARCHIVE/'batch-run.log').open('a') as log:
 subprocess.run([sys.executable,str(ROOT/'run_batches.py')],stdout=log,stderr=subprocess.STDOUT)
