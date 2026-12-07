# 임시 품질 합성 BGM. 나중에 실제 에셋으로 교체 가능 (파일명은 MusicId와 1:1 유지).
# 모든 이벤트는 루프 길이에서 되감아(wrap) 더하고, 드론은 루프 안에서 정수 주기를 돌게 해 이음매가 없다.
import math
import os
import random
import struct
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_sfx as sfx  # noqa: E402

SR = sfx.SR
LOOP_PEAK = 0.8
LOOP_MIN, LOOP_MAX = 20.0, 40.0
STING_MIN, STING_MAX = 2.0, 5.0

MINOR = [0, 2, 3, 5, 7, 8, 10]
PHRYG = [0, 1, 3, 5, 7, 8, 10]
DORIAN = [0, 2, 3, 5, 7, 9, 10]
HARM_MINOR = [0, 2, 3, 5, 7, 8, 11]


def hz(root, semis):
    return root * 2.0 ** (semis / 12.0)


class Loop:
    def __init__(self, bpm, bars):
        self.beat = SR * 60 // bpm
        assert self.beat * bpm == SR * 60, "bpm must give whole-sample beats"
        self.bpm, self.bars = bpm, bars
        self.n = self.beat * 4 * bars
        self.buf = [0.0] * self.n

    def step_pos(self, bar, step):
        return bar * self.beat * 4 + int(round(step * self.beat / 4.0))

    def add(self, sig, start, gain=1.0):
        n, buf = self.n, self.buf
        p = start % n
        for v in sig:
            buf[p] += v * gain
            p += 1
            if p == n:
                p = 0

    def drone(self, freq, gain, partials=((1, 1.0),)):
        # 루프 안에서 정수 주기가 되도록 주파수를 맞춘다
        f = round(freq * self.n / SR) * SR / self.n
        for mult, amp in partials:
            k = round(f * mult * self.n / SR)
            w = 2.0 * math.pi * k / self.n
            g = gain * amp
            buf = self.buf
            for i in range(self.n):
                buf[i] += g * math.sin(w * i)

    def seconds(self):
        return self.n / SR


def tone(freq, sec, kind="sine", attack=0.02, decay_pow=2.0):
    n = sfx.n_samples(sec)
    w = 2.0 * math.pi * freq / SR
    if kind == "sine":
        s = [math.sin(w * i) for i in range(n)]
    elif kind == "tri":
        s = [math.sin(w * i) + 0.11 * math.sin(3 * w * i) * -1 + 0.04 * math.sin(5 * w * i) for i in range(n)]
    else:  # brass: 배음 많은 톱니 근사
        s = [sum(math.sin(h * w * i) / h for h in (1, 2, 3, 4, 5)) * 0.45 for i in range(n)]
    return sfx.mul(s, sfx.env_ad(n, attack, decay_pow))


def kick(rng, sec=0.35, f0=110, f1=42, pitch_drop=0.12):
    n = sfx.n_samples(sec)
    ph, body = 0.0, []
    for i in range(n):
        t = i / SR
        f = f1 + (f0 - f1) * math.exp(-t / pitch_drop)
        ph += 2.0 * math.pi * f / SR
        body.append(math.sin(ph))
    body = sfx.mul(body, sfx.env_ad(n, 0.002, 3))
    click = sfx.mul(sfx.lowpass(sfx.noise(rng, sec), 2500), sfx.env_ad(n, 0.0005, 12))
    return sfx.mix(body, sfx.scale(click, 0.25))


def snare(rng, sec=0.22):
    n = sfx.n_samples(sec)
    nz = sfx.mul(sfx.bandpass(sfx.noise(rng, sec), 400, 4500), sfx.env_ad(n, 0.001, 5))
    body = sfx.mul(sfx.sine(190, sec), sfx.env_ad(n, 0.001, 6))
    return sfx.mix(nz, sfx.scale(body, 0.4))


def hat(rng, sec=0.06):
    n = sfx.n_samples(sec)
    return sfx.mul(sfx.highpass(sfx.noise(rng, sec), 6000), sfx.env_ad(n, 0.0005, 6))


def stone(rng, sec=0.5):
    # 골렘 전용 묵직한 돌 타격
    n = sfx.n_samples(sec)
    body = sfx.mul(sfx.sine(62, sec), sfx.env_ad(n, 0.004, 3))
    crack = sfx.mul(sfx.lowpass(sfx.noise(rng, sec), 900), sfx.env_ad(n, 0.001, 8))
    return sfx.mix(body, sfx.scale(crack, 0.6))


def war_drum(rng, sec=0.6):
    n = sfx.n_samples(sec)
    body = sfx.mul(sfx.sine_curve(lambda u: 85 - 25 * u, sec), sfx.env_ad(n, 0.003, 2.5))
    skin = sfx.mul(sfx.lowpass(sfx.noise(rng, sec), 1200), sfx.env_ad(n, 0.001, 7))
    return sfx.mix(body, sfx.scale(skin, 0.5))


def crowd_bed(rng, lp):
    # 루프 이음매를 위해 루프 길이를 맞춰 만든 뒤 앞뒤 크로스페이드로 이어 붙인다
    n = lp.n
    xf = SR  # 1초
    raw = sfx.bandpass([rng.uniform(-1, 1) for _ in range(n + xf)], 200, 1800)
    out = raw[:n]
    for i in range(xf):
        a = i / xf
        out[i] = raw[i] * a + raw[n + i] * (1.0 - a)
    return out


def pattern_hits(pat):
    return [i for i, c in enumerate(pat) if c != "."]


def melody_line(rng, scale, bars, density, octave_pool, phrase_bars=4):
    # 한 프레이즈를 만들어 반복해 곡의 기억에 남는 모티프로 쓴다
    notes = []
    degree = 0
    for b in range(phrase_bars):
        for beat in range(4):
            if rng.random() < density:
                degree = max(0, min(len(scale) - 1, degree + rng.choice([-2, -1, -1, 0, 1, 1, 2])))
                notes.append((b, beat, scale[degree] + 12 * rng.choice(octave_pool), rng.choice([1, 1, 2])))
    return notes


def build_loop(cfg, intense):
    rng = random.Random(cfg["seed"])  # 강도 변형도 같은 선율을 쓰도록 시드는 곡 단위
    lp = Loop(cfg["bpm"], cfg["bars"])
    root = cfg["root"]
    brng = random.Random(cfg["seed"] + (1000 if intense else 0))  # 타악 노이즈만 변형

    # 드론
    lp.drone(root, cfg["drone_gain"] * (1.3 if intense else 1.0), cfg["drone_partials"])
    lp.drone(hz(root, 7), cfg["drone_gain"] * 0.5, ((1, 1.0), (2, 0.2)))
    if intense:
        lp.drone(hz(root, 12), cfg["drone_gain"] * 0.4, ((1, 1.0), (3, 0.15)))

    # 코드 패드: 마디마다 근음 이동
    prog = cfg["prog"]
    for bar in range(lp.bars):
        deg = prog[bar % len(prog)]
        for off in (0, 7, 12 + cfg["scale"][2] if cfg.get("pad_third") else 12):
            f = hz(root * 2, cfg["scale"][deg % len(cfg["scale"])] + off)
            sec = lp.beat * 4 * 1.05 / SR
            sig = sfx.mul(tone(f, sec, "sine", 0.4, 1.0), sfx.env_swell(sfx.n_samples(sec), 0.5))
            lp.add(sig, lp.step_pos(bar, 0), cfg["pad_gain"])

    # 타악
    for bar in range(lp.bars):
        kp = cfg["kick"][bar % len(cfg["kick"])]
        for s in pattern_hits(kp):
            if cfg["drum"] == "stone":
                lp.add(stone(brng), lp.step_pos(bar, s), cfg["kick_gain"])
            elif cfg["drum"] == "war":
                lp.add(war_drum(brng), lp.step_pos(bar, s), cfg["kick_gain"])
            else:
                lp.add(kick(brng), lp.step_pos(bar, s), cfg["kick_gain"])
        sp = cfg["snare"][bar % len(cfg["snare"])]
        for s in pattern_hits(sp):
            lp.add(snare(brng), lp.step_pos(bar, s), cfg["snare_gain"])
        if intense and cfg["intense_hat"]:
            for s in range(0, 16, cfg["intense_hat"]):
                lp.add(hat(brng), lp.step_pos(bar, s), 0.12)
        if intense:
            ip = cfg["intense_kick"][bar % len(cfg["intense_kick"])]
            for s in pattern_hits(ip):
                lp.add(kick(brng, 0.3, 95, 40) if cfg["drum"] != "stone" else stone(brng, 0.4),
                       lp.step_pos(bar, s), cfg["kick_gain"] * 0.8)

    # 선율
    phrase = melody_line(rng, cfg["scale"], lp.bars, cfg["mel_density"], cfg["mel_octaves"])
    for ph_start in range(0, lp.bars, 4):
        for (b, beat, semi, length) in phrase:
            bar = ph_start + b
            if bar >= lp.bars:
                continue
            sec = length * lp.beat / SR * 0.95
            f = hz(root * 2, semi)
            sig = tone(f, sec + 0.4, cfg["mel_kind"], cfg["mel_attack"], 2.0)
            lp.add(sig, lp.step_pos(bar, beat * 4), cfg["mel_gain"])
            if intense:
                hi = tone(f * 2, sec + 0.3, cfg["mel_kind"], cfg["mel_attack"], 2.5)
                lp.add(hi, lp.step_pos(bar, beat * 4), cfg["mel_gain"] * 0.45)

    # 군중 웅성임(황제곡)
    if cfg.get("crowd"):
        bed = crowd_bed(random.Random(cfg["seed"] + 7), lp)
        lp.add(bed, 0, cfg["crowd"] * (1.5 if intense else 1.0))

    return finalize_loop(lp.buf)


def finalize_loop(buf):
    p = max(abs(v) for v in buf) or 1.0
    g = LOOP_PEAK / p
    return [v * g for v in buf]


TRACKS = {
    # 쓸쓸하고 느림
    "Title": dict(seed=101, bpm=70, bars=8, root=55.0, scale=MINOR, prog=[0, 5, 3, 4], drone_gain=0.5,
                  drone_partials=((1, 1.0), (2, 0.35), (3, 0.12)), pad_gain=0.12, pad_third=True,
                  drum="kick", kick=["x.......", "x......."], snare=["................"], kick_gain=0.35, snare_gain=0.0,
                  mel_density=0.4, mel_octaves=[0, 1], mel_kind="sine", mel_attack=0.08, mel_gain=0.28),
    # 약간 긴장
    "Lobby": dict(seed=102, bpm=90, bars=12, root=55.0, scale=DORIAN, prog=[0, 0, 3, 4], drone_gain=0.5,
                  drone_partials=((1, 1.0), (2, 0.4), (3, 0.2)), pad_gain=0.1, pad_third=True,
                  drum="kick", kick=["x.......x.......", "x.......x...x..."], snare=["................"],
                  kick_gain=0.3, snare_gain=0.0,
                  mel_density=0.5, mel_octaves=[0, 1], mel_kind="tri", mel_attack=0.03, mel_gain=0.26),
    # 조용함
    "Tutorial": dict(seed=103, bpm=75, bars=8, root=65.41, scale=MINOR, prog=[0, 2, 5, 4], drone_gain=0.4,
                     drone_partials=((1, 1.0), (2, 0.2)), pad_gain=0.14, pad_third=False,
                     drum="kick", kick=["................"], snare=["................"], kick_gain=0.0, snare_gain=0.0,
                     mel_density=0.3, mel_octaves=[1], mel_kind="sine", mel_attack=0.12, mel_gain=0.22),
    # 느리고 묵직한 돌 타악
    "BattleGolem": dict(seed=201, bpm=60, bars=8, root=36.71, scale=PHRYG, prog=[0, 0, 1, 0], drone_gain=0.7,
                        drone_partials=((1, 1.0), (2, 0.5), (3, 0.25)), pad_gain=0.08, pad_third=False,
                        drum="stone", kick=["x.......x.......", "x.......x.....x."], snare=["................"],
                        kick_gain=0.9, snare_gain=0.0, intense_kick=["....x.......x...", "................"],
                        intense_hat=0, mel_density=0.2, mel_octaves=[0], mel_kind="brass", mel_attack=0.1,
                        mel_gain=0.14),
    # 차갑고 빠름
    "BattleKnight": dict(seed=202, bpm=120, bars=16, root=73.42, scale=HARM_MINOR, prog=[0, 5, 3, 4], drone_gain=0.4,
                         drone_partials=((1, 1.0), (2, 0.4)), pad_gain=0.08, pad_third=True,
                         drum="kick", kick=["x.....x.x.......", "x.....x.x...x..."],
                         snare=["....x.......x..."], kick_gain=0.6, snare_gain=0.4,
                         intense_kick=["..x...x...x...x."], intense_hat=2,
                         mel_density=0.7, mel_octaves=[0, 1], mel_kind="tri", mel_attack=0.01, mel_gain=0.3),
    # 웅장한 금관 + 전쟁 북 + 군중
    "BattleEmperor": dict(seed=203, bpm=100, bars=12, root=49.0, scale=HARM_MINOR, prog=[0, 3, 4, 0], drone_gain=0.6,
                          drone_partials=((1, 1.0), (2, 0.5), (3, 0.3)), pad_gain=0.1, pad_third=True,
                          drum="war", kick=["x...x...x.x.x...", "x.......x.x.x.x."],
                          snare=["........x......."], kick_gain=0.7, snare_gain=0.3,
                          intense_kick=["..x...x...x...x."], intense_hat=4,
                          mel_density=0.45, mel_octaves=[0], mel_kind="brass", mel_attack=0.06, mel_gain=0.2,
                          crowd=0.05),
}

LOOPS = {}
for _name in TRACKS:
    LOOPS[_name] = (_name, False)
for _name in ("BattleGolem", "BattleKnight", "BattleEmperor"):
    LOOPS[_name + "_Intense"] = (_name, True)


def victory(rng):
    out = []
    root = 130.81
    for k, semis in enumerate([0, 4, 7, 12, 16]):
        note = sfx.mix(tone(hz(root, semis), 1.8, "brass", 0.03, 1.8),
                       sfx.scale(tone(hz(root, semis) * 2, 1.8, "sine", 0.03, 2.5), 0.3))
        out = sfx.mix(out, sfx.offset(note, 0.25 * k)) if out else note
    boom = sfx.mul(sfx.sine_curve(lambda u: 90 - 40 * u, 1.5), sfx.env_ad(sfx.n_samples(1.5), 0.003, 3))
    return sfx.mix(out, sfx.scale(boom, 0.9))


def defeat(rng):
    root = 110.0
    out = []
    for k, semis in enumerate([0, -2, -4, -7]):
        note = sfx.mix(tone(hz(root, semis), 2.6, "tri", 0.05, 1.6),
                       sfx.scale(tone(hz(root, semis - 12), 2.6, "sine", 0.05, 1.6), 0.8))
        out = sfx.mix(out, sfx.offset(note, 0.5 * k)) if out else note
    thud = sfx.mul(sfx.sine_curve(lambda u: 70 - 40 * u, 1.2), sfx.env_ad(sfx.n_samples(1.2), 0.003, 3))
    return sfx.mix(out, sfx.scale(thud, 0.9), sfx.offset(sfx.scale(thud, 0.6), 1.5))


STINGERS = {"Victory": (victory, 301), "Defeat": (defeat, 302)}


def write_wav(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, v)) * 32767)) for v in samples))


def generate(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for name, (track, intense) in LOOPS.items():
        samples = build_loop(TRACKS[track], intense)
        write_wav(os.path.join(out_dir, name + ".wav"), samples)
        print("wrote", name)
    for name, (fn, seed) in STINGERS.items():
        samples = sfx.normalize(sfx.fade_edges(fn(random.Random(seed)), 8))
        write_wav(os.path.join(out_dir, name + ".wav"), samples)
        print("wrote", name)


def read_wav(path):
    with wave.open(path, "rb") as w:
        frames = w.readframes(w.getnframes())
        fmt = (w.getnchannels(), w.getsampwidth(), w.getframerate())
        length = w.getnframes() / w.getframerate()
    return fmt, length, struct.unpack("<%dh" % (len(frames) // 2), frames)


def check(out_dir):
    ok_all = True
    lengths = {}
    for name in list(LOOPS) + list(STINGERS):
        path = os.path.join(out_dir, name + ".wav")
        if not os.path.exists(path):
            print(f"{name}: MISSING")
            ok_all = False
            continue
        fmt, length, data = read_wav(path)
        lengths[name] = len(data)
        peak = max(abs(v) for v in data) / 32768.0
        fmt_ok = fmt == (1, 2, SR)
        if name in LOOPS:
            track = LOOPS[name][0]
            beat = SR * 60 // TRACKS[track]["bpm"]
            bars_ok = len(data) == beat * 4 * TRACKS[track]["bars"]
            # 이음매: 끝 샘플→처음 샘플 점프가 곡 내부의 최대 연속 샘플 변화보다 작아야 한다
            jump = abs(data[0] - data[-1])
            maxstep = max(abs(a - b) for a, b in zip(data, data[1:])) or 1
            seam_ok = jump <= maxstep
            ok = fmt_ok and LOOP_MIN <= length <= LOOP_MAX and 0.3 < peak <= 1.0 and bars_ok and seam_ok
            extra = f" seam_jump={jump} max_step={maxstep} whole_bars={bars_ok}"
        else:
            ok = fmt_ok and STING_MIN <= length <= STING_MAX and peak <= 1.0
            extra = ""
        ok_all &= ok
        print(f"{name}: len={length:.2f}s peak={peak:.3f}{extra} {'OK' if ok else 'FAIL'}")
    for t in ("BattleGolem", "BattleKnight", "BattleEmperor"):
        if lengths.get(t) != lengths.get(t + "_Intense"):
            print(f"{t}: base/intense length mismatch")
            ok_all = False
    return ok_all


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print("usage: make_bgm.py <output dir> [--check]")
        return 2
    if "--check" in sys.argv:
        return 0 if check(args[0]) else 1
    generate(args[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
