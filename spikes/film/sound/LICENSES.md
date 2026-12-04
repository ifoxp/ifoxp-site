# Midgard ambience: sources and licences

Every file here is cut from a real field recording. Each source is either marked public domain
(Creative Commons Public Domain Mark 1.0, so no attribution is required) or licensed CC BY 3.0, which
requires the attribution line given below. None of the sources is NC, SA, BBC, YouTube or "personal use only".
Most of the recordings come from the radio aporee ::: maps archive (aporee.org), which the Internet Archive mirrors
with the licence the recordist chose. We credit the public-domain recordists as a courtesy.

## Shared processing (all loops)
- The cut is `[start, start+38 s]`. The loop body is `[start+2, start+38]`. Its last 2 s are equal-power
  (quarter-sine) crossfaded into the first 2 s of the cut (`[start, start+2]`), which makes a seamless 36.0 s loop
  with no fade to silence at the seam. The seam was checked sample by sample and on a spectrogram of two copies
  played back to back.
- Resampled to 44.1 kHz. "Mono" means one capsule (the left channel), not L+R, so spaced pairs do not comb-filter.
  4th-order high-pass at the cutoff listed for each file.
- Linear gain to -23 LUFS integrated (EBU R128). Where the true peak would pass -1 dBTP, a brickwall limiter at
  -2.5 dBFS catches only the rare transients. It runs over three back-to-back copies and the middle copy is kept, so
  the limiter state also wraps around the seam.
- Encoded as `.mp3` (LAME, 128 kbps CBR, 44.1 kHz) and as `.ogg` (Opus, 96 kbps VBR, 48 kHz).

## Main set (`out/`)

### wind.mp3 / wind.ogg: summit and standing stones (mono, 36.0 s)
- Source: "Grybeliai, Lithuania, in the blizzard" by alas23/sala (radio aporee, 2023-03-04).
  https://archive.org/details/aporee_59354_68115 (file `blizzardplane.flac`)
- Licence: Public Domain Mark 1.0. Courtesy credit: "Wind recording: alas23/sala, radio aporee (public domain)".
- Cut: 118.0–156.0 s, which holds one full gust swell. High-pass 130 Hz, which removes a steady low drone and
  mic rumble. Over 140.5–141.6 s a -9 dB high-shelf above 1.5 kHz is blended in to soften a faint bird chirp.
  Gain +0.4 dB.

### waterfall.mp3 / waterfall.ogg: falls (stereo, 36.0 s)
- Source: "Zakopane, Poland, Siklawica waterfall" by alas23/sala (radio aporee, 2025-11-04). This is a 24 m
  waterfall in the Polish Tatra Mountains.
  https://archive.org/details/aporee_70170_81768 (file `wodospadsiklavica11041630.flac`)
- Licence: Public Domain Mark 1.0. Courtesy credit: "Waterfall: alas23/sala, radio aporee (public domain)".
- Cut: 60.0–98.0 s. High-pass 30 Hz, gain -6.4 dB.

### hearth.mp3 / hearth.ogg: log hut (mono, 36.0 s)
- Source: "Colonel's House (fireplace), Kłodzko, Poland - 944 fireplace hiss and crackling" by Piotrek Zyla
  (radio aporee, 2022-12-01). Indoor fireplace, recorded close with an AB pair of Sennheiser MKH 8020 mics.
  https://archive.org/details/aporee_60408_69385 (file `944ABWOJCIECHOWICEfireplacehissandcracklingat2119221201002.flac`)
- Licence: Public Domain Mark 1.0. Courtesy credit: "Fireplace: Piotrek Zyla (piotrekzyla.com), radio aporee (public domain)".
- Cut: 20.0–58.0 s. High-pass 50 Hz, gain +3.7 dB, limiter on about 11 crackle peaks (up to about 5 dB).

### forest.mp3 / forest.ogg: tower and ruins (mono, 36.0 s)
- Source: "Alytus, Lithuania - Cold windy forest" by Martynas Baranauskas (radio aporee, 2026-02-08). Old
  snow-covered forest on a windy day.
  https://archive.org/details/aporee_70978_82772 (file `RadziunupiliakalnisEM272Z10802261400.flac`)
- Licence: Public Domain Mark 1.0. Courtesy credit: "Winter forest: Martynas Baranauskas, radio aporee (public domain)".
- Cut: 6.0–44.0 s, which ends before the bird and woodpecker heard from about 48 s on. High-pass 50 Hz,
  gain +2.1 dB, limiter on one peak.

### stream.mp3 / stream.ogg: between the tower and the falls (mono, 36.0 s)
- Source: "Alytus, Lithuania - Brook among thawing snow" by Martynas Baranauskas (radio aporee, 2026-03-07).
  https://archive.org/details/aporee_71794_83851 (file `0703261149BrookamongthawingsnowEM272F3.flac`)
- Licence: Public Domain Mark 1.0. Courtesy credit: "Brook: Martynas Baranauskas, radio aporee (public domain)".
- Cut: 20.0–58.0 s. High-pass 60 Hz, gain -0.2 dB.

### whoosh.mp3 / whoosh.ogg: camera moves between stations (mono, 1.2 s)
- Source: the same blizzard recording as `wind` (alas23/sala, aporee_59354_68115, Public Domain Mark 1.0).
- Cut: 135.5–136.7 s, the peak of a gust. High-pass 150 Hz (4th order), low-pass 9 kHz, quarter-sine fade in over
  0.5 s and fade out over 0.7 s, peak -6 dBFS (+4.4 dB).

## Backups (`out/backup/`, same processing)

| file | source | licence | cut | notes |
|---|---|---|---|---|
| wind_backup | "Pic du Canigou - Sound of Wind on top of the Canigou Mountain", David Lagarde, https://archive.org/details/aporee_65562_75723 | PD Mark 1.0 | 60.0–98.0 s | HP 120 Hz, +18.8 dB. Mostly low buffeting: the weaker choice |
| waterfall_backup | "Koseška korita, Kobarid, Slovenia - Waterfall Brusnik", Bojan Marusic, https://archive.org/details/aporee_57160_65424 | PD Mark 1.0 | 40.0–78.0 s | stereo, HP 30 Hz, -3.6 dB; the only source file is a VBR mp3 |
| hearth_backup | "Colonel's House (fireplace) - 945 fireplace close-up (hiss)", Piotrek Zyla, https://archive.org/details/aporee_60408_69386 | PD Mark 1.0 | 30.0–68.0 s | HP 50 Hz, +5.5 dB, limiter |
| forest_backup | "Schönbuch, Tübingen, Germany - The first snow of winter", thirdsilence, https://archive.org/details/aporee_66005_76312 | **CC BY 3.0** | 40.0–78.0 s | HP 50 Hz, +13.5 dB, limiter; the only source file is an mp3 |
| stream_backup | "Stream on the Slopes of Tromsdalstinden / Sálašoaivi in North Norway / Sápmi", Angus Carlyle, https://archive.org/details/aporee_65128_75222 | PD Mark 1.0 | 40.0–78.0 s | HP 60 Hz, +6.5 dB |

Required attribution if `forest_backup` is used:
> "The first snow of winter" (Schönbuch, Tübingen) by thirdsilence, radio aporee / Internet Archive
> (https://archive.org/details/aporee_66005_76312), licensed CC BY 3.0
> (https://creativecommons.org/licenses/by/3.0/). Trimmed, looped, filtered and loudness-normalised.

## Rejected
- US National Park Service sound libraries (Yellowstone woodstove, Peale Island wind, Rocky Mountain wind and stream):
  every media page says "Multimedia made available by NPS should not be presumed to be public domain". Many items are
  credited to non-federal partners (MSU Acoustic Atlas, J. Job), so they are not clearly public domain.
- Wikimedia Commons: almost all the suitable wind, waterfall and forest audio is CC BY-SA. The few PD/CC0 files
  were weaker.


## 2026-12-04, after the owner listened

wind and forest: the microphone's wind rumble cut - looped 3x, high-pass 300 Hz twice (24 dB/oct), low-pass 7 kHz, the middle copy kept (a clean seam), loudness -26 LUFS; opus 96k + mp3 128k.
