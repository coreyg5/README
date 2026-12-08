"""Procedural sound design (all synthesized locally - no licensing issues), suspense score and mixer.

mix(story, timing, narration_wav, out_wav, plan) where plan = dict(ambience=[(t0,t1,kind,gain)], music=[(t, intensity)], silences=[(t0,t1)])
"""
import json
import subprocess

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
RNG = np.random.default_rng(7)


def _t(d):
    return np.arange(int(d * SR)) / SR


def noise(d, seed=None):
    r = np.random.default_rng(seed) if seed is not None else RNG
    return r.standard_normal(int(d * SR)).astype(np.float32)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def lp(x, f, order=2):
    sos = signal.butter(order, f, btype="low", fs=SR, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def hp(x, f, order=2):
    sos = signal.butter(order, f, btype="high", fs=SR, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def env(d, a=0.005, r=0.2, shape=4.0):
    t = _t(d)
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) * shape / max(r, 1e-3))
    return e.astype(np.float32)


def sweep(f0, f1, d, kind="exp"):
    t = _t(d)
    if kind == "exp":
        f = f0 * (f1 / f0) ** (t / d)
    else:
        f = f0 + (f1 - f0) * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR).astype(np.float32)


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) + 1e-9
    return (x / m * peak).astype(np.float32)


def reverb_ir(d=1.6, decay=3.0, seed=3):
    n = noise(d, seed) * np.exp(-_t(d) * decay)
    n = lp(n, 6000)
    n[:int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))
    return n / np.sqrt(np.sum(n ** 2))


IR = None


def reverb(x, wet=0.25, d=1.6, decay=3.0):
    global IR
    if IR is None:
        IR = reverb_ir(d, decay)
    y = signal.fftconvolve(x, IR)[:len(x) + int(d * SR)]
    out = np.zeros(len(y), np.float32)
    out[:len(x)] += x * (1 - wet * 0.5)
    out += y.astype(np.float32) * wet
    return out


# ------------------------------------------------------------------ one-shots
def sfx_thud():
    d = 0.5
    s = sweep(110, 45, d) * env(d, 0.002, 0.18)
    s += lp(noise(d), 400) * env(d, 0.001, 0.05) * 0.6
    return norm(s)


def sfx_trunk_thump():
    d = 0.9
    s = sweep(75, 38, d) * env(d, 0.003, 0.28) * 1.2
    s += lp(noise(d), 250) * env(d, 0.002, 0.12)
    rattle = bp(noise(d), 300, 1800) * env(d, 0.05, 0.2) * 0.15
    s += np.roll(rattle, int(0.05 * SR))
    return norm(reverb(s, 0.15)[:int(1.2 * SR)])


def sfx_boom():
    d = 2.2
    s = sweep(60, 28, d) * env(d, 0.004, 1.0, 3)
    s += lp(noise(d), 180) * env(d, 0.002, 0.4) * 0.8
    s = np.tanh(s * 1.8)
    return norm(reverb(s, 0.3))


def sfx_sub():
    d = 1.4
    s = sweep(48, 30, d) * env(d, 0.01, 0.8, 3)
    return norm(s)


def sfx_whoosh(d=0.55, up=True):
    n = noise(d)
    t = _t(d)
    out = np.zeros_like(n)
    # time-varying bandpass by blending three bands
    bands = [bp(n, 300, 900), bp(n, 900, 2500), bp(n, 2500, 7000)]
    k = t / d
    w = [np.clip(1 - np.abs(k - c) * 2.2, 0, 1) for c in ((0.15, 0.5, 0.85) if up else (0.85, 0.5, 0.15))]
    for b, ww in zip(bands, w):
        out += b * ww
    e = np.sin(np.pi * np.clip(k, 0, 1)) ** 1.5
    return norm(out * e)


def sfx_click():
    d = 0.06
    s = np.sin(2 * np.pi * 1400 * _t(d)) * env(d, 0.001, 0.015) + np.sin(2 * np.pi * 700 * _t(d)) * env(d, 0.001, 0.02) * 0.6
    return norm(s, 0.7)


def sfx_pop():
    d = 0.25
    s = sweep(300, 900, d) * env(d, 0.002, 0.07)
    s += bp(noise(d), 1000, 5000) * env(d, 0.001, 0.02) * 0.3
    return norm(s, 0.8)


def sfx_paper(d=0.35):
    s = bp(noise(d), 1800, 7000) * env(d, 0.02, 0.12)
    s *= 1 + 0.6 * np.sin(2 * np.pi * 37 * _t(d))
    return norm(s, 0.6)


def sfx_paper_slide():
    d = 0.6
    s = bp(noise(d), 1200, 6000) * np.sin(np.pi * _t(d) / d) ** 2
    return norm(s, 0.6)


def sfx_stamp():
    d = 0.6
    s = sweep(160, 60, d) * env(d, 0.001, 0.08) * 1.2
    s += bp(noise(d), 800, 5000) * env(d, 0.001, 0.03) * 0.8
    return norm(reverb(s, 0.12)[:int(0.8 * SR)])


def sfx_draw():
    d = 1.2
    s = bp(noise(d), 2000, 8000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 6 * _t(d)))) * env(d, 0.05, 1.0, 1.5)
    return norm(s, 0.35)


def sfx_steps(n=5, gap=0.42):
    d = n * gap + 0.4
    out = np.zeros(int(d * SR), np.float32)
    for i in range(n):
        st = sweep(140, 70, 0.18) * env(0.18, 0.001, 0.05) + bp(noise(0.18), 1500, 5000) * env(0.18, 0.001, 0.015) * 0.4
        k = int(i * gap * SR)
        out[k:k + len(st)] += st * (0.8 + 0.2 * (i % 2))
    return norm(out, 0.7)


def sfx_hum(d=4.0):
    t = _t(d)
    s = sum(np.sin(2 * np.pi * 60 * h * t) / h for h in (1, 2, 3, 5)) * 0.3
    s += bp(noise(d), 2000, 6000) * 0.05
    return s.astype(np.float32)


def sfx_phone_off():
    d1 = 0.16
    a = np.sin(2 * np.pi * 880 * _t(d1)) * env(d1, 0.005, 0.12)
    b = np.sin(2 * np.pi * 587 * _t(0.3)) * env(0.3, 0.005, 0.25)
    return norm(np.concatenate([a, b]), 0.6)


def sfx_knob():
    out = np.zeros(int(0.4 * SR), np.float32)
    for i in range(5):
        cl = bp(noise(0.02), 2000, 8000) * env(0.02, 0.0005, 0.006)
        k = int(i * 0.05 * SR)
        out[k:k + len(cl)] += cl
    return norm(out, 0.6)


def sfx_static(d=1.3, cut=False):
    s = bp(noise(d), 500, 5000)
    gate = (np.random.default_rng(5).random(int(d * 40)) > 0.25).astype(np.float32)
    gate = np.repeat(gate, int(SR / 40))[:len(s)]
    if len(gate) < len(s):
        gate = np.pad(gate, (0, len(s) - len(gate)), constant_values=1)
    s *= 0.6 + 0.4 * gate
    if cut:
        s *= np.where(_t(d) < d * 0.7, 1, 0)
    else:
        s *= env(d, 0.01, d, 1.2)
    return norm(s, 0.5)


def sfx_blip_down():
    d = 0.45
    return norm(sweep(900, 250, d) * env(d, 0.005, 0.35, 2), 0.5)


def sfx_tick(n=4, gap=0.5):
    d = n * gap + 0.1
    out = np.zeros(int(d * SR), np.float32)
    for i in range(n):
        f = 2600 if i % 2 == 0 else 2000
        cl = (np.sin(2 * np.pi * f * _t(0.03)) + bp(noise(0.03), 3000, 9000) * 0.5) * env(0.03, 0.0005, 0.01)
        k = int(i * gap * SR)
        out[k:k + len(cl)] += cl
    return norm(out, 0.6)


def sfx_rewind():
    d = 0.7
    s = sweep(1800, 200, d) * 0.4 + bp(noise(d), 500, 4000) * 0.5
    s *= np.sin(np.pi * _t(d) / d)
    s *= 1 + 0.5 * np.sin(2 * np.pi * 18 * _t(d))
    return norm(s[::-1].copy(), 0.6)


def sfx_shutter():
    a = bp(noise(0.03), 1500, 7000) * env(0.03, 0.0005, 0.01)
    gap = np.zeros(int(0.06 * SR), np.float32)
    return norm(np.concatenate([a, gap, a * 0.7]), 0.6)


def sfx_pass_by():
    d = 1.4
    t = _t(d)
    s = bp(noise(d), 200, 3000) + lp(noise(d), 200) * 1.5
    s *= np.exp(-((t - 0.6) ** 2) / 0.05)
    return norm(s, 0.8)


def sfx_fuel_chime():
    d = 0.6
    a = np.sin(2 * np.pi * 1046 * _t(d)) * env(d, 0.003, 0.4)
    b = np.sin(2 * np.pi * 880 * _t(d)) * env(d, 0.003, 0.4)
    out = np.zeros(int(1.0 * SR), np.float32)
    out[:len(a)] += a
    out[int(0.25 * SR):int(0.25 * SR) + len(b)] += b
    return norm(out, 0.5)


def sfx_radio_chatter():
    d = 1.8
    s = bp(noise(d), 600, 2600)
    e = np.abs(signal.sosfilt(signal.butter(2, 6, fs=SR, output="sos"), noise(d, 9)))
    s *= e / (np.max(e) + 1e-9) * 1.5
    return norm(s, 0.4)


def sfx_leather():
    d = 0.6
    s = bp(noise(d), 200, 1200) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * _t(d)) ** 4) * env(d, 0.1, 0.4, 2)
    return norm(s, 0.5)


def sfx_heartbeat(n=3, gap=0.85):
    d = n * gap + 0.4
    out = np.zeros(int(d * SR), np.float32)
    for i in range(n):
        for off, g in ((0, 1.0), (0.22, 0.7)):
            b = sweep(70, 40, 0.25) * env(0.25, 0.004, 0.08) * g
            k = int((i * gap + off) * SR)
            out[k:k + len(b)] += b
    return norm(out, 0.9)


def sfx_alert():
    d = 0.5
    t = _t(d)
    tone = (np.sin(2 * np.pi * 853 * t) + np.sin(2 * np.pi * 960 * t)) * 0.5
    tone *= np.minimum(1, t / 0.01) * np.minimum(1, (d - t) / 0.01)
    gap = np.zeros(int(0.12 * SR), np.float32)
    return norm(np.concatenate([tone, gap, tone]), 0.5)


def sfx_riser(d=1.6):
    t = _t(d)
    s = bp(noise(d), 1000, 8000) * (t / d) ** 2 + sweep(200, 1200, d) * 0.25 * (t / d) ** 2
    return norm(s, 0.6)


def sfx_siren(d=4.0):
    t = _t(d)
    f = 700 + 250 * np.sin(2 * np.pi * 0.6 * t)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    s = lp(s, 1500) * np.minimum(1, t / 1.0) * np.minimum(1, (d - t) / 1.0)
    return norm(reverb(s, 0.4), 0.4)


def sfx_cash():
    d = 0.6
    s = np.zeros(int(d * SR), np.float32)
    for i in range(14):
        cl = bp(noise(0.02), 2500, 9000) * env(0.02, 0.0005, 0.008)
        k = int((i * 0.035 + 0.02 * RNG.random()) * SR)
        s[k:k + len(cl)] += cl
    return norm(s, 0.5)


def sfx_final_hit():
    s = sfx_boom()
    hit = bp(noise(0.3), 200, 6000) * env(0.3, 0.001, 0.1)
    s[:len(hit)] += hit
    return norm(s, 0.95)


def sfx_drone_high(d=3.5):
    t = _t(d)
    s = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 5.5 * t)) for f in (1174.7, 1180, 880))
    s *= np.sin(np.pi * t / d) ** 2
    return norm(s, 0.25)


SFX = {
    "thud": sfx_thud, "trunk_thump": sfx_trunk_thump, "boom": sfx_boom, "sub": sfx_sub, "whoosh": sfx_whoosh,
    "click": sfx_click, "pop": sfx_pop, "paper": sfx_paper, "paper_slide": sfx_paper_slide, "stamp": sfx_stamp,
    "draw": sfx_draw, "steps": sfx_steps, "hum": lambda: sfx_hum(3.5), "phone_off": sfx_phone_off, "knob": sfx_knob,
    "static": sfx_static, "static_cut": lambda: sfx_static(0.4, True), "blip_down": sfx_blip_down, "tick": sfx_tick,
    "tick_count": lambda: sfx_tick(10, 0.12), "rewind": sfx_rewind, "shutter": sfx_shutter, "pass_by": sfx_pass_by,
    "fuel_chime": sfx_fuel_chime, "radio_chatter": sfx_radio_chatter, "leather": sfx_leather, "heartbeat": sfx_heartbeat,
    "alert": sfx_alert, "riser": sfx_riser, "siren": sfx_siren, "cash": sfx_cash, "final_hit": sfx_final_hit,
    "drone_high": sfx_drone_high,
}
CONTROL = {"rain_car", "road", "drone_low", "music_cut"}  # handled by ambience / music plans


# ------------------------------------------------------------------ ambience loops
def amb_rain_car(d):
    n = noise(d, 11)
    s = lp(n, 1400) * 0.5 + bp(n, 2000, 6000) * 0.08
    drops = np.zeros(len(n), np.float32)
    idx = np.random.default_rng(4).integers(0, len(n) - 400, int(d * 60))
    for i in idx:
        drops[i:i + 300] += bp(noise(300 / SR), 1500, 6000) * env(300 / SR, 0.0005, 0.002) * 0.6
    return (s + drops).astype(np.float32)


def amb_rain_out(d):
    n = noise(d, 12)
    return (bp(n, 500, 7000) * 0.35 + lp(n, 300) * 0.2).astype(np.float32)


def amb_road(d):
    n = noise(d, 13)
    t = _t(d)
    rumble = lp(n, 120, 4) * 1.4 * (1 + 0.15 * np.sin(2 * np.pi * 0.3 * t))
    hiss = bp(n, 1500, 5000) * 0.12
    engine = (np.sin(2 * np.pi * 42 * t) + 0.5 * np.sin(2 * np.pi * 84 * t)) * 0.12
    return (rumble + hiss + engine).astype(np.float32)


def amb_hall(d):
    return (sfx_hum(d) * 0.5 + lp(noise(d, 14), 500) * 0.1).astype(np.float32)


AMB = {"rain_car": amb_rain_car, "rain_out": amb_rain_out, "road": amb_road, "hall": amb_hall}


# ------------------------------------------------------------------ music
def saw(f, t):
    return 2 * ((f * t) % 1) - 1


def score(d, intensity, silences=()):
    """Suspense score. intensity: list of (t, 0..1) keyframes."""
    t = _t(d)
    ki = np.interp(t, [k[0] for k in intensity], [k[1] for k in intensity]).astype(np.float32)
    # pad: D minor cluster, detuned saws
    pad = np.zeros_like(t, dtype=np.float32)
    for f in (73.42, 110.0, 146.83, 174.61, 220.0):
        for det in (-0.25, 0.25):
            pad += saw(f + det, t + RNG.random()) * 0.12
    pad = lp(pad, 700, 2) * (0.55 + 0.25 * np.sin(2 * np.pi * 0.07 * t))
    # high tension layer (tremolo strings-ish)
    hi = sum(np.sin(2 * np.pi * f * t) for f in (587.33, 880.0, 932.33)) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t)) * 0.06
    # pulse bass (100 bpm eighths)
    beat = 60 / 100 / 2
    ph = (t % beat) / beat
    bass = (np.sin(2 * np.pi * 36.7 * t) + 0.4 * saw(36.7, t)) * np.exp(-ph * 5) * 0.55
    # ticking
    tick_env = np.exp(-((t % (beat * 2)) / (beat * 2)) * 60)
    ticks = hp(noise(d, 21), 5000) * tick_env * 0.07
    music = pad * (0.35 + 0.4 * ki) + hi * np.clip((ki - 0.45) * 2.5, 0, 1) + bass * np.clip((ki - 0.25) * 1.6, 0, 1) \
        + ticks * np.clip((ki - 0.35) * 2, 0, 1)
    music = lp(music, 4000)
    g = np.ones_like(t, dtype=np.float32)
    for (a, b) in silences:
        ia, ib = int(a * SR), int(b * SR)
        fade = int(0.04 * SR)
        g[ia:ib] = 0
        g[max(0, ia - fade):ia] *= np.linspace(1, 0, ia - max(0, ia - fade))
        rin = int(0.8 * SR)
        g[ib:ib + rin] *= np.linspace(0, 1, len(g[ib:ib + rin]))
    return (music * g).astype(np.float32)


# ------------------------------------------------------------------ mixer
def db(x):
    return 10 ** (x / 20)


def place(bus, clip, t0, gain=1.0):
    i = int(t0 * SR)
    if i >= len(bus):
        return
    j = min(len(bus), i + len(clip))
    bus[max(0, i):j] += clip[max(0, -i):j - i] * gain


def envelope_follow(x, attack=0.01, release=0.25):
    a = np.abs(x)
    sos = signal.butter(1, 8, fs=SR, output="sos")
    e = signal.sosfilt(sos, a)
    e = e / (np.max(e) + 1e-9)
    return np.clip(e * 4, 0, 1).astype(np.float32)


def mix(duration, narration_wav, cues, plan, out_wav):
    n = int((duration + 0.5) * SR)
    voice, vsr = sf.read(narration_wav, dtype="float32")
    if voice.ndim > 1:
        voice = voice.mean(1)
    voice = signal.resample_poly(voice, SR, vsr).astype(np.float32)
    vbus = np.zeros(n, np.float32)
    vbus[:min(n, len(voice))] = voice[:n]
    vbus = norm(vbus, 0.9)
    # light presence + gentle compression on voice
    vbus = vbus + hp(vbus, 2500) * 0.15
    vbus = np.tanh(vbus * 1.4) / np.tanh(1.4)

    amb = np.zeros(n, np.float32)
    for (a, b, kind, g) in plan["ambience"]:
        d = b - a + 0.6
        clip = AMB[kind](d)
        clip = norm(clip, 0.9)
        fade = int(0.3 * SR)
        clip[:fade] *= np.linspace(0, 1, fade)
        clip[-fade:] *= np.linspace(1, 0, fade)
        place(amb, clip, a - 0.3, db(g))

    sfx = np.zeros(n, np.float32)
    cache = {}
    for (t0, name, g) in cues:
        if name in CONTROL or g <= 0:
            continue
        if name not in cache:
            cache[name] = SFX[name]()
        place(sfx, cache[name], t0, g * db(-6))
    sfx = reverb(sfx, 0.12)[:n]

    music = score(duration + 0.5, plan["music"], plan.get("silences", ()))[:n]
    music = norm(music, 0.9) * db(-17)
    music = reverb(music, 0.25)[:n]

    duck = envelope_follow(vbus)
    duck = signal.sosfilt(signal.butter(1, 3, fs=SR, output="sos"), duck).astype(np.float32)
    music_d = music * (1 - 0.55 * duck)
    amb_d = amb * db(-24) * (1 - 0.45 * duck)

    mixl = vbus + music_d + amb_d + sfx
    # stereo: slight width on music/amb
    left = vbus + music_d * 0.95 + amb_d * 1.05 + sfx
    right = vbus + np.roll(music_d, 240) * 1.0 + np.roll(amb_d, 480) * 0.95 + sfx
    st = np.stack([left, right], 1)
    st = st / (np.max(np.abs(st)) + 1e-9) * 0.95
    tmp = out_wav + ".raw.wav"
    sf.write(tmp, st, SR)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), out_wav], check=True)
    return out_wav
