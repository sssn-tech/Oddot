# Audio credits

## Music

**"Arena" by KV** — https://www.youtube.com/c/KVmusicprod
Royalty Free Music by https://www.free-stock-music.com
Source page: https://www.free-stock-music.com/kv-arena.html
License: Creative Commons Attribution 4.0 International (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/

File: `src/kv-arena.mp3` (320 kbps MP3, 108.8 s, 128 BPM)
sha256 `6e446a2db1999e27a2fcf75e5cb7bf536e16de23fd9aaaf8de1fc9768ccee0f6`, downloaded 2026-12-26.

Changes made (v2): excerpted and re-ordered on bar lines (see `MAIN_EDIT` / `SOCIAL_EDIT` in
`../audio.py`), level-matched, faded at the end, mixed with sound effects and loudness-normalized.

- Main film: source bars 21–38 uncut (four bars of the first drop, the four-bar breakdown, the
  four-bar build, six bars of the second drop) → bars 55–56 and the natural tail (bar 57).
- 15 s film: source bars 23–24 → bar 32 → bars 33–35 → bar 56 and the tail (bar 57).

When publishing a film, include the credit above (title, artist, source link, license link and
"edited") in the video description.

## Sound effects

All ticks, pops, clicks, whooshes, the riser, the launch boom, the seam "slice" and the low thump
are synthesized from noise and sine sweeps by `synth()` in `../audio.py`. No recordings or
third-party samples are used.
