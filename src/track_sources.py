"""Keep data/sources.json complete: every outlet and article ever used for a figure, plus outlets and leads to check daily.

    python3 src/track_sources.py                      # sync from data/*.json, print the daily check list
    python3 src/track_sources.py --checked a.com b.ph # also stamp those outlets as checked on ph.json's as_of (or --date YYYY-MM-DD)
    python3 src/track_sources.py --history            # also pull in sources from every past commit

Never removes an outlet or article. Internal file, not published on the site.
"""
import argparse, json, os, subprocess
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
OUT = P("data", "sources.json")
ap = argparse.ArgumentParser()
ap.add_argument("--checked", nargs="*", default=[]); ap.add_argument("--date"); ap.add_argument("--history", action="store_true")
a = ap.parse_args()

db = json.load(open(OUT)) if os.path.exists(OUT) else {"outlets": [], "leads": []}
by = {o["domain"]: o for o in db["outlets"]}
host = lambda u: urlparse(u).netloc.removeprefix("www.")


def outlet(h, name):
    if h not in by:
        by[h] = {"domain": h, "name": name, "covers": "", "articles": []}
        db["outlets"].append(by[h])
    return by[h]


def walk(o, parent=""):
    if isinstance(o, dict):
        if o.get("url") and o.get("source"):
            s = o["source"]; place = o.get("name") or parent
            x = outlet(host(o["url"]), s.split("via ")[-1].split(",")[0])
            art = next((r for r in x["articles"] if r["url"] == o["url"]), None)
            if not art:
                art = {"url": o["url"], "office": s.split(", via ")[0].split(" via ")[0], "through": o.get("through") or o.get("date") or "", "places": []}
                x["articles"].append(art)
            if place not in art["places"]: art["places"].append(place)
        for k, v in o.items(): walk(v, {"national": "Philippines", "flagged": "DOH flagged list", "reports": "Bohol"}.get(k, parent))
    elif isinstance(o, list):
        for v in o: walk(v, parent)


for f in ("data/ph.json", "data/bohol.json"):
    if a.history:
        for r in reversed(subprocess.run(["git", "-C", ROOT, "log", "--format=%h", "--", f], capture_output=True, text=True).stdout.split()):
            try: walk(json.loads(subprocess.run(["git", "-C", ROOT, "show", f"{r}:{f}"], capture_output=True, text=True).stdout))
            except ValueError: pass
    walk(json.load(open(P(f))))

day = a.date or json.load(open(P("data", "ph.json")))["as_of"]
for h in a.checked:
    h = h.removeprefix("www.")
    if h not in by: raise SystemExit(f"unknown outlet {h}: add it to data/sources.json first")
    by[h]["last_checked"] = day
for o in db["outlets"]: o["articles"].sort(key=lambda r: r["through"], reverse=True)
json.dump(db, open(OUT, "w"), indent=1, ensure_ascii=False); open(OUT, "a").write("\n")

live = sorted((o for o in db["outlets"] if not o.get("skip")), key=lambda o: (o.get("last_checked", ""), o["domain"]))
print(f"{len(db['outlets'])} outlets, {sum(len(o['articles']) for o in db['outlets'])} articles, {len(db['leads'])} leads. Check oldest first:")
for i in range(0, len(live), 6): print(" ", " ".join(o["domain"] for o in live[i:i + 6]))
for o in live: print(f"  {o.get('last_checked', 'never'):10} {o['domain']:28} {o['covers']}")
