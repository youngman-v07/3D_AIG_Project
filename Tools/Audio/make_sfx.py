# 임시 품질 합성음. 나중에 실제 에셋으로 교체 가능 (파일명은 SoundId와 1:1 유지).
import math
import os
import random
import struct
import sys
import wave

SR = 44100
PEAK = 0.9
MIN_LEN, MAX_LEN = 0.05, 4.0


def n_samples(sec):
    return int(sec * SR)


def noise(rng, sec):
    return [rng.uniform(-1.0, 1.0) for _ in range(n_samples(sec))]


def lowpass(x, cutoff):
    a = 1.0 - math.exp(-2.0 * math.pi * cutoff / SR)
    y, s = [], 0.0
    for v in x:
        s += a * (v - s)
        y.append(s)
    return y


def lowpass_sweep(x, c0, c1):
    n = len(x)
    y, s = [], 0.0
    for i, v in enumerate(x):
        c = c0 + (c1 - c0) * i / max(1, n - 1)
        a = 1.0 - math.exp(-2.0 * math.pi * c / SR)
        s += a * (v - s)
        y.append(s)
    return y


def highpass(x, cutoff):
    lp = lowpass(x, cutoff)
    return [v - l for v, l in zip(x, lp)]


def bandpass(x, lo, hi):
    return highpass(lowpass(x, hi), lo)


def env_ad(n, attack, decay_pow=3.0):
    # 어택 후 지수형 감쇠
    a = max(1, int(attack * SR))
    out = []
    for i in range(n):
        if i < a:
            out.append(i / a)
        else:
            t = (i - a) / max(1, n - a)
            out.append((1.0 - t) ** decay_pow)
    return out


def env_swell(n, peak_pos=0.5):
    out = []
    for i in range(n):
        t = i / max(1, n - 1)
        if t < peak_pos:
            out.append(math.sin(0.5 * math.pi * t / peak_pos))
        else:
            out.append(math.cos(0.5 * math.pi * (t - peak_pos) / (1.0 - peak_pos)))
    return out


def sine(freq, sec, phase=0.0):
    return [math.sin(2.0 * math.pi * freq * i / SR + phase) for i in range(n_samples(sec))]


def sine_curve(freq_fn, sec):
    # freq_fn(t01) -> Hz; 위상 누적으로 피치 곡선을 만든다
    n = n_samples(sec)
    ph, out = 0.0, []
    for i in range(n):
        ph += 2.0 * math.pi * freq_fn(i / max(1, n - 1)) / SR
        out.append(math.sin(ph))
    return out


def mul(a, b):
    return [x * y for x, y in zip(a, b)]


def scale(a, g):
    return [x * g for x in a]


def mix(*tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, v in enumerate(t):
            out[i] += v
    return out


def offset(x, sec):
    return [0.0] * n_samples(sec) + x


def fade_edges(x, ms=5):
    f = int(ms / 1000.0 * SR)
    n = len(x)
    for i in range(min(f, n)):
        g = i / f
        x[i] *= g
        x[n - 1 - i] *= g
    return x


def normalize(x):
    p = max(abs(v) for v in x) or 1.0
    g = PEAK / p
    return [v * g for v in x]


# ---- 사운드 정의 ----

def player_swing(rng):
    n = noise(rng, 0.3)
    s = lowpass_sweep(n, 600, 4000)
    s = highpass(s, 300)
    return mul(s, env_swell(len(s), 0.4))


def player_hit(rng):
    n = mul(lowpass(noise(rng, 0.2), 3000), env_ad(n_samples(0.2), 0.001, 6))
    b = mul(sine(110, 0.25), env_ad(n_samples(0.25), 0.002, 4))
    return mix(scale(n, 0.8), b)


def player_dodge(rng):
    n = bandpass(noise(rng, 0.35), 500, 3000)
    n = lowpass_sweep(n, 3000, 700)
    return mul(n, env_swell(len(n), 0.3))


def player_hurt(rng):
    t = sine_curve(lambda u: 260 - 120 * u, 0.3)
    t2 = sine_curve(lambda u: 520 - 240 * u, 0.3)
    tone = mix(t, scale(t2, 0.3))
    nz = scale(lowpass(noise(rng, 0.3), 1500), 0.3)
    return mul(mix(tone, nz), env_ad(n_samples(0.3), 0.005, 2.5))


def player_flask(rng):
    # 꿀꺽꿀꺽: 짧은 상승 피치 3번
    out = []
    for k in range(3):
        base = 220 + 40 * k
        g = sine_curve(lambda u, b=base: b + 260 * u, 0.12)
        g = mul(g, env_ad(len(g), 0.01, 2))
        out = mix(out, offset(g, 0.14 * k)) if out else g
    nz = scale(lowpass(noise(rng, 0.5), 2500), 0.08)
    return mix(out, nz)


def player_death(rng):
    t = sine_curve(lambda u: 180 * (1 - u) + 40 * u, 1.2)
    nz = scale(lowpass_sweep(noise(rng, 1.2), 1500, 150), 0.5)
    return mul(mix(t, nz), env_ad(n_samples(1.2), 0.01, 2))


def boss_telegraph(rng):
    # 점점 올라가는 경고 웅웅거림
    n = n_samples(0.9)
    t = sine_curve(lambda u: 90 + 110 * u, 0.9)
    t2 = sine_curve(lambda u: 180 + 220 * u, 0.9)
    nz = lowpass_sweep(noise(rng, 0.9), 200, 1200)
    sig = mix(t, scale(t2, 0.4), scale(nz, 0.3))
    return mul(sig, [min(1.0, i / (0.8 * n)) * (1.0 if i < 0.9 * n else (n - i) / (0.1 * n)) for i in range(n)])


def boss_attack_hit(rng):
    n = mul(lowpass(noise(rng, 0.4), 1800), env_ad(n_samples(0.4), 0.002, 5))
    b = mul(sine_curve(lambda u: 90 - 40 * u, 0.5), env_ad(n_samples(0.5), 0.003, 3))
    return mix(scale(n, 0.7), b)


def boss_hurt(rng):
    t = sine_curve(lambda u: 140 - 50 * u, 0.4)
    t = mix(t, scale([math.copysign(1, v) for v in t], 0.15))  # 거친 배음
    nz = scale(lowpass(noise(rng, 0.4), 900), 0.3)
    return mul(mix(t, nz), env_ad(n_samples(0.4), 0.01, 2.5))


def boss_phase_change(rng):
    t = sine_curve(lambda u: 50 + 90 * u, 1.8)
    t2 = sine_curve(lambda u: 100 + 180 * u, 1.8)
    nz = lowpass_sweep(noise(rng, 1.8), 300, 2500)
    sig = mix(t, scale(t2, 0.5), scale(nz, 0.35))
    return mul(sig, env_swell(len(sig), 0.6))


def boss_death(rng):
    t = sine_curve(lambda u: 110 * (1 - u) + 30 * u, 2.5)
    rumble = lowpass(noise(rng, 2.5), 250)
    crash = mul(lowpass(noise(rng, 2.5), 2000), env_ad(n_samples(2.5), 0.002, 8))
    sig = mix(t, scale(rumble, 1.2), scale(crash, 0.6))
    return mul(sig, env_ad(len(sig), 0.01, 1.6))


def boss_slam(rng):
    b = mul(sine_curve(lambda u: 80 - 45 * u, 0.9), env_ad(n_samples(0.9), 0.002, 3))
    n = mul(lowpass(noise(rng, 0.7), 1200), env_ad(n_samples(0.7), 0.001, 5))
    rumble = mul(lowpass(noise(rng, 0.9), 150), env_ad(n_samples(0.9), 0.01, 2))
    return mix(b, scale(n, 0.7), scale(rumble, 1.5))


def boss_roar(rng):
    n_ = n_samples(1.6)
    t = sine_curve(lambda u: 85 + 25 * math.sin(math.pi * u), 1.6)
    harm = [math.tanh(3 * v) for v in t]  # 거친 배음
    nz = bandpass(noise(rng, 1.6), 150, 1200)
    sig = mix(harm, scale(nz, 0.6))
    return mul(sig, env_swell(n_, 0.3))


def lightning(rng):
    n_ = n_samples(0.9)
    crack = mul(highpass(noise(rng, 0.9), 1500), env_ad(n_, 0.0005, 9))
    zap = mul(highpass(noise(rng, 0.9), 500), env_ad(n_, 0.001, 4))
    # 지직거림: 감쇠 중 무작위 게이트
    gate = []
    on = 1.0
    for i in range(n_):
        if i % 300 == 0:
            on = 1.0 if rng.random() < 0.65 else 0.2
        gate.append(on)
    zap = mul(zap, gate)
    low = mul(sine_curve(lambda u: 70 - 30 * u, 0.9), env_ad(n_, 0.002, 3))
    return mix(scale(crack, 0.9), scale(zap, 0.5), scale(low, 0.7))


def wolf_howl(rng):
    def f(u):
        return 330 + 330 * math.sin(0.5 * math.pi * min(1.0, u * 2.2)) - 180 * max(0.0, u - 0.6) / 0.4
    t = sine_curve(f, 2.8)
    t2 = sine_curve(lambda u: 2 * f(u), 2.8)
    vib = [1.0 + 0.04 * math.sin(2 * math.pi * 5.5 * i / SR) for i in range(len(t))]
    nz = scale(bandpass(noise(rng, 2.8), 400, 1800), 0.05)
    sig = mix(t, scale(t2, 0.25), nz)
    sig = mul(sig, vib)
    return mul(sig, env_swell(len(sig), 0.4))


def crowd_layer(rng, sec, lo, hi, voices, burst_rate):
    n_ = n_samples(sec)
    base = bandpass(noise(rng, sec), lo, hi)
    out = scale(base, 0.5)
    for _ in range(voices):
        # 개별 목소리: 느리게 변하는 진폭의 대역 노이즈
        v = bandpass(noise(rng, sec), rng.uniform(lo, lo * 1.5), rng.uniform(hi * 0.5, hi))
        slow = lowpass([rng.uniform(-1, 1) for _ in range(n_)], burst_rate)
        peak = max(abs(s) for s in slow) or 1.0
        slow = [0.5 + 0.5 * s / peak for s in slow]
        out = mix(out, mul(v, slow))
    return out


def crowd_cheer(rng):
    sig = crowd_layer(rng, 3.0, 300, 3000, 6, 4)
    return mul(sig, env_swell(len(sig), 0.3))


def crowd_murmur(rng):
    sig = crowd_layer(rng, 3.0, 150, 1000, 5, 2)
    return mul(sig, env_swell(len(sig), 0.5))


def crowd_silence(rng):
    # 완전한 무음 대신 아주 낮은 웅성거림
    sig = lowpass(noise(rng, 2.0), 400)
    sig = mix(sig, scale(sine(55, 2.0), 0.5))
    return mul(sig, env_swell(len(sig), 0.5))


def beep(freq, sec, vol=1.0):
    s = sine(freq, sec)
    return scale(mul(s, env_ad(len(s), 0.004, 2)), vol)


def ui_select(rng):
    return beep(880, 0.09)


def ui_confirm(rng):
    return mix(beep(660, 0.1), offset(beep(990, 0.14), 0.09))


def stage_clear(rng):
    out = []
    for k, f in enumerate([392, 523, 659, 784]):
        note = mix(beep(f, 0.5), scale(beep(f * 2, 0.5), 0.3))
        out = mix(out, offset(note, 0.14 * k)) if out else note
    return out


def ui_hover(rng):
    return beep(1320, 0.06, 0.5)


def ui_cancel(rng):
    return mix(beep(660, 0.09), offset(beep(440, 0.13), 0.08))


def ui_pause_open(rng):
    n = n_samples(0.3)
    t = sine_curve(lambda u: 300 + 300 * u, 0.3)
    nz = lowpass_sweep(noise(rng, 0.3), 400, 2000)
    return mul(mix(t, scale(nz, 0.2)), env_swell(n, 0.5))


def ui_pause_close(rng):
    n = n_samples(0.3)
    t = sine_curve(lambda u: 600 - 300 * u, 0.3)
    nz = lowpass_sweep(noise(rng, 0.3), 2000, 400)
    return mul(mix(t, scale(nz, 0.2)), env_swell(n, 0.5))


def ui_unlock(rng):
    out = []
    for k, f in enumerate([523, 784, 1047]):
        note = mix(beep(f, 0.4), scale(beep(f * 2, 0.4), 0.25))
        out = mix(out, offset(note, 0.09 * k)) if out else note
    return out


def ui_result(rng):
    # 결과창 등장: 낮은 화음 스윕 뒤에 맑은 종소리
    pad = mul(mix(sine(196, 0.9), sine(294, 0.9)), env_swell(n_samples(0.9), 0.4))
    bell = mix(beep(784, 0.7), scale(beep(1568, 0.7), 0.3))
    return mix(scale(pad, 0.6), offset(bell, 0.25))


def ui_step_done(rng):
    return mix(beep(784, 0.08), offset(beep(1175, 0.16), 0.07))


def shield_block(rng):
    # 금속 방패에 칼이 맞는 소리: 비정수배 금속 부분음 + 짧은 노이즈 타격음
    n_ = n_samples(0.35)
    sig = [0.0] * n_
    for freq, gain, pw in [(820, 1.0, 5.0), (1370, 0.7, 6.0), (2210, 0.5, 7.0), (3340, 0.35, 8.0), (4870, 0.2, 9.0)]:
        sig = mix(sig, scale(mul(sine(freq * rng.uniform(0.98, 1.02), 0.35), env_ad(n_, 0.001, pw)), gain))
    tick = mul(highpass(noise(rng, 0.35), 2500), env_ad(n_, 0.0005, 30))
    return mix(sig, scale(tick, 0.8))


SOUNDS = {
    "PlayerSwing": (player_swing, 1),
    "PlayerHit": (player_hit, 2),
    "PlayerDodge": (player_dodge, 3),
    "PlayerHurt": (player_hurt, 4),
    "PlayerFlask": (player_flask, 5),
    "PlayerDeath": (player_death, 6),
    "BossTelegraph": (boss_telegraph, 7),
    "BossAttackHit": (boss_attack_hit, 8),
    "BossHurt": (boss_hurt, 9),
    "BossPhaseChange": (boss_phase_change, 10),
    "BossDeath": (boss_death, 11),
    "BossSlam": (boss_slam, 12),
    "BossRoar": (boss_roar, 13),
    "Lightning": (lightning, 14),
    "WolfHowl": (wolf_howl, 15),
    "CrowdCheer": (crowd_cheer, 16),
    "CrowdMurmur": (crowd_murmur, 17),
    "CrowdSilence": (crowd_silence, 18),
    "UiSelect": (ui_select, 19),
    "UiConfirm": (ui_confirm, 20),
    "StageClear": (stage_clear, 21),
    "UiHover": (ui_hover, 22),
    "UiCancel": (ui_cancel, 23),
    "UiPauseOpen": (ui_pause_open, 24),
    "UiPauseClose": (ui_pause_close, 25),
    "UiUnlock": (ui_unlock, 26),
    "UiResult": (ui_result, 27),
    "UiStepDone": (ui_step_done, 28),
    "ShieldBlock": (shield_block, 29),
}


def write_wav(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v)) * 32767)) for v in samples))


def generate(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for name, (fn, seed) in SOUNDS.items():
        rng = random.Random(seed)
        samples = normalize(fade_edges(fn(rng)))
        write_wav(os.path.join(out_dir, name + ".wav"), samples)
        print("wrote", name)


def check(out_dir):
    ok_all = True
    for name in SOUNDS:
        path = os.path.join(out_dir, name + ".wav")
        if not os.path.exists(path):
            print(f"{name}: MISSING")
            ok_all = False
            continue
        with wave.open(path, "rb") as w:
            frames = w.readframes(w.getnframes())
            length = w.getnframes() / w.getframerate()
            fmt_ok = (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, SR)
        data = struct.unpack("<%dh" % (len(frames) // 2), frames)
        peak = max(abs(v) for v in data) / 32768.0
        ok = fmt_ok and MIN_LEN <= length <= MAX_LEN and peak <= 1.0
        ok_all &= ok
        print(f"{name}: len={length:.2f}s peak={peak:.3f} {'OK' if ok else 'FAIL'}")
    return ok_all


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print("usage: make_sfx.py <output dir> [--check]")
        return 2
    if "--check" in sys.argv:
        return 0 if check(args[0]) else 1
    generate(args[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
