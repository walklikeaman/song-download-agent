# Song Download Agent — Wiki Index

> LLM-maintained knowledge base. Raw sources live in `raw/`. See `SCHEMA.md` for conventions.

## Process pages

| Page | What it covers |
|---|---|
| [download-a-track.md](download-a-track.md) | Full workflow: select source → lucida.to API → download → move → tag → Spotify sync |
| [tag-fixer-pipeline.md](tag-fixer-pipeline.md) | All tag_fixer.py enrichment steps in order |
| [spotify-sync.md](spotify-sync.md) | Add to New Music {year} playlist + remove from Liked Songs via Spotify Web API |
| [token-renewal.md](token-renewal.md) | How to renew the lucida.to session token |

## Concept pages

| Page | What it covers |
|---|---|
| [lucida-to-api.md](lucida-to-api.md) | Handoff API flow, polling, download URL, CDN behaviour |
| [cloudflare-behaviour.md](cloudflare-behaviour.md) | Why Python/curl fail; what passes; real-browser requirement |
| [genre-pipeline.md](genre-pipeline.md) | 5-source genre chain: iTunes → cache → MusicBrainz → Wikipedia |
| [lyrics-pipeline.md](lyrics-pipeline.md) | 6-source lyrics chain with per-source notes |
| [chrome-extension-setup.md](chrome-extension-setup.md) | iMac vs laptop browser, deviceId, selection |
| [source-quality-guide.md](source-quality-guide.md) | Qobuz > Tidal > Amazon > Deezer priority; never lossy |

## Entity pages

| Page | What it covers |
|---|---|
| [artist-jim-noir.md](artist-jim-noir.md) | Session notes, ASINs, downloaded tracks, tag results |
| [artist-neutral-milk-hotel.md](artist-neutral-milk-hotel.md) | Session notes, ASIN, downloaded track, tag results |
| [artist-dreams-on-tape.md](artist-dreams-on-tape.md) | Session notes, ASINs, downloaded tracks, quirks (bad ASINs, CDN retries) |
| [artist-glyders.md](artist-glyders.md) | Session notes, Qobuz track IDs, 2 tracks downloaded (not on Amazon Music) |
| [artist-the-neville-brothers.md](artist-the-neville-brothers.md) | Session notes, ASIN, Voodoo downloaded (CD quality, 1989 catalogue) |
| [artist-little-barrie.md](artist-little-barrie.md) | Session notes, ASINs, 3 tracks from Gravity Freeze (2026) |
| [artist-levitation-room.md](artist-levitation-room.md) | Session notes, ASIN, Equinox (Hi-Res 24/48, Equinox EP 2026); Spotify auto-playback quirk |
| [artist-violet-grohl.md](artist-violet-grohl.md) | Session notes, ASINs, 3 tracks (Bug In The Cake, 595, THUM); CD quality |
| [artist-paul-mccartney.md](artist-paul-mccartney.md) | Session notes, ASINs, 3 tracks from The Boys of Dungeon Lane (2026); standard vs deluxe edition ASINs; lucida uh-oh retry |
| [artist-kurt-vile.md](artist-kurt-vile.md) | Session notes, ASINs, 4 tracks (Philadelphia's been good to me + Back to Moon Beach); lucida flaky-click + 520 outage; Spotify full-event removal fix |
| [artist-the-call.md](artist-the-call.md) | 5/8 tracks downloaded (Qobuz+Amazon mixed); 3 unavailable in lossless (Modern Romans/self-titled); Qobuz non-sample + Amazon unavailable-for-streaming quirks; python3 path note |
| [artist-common-saints.md](artist-common-saints.md) | 6 tracks, all Hi-Res 24-bit from Qobuz (Cinema 3000 + singles/EPs); lucida mid-download abort quirk |
| [artist-mike-sanders.md](artist-mike-sanders.md) | 3 instrumental singles from Qobuz (Soul Arch/Wave Paths Hi-Res); repeated lucida abort-on-fetch |
| [artist-jesse-roper.md](artist-jesse-roper.md) | Sweet Little Caroline (Hi-Res 24/44.1, Amazon, Blues-Rock) |
| [artist-kevin-morby.md](artist-kevin-morby.md) | 8 tracks from Qobuz (7 Hi-Res); 5 albums 2014–2026; heavy lucida flakiness + retry pattern |
| [artist-fink.md](artist-fink.md) | 4 tracks (The City Is Coming To Erase It All 2026, Hi-Res 24/48); lucida Qobuz-down → Amazon album per-track expand workaround |

## Error pages

| Page | What it covers |
|---|---|
| [error-cloudflare-block.md](error-cloudflare-block.md) | 403 on Python/curl, TLS fingerprinting, solution |
| [error-poll-failed-to-fetch.md](error-poll-failed-to-fetch.md) | Transient CDN "Failed to fetch" errors, fallback logic |
| [error-download-to-wrong-machine.md](error-download-to-wrong-machine.md) | Files landing on laptop instead of iMac |

## Reference pages

| Page | What it covers |
|---|---|
| [ref-tag-fields.md](ref-tag-fields.md) | All FLAC tags written/removed/preserved by tag_fixer.py |
| [ref-config-files.md](ref-config-files.md) | artist_genres.json and artist_groups.json formats |

## Meta

- [_ingest_log.md](_ingest_log.md) — what was ingested and when
- [_lint_report.md](_lint_report.md) — latest lint findings
- [SCHEMA.md](SCHEMA.md) — wiki conventions and page types
