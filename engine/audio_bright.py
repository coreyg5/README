"""Audio for the bright cartoon series: sly pizzicato/marimba score, extra household SFX, mixer.

Everything is synthesised in code (no licensing issues). Reuses the helpers in engine.audio.
"""
import subprocess

import numpy as np
import soundfile as sf
from scipy import signal

from . import audio as A
from .audio import SR, _t, noise, bp, lp, hp, env, sweep, norm, reverb, place, db, envelope_follow

RNG = np.random.default_rng(7)


# ------------------------------------------------------------------ SFX ------
def sfx_knock(n=3, gap=0.22):
    out = np.zeros(int((n * gap + 0.4) * SR), np.float32)
    for i in range(n):
        d = 0.18
        k = (lp(noise(d, 30 + i), 900) * 2 + np.sin(2 * np.pi * 110 * _t(d)) * 0.8) * env(d, 0.001, 0.06, 3)
        place(out, k, i * gap, 1.0 - 0.1 * i)
    return norm(reverb(out, 0.18, 0.6), 0.9)


def sfx_creak(d=1.1):
    t = _t(d)
    f = 340 + 90 * np.sin(2 * np.pi * 1.3 * t) + 40 * np.sin(2 * np.pi * 7 * t)
    tone = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 23 * t)))
    s = bp(tone, 250, 2500) * np.sin(np.pi * t / d) ** 0.6
    return norm(s, 0.45)


def sfx_tape():
    d = 0.45
    t = _t(d)
    s = bp(noise(d, 41), 1500, 9000) * (0.4 + 0.6 * (np.sin(2 * np.pi * 60 * t) > 0)) * env(d, 0.01, 0.2, 2)
    return norm(s, 0.5)


def sfx_printer(d=1.6):
    t = _t(d)
    s = bp(noise(d, 42), 300, 2400) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)) * 0.5
    s += np.sin(2 * np.pi * 180 * t + 2 * np.sin(2 * np.pi * 9 * t)) * 0.25
    s *= np.minimum(1, t / 0.08) * np.minimum(1, (d - t) / 0.15)
    return norm(s, 0.45)


def sfx_beep():
    d = 0.16
    return norm(np.sin(2 * np.pi * 1760 * _t(d)) * env(d, 0.003, 0.05), 0.35)


def sfx_rec():
    out = np.zeros(int(0.5 * SR), np.float32)
    place(out, sfx_beep(), 0)
    place(out, sfx_beep() * 0.8, 0.18)
    return out


def sfx_ding():
    d = 1.2
    t = _t(d)
    s = sum(np.sin(2 * np.pi * f * t) * g for f, g in ((1318.5, 1), (2637, 0.35), (1975.5, 0.25))) * np.exp(-t * 4)
    return norm(s, 0.4)


def sfx_slap():
    d = 0.25
    s = bp(noise(d, 43), 400, 5000) * env(d, 0.001, 0.05, 3) + np.sin(2 * np.pi * 90 * _t(d)) * env(d, 0.001, 0.08)
    return norm(s, 0.8)


def sfx_cuffs():
    out = np.zeros(int(0.5 * SR), np.float32)
    for i, f in enumerate((2400, 3100)):
        d = 0.12
        place(out, bp(noise(d, 50 + i), f, f * 2) * env(d, 0.001, 0.03), i * 0.12)
    return norm(out, 0.5)


def sfx_boing():
    d = 0.5
    t = _t(d)
    f = 220 + 160 * np.exp(-t * 6) * np.sin(2 * np.pi * 9 * t)
    return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, 0.003, 0.25), 0.45)


def sfx_scratch():
    """Record-scratch stop (the police reveal)."""
    d = 0.5
    t = _t(d)
    s = bp(noise(d, 44), 300, 4000) * np.sin(2 * np.pi * (14 - 18 * t) * t) ** 2 + sweep(900, 120, d) * 0.3
    return norm(s * env(d, 0.005, 0.2), 0.6)


SFX = {"knock": sfx_knock, "creak": sfx_creak, "tape": sfx_tape, "printer": sfx_printer, "beep": sfx_beep,
       "rec": sfx_rec, "ding": sfx_ding, "slap": sfx_slap, "cuffs": sfx_cuffs, "boing": sfx_boing, "scratch": sfx_scratch}
A.SFX.update(SFX)


# ------------------------------------------------------------------ ambience --
def amb_room(d):
    return (lp(noise(d, 61), 300) * 0.25 + A.sfx_hum(d) * 0.15).astype(np.float32)


def amb_street(d):
    t = _t(d)
    n = noise(d, 62)
    s = lp(n, 400) * 0.5 + bp(n, 800, 3000) * 0.06
    for k in range(3):  # distant passing cars
        c = 1.5 + k * 3.1
        s += bp(noise(d, 63 + k), 200, 1500) * np.exp(-((t - c) ** 2) / 0.6) * 0.5
    for k in range(6):  # birds
        c = 0.7 + k * 1.37
        dd = 0.12
        ch = np.sin(2 * np.pi * (3200 + 900 * np.sin(2 * np.pi * 30 * _t(dd))) * _t(dd)) * env(dd, 0.005, 0.05) * 0.15
        place(s, ch.astype(np.float32), c % max(0.1, d - 0.2))
    return s.astype(np.float32)


A.AMB.update({"room": amb_room, "street": amb_street})


# ------------------------------------------------------------------ score ----
def pluck(f, d=0.35, bright=1.0):
    t = _t(d)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) * bright + 0.12 * np.sin(6 * np.pi * f * t) * bright
    return (s * np.exp(-t * 9) * np.minimum(1, t / 0.003)).astype(np.float32)


def marimba(f, d=0.5):
    t = _t(d)
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 30)
    return (s * np.exp(-t * 7) * np.minimum(1, t / 0.002)).astype(np.float32)


def score_sly(d, intensity, silences=(), bpm=108):
    """Mischievous A-minor groove. intensity 0..1 adds layers (bass -> marimba -> hats -> low strings)."""
    n = int(d * SR)
    t = _t(d)
    ki = np.interp(t, [k[0] for k in intensity], [k[1] for k in intensity]).astype(np.float32)
    beat = 60 / bpm
    bass = np.zeros(n, np.float32)
    mar = np.zeros(n, np.float32)
    hat = np.zeros(n, np.float32)
    stab = np.zeros(n, np.float32)
    walk = [110.0, 130.81, 164.81, 155.56, 146.83, 130.81, 123.47, 103.83]  # A C E Eb D C B G#
    motif = [880.0, None, 1046.5, 987.77, None, 880.0, 830.61, None, 659.25, None, 698.46, 659.25, None, 622.25, 659.25, None]
    i = 0
    tt = 0.0
    while tt < d:
        place(bass, pluck(walk[i % len(walk)]), tt, 0.9)
        m = motif[(i * 2) % len(motif)], motif[(i * 2 + 1) % len(motif)]
        if m[0]:
            place(mar, marimba(m[0]), tt, 0.5)
        if m[1]:
            place(mar, marimba(m[1]), tt + beat / 2, 0.45)
        if i % 4 == 0:  # chord stab on each bar
            root = walk[i % len(walk)]
            for mul in (2.0, 2.0 * 1.189, 2.0 * 1.498):
                place(stab, marimba(root * mul, 0.35), tt, 0.28)
        if (i // 16) % 2 == 1 and m[0]:  # answer phrase: motif up a fourth every other 16 beats
            place(mar, marimba(m[0] * 1.335, 0.4), tt + beat * 0.75, 0.22)
        place(hat, hp(noise(0.04, 70 + i % 5), 7000) * env(0.04, 0.001, 0.012), tt + beat / 2, 0.35)
        if i % 2 == 1:
            place(hat, (lp(noise(0.12, 80), 2500) * env(0.12, 0.001, 0.04)).astype(np.float32), tt, 0.35)  # brush snare
        i += 1
        tt += beat
    strings = sum(np.sin(2 * np.pi * f * t + 0.2 * np.sin(2 * np.pi * 5 * t)) for f in (220.0, 261.63, 329.63)) * 0.1
    music = bass * np.clip(0.4 + ki, 0, 1) + mar * np.clip((ki - 0.15) * 2.5, 0, 1) + hat * np.clip((ki - 0.35) * 2.5, 0, 1) \
        + strings * np.clip((ki - 0.6) * 2.5, 0, 1) + stab * np.clip((ki - 0.4) * 2.5, 0, 1)
    g = np.ones(n, np.float32)
    for (a, b) in silences:
        ia, ib = int(a * SR), min(n, int(b * SR))
        f = int(0.03 * SR)
        g[ia:ib] = 0
        g[max(0, ia - f):ia] *= np.linspace(1, 0, ia - max(0, ia - f))
        r = int(0.5 * SR)
        g[ib:ib + r] *= np.linspace(0, 1, len(g[ib:ib + r]))
    return (lp(music, 6000) * g).astype(np.float32)


# ------------------------------------------------------------------ mixer ----
def mix(duration, narration_wav, cues, plan, out_wav, music_db=-19):
    n = int((duration + 0.5) * SR)
    voice, vsr = sf.read(narration_wav, dtype="float32")
    if voice.ndim > 1:
        voice = voice.mean(1)
    voice = signal.resample_poly(voice, SR, vsr).astype(np.float32)
    vbus = np.zeros(n, np.float32)
    vbus[:min(n, len(voice))] = voice[:n]
    vbus = norm(vbus, 0.9)
    vbus = vbus + hp(vbus, 2500) * 0.12
    vbus = np.tanh(vbus * 1.3) / np.tanh(1.3)

    amb = np.zeros(n, np.float32)
    for (a, b, kind, gn) in plan["ambience"]:
        clip = norm(A.AMB[kind](b - a + 0.6), 0.9)
        f = int(0.2 * SR)
        clip[:f] *= np.linspace(0, 1, f); clip[-f:] *= np.linspace(1, 0, f)
        place(amb, clip, a - 0.2, db(gn))

    sfx = np.zeros(n, np.float32)
    cache = {}
    for (t0, name, gn) in cues:
        if gn <= 0:
            continue
        if name not in cache:
            cache[name] = A.SFX[name]()
        place(sfx, cache[name], t0, gn * db(-5))
    sfx = reverb(sfx, 0.1)[:n]

    music = score_sly(duration + 0.5, plan["music"], plan.get("silences", ()))[:n]
    music = norm(music, 0.9) * db(music_db)
    music = reverb(music, 0.2)[:n]
    duck = signal.sosfilt(signal.butter(1, 3, fs=SR, output="sos"), envelope_follow(vbus)).astype(np.float32)
    music_d = music * (1 - 0.5 * duck)
    amb_d = amb * db(-26) * (1 - 0.4 * duck)
    left = vbus + music_d * 0.95 + amb_d * 1.05 + sfx
    right = vbus + np.roll(music_d, 240) + np.roll(amb_d, 480) * 0.95 + sfx
    st = np.stack([left, right], 1)
    st = st / (np.max(np.abs(st)) + 1e-9) * 0.95
    tmp = out_wav + ".raw.wav"
    sf.write(tmp, st, SR)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), out_wav], check=True)
    return out_wav
