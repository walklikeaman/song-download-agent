# Fink

> Fin Greenall's project — British folk / blues / downtempo singer-songwriter.

## Session 1: 2026-06-08

4 liked tracks downloaded from **Amazon Music** via lucida.to — all from the 2026 album **The City Is Coming To Erase It All** (8 tracks). tag_fixer.py run (Hi-Res 24/48, genre Folk, lyrics). Spotify synced to "New Music 2026".

### Tracks downloaded

| Title | Amazon ASIN | File | Album track | Quality |
|---|---|---|---|---|
| Keeping You Awake | B0GKPVN11Q | Fink - Keeping You Awake.flac | 6/8 | Hi-Res 24/48 |
| Dark Edges | B0GKPW5PHR | Fink - Dark Edges.flac | 5/8 | Hi-Res 24/48 |
| Memorise Your Senses | B0GKPNBF9C | Fink - Memorise Your Senses.flac | 4/8 | Hi-Res 24/48 |
| Wishing For Blue Sky | B0GKPNBJB9 | Fink - Wishing For Blue Sky.flac | 1/8 | Hi-Res 24/48 |

Album ASIN: `B0GKPVRPLG`. All genre Folk; lyrics via syncedlyrics.

### IMPORTANT lesson: lucida Qobuz backend down → use Amazon album + per-track expand

- This session lucida.to **would not resolve `open.qobuz.com/track/ID` URLs at all** — the `?url=` page just returned the lucida homepage (no download button), for every Qobuz track. The Qobuz resolver was down.
- **Amazon worked.** Fix that succeeded: feed lucida the **Amazon album** URL `https://lucida.to/?url=https://music.amazon.com/albums/ALBUM_ASIN&country=auto`, which resolves to the album page. Then expand the `<details>`/`<summary>` "tracklist" — each track row contains a per-track link `/?url=https%3A%2F%2Fmusic.amazon.com%2Ftracks%2FTRACK_ASIN`. Extract those TRACK_ASINs and download each via `https://lucida.to/?url=https://music.amazon.com/tracks/TRACK_ASIN&country=auto`.
- So: when one backend (Qobuz) is down, try the **Amazon** album route to get per-track ASINs even though Amazon search only surfaces the whole album.

### Other quirks
- Chrome extension dropped mid-session; reconnected via list_connected_browsers + select_browser (only Chrome iMac present).
- Wishing For Blue Sky made a "(1)" duplicate from a double-click → moved to Trash.

### Destination
`~/Downloads/Spotify downloads/Fink/`

## Related
- [download-a-track.md](download-a-track.md)
