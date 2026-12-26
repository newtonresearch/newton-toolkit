#!/bin/bash
# Build a Newton package headlessly with NTX, then validate it.
#   Tools/ntxbuild.sh path/to/Project.newtonproj
# Builds NTX first if needed. Uses a private, fresh Newton store per run
# (the framework's flash store does not reliably reopen), so it never touches
# ~/Library/Application Support/Newton.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$HERE")"
WORK="${NTX_WORK:-$HOME/Library/Caches/ntxbuild}"
mkdir -p "$WORK/home"
proj="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
xcodebuild -project "$ROOT/NTX.xcodeproj" -scheme NTX -configuration Debug \
	-derivedDataPath "$WORK/dd" build > "$WORK/xcodebuild.log" 2>&1 \
	|| { grep "error:" "$WORK/xcodebuild.log" | sort -u; exit 99; }
rm -f "$WORK/home/Library/Application Support/Newton/Internal"
CFFIXED_USER_HOME="$WORK/home" timeout 120 \
	"$WORK/dd/Build/Products/Debug/NTX.app/Contents/MacOS/NTX" -build "$proj" > "$WORK/run.log" 2>&1
rc=$?
grep -vE '^20..-..-.. .*NTX\[|^\[ GC!|^#0x|^total |scripts: |^frames |^arrays |^binaries |^OT: |RefHandle|^$|MNP serial' "$WORK/run.log"
[ $rc -eq 0 ] && python3 -I "$HERE/pkgcheck.py" "${proj%.newtonproj}.newtonpkg" | grep -E "^name|^part|OK|ERROR|^  "
exit $rc
