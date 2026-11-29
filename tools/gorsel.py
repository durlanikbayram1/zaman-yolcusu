"""Sahne görsellerini Pollinations ile üretir. Kullanım: python tools/gorsel.py shots.json [cekim_id ...]"""
import json, sys, os, time, urllib.parse, urllib.request

STYLE = ("cinematic film still, historical epic movie 1453 Constantinople, photorealistic, "
         "35mm anamorphic, dramatic lighting, volumetric haze, film grain, highly detailed")

def fetch(prompt, seed, dest):
    q = urllib.parse.quote(f"{prompt}, {STYLE}")
    url = f"https://image.pollinations.ai/prompt/{q}?width=1344&height=768&nologo=true&enhance=true&seed={seed}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                data = r.read()
            if len(data) > 20000:
                open(dest, "wb").write(data); return True
        except Exception as e:
            print("hata", e)
        time.sleep(20)
    return False

path = sys.argv[1]; only = set(sys.argv[2:])
folder = os.path.join(os.path.dirname(path), "gorsel"); os.makedirs(folder, exist_ok=True)
for s in json.load(open(path, encoding="utf-8")):
    if only and s["id"] not in only: continue
    dest = os.path.join(folder, f"{s['id']}.jpg")
    ok = fetch(s["prompt"], s.get("seed", 7), dest)
    print(s["id"], "ok" if ok else "BASARISIZ", flush=True)
    time.sleep(17)
