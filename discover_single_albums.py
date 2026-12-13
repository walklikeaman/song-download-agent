"""Find full album versions for held singles, without downloading singles."""
import json,time
from urllib.parse import urlencode
from run_batches import ARCHIVE,fetch,normalize,write_json,PlatformLinks

def main():
 state=json.loads((ARCHIVE/'queue-state.json').read_text());library=json.loads((ARCHIVE/'current-liked.json').read_text());known=json.loads((ARCHIVE/'source-links.json').read_text());n=0
 for track in library['tracks']:
  key=track['uri'].split(':')[-1];record=state.get(key,{})
  if record.get('status')!='single_or_ep' or record.get('apple_album_search_checked'):continue
  try:
   hits=fetch('https://itunes.apple.com/search?'+urlencode({'term':track['artist']+' '+track['track'],'entity':'song','limit':50,'country':'US'})).get('results',[])
   hits=[h for h in hits if normalize(h.get('artistName',''))==normalize(track['artist']) and normalize(h.get('trackName',''))==normalize(track['track'])]
   albums={}
   for hit in hits:
    name=hit.get('collectionName','')
    if any(t in name.lower() for t in ['single','live','karaoke']):continue
    rows=fetch('https://itunes.apple.com/lookup?id='+str(hit['collectionId'])).get('results',[])
    if rows and rows[0].get('trackCount',0)>=7 and normalize(rows[0].get('artistName',''))==normalize(track['artist']):albums.setdefault(name,hit)
    time.sleep(1)
   if len(albums)==1:
    album,hit=next(iter(albums.items()));parser=PlatformLinks();parser.feed(fetch('https://song.link/i/'+str(hit['trackId']),False))
    if parser.links:
     track.setdefault('original_album',track['album']);track['album']=album
     known[key]=list(dict.fromkeys(parser.links+known.get(key,[])))
     record.update(track,status='ready',sources=known[key],catalog_album_verified=True,album_evidence=hit.get('trackViewUrl'))
     print('Full album found: '+track['artist']+' — '+track['track']+' → '+album,flush=True)
   record['apple_album_search_checked']=True
   write_json(ARCHIVE/'queue-state.json',state);write_json(ARCHIVE/'current-liked.json',library);write_json(ARCHIVE/'source-links.json',known)
  except Exception as e:print('Deferred: '+str(e),flush=True)
  n+=1
  if n>=10:break
  time.sleep(2)
if __name__=='__main__':main()
