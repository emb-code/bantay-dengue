"""Render the Bohol animation as a shareable MP4 and GIF (needs playwright + ffmpeg).

Output: public/bohol/bohol-dengue-2026.mp4 and .gif (4:5, sized for Facebook feeds).
Run after ./build.sh whenever data/bohol.json changes.
"""
import json, os, re, shutil, subprocess, tempfile, datetime
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
page = open(P("public", "bohol", "index.html")).read()
data = re.search(r"^const D = (\{.*\});$", page, re.M).group(1)
cfg = json.load(open(P("data", "bohol.json")))
last = cfg["reports"][-1]
d = datetime.date.fromisoformat(last["through"])
change = next((h["value"] for h in cfg["headline"] if "%" in h["value"]), "")
html = (open(P("src", "card.html")).read().replace("__DATA__", data).replace("__LOGO__", open(P("src", "icon.svg")).read())
        .replace("__TOTAL__", f"{last['cases']:,}").replace("__THROUGH__", d.strftime("%b %-d"))
        .replace("__DEATHS__", str(last.get("deaths", ""))).replace("__CHANGE__", change))

tmp = tempfile.mkdtemp()
card = os.path.join(tmp, "card.html"); open(card, "w").write(html)
frames, i = os.path.join(tmp, "f%04d.png"), 0
FPS = 10
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1080, "height": 1350})
    pg.goto("file://" + card); pg.wait_for_timeout(1500)
    def hold(sec, k, end=False):
        global i
        pg.evaluate(f"setMonth({k}, {str(end).lower()})"); pg.wait_for_timeout(60)
        shot = os.path.join(tmp, "cur.png"); pg.screenshot(path=shot)
        for _ in range(int(sec * FPS)):
            i += 1; shutil.copyfile(shot, frames % i)
    for k in range(11):
        hold(0.9 if k < 10 else 1.6, k)
    hold(3.0, 10, end=True)
    b.close()

out = P("public", "bohol", "bohol-dengue-2026")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", frames,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out + ".mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", frames, "-vf",
                "scale=540:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                "-loop", "0", out + ".gif"], check=True)
for ext in ("mp4", "gif"):
    print(ext, os.path.getsize(out + "." + ext) // 1024, "KB")
