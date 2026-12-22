"""Build the national page: public/index.html, sitemap.xml, robots.txt."""
import json, math, html, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_places

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
cfg = json.load(open(P("data", "ph.json")))
bohol = json.load(open(P("data", "bohol.json")))
geo = json.load(open(P("src", "ph-provinces.geojson")))
towns = json.load(open(P("src", "towns.json")))
SITE = cfg["site_url"].rstrip("/")
esc = html.escape

def group(n):
    return "Metro Manila" if n.startswith("Metro Manila") else n

# fill Bohol from its own data file so both pages agree
last = bohol["reports"][-1]
for p in cfg["places"]:
    if p.get("from_bohol_data"):
        p.update({"cases": last["cases"], "deaths": last.get("deaths"), "start": "2026-01-01",
                  "through": last["through"], "source": "Bohol PHO-PESU, via " + last["source"].split(",")[0], "url": last.get("url"),
                  "published": last["through"]})
        for h in bohol["headline"]:
            if h["value"].startswith(("+", "-")) and "%" in h["value"]:
                p["compare"] = h["value"].lstrip("+") + " more than the same period of 2025" if h["value"].startswith("+") else h["value"]

# projection into a 1000-wide plane
lat0 = math.radians(12)
def pr(lon, lat): return lon * math.cos(lat0), -lat
xs, ys = [], []
for f in geo["features"]:
    for poly in f["geometry"]["coordinates"]:
        for x, y in (pr(*c) for c in poly[0]): xs.append(x); ys.append(y)
minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
k = 1000 / (maxx - minx); H = round((maxy - miny) * k)
def xy(lon, lat):
    x, y = pr(lon, lat); return round((x - minx) * k, 1), round((y - miny) * k, 1)

shapes = []
for f in geo["features"]:
    d, bx = [], [1e9, 1e9, -1e9, -1e9]
    for poly in f["geometry"]["coordinates"]:
        pts = [xy(*c) for c in poly[0]]
        d.append("M" + "L".join(f"{x},{y}" for x, y in pts) + "Z")
        for x, y in pts:
            bx = [min(bx[0], x), min(bx[1], y), max(bx[2], x), max(bx[3], y)]
    shapes.append({"n": group(f["properties"]["name"]), "r": f["properties"]["region"], "d": "".join(d), "b": [round(v, 1) for v in bx]})

CITY_XY = {"Cebu City": (123.8854, 10.3157), "Lapu-Lapu City": (123.9494, 10.3103),
           "Mandaue City": (123.9223, 10.3236), "Zamboanga City": (122.0790, 6.9214),
           "Quezon City": (121.0437, 14.6760), "Iloilo City": (122.5621, 10.7202),
           "Tacloban City": (125.0036, 11.2444), "Manila": (120.9842, 14.5995),
           "Cagayan de Oro": (124.6319, 8.4542), "Iligan City": (124.2452, 8.2280),
           "Bacolod City": (122.9511, 10.6765), "Taguig": (121.0509, 14.5176),
           "Talisay City": (123.8494, 10.2447), "Toledo City": (123.6386, 10.3773),
           "Danao City": (124.0272, 10.5208), "Tagbilaran City": (123.8541, 9.6500),
           "La Carlota City": (122.9212, 10.4242), "Bago City": (122.8358, 10.5388),
           "Silay City": (122.9770, 10.8000), "Passi City": (122.6419, 11.1087),
           "Baguio City": (120.5960, 16.4023),
           "San Carlos City": (123.4186, 10.4929), "Sagay City": (123.4247, 10.8967),
           "Talisay City (Negros Occidental)": (122.9667, 10.7367), "Cadiz City": (123.3098, 10.9508),
           "Kabankalan City": (122.8140, 9.9856), "Canlaon City": (123.1970, 10.3870),
           "Dumaguete City": (123.3054, 9.3068)}
for p in cfg["places"]:
    if p["name"] in CITY_XY: p["xy"] = xy(*CITY_XY[p["name"]])

provinces = sorted({s["n"] for s in shapes})
region_of = {s["n"]: s["r"] for s in shapes}
towns = {t: group(v) for t, v in towns.items()}
towns["quezon city"] = "Metro Manila"; towns["manila"] = "Metro Manila"

payload = {"H": H, "shapes": shapes, "places": cfg["places"], "regions": cfg["regions"],
           "national": cfg["national"], "flagged": cfg["flagged"], "towns": towns, "regionOf": region_of}

def fmt_date(s):
    import datetime
    if len(s) == 7: return datetime.date.fromisoformat(s + "-01").strftime("%B %Y")  # month only: source gave no day
    try: d = datetime.date.fromisoformat(s); return d.strftime("%b %-d, %Y")
    except Exception: return s

def table_date(s):
    """Every count in the tables is 2026, so leave the year out."""
    return fmt_date(s).replace(", 2026", "").replace(" 2026", "")

def table_source(s):
    """Full 'office, via outlet' on wide screens; just the outlet on phones."""
    office, via, outlet = s.partition(", via ")
    return f'<span class="hide-s">{esc(office)}, via </span>{esc(outlet)}' if via else esc(s)

# static, crawlable list of published counts (also the no-JS fallback)
rows = sorted([p for p in cfg["places"] if p.get("cases")], key=lambda p: -p["cases"])
rows_html = "".join(
    f'<tr><td><a href="{build_places.page_url(p["name"])}">{esc(p["name"])}</a></td><td class="n">{p["cases"]:,}</td><td class="n">{"" if p.get("deaths") is None else format(p["deaths"], ",")}</td>'
    f'<td class="d">{esc(table_date(p["through"]))}</td><td><a href="{esc(p["url"]) if p.get("url") else "/bohol/"}" rel="noopener">{table_source(p["source"])}</a></td></tr>'
    for p in rows)
reg_html = "".join(
    f'<tr><td><a href="{build_places.page_url(r["name"])}">{esc(r["name"])}</a></td><td class="n">{r["cases"]:,}</td><td class="n">{"" if r.get("deaths") is None else format(r["deaths"], ",")}</td>'
    f'<td class="d">{esc(table_date(r["through"]))}</td><td><a href="{esc(r["url"])}" rel="noopener">{table_source(r["source"])}</a></td></tr>'
    for r in sorted(cfg["regions"], key=lambda r: (r["through"], r["cases"]), reverse=True))
# regions with no published region-wide count: one quiet line instead of empty rows
reg_none = sorted({s["r"] for s in shapes} - {r["name"] for r in cfg["regions"]})
reg_none_html = (f'<p class="small" style="margin-top:12px">No region-wide count found yet: {esc(", ".join(reg_none))}.</p>'
                 if reg_none else "")
nat = cfg["national"]
# Why the national date trails the "Updated" date, and which local count is the newest.
newest = max((p for p in rows if len(p["through"]) == 10), key=lambda p: (p["through"], p["cases"]))
nat_lag = (f"Latest national count found, published {fmt_date(nat['published'])}. National reports run behind local ones; "
           f"the newest local count here is {newest['name']}, to {fmt_date(newest['through'])}.")
payload["natLag"] = nat_lag
national_period = build_places.period(nat)
desc = (f"Track 2026 dengue cases by Philippine province, city and region. "
        f"{nat['cases']:,} cases nationwide ({national_period}). See the map and reporting sources.")
reports = [nat] + rows + cfg["regions"]
coverage_start = min(report["start"] for report in reports)
coverage_end = max(report["through"] for report in reports)
jsonld = [
    {"@context": "https://schema.org", "@type": "WebSite", "name": "Bantay Dengue", "url": SITE + "/"},
    {"@context": "https://schema.org", "@type": "Dataset",
     "name": "Dengue cases in the Philippines by province, city and region, 2026",
     "description": desc, "url": SITE + "/", "dateModified": cfg["as_of"],
     "temporalCoverage": f"{coverage_start}/{coverage_end}", "spatialCoverage": "Philippines",
     "isAccessibleForFree": True, "inLanguage": ["en", "ceb", "tl"],
     "creator": {"@type": "Organization", "name": "Embento"},
     "publisher": {"@type": "Organization", "name": "Bantay Dengue", "url": SITE, "logo": SITE + "/icon-512.png", "sameAs": ["https://www.facebook.com/bantaydengue/"]},
     "citation": sorted({report["url"] for report in reports if report.get("url")})},
]

tpl = open(P("src", "template_ph.html")).read()
out = (tpl.replace("__DATA__", json.dumps(payload, separators=(",", ":"), ensure_ascii=False))
          .replace("__ROWS__", rows_html).replace("__REGROWS__", reg_html).replace("__REGNONE__", reg_none_html)
          .replace("__DESC__", esc(desc)).replace("__CARDV__", build_places.card_ver(nat)).replace("__SITE__", SITE)
          .replace("__ASOF__", esc(fmt_date(cfg["as_of"]))).replace("__ASOFS__", esc(fmt_date(cfg["as_of"]).rsplit(",", 1)[0]))
          .replace("__NATCASES__", f"{nat['cases']:,}").replace("__NATPERIOD__", esc(national_period))
          .replace("__NATCOMPARE__", esc(nat["compare"]))
          .replace("__JSONLD__", json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/")))
open(P("public", "index.html"), "w").write(out)
open(P("public", "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
print("national page:", len(out) // 1024, "KB;", len(shapes), "shapes;", len(rows), "places with counts")

# one page per province, city and region with a published count
place_urls = build_places.run(cfg, shapes, ROOT, SITE)
open(P("public", "sitemap.xml"), "w").write(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + f"  <url><loc>{SITE}/</loc><lastmod>{cfg['as_of']}</lastmod></url>\n"
    + "".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{cfg['as_of']}</lastmod></url>\n" for u in ["/bohol/"] + place_urls)
    + "</urlset>\n")
print("place pages:", len(place_urls), " ".join(place_urls))
# card specs for src/make_cards.py (share images); not published
os.makedirs(P(".build"), exist_ok=True)
json.dump(build_places.CARDS, open(P(".build", "cards.json"), "w"), ensure_ascii=False)
