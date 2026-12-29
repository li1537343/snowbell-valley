#!/usr/bin/env python3
"""《听雪钟谷》从 0 到完整呈现的配乐：26 秒渐进式国风氛围器乐 + 极轻点击反馈。

编配随场景从空到满逐步叠加：风雪与低音 → 拨弦 → 编钟 → 竹笛 → 完整合鸣。
"""
import math
import wave
from pathlib import Path
import numpy as np

SR = 48000
DUR = 624 / 24.0
N = int(SR * DUR)
rng = np.random.default_rng(20261229)
L = np.zeros(N, dtype=np.float64)
R = np.zeros(N, dtype=np.float64)
t_all = np.arange(N) / SR

D2, A2, D3, F3, G3, A3, C4, D4, F4, G4, A4, C5 = (
    73.42, 110.00, 146.83, 174.61, 196.00, 220.00,
    261.63, 293.66, 349.23, 392.00, 440.00, 523.25)


def add(start, sig, pan=0.0, gain=1.0):
    i = int(start * SR)
    if i >= N or i + len(sig) <= 0:
        return
    a, b = max(0, -i), min(len(sig), N - i)
    o = max(0, i)
    L[o:o + b - a] += sig[a:b] * gain * math.sqrt((1 - pan) / 2)
    R[o:o + b - a] += sig[a:b] * gain * math.sqrt((1 + pan) / 2)


def bell(freq, length=5.5, gain=0.22):
    t = np.arange(int(length * SR)) / SR
    sig = np.zeros_like(t)
    for ratio, amp, tau in [(1.0, 1.0, 3.0), (2.01, 0.42, 1.9), (2.76, 0.24, 1.15),
                            (4.07, 0.10, 0.65), (5.43, 0.05, 0.38)]:
        sig += amp * np.sin(2 * np.pi * freq * ratio * t) * np.exp(-t / tau)
    return sig * np.minimum(1.0, t / 0.008) * gain / 1.7


def guzheng(freq, length=2.2, gain=0.13):
    t = np.arange(int(length * SR)) / SR
    sig = np.zeros_like(t)
    for k, amp, tau in [(1, 1.0, 1.25), (2, 0.36, 0.70), (3, 0.14, 0.42), (4, 0.06, 0.26)]:
        sig += amp * np.sin(2 * np.pi * freq * k * t) * np.exp(-t / tau)
    return sig * np.minimum(1.0, t / 0.004) * gain


def flute(freq, length=3.4, gain=0.11):
    t = np.arange(int(length * SR)) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 4.6 * t) * np.minimum(1, t / 0.5)
    phase = 2 * np.pi * freq * np.cumsum(vib) / SR
    sig = np.sin(phase) + 0.18 * np.sin(2 * phase) + 0.04 * np.sin(3 * phase)
    env = np.minimum(1, t / 0.55) * np.minimum(1, np.maximum(0, (length - t) / 0.9))
    return sig * env * gain / 1.2


def click_tick(gain=0.045):
    t = np.arange(int(0.035 * SR)) / SR
    return (np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.004)
            + 0.4 * np.sin(2 * np.pi * 3600 * t) * np.exp(-t / 0.002)) * gain


def drone(freq, gain=0.045):
    sig = (np.sin(2 * np.pi * freq * t_all)
           + 0.30 * np.sin(2 * np.pi * freq * 1.5 * t_all + 0.7)
           + 0.12 * np.sin(2 * np.pi * freq * 2.0 * t_all + 1.3))
    swell = 0.30 + 0.70 * (0.5 - 0.5 * np.cos(2 * np.pi * np.minimum(1, t_all / DUR)))
    return sig * gain * swell


# 从 0 起步：只有风雪与低音，随落位逐步叠加声部
L += drone(D2, 0.052)
R += drone(A2, 0.030)
wind = np.convolve(rng.normal(0, 1, N), np.ones(600) / 600, mode="same")
swell = 0.35 + 0.65 * np.sin(np.pi * np.minimum(1, t_all / DUR)) ** 1.1
L += wind * 0.056 * swell
R += np.roll(wind, 1600) * 0.056 * swell

add(0.55, bell(D3, 5.2, 0.11), pan=-0.06)  # 新建场景点击

stage_dt = 40 / 24.0
stage_t = [1.0 + k * stage_dt for k in range(10)]
stage_notes = [D3, G3, A3, D4, F4, A3, G4, D4, A3, D4]
for k, (t0, f) in enumerate(zip(stage_t, stage_notes)):
    density = 0.55 + 0.45 * (k / 9.0)
    add(t0, bell(f, 3.8, (0.13 if k % 2 == 0 else 0.09) * density),
        pan=(-0.18 if k % 2 else 0.18))
    add(t0 + 0.32, guzheng(f * (2 if k < 5 else 1), 1.8, 0.095 * density),
        pan=0.18 if k % 2 else -0.18)
    if k >= 2:
        add(t0 + 0.88, guzheng([A4, C5, D4][k % 3], 1.6, 0.075 * density),
            pan=-0.16 if k % 2 else 0.16)
    for ratio in [0.34, 0.48, 0.60, 0.72]:
        add(t0 + stage_dt * ratio, click_tick(0.042), pan=(-0.25 if ratio < 0.5 else 0.25))

light_t = 1.0 + 10 * stage_dt  # 17.667s
add(light_t, bell(D3, 6.0, 0.24), pan=0.04)
add(light_t + 0.60, bell(A3, 5.0, 0.15), pan=-0.10)
add(light_t + 1.20, guzheng(D4, 2.4, 0.12), pan=0.14)
add(light_t + 2.20, flute(A4, 4.6, 0.12), pan=-0.08)

hold_t = light_t + 56 / 24.0  # 20.0s 完整成品
add(hold_t, bell(D3, 6.0, 0.25), pan=-0.04)
add(hold_t + 0.4, bell(G3, 5.4, 0.13), pan=0.10)
add(hold_t + 0.9, flute(D4, 4.8, 0.115), pan=0.12)
add(hold_t + 2.4, guzheng(A4, 2.6, 0.10), pan=-0.12)
add(hold_t + 3.6, click_tick(0.038), pan=0.05)

# 山谷混响
out_l, out_r = L.copy(), R.copy()
for delay, amp in [(0.13, 0.18), (0.29, 0.12), (0.51, 0.07), (0.83, 0.04)]:
    d = int(delay * SR)
    out_l[d:] += R[:-d] * amp
    out_r[d:] += L[:-d] * amp

fade_in = int(0.35 * SR)
fade_out = int(2.0 * SR)
out_l[:fade_in] *= np.linspace(0, 1, fade_in)
out_r[:fade_in] *= np.linspace(0, 1, fade_in)
out_l[-fade_out:] *= np.linspace(1, 0, fade_out)
out_r[-fade_out:] *= np.linspace(1, 0, fade_out)

peak = max(np.max(np.abs(out_l)), np.max(np.abs(out_r)))
stereo = np.stack([out_l, out_r], axis=1) * (0.75 / peak)
pcm = np.clip(stereo * 32767, -32768, 32767).astype("<i2")
out = Path(__file__).with_name("music_from_zero.wav")
with wave.open(str(out), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("written", out, "duration", round(DUR, 3), "peak", round(float(np.max(np.abs(stereo))), 3))
