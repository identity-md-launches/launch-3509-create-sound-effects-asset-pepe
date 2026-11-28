"""Render the PEPE RUN sprite with Python 3 and its standard library."""

import json
import math
import random
import struct
import wave
from pathlib import Path

RATE = 44100
GAP_MS = 90
FULL_SCALE = 32768
OUTPUT = Path(__file__).resolve().parent


def frames(ms):
    return round(ms * RATE / 1000)


def pitch(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def oscillator(shape, phase):
    if shape == "pulse":
        # The first eight harmonics of a 25% duty pulse.
        return sum(
            2 * math.sin(math.pi * harmonic / 4)
            * math.cos(math.tau * harmonic * phase)
            / (math.pi * harmonic)
            for harmonic in range(1, 9)
        )
    if shape == "triangle":
        return 1 - 4 * abs(phase % 1 - 0.5)
    return math.sin(math.tau * phase)


def tone(track, start, length, low, high=None, *, shape="pulse",
         gain=0.6, attack=3, release=25, decay=1):
    count = frames(length)
    low_hz = pitch(low)
    high_hz = pitch(high) if high is not None else low_hz
    phase = 0.13
    for i in range(count):
        progress = i / (count - 1)
        envelope = min(1, i / frames(attack), (count - 1 - i) / frames(release))
        envelope *= math.exp(-decay * progress)
        track[frames(start) + i] += gain * envelope * oscillator(shape, phase)
        phase += low_hz * (high_hz / low_hz) ** progress / RATE


def noise(track, start, length, *, clock, gain, seed, decay):
    rng = random.Random(seed)
    held = 0
    clock_frames = round(RATE / clock)
    count = frames(length)
    for i in range(count):
        if i % clock_frames == 0:
            held = rng.choice((-1, 1))
        envelope = min(1, i / frames(2), (count - 1 - i) / frames(12))
        track[frames(start) + i] += gain * held * envelope * math.exp(-decay * i / count)


def render_cues():
    menu = [0.0] * frames(100)
    tone(menu, 0, 42, 81, release=14)
    tone(menu, 40, 60, 88, release=38)

    jump = [0.0] * frames(180)
    tone(jump, 0, 180, 58, 88, release=52, decay=0.5)
    tone(jump, 0, 48, 46, 62, shape="triangle", gain=0.22)

    duck = [0.0] * frames(140)
    tone(duck, 0, 80, 72, 47, shape="triangle", gain=0.65)
    tone(duck, 60, 80, 52, 42, release=40, gain=0.42)

    landing = [0.0] * frames(100)
    tone(landing, 0, 100, 41, 29, shape="sine", gain=0.7, decay=4)
    noise(landing, 0, 56, clock=3800, gain=0.31, seed=7, decay=5)

    milestone = [0.0] * frames(420)
    for start, length, note in [(0, 95, 72), (70, 95, 76), (140, 95, 79), (210, 210, 84)]:
        tone(milestone, start, length, note, release=length // 2, decay=1.5)
        tone(milestone, start, length, note + 12, shape="sine", gain=0.14,
             release=length // 2, decay=3)

    revive = [0.0] * frames(510)
    for start, note in [(0, 55), (90, 62), (180, 67)]:
        tone(revive, start, 145, note, note + 3, shape="triangle",
             release=55, gain=0.45)
    for note in (67, 71, 74, 78):
        tone(revive, 270, 240, note, shape="triangle", gain=0.18, release=125)
    tone(revive, 305, 205, 90, shape="sine", gain=0.22, release=120)

    death = [0.0] * frames(460)
    for start, length, note in [(0, 125, 63), (105, 135, 60), (222, 238, 54)]:
        tone(death, start, length, note, note - 7, gain=0.65,
             release=length // 3)
        tone(death, start, length, note + 6, note - 1, shape="triangle",
             gain=0.25, release=length // 3)
    noise(death, 222, 238, clock=720, gain=0.20, seed=11, decay=2)
    return dict(menu=menu, jump=jump, duck=duck, landing=landing,
                milestone=milestone, revive=revive, death=death)


def pcm_cue(track, target_dbfs):
    # Remove the mean with an edge-preserving taper before quantization.
    taper = [math.sin(math.pi * i / (len(track) - 1)) ** 2 for i in range(len(track))]
    bias = math.fsum(track) / math.fsum(taper)
    centered = [sample - bias * weight for sample, weight in zip(track, taper)]
    scale = FULL_SCALE * 10 ** (target_dbfs / 20) / max(map(abs, centered))
    pcm = [round(sample * scale) for sample in centered]

    # Distribute the rounding remainder in one-LSB steps over the active interior.
    remainder = sum(pcm)
    adjustment = -1 if remainder > 0 else 1
    for i in range(frames(5), len(pcm) - frames(5)):
        if remainder == 0:
            break
        if abs(pcm[i]) > 16:
            pcm[i] += adjustment
            remainder += adjustment
    assert sum(pcm) == 0
    return pcm


def main():
    levels = dict(menu=-7, jump=-5, duck=-8, landing=-6,
                  milestone=-5, revive=-4.5, death=-4)
    silence = [0] * frames(GAP_MS)
    sprite = silence.copy()
    cue_map = {}
    for name, track in render_cues().items():
        start = round(len(sprite) * 1000 / RATE)
        sprite.extend(pcm_cue(track, levels[name]))
        end = round(len(sprite) * 1000 / RATE)
        assert (frames(start), frames(end)) == (len(sprite) - len(track), len(sprite))
        cue_map[name] = [start, end]
        sprite.extend(silence)

    with wave.open(str(OUTPUT / "cues.wav"), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(struct.pack(f"<{len(sprite)}h", *sprite))
    peak = max(map(abs, sprite))
    cue_map.update(sampleRate=RATE, channels=1, peakDbFS=20 * math.log10(peak / FULL_SCALE))
    (OUTPUT / "cues.json").write_text(json.dumps(cue_map, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
