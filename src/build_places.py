"""One crawlable page per province, city and region with a published count: public/<slug>/index.html.

Called from build_ph.py after the data is filled in (Bohol keeps its own town-by-town page at /bohol/).
Every number comes straight from data/ph.json; nothing is computed or estimated here.
"""
import datetime, html, json, os, re, unicodedata

esc = html.escape


def slug(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def d(s, year=True):
    if re.fullmatch(r"\d{4}-\d{2}", s or ""):  # month-only date: the source gave no day
        x = datetime.date.fromisoformat(s + "-01")
        return x.strftime("%B %Y" if year else "%B")
    try:
        x = datetime.date.fromisoformat(s)
    except Exception:
        return s or ""
    return x.strftime("%b %-d, %Y" if year else "%b %-d")


def period(e, sep=" – "):
    return f"{d(e['start'], False)}{sep}{d(e['through'])}"


def the(office):
    return ("the " if re.search(r"\b(Office|Division|Unit|Department)\b", office) and not office.startswith(("DOH", "Gov")) else "") + office


def split_source(s):
    office, _, outlet = (s or "").partition(", via ")
    return office, outlet


def page_url(name):
    return "/bohol/" if name == "Bohol" else f"/{slug(name)}/"


def card_ver(e):
    """Changes whenever the figure changes, so Facebook fetches the new card instead of its cached one."""
    return f"{e.get('through', '')}-{e.get('cases', '')}".replace("-", "")


def share_texts(name, e, url):
    """Ready-to-paste share text in English, Bisaya and Tagalog. Only the published figure, dates and office."""
    office = split_source(e["source"])[0]
    s, t = d(e["start"], False), d(e["through"])
    n, dd = e["cases"], e.get("deaths")
    en_d = "" if dd is None else f" and {dd:,} death{'' if dd == 1 else 's'}"
    ceb_d = "" if dd is None else f" ug {dd:,} ang namatay"
    tl_d = "" if dd is None else f" at {dd:,} ang namatay"
    return {
        "en": f"Dengue in {name}: {n:,} cases{en_d} from {s} to {t}, per {the(office)}. Latest count and warning signs: {url}",
        "ceb": f"Dengue sa {name}: {n:,} ka kaso{ceb_d} gikan {s} hangtod {t}, sumala sa {office}. Tan-awa ang pinakabag-ong ihap ug mga timailhan: {url}",
        "tl": f"Dengue sa {name}: {n:,} kaso{tl_d} mula {s} hanggang {t}, ayon sa {office}. Tingnan ang pinakabagong bilang at mga babalang senyales: {url}",
    }


CARDS = []  # filled by run(); src/make_cards.py renders each into public/<slug>/card.png


def card_spec(name, e, where_label, map_svg, page):
    office = split_source(e["source"])[0]
    return {"slug": page.strip("/"), "name": name, "where": where_label, "cases": e["cases"], "deaths": e.get("deaths"),
            "period": period(e), "compare": e.get("compare") or "", "office": office,
            "url": "bantaydengue.com" + page.rstrip("/"), "map": map_svg}


def share_bar(name, e, page, site):
    texts = share_texts(name, e, site + page)
    card = page + "card.png"
    file = f"bantay-dengue-{slug(name)}-2026.png"
    return (f'<div class="pshare"><h2>Share {esc(name)}\'s count</h2>'
            f'<img class="pcard" src="{card}" width="1200" height="630" loading="lazy" alt="Share card: {esc(name)}, {e["cases"]:,} dengue cases, {esc(period(e))}">'
            f'<p class="small" id="shTxt">{esc(texts["en"])}</p>'
            f'<div class="shbtns" id="shBtns"><button type="button" id="shI" class="pri" hidden disabled>Preparing image…</button>'
            f'<button type="button" id="shL" hidden>Share link</button>'
            f'<a id="shFb" target="_blank" rel="noopener">Facebook</a><a id="shMs">Messenger</a><a id="shVb">Viber</a>'
            f'<a href="{card}" download="{file}">Save image</a><button type="button" id="cpy">Copy text</button></div></div>'
            "<script>{const T=" + json.dumps(texts, ensure_ascii=False) + f",U={json.dumps(site + page)},C={json.dumps(card)},F={json.dumps(file)};"
            "const $=i=>document.getElementById(i),e=encodeURIComponent;let file=null;"
            "function txt(){const b=document.querySelector('.lang [aria-pressed=\"true\"]');return T[b?b.dataset.l:'en']||T.en}"
            "function set(){const t=txt();$('shTxt').textContent=t;$('shFb').href='https://www.facebook.com/sharer/sharer.php?u='+e(U);"
            "$('shMs').href='fb-messenger://share?link='+e(U);$('shVb').href='viber://forward?text='+e(t)}"
            "set();addEventListener('DOMContentLoaded',set);document.addEventListener('click',ev=>{if(ev.target.closest('.lang'))setTimeout(set,0)});"
            "$('cpy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(txt());$('cpy').textContent='Copied'}catch(_){$('cpy').textContent='Select the text above'}});"
            "if(navigator.share){const l=$('shL');l.hidden=false;l.addEventListener('click',async()=>{try{await navigator.share({title:document.title,text:txt().replace(U,'').trim(),url:U})}catch(_){}})}"
            # fetch the card up front so the share call stays inside the tap (phones refuse a share that starts long after it)
            "try{if(navigator.canShare&&navigator.canShare({files:[new File([''],'x.png',{type:'image/png'})]})){const b=$('shI');b.hidden=false;"
            "fetch(C).then(r=>r.blob()).then(x=>{file=new File([x],F,{type:'image/png'});b.disabled=false;b.textContent='Share image'}).catch(()=>b.remove());"
            "b.addEventListener('click',async()=>{if(!file)return;try{await navigator.share({files:[file],text:txt()})}catch(err){if(!err||err.name!=='AbortError'){try{await navigator.share({files:[file]})}catch(_){}}}})}}catch(_){}"
            "}</script>")


def run(cfg, shapes, root, site):
    places = [p for p in cfg["places"] if p.get("cases") and p.get("through")]
    regions = [r for r in cfg["regions"] if r.get("cases")]
    region_of = {s["n"]: s["r"] for s in shapes}
    flagged = cfg.get("flagged") or {}
    flagged_names = set(flagged.get("places") or [])
    status_of = {p["name"]: p for p in cfg["places"] if p.get("status")}
    reg_by_geo = {r["name"]: r for r in regions}
    nat = cfg["national"]
    as_of = cfg["as_of"]

    tpl = open(os.path.join(root, "src", "template_ph.html")).read()
    style = re.search(r"<style>.*?</style>", tpl, re.S).group(0)
    fbbox = re.search(r'<div class="fbbox">.*?</div></div>', tpl, re.S).group(0)
    signs = json.loads(re.sub(r"(\w+): \[", r'"\1": [', re.search(r"const L = (\{.*?\n\});", tpl, re.S).group(1)).replace("\n", " "))

    def geo_region(p):
        return region_of.get(p.get("map") or p["name"])

    def svg_map(highlight, region, dot=None):
        sh = [s for s in shapes if s["r"] == region]
        if not sh:
            return ""
        x0 = min(s["b"][0] for s in sh); y0 = min(s["b"][1] for s in sh)
        x1 = max(s["b"][2] for s in sh); y1 = max(s["b"][3] for s in sh)
        pad = max(x1 - x0, y1 - y0) * 0.06
        vb = f"{x0 - pad:.0f} {y0 - pad:.0f} {x1 - x0 + 2 * pad:.0f} {y1 - y0 + 2 * pad:.0f}"
        sw = max(x1 - x0, y1 - y0) / 400
        counted = {p.get("map") or p["name"] for p in places if p["kind"] == "province"}
        out = []
        for s in sh:
            n = s["n"]
            if n in highlight:
                fill = "var(--k3)"
            elif n in status_of and status_of[n].get("status") == "outbreak":
                fill = "#e6798a"
            elif n in counted or n == "Bohol":
                fill = "var(--k1)"
            else:
                fill = "var(--k0)"
            out.append(f'<path d="{s["d"]}" fill="{fill}"><title>{esc(n)}</title></path>')
        if dot:
            out.append(f'<circle cx="{dot[0]}" cy="{dot[1]}" r="{sw * 9:.2f}" fill="#fff" stroke="var(--k3)" stroke-width="{sw * 4:.2f}"/>')
        return (f'<svg class="pmap" viewBox="{vb}" role="img" aria-label="Map of {esc(region)}">'
                f'<g stroke="#fff" stroke-width="{sw:.2f}" stroke-linejoin="round">{"".join(out)}</g></svg>')

    def signs_html():
        en = signs["en"]
        btns = "".join(f'<button type="button" data-l="{k}" aria-pressed="{str(k == "en").lower()}">{lbl}</button>'
                       for k, lbl in (("en", "English"), ("ceb", "Bisaya"), ("tl", "Tagalog")))
        return (f'<div class="signs" id="signs"><div class="lang" role="group" aria-label="Language">{btns}</div>'
                f'<h2 id="sTitle">{esc(en[0])}</h2><ul id="sList">{"".join(f"<li>{esc(x)}</li>" for x in en[1])}</ul>'
                f'<p class="tip" id="sTip">{esc(en[2])}</p><p class="tip" id="sPrev">{esc(en[3])}</p><p class="call" id="sCall">{esc(en[4])}</p></div>'
                "<script>{const L=" + json.dumps(signs, ensure_ascii=False) + ";const $=i=>document.getElementById(i);"
                "function lang(k){const t=L[k]||L.en;$('sTitle').textContent=t[0];$('sList').replaceChildren(...t[1].map(x=>{const l=document.createElement('li');l.textContent=x;return l}));"
                "$('sTip').textContent=t[2];$('sPrev').textContent=t[3];$('sCall').textContent=t[4];"
                "document.querySelectorAll('.lang button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.l===k));try{localStorage.setItem('dph-lang',k)}catch(_){}}"
                "try{const l=localStorage.getItem('dph-lang');if(l&&l!=='en')lang(l)}catch(_){}"
                "document.querySelector('.lang').addEventListener('click',e=>{const b=e.target.closest('button');if(b)lang(b.dataset.l)})}</script>")

    def entry_line(e):
        office, outlet = split_source(e["source"])
        deaths = "" if e.get("deaths") is None else f" and {e['deaths']:,} death{'' if e['deaths'] == 1 else 's'}"
        via = f" (reported by {esc(outlet)})" if outlet else ""
        return office, outlet, deaths, via

    def dline(e):
        return "" if e.get("deaths") is None else f" · {e['deaths']:,} death{'' if e['deaths'] == 1 else 's'}"

    def source_block(e):
        pub = f", published {esc(d(e['published']))}" if e.get("published") and len(e["published"]) == 10 else ""
        return f'<p class="src">Source: <a href="{esc(e["url"])}" rel="noopener">{esc(e["source"])}</a>{pub}</p>'

    def all_links(skip):
        names = sorted({p["name"] for p in places} | {"Bohol"})
        li = "".join(f'<li><a href="{page_url(n)}">{esc(n)}</a></li>' for n in names if n != skip)
        rl = "".join(f'<li><a href="{page_url(r["name"])}">{esc(r["name"])}</a></li>' for r in sorted(regions, key=lambda r: r["name"]) if r["name"] != skip)
        return (f'<section class="more"><h2>Dengue in other places</h2><ul class="plist">{li}</ul>'
                f'<h2 style="margin-top:20px">Regions</h2><ul class="plist">{rl}</ul>'
                f'<p class="small"><a href="/">All of the Philippines: map and every published count</a></p></section>')

    def write(name, title, desc, h1, kicker, body, crumbs, temporal, citation, area, side="", ver=""):
        url = site + page_url(name)
        ld = [{"@context": "https://schema.org", "@type": "Dataset", "name": h1,
               "description": desc, "url": url, "dateModified": as_of, "temporalCoverage": temporal,
               "spatialCoverage": {"@type": "Place", "name": area + ", Philippines"},
               "isAccessibleForFree": True, "inLanguage": ["en", "ceb", "tl"], "citation": citation,
               "creator": {"@type": "Organization", "name": "Embento"},
               "publisher": {"@type": "Organization", "name": "Bantay Dengue", "url": site, "logo": site + "/icon-512.png",
                             "sameAs": ["https://www.facebook.com/bantaydengue/"]}},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": i + 1, "name": n, "item": site + u} for i, (n, u) in enumerate(crumbs)]}]
        crumb_html = " › ".join(f'<a href="{u}">{esc(n)}</a>' if i < len(crumbs) - 1 else esc(n) for i, (n, u) in enumerate(crumbs))
        doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(title)}">
<meta property="og:site_name" content="Bantay Dengue">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{site}{page_url(name)}card.png?v={ver}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(desc)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<meta name="theme-color" content="#c8102e">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")}</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,600;7..72,700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
{style}
<style>
.crumbs{{font-size:14px;color:var(--mute);margin:6px 0 0}}
.top a{{color:inherit;text-decoration:none}}
.pg{{display:grid;grid-template-columns:minmax(0,1fr);gap:16px;margin-top:8px}}
@media(min-width:900px){{.pg{{grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:24px;align-items:start}}}}
h1.ph{{font-size:clamp(28px,7vw,40px);margin:14px 0 0}}
.card .lead{{margin:12px 0 0;color:var(--ink)}}
.card .src{{margin:12px 0 0;font-size:14px;color:var(--mute)}}
.badge{{display:inline-block;margin:10px 8px 0 0;padding:4px 10px;border-radius:999px;font-size:14px;font-weight:600}}
.b-out{{background:#c8102e;color:#fff}}.b-flag{{background:#f29a1f;color:#1a1200}}
.side-map{{margin-bottom:16px}}
.pmap{{display:block;width:100%;height:auto;max-height:420px;background:var(--sea);border-radius:14px}}
.mapnote{{font-size:14px;color:var(--mute);margin:8px 0 0}}
.ctx{{margin-top:14px;font-size:15px}}
.ctx table{{margin-top:8px}}
ul.plist{{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:8px}}
ul.plist a{{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:20px;border:1px solid var(--rule);background:var(--soft);color:var(--ink);text-decoration:none;font-size:15px}}
.pshare{{margin-top:16px;padding:16px;border:1px solid var(--rule);border-radius:14px;background:var(--soft)}}
.pshare h2{{font-size:19px;margin:0 0 6px}}.pshare .small{{overflow-wrap:anywhere;margin:0 0 10px}}
.pshare .shbtns a,.pshare .shbtns button{{background:var(--bg)}}.pshare .shbtns .pri{{background:var(--red);color:#fff}}
.pshare [hidden]{{display:none}}
.pcard{{display:block;width:100%;height:auto;border-radius:10px;border:1px solid var(--rule);margin:4px 0 10px}}
.cta{{display:inline-flex;align-items:center;min-height:48px;padding:0 20px;border-radius:24px;background:var(--red);color:#fff;font-weight:600;text-decoration:none;margin-top:14px}}
</style>
</head>
<body>
<div class="wrap">
  <div class="top"><a class="brand" href="/"><img class="logo" src="/favicon.svg" alt="">Bantay Dengue</a><span class="upd">Updated {esc(d(as_of, False))}</span></div>
  <nav class="crumbs" aria-label="Breadcrumb">{crumb_html}</nav>
  <h1 class="ph">{esc(h1)}</h1>
  <div class="pg">
    <div>{kicker}{body}</div>
    <div>{side}{signs_html()}</div>
  </div>
  {all_links(name)}
  {fbbox}
  <footer>
    <p>Numbers come only from health offices (DOH, regional offices, provincial and city health offices) as published by them or by news outlets; each links to its source. Dates differ by place. This site is independent and not run by the Department of Health. It is for information, not medical advice.</p>
    <p>Bantay Dengue · bantaydengue.com · <a href="https://www.facebook.com/bantaydengue/" rel="noopener">facebook.com/bantaydengue</a>. Map boundaries: PSA/NAMRIA via philippines-json-maps.</p>
  </footer>
</div>
</body>
</html>
"""
        out = os.path.join(root, "public", slug(name))
        os.makedirs(out, exist_ok=True)
        open(os.path.join(out, "index.html"), "w").write(doc)
        return page_url(name)

    CARDS.clear()
    bo = next((p for p in places if p["name"] == "Bohol"), None)
    if bo:
        CARDS.append(card_spec("Bohol", bo, f"Province in {region_of.get('Bohol', 'Central Visayas')}", svg_map({"Bohol"}, region_of.get("Bohol")), "/bohol/"))
    counted = {p.get("map") or p["name"] for p in places if p["kind"] == "province"} | {"Bohol"}
    allx0 = min(s["b"][0] for s in shapes); ally0 = min(s["b"][1] for s in shapes)
    allx1 = max(s["b"][2] for s in shapes); ally1 = max(s["b"][3] for s in shapes)
    natmap = (f'<svg class="pmap" viewBox="{allx0 - 10:.0f} {ally0 - 10:.0f} {allx1 - allx0 + 20:.0f} {ally1 - ally0 + 20:.0f}">'
              '<g stroke="#fff" stroke-width="1.2" stroke-linejoin="round">'
              + "".join(f'<path d="{s["d"]}" fill="{"#c8102e" if s["n"] in status_of and status_of[s["n"]].get("status") == "outbreak" else "var(--k1)" if s["n"] in counted else "var(--k0)"}"/>' for s in shapes)
              + "</g></svg>")
    CARDS.append(card_spec("the Philippines", nat, "Nationwide, DOH", natmap, "/") | {"slug": "", "name": "Philippines"})

    urls = []
    for p in places:
        if p["name"] == "Bohol":
            continue
        name, region = p["name"], geo_region(p)
        office, outlet, deaths, via = entry_line(p)
        where = f"{name}, {p['map']}" if p.get("kind") == "city" and p.get("map") and p["map"] != "Metro Manila" and p["map"] not in name else name
        lead = (f"According to {esc(the(office))}{via}, {esc(name)} recorded <b>{p['cases']:,} dengue cases</b>{deaths} "
                f"from {esc(period(p, ' to '))}.")
        if p.get("compare"):
            lead += f" Compared with 2025: {esc(p['compare'])}."
        badges = ""
        if p.get("status") == "outbreak":
            badges += f'<span class="badge b-out">{esc(p.get("status_text") or "Outbreak declared")}</span>'
        if name in flagged_names:
            badges += f'<span class="badge b-flag">Flagged by DOH for rising cases ({esc(d(flagged.get("date"), False))} report)</span>'
        note = f'<p class="small" style="margin:10px 0 0">{esc(p["note"])}</p>' if p.get("note") else ""
        card = (f'<div class="card"><div class="where">{esc("City" if p.get("kind") == "city" else "Province")}'
                f'{" in " + esc(region) if region else ""}</div>'
                f'<div class="big">{p["cases"]:,}</div><p>dengue cases, {esc(period(p))}'
                f'{dline(p)}</p>'
                f'{badges}<p class="lead">{lead}</p>{note}{source_block(p)}'
                f'<a class="cta" href="/#{slug(name)}">See {esc(name)} on the full map</a></div>')
        ctx = ""
        r = reg_by_geo.get(region)
        if r:
            ro, _, rd, rv = entry_line(r)
            ctx = (f'<p class="ctx">{esc(region)} region: <a href="{page_url(r["name"])}">{r["cases"]:,} cases{rd}</a>, '
                   f'{esc(period(r))} ({esc(ro)}).</p>')
        if p.get("kind") == "city" and p.get("map") and p["map"] != name:
            parent = next((q for q in places if q["name"] == p["map"]), None)
            if parent:
                ctx += (f'<p class="ctx">{esc(p["map"])} province: <a href="{page_url(parent["name"])}">{parent["cases"]:,} cases</a>, '
                        f'{esc(period(parent))}.</p>')
        kids = [q for q in places if q.get("kind") == "city" and q.get("map") == name]
        if kids:
            ctx += '<p class="ctx">Cities with their own counts: ' + ", ".join(
                f'<a href="{page_url(q["name"])}">{esc(q["name"])}</a> ({q["cases"]:,})' for q in kids) + ".</p>"
        side = ""
        if region:
            is_city = p.get("kind") == "city"
            m = svg_map(set() if is_city else {name}, region, p.get("xy") if is_city else None)
            what = f"{esc(name)}: white dot" if is_city else f"{esc(name)} in red"
            side = (f'<div class="side-map">{m}<p class="mapnote">{what}. Darker pink: outbreak or calamity declared. '
                    f'Pink: other provinces with a published 2026 count. Beige: none found yet.</p></div>')
        pu = page_url(name)
        CARDS.append(card_spec(name, p, ("City" if p.get("kind") == "city" else "Province") + (f" in {region}" if region else ""),
                               svg_map(set() if p.get("kind") == "city" else {name}, region, p.get("xy") if p.get("kind") == "city" else None) if region else "", pu))
        card += share_bar(name, p, pu, site)
        deaths_txt = "" if p.get("deaths") is None else f", {p['deaths']:,} death{'' if p['deaths'] == 1 else 's'}"
        title = f"Dengue cases in {name} 2026: {p['cases']:,} as of {d(p['through'], False)} | Bantay Dengue"
        desc = (f"{name} dengue cases 2026: {p['cases']:,}{deaths_txt} from {period(p)}, per {office}. "
                f"Warning signs in English, Bisaya and Tagalog, and the source for every number.")
        crumbs = [("Philippines", "/")] + ([(region, page_url(r["name"]))] if r else []) + [(name, page_url(name))]
        urls.append(write(name, title, desc, f"2026 dengue cases in {where}", "", card + ctx, crumbs,
                          f"{p['start']}/{p['through']}", [p["url"]], where, side, card_ver(p)))

    for r in regions:
        name = r["name"]
        office, outlet, deaths, via = entry_line(r)
        lead = f"According to {esc(the(office))}{via}, {esc(name)} recorded <b>{r['cases']:,} dengue cases</b>{deaths} from {esc(period(r, ' to '))}."
        if r.get("compare"):
            lead += f" Compared with 2025: {esc(r['compare'])}."
        card = (f'<div class="card"><div class="where">Region</div><div class="big">{r["cases"]:,}</div>'
                f'<p>dengue cases, {esc(period(r))}{dline(r)}</p>'
                f'<p class="lead">{lead}</p>{source_block(r)}<a class="cta" href="/#{slug(name)}">See {esc(name)} on the full map</a></div>')
        inside = sorted([p for p in places if geo_region(p) == name], key=lambda p: -p["cases"])
        ctx = ""
        if inside:
            rows = "".join(f'<tr><td><a href="{page_url(p["name"])}">{esc(p["name"])}</a></td><td class="n">{p["cases"]:,}</td>'
                           f'<td class="n">{"" if p.get("deaths") is None else format(p["deaths"], ",")}</td><td>{esc(d(p["through"]))}</td></tr>'
                           for p in inside)
            ctx = (f'<div class="ctx"><h2 style="font-size:20px;margin-top:20px">Provinces and cities in {esc(name)}</h2>'
                   f'<div class="scroll"><table><thead><tr><th>Place</th><th class="n">Cases</th><th class="n">Deaths</th><th>As of</th></tr></thead>'
                   f'<tbody>{rows}</tbody></table></div><p class="small">Dates differ by place; see each page for its source.</p></div>')
        hl = {p.get("map") or p["name"] for p in inside if p.get("kind") == "province"}
        m = svg_map(hl, name)
        side = (f'<div class="side-map">{m}<p class="mapnote">Red: provinces in {esc(name)} with a published 2026 count. '
                f'Beige: none found yet.</p></div>') if m else ""
        CARDS.append(card_spec(name, r, "Region", m, page_url(name)))
        card += share_bar(name, r, page_url(name), site)
        deaths_txt = "" if r.get("deaths") is None else f", {r['deaths']:,} death{'' if r['deaths'] == 1 else 's'}"
        title = f"Dengue cases in {name} 2026: {r['cases']:,} as of {d(r['through'], False)} | Bantay Dengue"
        desc = (f"{name} dengue cases 2026: {r['cases']:,}{deaths_txt} from {period(r)}, per {office}. "
                f"Province and city counts, warning signs and sources.")
        cites = [r["url"]] + [p["url"] for p in inside if p.get("url")]
        urls.append(write(name, title, desc, f"2026 dengue cases in {name}", "", card + ctx,
                          [("Philippines", "/"), (name, page_url(name))], f"{r['start']}/{r['through']}", cites, name, side, card_ver(r)))
    return urls
