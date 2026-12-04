"""Render the Bantay Dengue icon set and share card from src/icon.svg into public/.
Needs playwright (chromium) and Pillow. Run after changing src/icon.svg."""
import io, os, re
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
svg = open(P("src", "icon.svg")).read()
square = re.sub(r'rx="\d+"', 'rx="0"', svg)  # full-bleed: iOS and Android round it themselves

CARD = """<!doctype html><meta charset=utf-8>
<link href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,700&family=Inter:wght@500;600&display=swap" rel="stylesheet">
<style>body{margin:0;width:1200px;height:630px;background:#fff;font-family:Inter,sans-serif;color:#10131a;
display:flex;flex-direction:column;justify-content:center;padding:0 96px;box-sizing:border-box;border-bottom:18px solid #c8102e}
.row{display:flex;align-items:center;gap:36px}.row svg{width:168px;height:168px;flex:none}
h1{font:700 96px/1 Literata,Georgia,serif;letter-spacing:-.02em;margin:0}
p{font-size:36px;line-height:1.35;color:#3d4350;margin:44px 0 0;max-width:960px}
.url{font-weight:600;color:#c8102e;font-size:32px;margin-top:28px}</style>
<div class=row>__SVG__<h1>Bantay Dengue</h1></div>
<p>Dengue cases near you, by province and city, from health office reports. Philippines 2026.</p>
<div class=url>bantaydengue.com</div>"""

def shot(pg, html, w, h):
    pg.set_viewport_size({"width": w, "height": h})
    pg.set_content(html); pg.wait_for_load_state("networkidle")
    return Image.open(io.BytesIO(pg.screenshot(omit_background=True)))

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    big = lambda s: shot(pg, f'<body style="margin:0">{s.replace("<svg ", "<svg width=1024 height=1024 ", 1)}</body>', 1024, 1024)
    rounded, full = big(svg), big(square)
    card = shot(pg, CARD.replace("__SVG__", svg), 1200, 630)
    b.close()

out = lambda n: P("public", n)
open(out("favicon.svg"), "w").write(svg)
rounded.save(out("favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
full.convert("RGB").resize((180, 180), Image.LANCZOS).save(out("apple-touch-icon.png"))
for s in (192, 512):
    full.resize((s, s), Image.LANCZOS).save(out(f"icon-{s}.png"))
card.convert("RGB").save(out("og.png"))
open(out("site.webmanifest"), "w").write("""{
  "name": "Bantay Dengue",
  "short_name": "Bantay Dengue",
  "description": "Dengue cases in the Philippines by province and city, from health office reports",
  "start_url": "/",
  "display": "browser",
  "background_color": "#ffffff",
  "theme_color": "#c8102e",
  "icons": [
    {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
    {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}
  ]
}
""")
print("icons + og.png written")
