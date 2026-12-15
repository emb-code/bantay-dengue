import datetime, json, math, random, sys

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEO = os.path.join(ROOT, "src", "bohol-municities.geojson"); TPL = os.path.join(ROOT, "src", "template.html")
OUT = os.path.join(ROOT, "public", "bohol", "index.html"); DATA = os.path.join(ROOT, "data", "bohol.json")
SITE = json.load(open(os.path.join(ROOT, "data", "ph.json")))["site_url"].rstrip("/")
g = json.load(open(GEO))
cfg = json.load(open(DATA))

# approximate 2020 census populations (thousands) used only to spread non-anchored cases
POP = {"Alburquerque":11,"Alicia":24,"Anda":18,"Antequera":15,"Baclayon":22,"Balilihan":19,"Batuan":13,
"Bien Unido":28,"Bilar":18,"Buenavista":29,"Calape":34,"Candijay":31,"Carmen":49,"Catigbian":24,
"Tagbilaran":105,"Clarin":22,"Corella":9,"Cortes":17,"Dagohoy":20,"Danao":20,"Dauis":52,"Dimiao":16,
"Duero":18,"Garcia Hernandez":25,"Getafe":34,"Guindulman":34,"Inabanga":47,"Jagna":35,"Lila":11,"Loay":17,
"Loboc":18,"Loon":44,"Mabini":30,"Maribojoc":22,"Panglao":41,"Pilar":29,"Pres. C. P. Garcia":26,
"Sagbayan":24,"San Isidro":10,"San Miguel":27,"Sevilla":13,"Sierra Bullones":26,"Sikatuna":7,"Talibon":70,
"Trinidad":34,"Tubigon":48,"Ubay":78,"Valencia":28}
RENAME = {"City of Tagbilaran":"Tagbilaran","President Carlos P. Garcia":"Pres. C. P. Garcia"}

# province monthly totals, fitted to PHO-PESU cumulative counts (1,883 by Aug 22; ~5,623 by end Oct; 6,828 by Nov 21)
MONTH = cfg["month_totals"]
# shares anchored on published town counts
A = {"Talibon":.100,"Tagbilaran":.091,"Ubay":.078,"Getafe":.057,"Tubigon":.053,"Inabanga":.040,
     "Trinidad":.034,"Dauis":.032,"Mabini":.032,"Candijay":.032}
B = {"Tagbilaran":.128,"Talibon":.100,"Inabanga":.088,"Ubay":.066,"Tubigon":.065,"Getafe":.040,
     "Trinidad":.030,"Dauis":.030,"Mabini":.022,"Candijay":.022}

names = sorted(POP)
rnd = random.Random(7)
def shares(anch):
    rest = 1 - sum(anch.values())
    others = [n for n in names if n not in anch]
    ps = sum(POP[n] for n in others)
    return {n: anch.get(n, rest * POP[n] / ps) for n in names}
SA, SB = shares(A), shares(B)

data = {n: [] for n in names}
for m, tot in enumerate(MONTH):
    base = SA if m < 8 else SB
    if m == 7:  # August blends into the September pattern
        base = {n: .6*SA[n] + .4*SB[n] for n in names}
    w = {n: base[n] * (1 + (rnd.uniform(-.12,.12) if n in A or n in B else rnd.uniform(-.35,.35))) for n in names}
    s = sum(w.values())
    raw = {n: tot * w[n] / s for n in names}
    fl = {n: int(raw[n]) for n in names}
    left = tot - sum(fl.values())
    for n in sorted(names, key=lambda n: raw[n]-fl[n], reverse=True)[:left]:
        fl[n] += 1
    for n in names: data[n].append(fl[n])

# checks against published figures
cumA = {n: sum(data[n][:7]) + data[n][7]*22/31 for n in names}
cumB = {n: sum(data[n][:10]) + data[n][10]*21/30 for n in names}
print("Aug22 total", round(sum(cumA.values())), sorted(cumA, key=cumA.get, reverse=True)[:5])
print("Nov21 total", round(sum(cumB.values())), "Tag share", round(cumB["Tagbilaran"]/sum(cumB.values())*100,2),
      sorted(cumB, key=cumB.get, reverse=True)[:5], file=sys.stderr)

# project lon/lat to a 1000-wide plane
lat0 = math.radians(9.85)
def P(lon, lat): return lon*math.cos(lat0), -lat
pts = []
for f in g["features"]:
    geo = f["geometry"]; polys = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
    for poly in polys:
        for ring in poly: pts += [P(*c) for c in ring]
minx = min(p[0] for p in pts); maxx = max(p[0] for p in pts)
miny = min(p[1] for p in pts); maxy = max(p[1] for p in pts)
k = 1000/(maxx-minx); H = round((maxy-miny)*k)
shapes = []
for f in g["features"]:
    n = RENAME.get(f["properties"]["adm3_en"], f["properties"]["adm3_en"])
    geo = f["geometry"]; polys = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
    d = []; cx = cy = cw = 0
    for poly in polys:
        for ri, ring in enumerate(poly):
            q = [((P(*c)[0]-minx)*k, (P(*c)[1]-miny)*k) for c in ring]
            if len(q) < 4 and ri: continue
            d.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in q) + "Z")
            if ri == 0:
                a = len(q); cx += sum(x for x,_ in q); cy += sum(y for _,y in q); cw += a
    shapes.append({"n": n, "d": "".join(d), "x": round(cx/cw,1), "y": round(cy/cw,1)})
assert all(s["n"] in POP for s in shapes), [s["n"] for s in shapes if s["n"] not in POP]
out = {"H": H, "shapes": shapes, "cases": data, "month": MONTH}
import html as H_
figs = "".join(f'<div><b>{H_.escape(f["value"])}</b><span>{H_.escape(f["label"])}</span></div>' for f in cfg["headline"])
hc = cfg.get("hospital_census")
if hc:  # same-day inpatient count from the PHO, shown apart from the cumulative totals
    hday = datetime.date.fromisoformat(hc["date"]).strftime("%b %-d")
    figs += (f'<div class="hosp"><b>{hc["dengue_patients"]:,}</b><span>dengue patients in the {hc["hospitals"]} Capitol-run hospitals on {hday}; '
             f'beds at {H_.escape(hc["bed_occupancy"])} overall. {H_.escape(hc["busiest"])}. {H_.escape(hc["note"])} '
             f'Source: <a href="{H_.escape(hc["image"])}" rel="noopener">{H_.escape(hc["source"])}</a></span></div>')
last = cfg["reports"][-1]
through = datetime.date.fromisoformat(last["through"]).strftime("%b %-d, %Y")
bdesc = H_.escape(f"Bohol reported {last['cases']:,} dengue cases through {through}. "
                 "Explore the published totals and estimated monthly figures by town and in Tagbilaran City.")
tpl = open(TPL).read().replace("__FIGS__", figs).replace("__BDESC__", bdesc).replace("__SITE__", SITE).replace("__CARDV__", "%s%s" % (last["through"].replace("-", ""), last["cases"]))
open(OUT, "w").write(tpl.replace("__DATA__", json.dumps(out, separators=(",", ":"))))
print("H", H, "bytes", len(json.dumps(out)))
