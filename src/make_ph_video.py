"""Render the national map animation as a shareable, branded MP4 and GIF (needs playwright + ffmpeg).

Output: public/bantay-dengue-ph-2026.mp4 and .gif (4:5, sized for Facebook feeds), with the
Bantay Dengue logo, bantaydengue.com and sources on every frame. Run after ./build.sh.
"""
import datetime, json, os, re, subprocess, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
page = open(P("public", "index.html")).read()
data = re.search(r"^const D = (\{.*\});$", page, re.M).group(1)
cfg = json.load(open(P("data", "ph.json")))
nat = cfg["national"]
day = lambda s: (datetime.date.fromisoformat(s + "-01").strftime("%B") if re.fullmatch(r"\d{4}-\d{2}", s)  # month-only: source gave no day
                 else datetime.date.fromisoformat(s).strftime("%b %-d"))
html = (open(P("src", "card_ph.html")).read()
        .replace("__DATA__", data)
        .replace("__LOGO__", open(P("src", "icon.svg")).read())
        .replace("__RANGE__", f"{day(nat['start'])} – {day(nat['through'])}, 2026 · DOH")
        .replace("__ASOF__", datetime.date.fromisoformat(cfg["as_of"]).strftime("%b %-d, %Y")))

tmp = tempfile.mkdtemp()
card = os.path.join(tmp, "card.html"); open(card, "w").write(html)
frames = os.path.join(tmp, "f%04d.png")
FPS, SECONDS = 12, 8.6
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1080, "height": 1350})
    pg.goto("file://" + card); pg.wait_for_load_state("networkidle"); pg.wait_for_timeout(500)
    for i in range(int(FPS * SECONDS)):
        pg.evaluate(f"setT({i / FPS})")
        pg.screenshot(path=frames % (i + 1))
    b.close()

out = P("public", "bantay-dengue-ph-2026")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", frames,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out + ".mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", frames, "-vf",
                "scale=540:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                "-loop", "0", out + ".gif"], check=True)
for ext in ("mp4", "gif"):
    print(ext, os.path.getsize(out + "." + ext) // 1024, "KB")
