"""Discover exact album track IDs in Apple's public catalog, then source links."""
import json,time
from urllib.parse import urlencode
from run_batches import ARCHIVE, fetch, normalize, PlatformLinks, write_json

def main():
    state=json.loads((ARCHIVE/'queue-state.json').read_text())
    known=json.loads((ARCHIVE/'source-links.json').read_text())
    count=0
    for key,track in state.items():
        if track.get('status') not in ('attempted', 'needs_album_review') or track.get('apple_discovery_checked'):
            continue
        try:
            query=urlencode({'term':track['artist']+' '+track['album'],'entity':'album','limit':25,'country':'US'})
            albums=fetch('https://itunes.apple.com/search?'+query).get('results',[])
            albums=[a for a in albums if normalize(a.get('artistName','')) in {normalize(track['artist']),*(normalize(x) for x in track.get('expected_artists',[]))} and normalize(a.get('collectionName',''))==normalize(track['album'])]
            if track.get('status') == 'needs_album_review':
                albums=[a for a in albums if a.get('trackCount',0)>=7]
            links=[]
            for album in albums[:2]:
                time.sleep(1)
                songs=fetch('https://itunes.apple.com/lookup?'+urlencode({'id':album['collectionId'],'entity':'song','country':'US'})).get('results',[])
                titles={normalize(track['track']),*(normalize(t) for t in track.get('expected_titles',[]))}
                for song in songs:
                    if song.get('wrapperType')!='track' or normalize(song.get('trackName','')) not in titles:continue
                    parser=PlatformLinks();parser.feed(fetch('https://song.link/i/'+str(song['trackId']),False));links.extend(parser.links)
            old=known.get(key,[]);old=old if isinstance(old,list) else [old]
            new=[u for u in links if u not in old]
            if new:
                known[key]=list(dict.fromkeys(new+old));track.update(sources=known[key],status='ready',catalog_album_verified=any(a.get('trackCount',0)>=7 for a in albums))
                print('New album links: '+track['artist']+' — '+track['track'],flush=True)
            track['apple_discovery_checked']=True
            write_json(ARCHIVE/'queue-state.json',state);write_json(ARCHIVE/'source-links.json',known)
        except Exception as error:
            print('Discovery deferred: '+track['artist']+' — '+str(error),flush=True)
        count+=1
        if count>=10:break
        time.sleep(2)

if __name__=='__main__':main()
