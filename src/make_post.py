"""Draft a Facebook post (English, Bisaya, Tagalog) for every figure that changed since a git revision.

    python3 src/make_post.py            # compare with HEAD (run after ./build.sh, before committing)
    python3 src/make_post.py HEAD~1     # compare with an earlier commit

Writes social/posts/<as_of>.md and prints it; prints nothing and writes nothing if no figure changed.
Only published figures, dates and offices are used, the same text as each page's share box.
"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_places import split_source, share_texts, page_url, slug, d

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)


def load(rev, path):
    if rev is None:
        return json.load(open(P(path)))
    try:
        return json.loads(subprocess.run(["git", "-C", ROOT, "show", f"{rev}:{path}"], capture_output=True, check=True, text=True).stdout)
    except subprocess.CalledProcessError:
        return {}


def entries(rev):
    cfg, bohol = load(rev, "data/ph.json"), load(rev, "data/bohol.json")
    out = {}
    if cfg.get("national"):
        out["Philippines"] = cfg["national"]
    for e in cfg.get("regions", []) + cfg.get("places", []):
        if e.get("from_bohol_data") and bohol.get("reports"):
            r = bohol["reports"][-1]
            e = {"name": e["name"], "cases": r["cases"], "deaths": r.get("deaths"), "start": "2026-01-01", "through": r["through"],
                 "source": "Bohol PHO-PESU, via " + r["source"].split(",")[0], "url": r.get("url")}
        if e.get("cases") and e.get("through"):
            out[e["name"]] = e
    return out, cfg


rev = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
now, cfg = entries(None)
before, _ = entries(rev)
key = lambda e: (e.get("cases"), e.get("deaths"), e.get("through"))
changed = [n for n in now if n not in before or key(now[n]) != key(before[n])]
if not changed:
    sys.exit(0)

site = cfg["site_url"].rstrip("/")
url = lambda n: site + ("/" if n == "Philippines" else page_url(n))
# national first, then biggest counts
changed.sort(key=lambda n: (n != "Philippines", -now[n]["cases"]))
first = changed[0]

head = {"en": "Dengue update", "ceb": "Update sa dengue", "tl": "Update sa dengue"}
sign = {"en": "Fever for 2 days or more? Go to a doctor right away. For fever, give paracetamol only.",
        "ceb": "Hilanat nga 2 ka adlaw o labaw pa? Dad-a dayon sa doktor. Sa hilanat, paracetamol lang.",
        "tl": "Lagnat na 2 araw o higit pa? Dalhin agad sa doktor. Para sa lagnat, paracetamol lang."}
more = {"en": "Check your province:", "ceb": "Tan-awa ang imong probinsya:", "tl": "Tingnan ang inyong probinsya:"}

lines = []
for k, label in (("en", "ENGLISH"), ("ceb", "BISAYA"), ("tl", "TAGALOG")):
    lines.append(f"{head[k]} · {d(cfg['as_of'])}")
    for n in changed:
        t = share_texts(n, now[n], url(n))[k]
        lines.append("• " + t[:t.rindex(". ") + 1])  # the figure sentence, without the trailing "see more: <url>"
    lines.append(sign[k])
    lines.append(f"{more[k]} {url(first) if len(changed) == 1 else site + '/'}")
    lines.append("")
tags = " ".join(["#Dengue", "#BantayDengue"] + ["#" + re.sub(r"[^A-Za-z0-9]", "", re.sub(r"\(.*?\)", "", n))
                                              for n in changed if n != "Philippines"][:4])
lines.append(tags)

sources = "\n".join(f"- {n}: {now[n]['source']} — {now[n].get('url') or ''}" for n in changed)
cards = "\n".join(f"- {n}: {site}{'/' if n == 'Philippines' else page_url(n)}card.png" for n in changed)
post = "\n".join(lines)
doc = (f"# Facebook post draft, {cfg['as_of']}\n\nPaste the text below into the Bantay Dengue page and attach the card image "
       f"(or share the page link; Facebook then shows the card itself).\n\n```\n{post}\n```\n\n"
       f"Card images (live after the push deploys):\n{cards}\n\nSources:\n{sources}\n")
os.makedirs(P("social", "posts"), exist_ok=True)
open(P("social", "posts", f"{cfg['as_of']}.md"), "w").write(doc)
print(doc)
