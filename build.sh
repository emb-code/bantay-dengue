#!/bin/sh
# Rebuild every page from data/*.json
set -e
cd "$(dirname "$0")"
python3 src/build.py
python3 src/build_ph.py
# Share cards (public/card.png, public/<slug>/card.png, each page's og:image): need playwright; skipped if missing
if python3 -c "import playwright" 2>/dev/null; then
  python3 src/make_cards.py
else
  echo "skipped share cards (needs playwright)"
fi
# Shareable national GIF/MP4 (public/bantay-dengue-ph-2026.*): needs playwright + ffmpeg; skipped if missing
if python3 -c "import playwright" 2>/dev/null && command -v ffmpeg >/dev/null; then
  python3 src/make_ph_video.py
else
  echo "skipped national GIF (needs playwright + ffmpeg)"
fi
