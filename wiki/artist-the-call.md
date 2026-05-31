# The Call

> American rock band (1980–2000), led by Michael Been. Best known for "The Walls Came Down" and "Let the Day Begin".

## Session 1: 2026-05-31

8 liked tracks requested. **5 downloaded**, **3 unavailable in lossless** (see below). Sourcing mixed (Qobuz + Amazon) due to messy back-catalog availability. tag_fixer.py run. Spotify synced to "New Music 2026".

### Tracks downloaded (5)

| Title | Source | ID/ASIN | File | Album (per tag_fixer) | Quality |
|---|---|---|---|---|---|
| For Love | Qobuz | track 16655796 | The Call - For Love.flac | Let the Day Begin (1989) 7/11 | CD 16/44.1 |
| Let The Day Begin | Qobuz | track 16655790 | The Call - Let The Day Begin.flac | Let the Day Begin (1989) 1/11 | CD 16/44.1 |
| Oklahoma | Qobuz | track 186633931 | The Call - Oklahoma.flac | Reconciled (1986) 5/9 | CD 16/44.1 |
| I Still Believe (Great Design) | Qobuz | track 186633928 | The Call - I Still Believe (Great Design).flac | Reconciled (1986) 2/9 | CD 16/44.1 |
| The Walls Came Down | Amazon | B0C896VNC4 (Single Version reissue) | The Call - The Walls Came Down.flac | tagged Winning Combinations (2000) comp | CD 16/44.1 |

All genre Rock (Walls tagged Pop by iTunes). Lyrics found (lrclib) for the 4 album tracks; Walls had lyrics embedded.

### NOT available in lossless (3) — left in Liked Songs

| Title | Album | Why unavailable |
|---|---|---|
| Time Of Your Life | Modern Romans (1983) | Not on Amazon, Qobuz, or Deezer (studio) |
| Turn A Blind Eye | Modern Romans (1983) | Qobuz Mercury-Years comp = "Could not get non-sample file"; Amazon track "unavailable for streaming"; Deezer only Live versions |
| This Is Life | The Call (self-titled, 1997) | Not on Amazon or Qobuz |

→ The studio **Modern Romans** (1983) album and the 1997 self-titled album are essentially absent from the lossless services lucida supports. Only "The Walls Came Down" survived (via a later single-version reissue on Amazon).

### Destination

`~/Downloads/Spotify downloads/The Call/` (For Love + Walls landed in root → manually `mv`d).

### Source notes / quirks

- **Qobuz album track IDs** (read from `div.track[data-track]`): Let The Day Begin album `0060253785394`; Reconciled album `uc80zdswyelba`; Mercury-Years best-of `0060253785389`.
- **Qobuz "non-sample file" error**: the *Walls Came Down: Best Of The Mercury Years* comp tracks (Turn A Blind Eye 16655778, The Walls Came Down 16655777) only yielded preview/sample — lucida can't fetch the full file. Avoid that comp for downloads.
- **Amazon old-catalog "unavailable for streaming"**: the original Mercury-era single-track ASINs (e.g. Turn A Blind Eye B00JYXAXBK) error on lucida. Newer reissue ASINs (e.g. Walls Came Down Single Version B0C896VNC4) DO work.
- **lucida flaky click**: first `.download-button` click often didn't start; reload + reclick. Some clicks register with a >12s delay → caused duplicate downloads for Oklahoma and Walls (dupes moved to Trash). Lesson: wait ~20s before deciding to reclick.
- **python3 / requests**: the shell sometimes resolves `python3` to `/usr/bin/python3` (no `requests`). Use **`/usr/local/bin/python3 tag_fixer.py`**.

## Related

- [download-a-track.md](download-a-track.md)
- [spotify-sync.md](spotify-sync.md)
- [source-quality-guide.md](source-quality-guide.md)
