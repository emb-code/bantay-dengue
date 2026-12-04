"""Facebook page images with the Bantay Dengue eye: brand/fb-profile.png (1080x1080, safe for the round crop)
and brand/fb-cover.png (1640x624; text and map kept inside the area phones show, clear of the profile picture)."""
import json, os, re, datetime
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
icon = open(P("src", "icon.svg")).read()
eye = re.sub(r'<rect[^>]*/>', '', icon)  # the eye without its square
D = json.loads(re.search(r"^const D = (\{.*\});$", open(P("public", "index.html")).read(), re.M).group(1))
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,700&family=Inter:wght@500;600;700&display=swap" rel="stylesheet">'

profile = f"""<!doctype html><meta charset=utf-8><body style="margin:0;width:1080px;height:1080px;background:#c8102e;display:flex;align-items:center;justify-content:center">
{eye.replace('<svg ', '<svg width="820" height="820" ', 1)}</body>"""

cover = f"""<!doctype html><meta charset=utf-8>{FONTS}<style>
body{{margin:0;width:1640px;height:624px;overflow:hidden;font-family:Inter,sans-serif;color:#10131a;
background:radial-gradient(120% 120% at 20% 10%,#ffffff 0%,#eef6fc 55%,#d3ecfa 100%);position:relative}}
.t{{position:absolute;left:345px;top:70px;width:680px}}
.t .row{{display:flex;align-items:center;gap:22px}}.t .row svg{{width:84px;height:84px;flex:none}}
h1{{font:700 76px/1 Literata,Georgia,serif;letter-spacing:-.02em;margin:0;white-space:nowrap}}
p{{font:500 31px/1.3 Inter,sans-serif;color:#3d4350;margin:22px 0 0}}
b{{display:block;font:700 34px Inter,sans-serif;color:#c8102e;margin-top:14px}}
.map{{position:absolute;left:1035px;top:30px;width:250px;height:564px}}
.map path{{stroke:#c2b08c;stroke-width:.8;vector-effect:non-scaling-stroke}}
</style><div class=t><div class=row>{icon}<h1>Bantay Dengue</h1></div>
<p>Dengue cases near you, from health office<br>reports · Philippines 2026</p><b>bantaydengue.com</b></div>
<svg class=map id=m></svg><script>
const D={json.dumps(D, separators=(",", ":"))};const low=s=>String(s).toLowerCase().trim();
const fl=new Set(D.flagged.places.map(low)),pb=new Map(D.places.map(p=>[low(p.name),p]));
const cat=n=>{{const p=pb.get(low(n));if(p&&p.kind==="province"&&p.status==="outbreak")return 3;if(fl.has(low(n)))return 2;if(p&&p.cases)return 1;return 0}};
const C=["#f6f0df","#f4b2a6","#f29a1f","#c8102e"];let b=[1e9,1e9,-1e9,-1e9];
D.shapes.forEach(s=>{{b=[Math.min(b[0],s.b[0]),Math.min(b[1],s.b[1]),Math.max(b[2],s.b[2]),Math.max(b[3],s.b[3])]}});
const m=document.getElementById("m");m.setAttribute("viewBox",`${{b[0]}} ${{b[1]}} ${{b[2]-b[0]}} ${{b[3]-b[1]}}`);
m.innerHTML=D.shapes.map(s=>`<path d="${{s.d}}" fill="${{C[cat(s.n)]}}"/>`).join("");
</script>"""

with sync_playwright() as p:
    br = p.chromium.launch()
    for name, html, w, h in [("fb-profile", profile, 1080, 1080), ("fb-cover", cover, 1640, 624)]:
        pg = br.new_page(viewport={"width": w, "height": h})
        pg.set_content(html); pg.wait_for_load_state("networkidle"); pg.wait_for_timeout(300)
        pg.screenshot(path=P("brand", name + ".png"))
    br.close()
print("brand/fb-profile.png, brand/fb-cover.png")
