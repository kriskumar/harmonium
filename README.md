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
- **Backing:** tabla, dholak and manjira in nine taals, in step with the tunes; a tanpura tuned to the raga; and a swarmandal to strum.
- **Also:** choose which key is Sa, transpose, record and play back, and follow guided scales and tunes.

The sound is synthesized with the Web Audio API, except the drums. Tabla: real strokes recorded by dio_333 (Freesound, CC0), taken from the Sonic Pi sample set. Dholak: real strokes from [gbajpai10/Dholak](https://github.com/gbajpai10/Dholak), used with permission.
The Help tab explains every control and lists the sources for the ragas.
