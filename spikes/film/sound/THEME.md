# Midgard theme: two loop variants

The music was composed note by note in code and rendered only from recordings of real instruments.
No AI music or voice generation was used. The melody is original.

| file | what | size |
|---|---|---|
| theme_a.ogg / .mp3 | A: cello-led, D Aeolian, darker | 1.34 MB / 1.92 MB |
| theme_b.ogg / .mp3 | B: solo-violin-led with a horn answer, D Dorian, wider and higher | 1.44 MB / 1.92 MB |
| check_a.png / check_b.png | self-check: spectrogram and level of each part | |

* **Loop:** exactly 80.000 s (20 bars of 4/4 at 60 bpm). The file is one period of an endless piece. The drones, reverb and harp tails that run past the end were folded back onto the start, so the end continues into the start.
  * Opus: loop the whole file (3,840,000 samples at 48 kHz).
  * MP3: the loop starts after LAME's priming (1105 encoder samples, reported start_time 0.025057 s; about 1634 samples, or 0.0371 s, if the decoder's 529 are also kept) and runs 80.000 s.
  * The file starts 1 ms before a soft drum hit. A lossy codec leaves a tiny (about -50 dB) step where the file wraps, and the drum attack covers it.
* **Loudness:** -20.0 LUFS integrated.
  * True peak: A -2.3 dBTP (ogg) / -2.8 (mp3). B -4.0 / -4.2.
  * A needed up to 0.8 dB of limiting on 2% of samples. B needed none.
  * Formats: stereo, Opus 128k VBR at 48 kHz, MP3 192k at 44.1 kHz.

## Form (both variants, times in the file, which starts 0.5 s into the composition)
* 0-15.5 s: drones only (D2 + A2), with a soft heartbeat on a felt-mallet timpani and a large hand drum every 8 s.
* 15.5 s, phrase 1: A-D-C-A, a rising fourth then falling.
* 27.5 s, phrase 2: G-A-F-E-D, coming to rest on D.
* 39.5 s: an answer an octave lower that ends open on A.
* 51.5 s, climax: D-E-F-E-D-C-(B flat / B natural)-A.
* 67.5 s: a cadence down to a long D.
* 78-80 s: the drones carry back into the start.
* Harp: a few rolled chords. In B there are also four high single notes in the intro.

**A (Aeolian, darker)**
* The cello section plays the melody. The low answer is the cello section with a solo double bass an octave below.
* Under the climax the upper drone sinks from A to B flat (the minor sixth).

**B (Dorian, wider)**
* A solo violin plays the melody an octave higher. A French horn plays the answer.
* A soft viola section holds D4/A4 above, from the answer to the end.
* At the climax the melody's B natural sits over a G under the drone (the Dorian IV).
* The heartbeat is lighter: single hits, not pairs.

## Sources and licences
* **Samples: VSCO 2 Community Edition**, Versilian Studios / Sam Gossner, CC0 1.0. https://github.com/sgossner/VSCO-2-CE
  * Used: Solo Contrabass SusNV, Cello Section susvib, Viola Section susvib, Solo Violin Arco Vib, F Horn sus, Harp (KSHarp), Timpani 1 hits v3, and Ethnic Large drum mallet pp/mf.
  * Only these folders were downloaded.
  * No credit is legally required. The authors ask for it as a courtesy: "Samples: VSCO 2 Community Edition by Versilian Studios (CC0) - versilstudios.com".
* **Reverb: Voxengo IM Reverbs, "St Nicolaes Church" impulse**, by Aleksey Vaneev. https://www.voxengo.com/impulses/
  * Licence: "royalty-free for any purpose, including commercial usage". Only the reverberated audio is published, not the IR file.
  * This IR was made with Voxengo's Impulse Modeler, so it is a modelled church, not a recorded one.
  * No credit is required.

## Re-render
Work folder: `/home/ifoxp/.cache/ifoxp-theme/` (samples in `vsco/`, IR in `ir/`).
* `./build.sh` re-renders both variants deterministically (seeded humanisation).
* `src/render.py` is the composition and the sampler engine: note lists, sustain building, drones, mix and convolution reverb.
* `src/check.py` checks for clicks, dips and a dead seam, and draws the PNG.
* `src/master.py` sets loudness, applies the loop-aware limiter and rotates the loop.
* `src/yin.py` is the pitch check for all samples.
