"""Sahne kurgusu: görseller + karakter sesleri + altyazı + efekt + müzik -> mp4"""
import json, os, subprocess, math, random, wave, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

D = "bolum01/sahne06"; W, H, FPS = 1920, 1080, 30; SR = 44100
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
lines = {l["id"]: l for l in json.load(open(f"{D}/lines.json", encoding="utf-8"))}
NAMES = {"KEREM": "Kerem", "ZAGANOS": "Zağanos Paşa", "HALIL": "Halil Paşa", "MEHMED": "Sultan Mehmed",
         "DENIZCI": "Denizci", "NOBETCI": "Bizanslı nöbetçi", "KONSTANTIN": "İmparator Konstantin"}
COL = {"KEREM": (230, 200, 150), "ZAGANOS": (120, 200, 120), "HALIL": (150, 180, 240), "MEHMED": (240, 110, 100),
       "DENIZCI": (240, 220, 120), "NOBETCI": (200, 160, 220), "KONSTANTIN": (190, 140, 230)}
# karakter başına ses rengi (tını + ortam)
FX = {"KEREM": "acompressor=threshold=-18dB:ratio=3,volume=1.1",
      "ZAGANOS": "asetrate=44100*0.91,aresample=44100,atempo=1.0989,aecho=0.8:0.5:40:0.18,volume=1.15",
      "HALIL": "asetrate=44100*0.95,aresample=44100,atempo=1.0526,aecho=0.8:0.5:40:0.18,highpass=f=120",
      "MEHMED": "asetrate=44100*0.97,aresample=44100,atempo=1.031,aecho=0.8:0.5:40:0.2,volume=1.1",
      "DENIZCI": "asetrate=44100*1.05,aresample=44100,atempo=0.952,aecho=0.8:0.6:70:0.25,volume=1.2",
      "NOBETCI": "aecho=0.8:0.6:120:0.3,volume=1.1",
      "KONSTANTIN": "asetrate=44100*0.94,aresample=44100,atempo=1.0638,aecho=0.8:0.6:110:0.28"}

os.makedirs("/tmp/kurgu", exist_ok=True)
def prep(lid):
    l = lines[lid]; src = f"{D}/ses/{lid}_{l['who']}.mp3"; dst = f"/tmp/kurgu/{lid}.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", FX[l["who"]], "-ac", "1", "-ar", str(SR), dst], check=True)
    with wave.open(dst) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a

# çekim -> replikler, ek süre, efekt türü
SHOTS = [("6.1", ["01"], 1.2, "dusk"), ("6.2", ["02"], 0.8, "lamp"), ("6.3", ["03"], 0.8, "lamp"),
         ("6.4", ["04", "05", "06"], 0.8, "lamp"), ("6.5", ["07"], 2.5, "fire"), ("6.6", ["08"], 1.2, "fire"),
         ("6.7", ["09"], 1.0, "dawn"), ("6.8", ["10", "11"], 2.0, "dawn")]
TITLE, END, GAP = 3.5, 3.5, 0.35

# zaman çizelgesi
t = TITLE; plan = []; voice_events = []
for sid, ids, extra, fx in SHOTS:
    start = t; t += 0.5
    for lid in ids:
        a = prep(lid); voice_events.append((t, a, lid, len(a) / SR)); t += len(a) / SR + GAP
    t += extra; plan.append((sid, start, t, fx))
DUR = t + END; N = int(DUR * FPS)
print("süre", round(DUR, 1))

# görseller: filigranı kırp, 16:9'a doldur, renk düzelt
def load(sid):
    im = Image.open(f"{D}/gorsel/{sid}.jpg").convert("RGB")
    w, h = im.size; im = im.crop((0, 0, w, int(h * 0.93)))
    w, h = im.size; tw = int(h * 16 / 9)
    if tw <= w: im = im.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
    else:
        th = int(w * 9 / 16); im = im.crop((0, (h - th) // 2, w, (h - th) // 2 + th))
    im = im.resize((int(W * 1.15), int(H * 1.15)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2))
    im = ImageEnhance.Contrast(im).enhance(1.08); im = ImageEnhance.Color(im).enhance(0.92)
    return im
IM = {s[0]: load(s[0]) for s in SHOTS}

yy, xx = np.mgrid[0:H, 0:W]
vig = (1 - 0.55 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) ** 1.4).clip(0.35, 1)[..., None].astype(np.float32)
grain_rng = np.random.default_rng(0)
grains = [grain_rng.normal(0, 6, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]

f_name = ImageFont.truetype(BOLD, 34); f_sub = ImageFont.truetype(BOLD, 46)
f_t1 = ImageFont.truetype(SERIF, 110); f_t2 = ImageFont.truetype(SERIF, 52); f_t3 = ImageFont.truetype(BOLD, 34)

def embers(img, t, n, col):
    d = ImageDraw.Draw(img, "RGBA"); r = random.Random(5)
    for i in range(n):
        x0 = r.uniform(0, W); sp = r.uniform(40, 140); ph = r.uniform(0, 50)
        y = H - ((t * sp + ph * 40) % (H * 1.1)); x = x0 + 40 * math.sin(t * 1.2 + i)
        s = r.uniform(1.5, 4); a = int(160 + 90 * math.sin(t * 6 + i))
        d.ellipse([x - s, y - s, x + s, y + s], fill=col + (max(0, a),))

def subtitle(img, t):
    for st, a, lid, du in voice_events:
        if st - 0.1 <= t <= st + du + 0.25:
            who = lines[lid]["who"]; txt = lines[lid]["text"]
            d = ImageDraw.Draw(img, "RGBA")
            words = txt.split(); rows = []; cur = ""
            for w_ in words:
                if d.textlength(cur + " " + w_, font=f_sub) > 1500: rows.append(cur); cur = w_
                else: cur = (cur + " " + w_).strip()
            rows.append(cur)
            y = H - 70 - 58 * len(rows)
            nm = NAMES[who]; d.text(((W - d.textlength(nm, font=f_name)) / 2, y - 46), nm, font=f_name, fill=COL[who] + (255,), stroke_width=3, stroke_fill=(0, 0, 0, 230))
            for i, rw in enumerate(rows):
                d.text(((W - d.textlength(rw, font=f_sub)) / 2, y + i * 58), rw, font=f_sub, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0, 235))
            return

def clamp(x): return max(0.0, min(1.0, x))
def ease(x): return 0.5 - 0.5 * math.cos(math.pi * clamp(x))

def frame(t):
    if t < TITLE or t >= DUR - END:
        img = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(img)
        if t < TITLE:
            a = clamp(min(t / 0.8, (TITLE - t) / 0.6))
            c = lambda rgb: tuple(int(v * a) for v in rgb)
            for txt, f, y, col in [("ZAMAN YOLCUSU", f_t1, 380, (226, 170, 100)), ("Bölüm 1 · İstanbul'un Fethi", f_t2, 540, (235, 225, 210)), ("Sahne 6 — Gemiler Karadan", f_t3, 630, (180, 170, 160))]:
                d.text(((W - d.textlength(txt, font=f)) / 2, y), txt, font=f, fill=c(col))
        else:
            a = clamp(min((t - (DUR - END)) / 0.8, (DUR - t) / 0.8)); c = lambda rgb: tuple(int(v * a) for v in rgb)
            for txt, f, y, col in [("Devam edecek…", f_t2, 440, (235, 225, 210)), ("Sıradaki sahne: Divanda kriz", f_t3, 540, (226, 170, 100))]:
                d.text(((W - d.textlength(txt, font=f)) / 2, y), txt, font=f, fill=c(col))
        return img
    for k, (sid, s0, s1, fx) in enumerate(plan):
        if s0 <= t < s1: break
    p = (t - s0) / (s1 - s0); src = IM[sid]; bw, bh = src.size
    z = 1.0 + 0.10 * ease(p) if k % 2 == 0 else 1.10 - 0.10 * ease(p)
    cw, ch = W * 1.15 / z / 1.15 * 1.0, H * 1.15 / z / 1.15
    cw, ch = bw / (1.0 + 0.15) / z * 1.0, bh / 1.15 / z
    pan = (0.04 if k % 3 == 0 else -0.03) * ease(p) * bw
    cx, cy = bw / 2 + pan, bh / 2
    img = src.resize((W, H), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
    arr = np.asarray(img).astype(np.float32)
    if fx == "lamp": arr *= 0.93 + 0.07 * (math.sin(t * 11) * math.sin(t * 7.3 + 1) * 0.5 + 0.5)
    if fx == "fire": arr *= 0.92 + 0.08 * (math.sin(t * 9) * 0.5 + 0.5)
    g = grains[int(t * FPS) % 6]; g = np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]
    arr = arr * vig + g
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    if fx == "fire": embers(img, t, 70, (255, 150, 60))
    if fx == "lamp": embers(img, t, 12, (255, 200, 120))
    # sahne geçişi: karartma
    edge = min(t - s0, s1 - t)
    if edge < 0.35:
        k2 = 1 - edge / 0.35; img = Image.blend(img, Image.new("RGB", (W, H)), k2 * 0.9)
    subtitle(img, t)
    return img

out_tmp = "/tmp/kurgu/video_tmp.mp4"
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p", out_tmp], stdin=subprocess.PIPE)
only = [float(x) for x in sys.argv[1:]]
if only:
    for tt in only: frame(tt).save(f"/tmp/kurgu/f_{tt}.jpg", quality=90)
    sys.exit()
for i in range(N):
    ff.stdin.write(frame(i / FPS).tobytes())
ff.stdin.close(); ff.wait()

# ---- ses: ortam + müzik + replikler ----
n = int(DUR * SR); tt = np.arange(n) / SR; rng = np.random.default_rng(1)
noise = rng.standard_normal(n); wind = np.convolve(noise, np.ones(300) / 300, mode="same") * 5
wind *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * tt)
mix = wind * 0.12
# müzik: D minör pad
for f0, amp in [(73.42, 0.05), (110.0, 0.035), (146.83, 0.03), (174.61, 0.022), (220.0, 0.015)]:
    mix += amp * np.sin(2 * np.pi * f0 * tt + 2 * np.sin(2 * np.pi * 0.07 * tt)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.05 * tt + f0))
def hit(t0, f0, amp, dec):
    i0 = int(t0 * SR); m = n - i0
    if m <= 0: return
    x = np.arange(m) / SR; e = np.exp(-x * dec)
    mix[i0:] += amp * (np.sin(2 * np.pi * f0 * x * (1 + 0.4 * np.exp(-x * 25))) * e + rng.standard_normal(m) * np.exp(-x * 40) * 0.25)
for sid, s0, s1, fx in plan:  # davullar: gece operasyonu sahneleri
    if fx == "fire":
        b = s0
        while b < s1 - 0.3: hit(b, 62, 0.35, 7); hit(b + 0.5, 88, 0.18, 9); b += 1.0
hit(TITLE - 0.2, 45, 0.6, 2.2)  # açılış vuruşu
env = np.clip(np.minimum(tt / 1.5, (DUR - tt) / 2.0), 0, 1); mix *= env
for st, a, lid, du in voice_events:  # replikler + ducking
    i0 = int(st * SR); i1 = min(n, i0 + len(a))
    mix[i0:i1] *= 0.55; mix[i0:i1] += a[: i1 - i0] * 0.95
mix = mix / np.max(np.abs(mix)) * 0.9
with wave.open("/tmp/kurgu/ses.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out_tmp, "-i", "/tmp/kurgu/ses.wav", "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "/tmp/kurgu/final.tmp.mp4"], check=True)
os.replace("/tmp/kurgu/final.tmp.mp4", "/tmp/kurgu/zaman_yolcusu_b1_s6.mp4")
print("bitti")
