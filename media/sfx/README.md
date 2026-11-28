# PEPE RUN sound effects

`cues.wav` is a 2.630-second mono sprite in 44,100 Hz, 16-bit signed PCM. Measured sample peak is −4.000088 dBFS. The shortest run of digital silence separating cues or padding the file edges is 3,970 samples (90.023 ms), including the zero-valued envelope endpoints. The cue map reserves 90 ms of silence at each boundary. Each cue and the whole sprite have an exact zero sample sum.

`cues.json` keeps the earlier pack’s top-level cue names and two-element millisecond ranges, with inclusive starts and exclusive ends. The three additional fields record the sample rate, channel count and measured sample peak in dBFS.

| Cue | Duration | Sound |
| --- | ---: | --- |
| menu | 100 ms | Two bright pulse notes for interface selection |
| jump | 180 ms | Rising pulse glide with a brief triangle accent |
| duck | 140 ms | Dropping triangle glide into a low pulse |
| landing | 100 ms | Low sine thud with a clocked noise transient |
| milestone | 420 ms | Rising four-note pulse chime with octave accents |
| revive | 510 ms | Ascending triangle fanfare, sustained chord and high shimmer for the Royal skin’s extra life |
| death | 460 ms | Three descending, detuned bends with a low-clock noise tail |

Run `python3 media/sfx/synthesize.py` from the repository root to regenerate both files. The source uses the Python standard library. The sprite is mono. Timing, sample peak and silence were checked against the rendered PCM. Perceptual balance in gameplay has yet to be reviewed.

Every sound is original synthesized work using no third-party samples. The earlier pack served as a reference for filenames and cue naming. The audio, cue map and generation source are dedicated to the public domain under [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/).
