#!/bin/bash
# Saves the first Opus run and the fix in git, then repeats the 60 questions with room for full answers.
cd "$(dirname "$0")/.." || exit 1
F="study/RULES.md study/ask_ai.py study/score_ai.py study/run_opus_long.sh study/out/ai_answers_opus.jsonl study/out/ai_result_opus.json"
git add -f $F || exit 1
git diff --cached --quiet -- $F || git commit -q -m "Opus 4.5 run 1: failed, 38 of 60 answers cut off; fix locked before one repeat" -- $F || exit 1
echo "Run 1 and the fix saved: $(git log -1 --format='%h %ad')"
python3 study/ask_ai.py --opus --long
