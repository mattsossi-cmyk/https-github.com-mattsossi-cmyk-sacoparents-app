#!/bin/bash
# Renders the Facebook 4:5 cuts: 6 caption presets of the overview + the teaser (white/standard). Run detached: setsid nohup bash render_facebook.sh &
cd /app/memory/scripts || exit 1
python3 make_social_cuts.py facebook
python3 - <<'EOF'
import make_social_cuts as sc
sc.build("facebook", "white", "standard", src="/tmp/vid/teaser/teaser.mp4", vtt="/tmp/vid/teaser/teaser.vtt", out="/app/frontend/public/align-teaser-facebook.mp4")
EOF
echo DONE
