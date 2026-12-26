#!/bin/bash
# Fetch any patents still listed in patents/failed.txt from the USPTO.
# These are image-only scans (no text layer), so no .txt is produced for them.
cd "$(dirname "$0")/.." || exit 1
[ -f patents/failed.txt ] || { echo "nothing to do"; exit 0; }
still=""
for n in $(cat patents/failed.txt); do
  core=$(echo "$n" | sed -E 's/^US//; s/[A-Z][0-9]$//')
  f="patents/pdf/$n.pdf"
  if [ -s "$f" ] && head -c4 "$f" | grep -q '%PDF'; then echo "have $n"; continue; fi
  code=$(curl -s -m 120 --retry 4 --retry-delay 4 -A "Mozilla/5.0" -o "$f" -w "%{http_code}" \
    "https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/$core")
  if [ "$code" = "200" ] && head -c4 "$f" | grep -q '%PDF'; then echo "got $n"; else rm -f "$f"; still="$still $n"; echo "fail $n ($code)"; fi
done
printf '%s\n' $still | sed '/^$/d' > patents/failed.txt
[ -s patents/failed.txt ] || rm -f patents/failed.txt
echo "DONE still:${still:-none}"
