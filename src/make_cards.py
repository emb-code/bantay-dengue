"""Render one 1200x630 share card per place, region, Bohol and the whole country (needs playwright).

Reads .build/cards.json (written by build_ph.py) and writes public/<slug>/card.png (public/card.png for
the national one). Each page's og:image points at its card, so a shared link shows that place's own
figure, dates and source instead of a generic logo. Every number comes straight from data/ph.json.
"""
import html, json, os
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
esc = html.escape
cards = json.load(open(P(".build", "cards.json")))
logo = open(P("src", "icon.svg")).read().replace("<svg ", '<svg class="logo" ', 1)

PAGE = """<!doctype html><meta charset=utf-8>
<link href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,700&family=Inter:wght@500;600;700&display=swap" rel="stylesheet">
<style>
:root{--k0:#f6f0df;--k1:#f4b2a6;--k3:#c8102e;--sea:#d3ecfa}
*{box-sizing:border-box}
body{margin:0;width:1200px;height:630px;overflow:hidden;background:#fff;font-family:Inter,system-ui,sans-serif;color:#10131a}
.c{display:flex;height:612px;padding:44px 52px 36px 60px;gap:40px}
.l{flex:1;min-width:0;display:flex;flex-direction:column}
.brand{display:flex;align-items:center;gap:14px;font:700 28px Inter,sans-serif}
.logo{width:48px;height:48px;flex:none}
.where{flex:none;margin-top:26px;font:600 24px Inter,sans-serif;color:#5a6170;text-transform:uppercase;letter-spacing:.04em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
h1{margin:6px 0 0;font:700 64px/1.05 Literata,Georgia,serif;letter-spacing:-.015em;white-space:nowrap}
.big{margin-top:10px;font:700 132px/1 Literata,Georgia,serif;color:#c8102e;letter-spacing:-.02em}
.what{margin-top:8px;font:600 30px Inter,sans-serif}
.dead{margin-top:6px;font:700 30px Inter,sans-serif;color:#c8102e}
.cmp{margin-top:8px;font:500 24px/1.3 Inter,sans-serif;color:#3d4350}
.foot{margin-top:auto;font:500 20px Inter,sans-serif;color:#5a6170}
.url{margin-top:6px;font:700 28px Inter,sans-serif;color:#c8102e;white-space:nowrap}
.src{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.r{position:relative;width:400px;flex:none;display:flex;align-items:center;justify-content:center;background:var(--sea);border-radius:22px;overflow:hidden}
.r svg{display:block;width:100%;height:100%;max-height:532px}
.leg{position:absolute;left:14px;right:14px;bottom:12px;font:600 16px/1.35 Inter,sans-serif;color:#3d4350}.leg i{display:inline-block;width:14px;height:14px;border-radius:3px;vertical-align:-2px;margin-right:6px}
.tight .where{margin-top:18px}.tight .big{font-size:112px;margin-top:6px}.tight .what{margin-top:4px}
.bar{height:18px;background:#c8102e}
</style>
<div class=c><div class=l>
<div class=brand>__LOGO__Bantay Dengue</div>
<div class=where>__WHERE__</div>
<h1 id=h>__NAME__</h1>
<div class=big>__CASES__</div>
<div class=what>dengue cases · __PERIOD__</div>
__DEATHS__
__CMP__
<div class=foot><div class=src>Source: __OFFICE__</div><div class=url>__URL__</div></div>
</div><div class=r>__MAP____LEG__</div></div><div class=bar></div>
<script>
// shrink long names until they fit on one line
const h=document.getElementById('h');let s=64;while(h.scrollWidth>h.clientWidth&&s>34){s-=2;h.style.fontSize=s+'px'}
</script>"""


def card_html(c):
    deaths = "" if c["deaths"] is None else f'<div class=dead>{c["deaths"]:,} death{"" if c["deaths"] == 1 else "s"}</div>'
    cmp = f'<div class=cmp>Compared with 2025: {esc(c["compare"])}</div>' if c["compare"] else ""
    leg = ('<div class=leg><i style="background:#c8102e"></i>Outbreak or calamity declared<br>'
           '<i style="background:#f4b2a6"></i>2026 count published</div>') if not c["slug"] else ""
    return (PAGE.replace("__LOGO__", logo).replace("__WHERE__", esc(c["where"])).replace("__NAME__", esc(c["name"]))
            .replace("__CASES__", f'{c["cases"]:,}').replace("__PERIOD__", esc(c["period"])).replace("__DEATHS__", deaths)
            .replace("__CMP__", cmp).replace("__OFFICE__", esc(c["office"])).replace("__URL__", esc(c["url"]))
            .replace("__LEG__", leg).replace("__MAP__", c["map"].replace('class="pmap"', 'preserveAspectRatio="xMidYMid meet"')))


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1200, "height": 630})
    for c in cards:
        pg.set_content(card_html(c))
        try:
            pg.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        pg.evaluate("document.fonts.ready.then(()=>{const h=document.getElementById('h');let s=64;h.style.fontSize='';while(h.scrollWidth>h.clientWidth&&s>34){s-=2;h.style.fontSize=s+'px'}const l=document.querySelector('.l'),c=document.querySelector('.cmp');if(c&&c.offsetHeight>40)l.classList.add('tight');const u=document.querySelector('.url');let k=28;while(u.scrollWidth>u.clientWidth&&k>18){k--;u.style.fontSize=k+'px'}})")
        out = P("public", c["slug"], "card.png") if c["slug"] else P("public", "card.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        pg.screenshot(path=out)
    b.close()
print("share cards:", len(cards))
