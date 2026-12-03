# Bohol dengue 2026 — animated town map

Static page: `public/index.html`, served by Cloudflare Pages (build output dir `public`, no build command).

## Rebuild
    python3 src/build.py src/bohol-municities.geojson src/template.html public/index.html data.json

## Updating with a new PHO-PESU report
1. Add the report to `data.json` → `reports` (through-date, cumulative cases, deaths, source).
2. Adjust `month_totals` so the cumulative sum up to each report date matches it
   (prorate the partial month by days). Make December (or the current month) a projection
   from the latest weekly pace. Update `headline` and `as_of`.
3. Rebuild, check `public/index.html` opens with no console errors, commit.

Town-by-month splits are estimates fitted to published provincial totals and published
top-town counts (see `src/build.py`, dicts A and B). Replace them if PESU shares a real table.

Boundaries: PSA/NAMRIA via github.com/faeldon/philippines-json-maps.
