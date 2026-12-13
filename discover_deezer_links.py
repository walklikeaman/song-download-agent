"""Cross-resolve verified album tracks from Deezer instead of single Spotify IDs."""
import json,time
from run_batches import ARCHIVE,fetch,normalize,write_json,PlatformLinks,album_match

def main():
 state=json.loads((ARCHIVE/'queue-state.json').read_text());known=json.loads((ARCHIVE/'source-links.json').read_text());cache=json.loads((ARCHIVE/'album-cache.json').read_text());n=0
 for key,t in state.items():
  if t.get('status')!='attempted' or t.get('deezer_album_discovery_checked'):continue
  try:
   item,album=album_match(t,cache)
   if item and album.get('record_type') in ('album','ep'):
    parser=PlatformLinks();parser.feed(fetch('https://song.link/d/'+str(item['id']),False))
    old=known.get(key,[]);old=old if isinstance(old,list) else [old];new=[u for u in parser.links if u not in old]
    if new:
     known[key]=list(dict.fromkeys(new+old));t.update(status='ready',sources=known[key]);print('New Deezer album links: '+t['artist']+' — '+t['track'],flush=True)
   t['deezer_album_discovery_checked']=True
   write_json(ARCHIVE/'queue-state.json',state);write_json(ARCHIVE/'source-links.json',known);write_json(ARCHIVE/'album-cache.json',cache)
  except Exception as e:print('Deferred: '+str(e),flush=True)
  n+=1
  if n>=10:break
  time.sleep(2)
if __name__=='__main__':main()
