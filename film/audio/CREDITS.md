# Audio credits

## Music

**"Arena" by KV** — https://www.youtube.com/c/KVmusicprod
Royalty Free Music by https://www.free-stock-music.com
Source page: https://www.free-stock-music.com/kv-arena.html
License: Creative Commons Attribution 4.0 International (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/

File: `src/kv-arena.mp3` (320 kbps MP3, 108.8 s, 128 BPM)
sha256 `6e446a2db1999e27a2fcf75e5cb7bf536e16de23fd9aaaf8de1fc9768ccee0f6`, downloaded 2026-12-26.

Changes made for 《奇点前夜》 (see `bed_main` in `../audio.py`): excerpted and re-ordered on
beats, one passage low-passed and lowered under a voice, one passage slowed to a stop (tape
stop), mixed with sound effects and levelled.

From the first fold of the ending to the end, the score is lowered by 8 dB and dulled (1.8 kHz
low-pass, mixed in at 60 %) under the drums (`duck_ending`).

Bars of the source, 1-based: 21–28 (the last four bars of the first drop, then the breakdown,
which is low-passed and lowered under the voice) → 30–32 (build) → 33–36 (drop) → bar 45 up to
beat 2.5, where the recording is slowed to a stop over 0.62 s → silence → bar 45 from beat 3 to
the end of bar 47 at the original tempo → 54–56 → the closing chord (57).

When publishing the film, include the credit above (title, artist, source link, license link and
"edited") in the video description.

## Voice

`voice/zh.wav` is the muffled voice stem supplied with the project (synthesized speech,
band-limited; no recording of a real person). `../voice.py` lengthens the silence inside the
stem so that the pause is exactly 1.80 s, which is what the picture measures. `voice_file()` in
`../audio.py` then muffles it further, as if heard through a meeting-room door (90–2600 Hz,
then a steep 450 Hz low-pass and a short dark room tail), so that only the pitch of the voice,
its timing and the pause come through, not the words.

## Sound effects

Every tick, pop, whoosh, thump, riser, boom, slice, seal stamp, paper fold, heartbeat, lid click,
the "shing" of the first light, the rush down the hall, the room tone under the voice and the two
drums of the ending (a taiko-like hit and a bigger one for the dot) are synthesized from noise
and sine sweeps by `synth()` in `../audio.py`. No recordings or third-party samples are used.
