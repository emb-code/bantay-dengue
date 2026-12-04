# Bantay Dengue (bantaydengue.com): public dengue tracker

Static site on Cloudflare Workers (project `bantay-dengue`, Workers Builds from GitHub `emb-code/bantay-dengue` main: no build command, deploy command `npx wrangler deploy`, static files in `public`, Worker `src/worker.js` for /api/where, config in `wrangler.jsonc`). If deploys stop after a repo rename, reconnect Git under Settings → Builds and give the Cloudflare Workers and Pages GitHub app access to the repo (Manage); a good build reads 14+ files from public/.

- `/` the whole country: province map, search (province, city or town), location default, warning signs in English, Bisaya and Tagalog
- `/bohol/` Bohol town-by-town animated map
- `/api/where` (src/worker.js; wrangler.jsonc serves public/ and runs the Worker for /api/*) that returns the visitor's approximate country, region and city from their IP (nothing stored); the home page uses it to open on the visitor's province, else the whole country

## Rebuild
    ./build.sh

Facebook: https://www.facebook.com/bantaydengue/ (Messenger: https://m.me/bantaydengue), linked from both pages. Page images: `python3 src/make_fb.py` writes brand/fb-profile.png and brand/fb-cover.png (cover uses the current map colours).

Shareable animations (logo + bantaydengue.com on every frame): `./build.sh` also renders the national map to `public/bantay-dengue-ph-2026.mp4/.gif` (src/card_ph.html, src/make_ph_video.py; needs playwright + ffmpeg). The Bohol one is `python3 src/make_video.py`.

Icon and share card: edit `src/icon.svg`, then `python3 src/make_icons.py` (needs playwright + Pillow) to regenerate favicon.ico/.svg, apple-touch-icon, icon-192/512, site.webmanifest and og.png in `public/`.

## Data (only figures a health office published; each with a source link)
- `data/ph.json`: national total, region totals, province/city counts, DOH flagged list, `as_of`, `site_url`
- `data/bohol.json`: Bohol PHO-PESU reports and the fitted Jan–Dec monthly totals for the Bohol animation
  (town-by-month splits there are estimates fitted to published totals; the page says so)

## Updating
1. Add the newer figure to the right file (date it covers, cases, deaths, source name, URL).
   For Bohol: add to `reports`, refit `month_totals` so cumulative sums match each report date
   (prorate partial months by day; project the current month from the latest weekly pace), update `headline`.
2. Set `as_of` in data/ph.json to today. Run ./build.sh, and if data/bohol.json changed also run `python3 src/make_video.py` (needs playwright + ffmpeg) to refresh the shareable MP4/GIF. Commit and push; Cloudflare deploys.
