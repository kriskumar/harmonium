# Harmonium

A harmonium you can play in the browser. There is no build step:
open `index.html`. Served over HTTPS (such as GitHub Pages) it also installs as an app on
iPhone, Android and desktop, and works offline; `sw.js`, `manifest.webmanifest` and `icons/` are for that.

- **Keys:** touch, mouse, or typing. `Z`–`M` is the lower octave, `Q`–`]` the upper; sharps are on the row above each.
- **Bellows:** automatic by default. Turn off "Auto bellows" and pump by dragging the red bellows or tapping `Space`.
- **Reeds:** one to four sets; each has its own stop, beside the coupler, tremolo, and Sa and Pa drones.
- **Sound:** classic, mellow, bright, nasal or old, with brightness, shimmer and echo sliders.
- **Ragas:** choose one of 78 ragas (or ten thaats) and the key Sa starts on; its keys are marked and a guide walks up and down it.
- **Chord mode:** one-touch chords that the chosen raga's notes can form, on brass pads or `Z`–`/`, with the keys free for melody.
- **Chords tab:** 399 bhajans with their words, chords and (for most) raga, found by words, number or raga, moved to any Sa, to step through by button or keyboard, or play along with the taal in a timing you tap yourself.
- **Backing:** tabla, dholak and manjira in 15 taals, in step with the tunes, with patterns such as laggi, fills and an ending on sam; two tanpuras tuned to the raga; and a swarmandal to strum.
- **Speed:** tap it, halve or double it, or let the taal speed up on sam every few cycles.
- **Tuning:** fine tuning in cents, and a tuner that listens and can set Sa.
- **Practice:** a large beat display, a daily goal and history, saved setups and playlists.
- **Songs:** scales, tunes and bhajans to hear and follow, and your own songs typed in sargam.
- **Voice recording:** your voice together with the music, kept in the browser until you download it. Afterwards, the Mix tab can rebalance the voice, harmonium, drums and strings.
- **Also:** choose which key is Sa, transpose, record and play back, and follow guided scales and tunes.

The sound is synthesized with the Web Audio API, except the drums and tanpura. Tanpura: rebuilt from measurements of real strings recorded by sankalp and luckylittleraven (Freesound, CC0). Tabla: real strokes recorded by dio_333 (Freesound, CC0), taken from the Sonic Pi sample set. Dholak: real strokes from [gbajpai10/Dholak](https://github.com/gbajpai10/Dholak), used with permission.
The Help tab explains every control and lists the sources for the ragas.

Bhajan melodies come from [Sai Rhythms](https://sairhythms.sathyasai.org/) sheet music (Sai Samarpan), which allows non-commercial use for devotional singing, learning and teaching, and from the book *The Gift of Love and Song*. Each song shows its source.

The words and chords of the Chords tab come from *Bhajan: Canto Devozionale*, a chord book for beginners (Mother Sai Publications), pages 40 to 54. Its play-along timing was made for this app.

## Tests

Browser tests, using the installed Google Chrome:

    uv run --no-project --with pytest --with pytest-xdist --with playwright pytest -q tests -n 2
