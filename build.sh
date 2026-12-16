#!/bin/bash
# Sestaví samostatnou aplikaci a ZIP do složky build/. Vyžaduje macOS a uv.
set -euo pipefail
cd "$(dirname "$0")"
rm -rf build; mkdir -p "build/Nahradit v PDF/zdrojovy-kod"; cd build
uv venv -q --python 3.12 --managed-python venv
uv pip install -q --python venv/bin/python pymupdf==1.26.5 pyinstaller==6.22.3
venv/bin/pyinstaller --noconfirm --log-level WARN --onedir --console \
  --name engine --exclude-module tkinter ../pdf_nahrad.py
S="Nahradit v PDF"; A="$S/Nahradit v PDF.app"; P="$A/Contents/Info.plist"
osacompile -o "$A" ../main.applescript
cp -R dist/engine "$A/Contents/Resources/engine"
plutil -replace CFBundleIdentifier -string "local.nahradit-v-pdf" "$P"
plutil -replace CFBundleShortVersionString -string "1.0" "$P"
plutil -remove LSMinimumSystemVersionByArchitecture "$P" || true
plutil -replace LSMinimumSystemVersion -string "11.0" "$P"
plutil -replace LSArchitecturePriority -json "[\"$(uname -m)\"]" "$P"
xattr -cr "$A"
codesign --force --deep -s - "$A"
codesign --verify --deep --strict "$A"
cp ../CTI-ME.txt "$S/"
cp ../pdf_nahrad.py ../main.applescript ../build.sh "$S/zdrojovy-kod/"
cp ../LICENSE "$S/zdrojovy-kod/COPYING"
ditto -c -k --keepParent --norsrc "$S" "Nahradit-v-PDF-$(uname -m).zip"
echo "Hotovo: build/Nahradit-v-PDF-$(uname -m).zip"
