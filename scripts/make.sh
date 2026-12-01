#!/usr/bin/env bash
# Two-pass build of the English translation:
#   parse source/tr/*.html -> AST -> .docx (pass 1) -> PDF -> page numbers -> .docx (pass 2) -> PDF
# Usage: scripts/make.sh [--publish]   (--publish copies the result into translation/)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
S="$ROOT/scripts"; W="$ROOT/source"; B="$ROOT/build"
export CAIGHDEAN_SRC="$W"
mkdir -p "$B"; cd "$B"
python3 -I "$S/parse.py" "$W/tr" "$B/ast.json"
rm -f "$B/pages.json"
node "$S/build.js" "$B/ast.json" "$B/pages.json" "$B/raw.docx"
python3 -I "$S/finish.py" fields "$B/raw.docx" "$B/pages.json" "$B/pass1.docx"
python3 -I "$S/finish.py" pdf "$B/pass1.docx" "$B" >/dev/null
python3 -I "$S/finish.py" pages "$B/pass1.pdf" "$B/pages.json"
node "$S/build.js" "$B/ast.json" "$B/pages.json" "$B/raw.docx"
python3 -I "$S/finish.py" fields "$B/raw.docx" "$B/pages.json" "$B/final.docx"
python3 -I "$S/finish.py" pdf "$B/final.docx" "$B" >/dev/null
pdfinfo "$B/final.pdf" | grep Pages
if [ "${1:-}" = "--publish" ]; then
  cp "$B/final.docx" "$ROOT/translation/Caighdean_Oifigiuil_2017_English.docx"
  cp "$B/final.pdf" "$ROOT/translation/Caighdean_Oifigiuil_2017_English.pdf"
  echo "copied to translation/"
fi
