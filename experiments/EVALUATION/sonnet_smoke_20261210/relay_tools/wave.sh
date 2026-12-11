#!/usr/bin/env bash
# advance both pipelines, then batch every undispatched pending request into $TEMP/batches
cd "c:/Users/hanati/Desktop/김수현/개발/docgen_eval/html_docgen_eval"
O=experiments/EVALUATION/sonnet_smoke_20261210; D=datasets/m1_controlled_v41
for m in m1_semantic m2_local; do
  python -m pipelines.$m run --backend subagent_relay --src-dir $D/src --gen-dir $D/gen --ids-file $D/subsets/smoke.txt --out $O/$m 2>&1 | grep -E '"pairs"|ERROR' | sed -E 's/.*"done": ([0-9]+), "pending": ([0-9]+), "failed": (.*)\}/'$m' done=\1 pending=\2 failed=\3/'
done
PYTHONIOENCODING=utf-8 python "$TEMP/next.py" $O/m1_semantic $O/m2_local > /dev/null
W="$TEMP/w$(date +%H%M%S)"; python "$TEMP/batch.py" "$W" "$TEMP/next_list.txt"; echo "$W"
ls "$W" | tr '\n' ' '
