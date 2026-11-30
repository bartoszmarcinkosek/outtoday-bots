#!/bin/sh
# Uruchomienie: sh scripts/functests/run.sh  (z katalogu app/). Każdy test w dwóch strefach: UAE i Polska.
cd "$(dirname "$0")/../.." || exit 1
fail=0
for f in scripts/functests/*.test.ts; do
  for tz in Asia/Dubai Europe/Warsaw; do
    TZ=$tz npx tsx "$f" || fail=1
  done
done
exit $fail
