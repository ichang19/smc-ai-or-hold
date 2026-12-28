#!/bin/bash
# Saves your prediction and the rules in git, then asks Claude Opus 4.5 the 60 weekly questions (about $0.50).
cd "$(dirname "$0")/.." || exit 1
if [ ! -f study/PREDICTION_OPUS.md ]; then
  read -r -p "Your prediction (will Opus 4.5 beat random picks? beat Haiku?): " guess
  [ -z "$guess" ] && { echo "Type a prediction first, then run this again."; exit 1; }
  printf '# My prediction for Claude Opus 4.5 (study 1, Method 3, second model)\n\nWritten on %s, before the AI was asked.\n\n- %s\n' "$(date '+%Y-%m-%d at %H:%M')" "$guess" > study/PREDICTION_OPUS.md
fi
F="study/PREDICTION_OPUS.md study/RULES.md study/ask_ai.py study/score_ai.py study/ai_review.py study/run_opus.sh"
git add $F || exit 1
git diff --cached --quiet -- $F || git commit -q -m "study 1 method 3: Opus 4.5 rules and prediction locked before running" -- $F || exit 1
echo "Rules and prediction saved: $(git log -1 --format='%h %ad')"
python3 study/ask_ai.py --opus
