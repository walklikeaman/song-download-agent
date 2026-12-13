# Hi-Res workflow for Spotify likes

1. Read Liked Songs through the Spotify connector. Keep each Spotify track ID
   and its parent release. Group by release and confirm titles and versions
   against the album track list. Download only the liked tracks.
2. For a single, look for the same recording on an album. Defer it if an album
   is announced. Ask about unresolved singles in one batch.
3. Check Qobuz for the matching album and its resolution. Use the track's
   More actions → Share link. Try DoubleDouble first, with external upload
   disabled, then Lucida. A service error advances to the next source.
4. If Qobuz does not yield Hi-Res, find the matching album on TIDAL, then
   Amazon Music, then Deezer. Verify artist, edition and track list against
   Spotify before passing the selected track links to Lucida and DoubleDouble.
   Choose the original lossless format. The loader sorts supplied track links
   in this order. Catalog discovery is a separate step.
5. Treat the streaming catalogs as starting points. If any catalog confirms
   a 24-bit edition that the download services did not deliver, search JTorrent
   for that exact album and edition. Check other accessible indexes if needed.
   Verify the listing and use its magnet link or .torrent file in uTorrent.
   Select the liked tracks when the client exposes the file list.
   Compare the actual resolution of available candidates. If no Hi-Res copy
   is obtainable, accept a verified CD-quality lossless copy from any source.
6. Verify the downloaded codec, bit depth, sample rate, album and track number.
   Check embedded cover art and lyrics. Record missing metadata. Save verified
   files under Music Archive/Artist/Album. Keep a CD copy as a fallback until
   an upgrade has been verified. Never upsample to meet the quality target.

Record each track's source, outcome and measured resolution so a later pass can
resume failed or CD-quality items without repeating completed work.


## Browser use

Use the user's already running main Chrome browser. Keep download work in a
background tab and close that tab after the run. Starting a queue must not launch
another Chrome instance, a separate profile, or an additional window. If the main
browser is not connected, report that connection requirement before proceeding.
The CLI currently connects to the Chrome instance listening on localhost:9222.
It does not launch Chrome or switch focus.
