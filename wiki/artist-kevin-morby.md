# Kevin Morby

> American singer-songwriter (Woods, The Babies). Folk-rock / indie, Dead Oceans label.

## Session 1: 2026-06-01

8 liked tracks downloaded from **Qobuz** (7 Hi-Res, 1 CD). Amazon only surfaced albums, not individual tracks → Qobuz album track IDs used. tag_fixer.py run; lyrics found for all 8 (lrclib). Spotify synced to "New Music 2026".

### Tracks downloaded

| Title | Qobuz track ID | File | Album | Quality |
|---|---|---|---|---|
| Natural Disaster | 385731230 | Kevin Morby - Natural Disaster.flac | Little Wide Open (2026) 5/13 | Hi-Res 24/48 |
| Javelin | 385731228 | Kevin Morby - Javelin.flac | Little Wide Open (2026) 3/13 | Hi-Res 24/48 |
| Die Young | 385731227 | Kevin Morby - Die Young.flac | Little Wide Open (2026) 2/13 | Hi-Res 24/48 |
| Rock Bottom | 145615887 | Kevin Morby - Rock Bottom.flac | This Is a Photograph (2022) 7/12 | Hi-Res 24/96 |
| Valley | 99765421 | Kevin Morby - Valley.flac | Sundowner (2020) 1/10 | Hi-Res 24/44.1 |
| Sing a Glad Song | 58800952 | Kevin Morby - Sing a Glad Song.flac | Oh My God (2019) 12/14 | Hi-Res 24/96 |
| OMG Rock n Roll | 58800944 | Kevin Morby - OMG Rock n Roll.flac | Oh My God (2019) 4/14 | Hi-Res 24/96 |
| Parade | 284256059 | Kevin Morby - Parade.flac | Still Life (2014) 7/10 | CD 16/44.1 |

### Qobuz album IDs
Little Wide Open `zkts3co0ssu6s`; This Is A Photograph `mn3tlcbe91xua`; Sundowner `k5dzzq91l5eec`; Oh My God `cj0aqcibdw0hb`; Still Life `gi2on2wtd8tcc`.

### Notes / quirks
- Genre enriched via iTunes; all lyrics via lrclib.
- **lucida very flaky this session**: many tracks needed reload+reclick; several aborted mid-download (crdownload vanished) — Javelin, Sing a Glad Song, OMG Rock n Roll each took 2-3 attempts; OMG Rock n Roll also hit a server "Could not initialize request" error that cleared on reload. Sing a Glad Song produced a "(1)" duplicate from repeated clicks → renamed to drop the suffix.
- Reliable pattern confirmed: click → check `*.crdownload` exists & growing after ~20s → if not, reload `?url=` page and click again.

### Destination
`~/Downloads/Spotify downloads/Kevin Morby/`

## Related
- [download-a-track.md](download-a-track.md)
