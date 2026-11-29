"""Seslendirme: lines.json içindeki her repliği karakterin sesiyle üretir (GitHub Actions'ta çalışır)."""
import asyncio, json, sys, os
import edge_tts

async def main(path):
    folder = os.path.dirname(path)
    out = os.path.join(folder, "ses")
    os.makedirs(out, exist_ok=True)
    for ln in json.load(open(path, encoding="utf-8")):
        dest = os.path.join(out, f"{ln['id']}_{ln['who']}.mp3")
        c = edge_tts.Communicate(ln["text"], ln["voice"], rate=ln.get("rate", "+0%"), pitch=ln.get("pitch", "+0Hz"))
        await c.save(dest)
        print("ok", dest, os.path.getsize(dest))

asyncio.run(main(sys.argv[1]))
