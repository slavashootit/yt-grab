#!/bin/bash
# Takes the universal build made by the GitHub "Build" workflow, signs it with the local certificate and packs
# dist/YT-Grab.dmg, dist/YT-Grab.zip and dist/SHA256SUMS.txt, ready for `gh release create`.
#
# Why: the GitHub runner has no signing certificate, and an ad-hoc signature changes with every build, so macOS
# resets the app's permissions after each update. A stable certificate ("Kadr Dev") keeps them.
#
# Usage:
#   gh workflow run build.yml --repo slavashootit/yt-grab --ref main -f version=1.5.2   # wait until it is green
#   macos/sign-release.sh <run-id>      # the id of that run (gh run list --workflow build.yml)
set -euo pipefail

RUN="${1:?Usage: macos/sign-release.sh <run-id of a Build run started with a version>}"
SIGN_ID="${YTGRAB_SIGN_ID:-Kadr Dev}"
HERE="$(cd "$(dirname "$0")" && pwd)"
DIST="$HERE/../dist"

if ! security find-identity -v -p codesigning 2>/dev/null | grep -q "\"$SIGN_ID\""; then
  echo "ПОМИЛКА: у зв'язці ключів нема сертифіката «$SIGN_ID»." >&2
  echo "Що зробити: запусти це на Маку, де він є (або задай YTGRAB_SIGN_ID). Без нього реліз скидатиме дозволи macOS." >&2
  exit 1
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "→ Беру збірку з GitHub (run $RUN)…"
gh run download "$RUN" --repo slavashootit/yt-grab --name YT-Grab --dir "$TMP/in"
ditto -x -k "$TMP/in/YT-Grab.zip" "$TMP/app"
APP="$TMP/app/YT Grab.app"
VERSION="$(defaults read "$APP/Contents/Info" CFBundleShortVersionString)"
if [ "$VERSION" = "0.0.0" ] || [ -z "$VERSION" ]; then
  echo "ПОМИЛКА: у збірці нема версії (0.0.0). Запускай Build вручну з полем version, напр. 1.5.2." >&2
  exit 1
fi
lipo -info "$APP/Contents/MacOS/YTGrab" "$APP/Contents/MacOS/uv"

echo "→ Підписую «$SIGN_ID»…"
codesign --force --sign "$SIGN_ID" "$APP/Contents/MacOS/uv"
codesign --force --sign "$SIGN_ID" "$APP"
codesign --verify --deep --strict "$APP"
codesign -dvv "$APP" 2>&1 | grep -E "^Authority|^Identifier" | head -2

rm -rf "$DIST"
mkdir -p "$DIST" "$TMP/dmg"
cp -R "$APP" "$TMP/dmg/"
ln -s /Applications "$TMP/dmg/Applications"
SIZE_MB=$(( $(du -sm "$TMP/dmg" | cut -f1) + 64 ))
hdiutil create -volname "YT Grab" -srcfolder "$TMP/dmg" -size "${SIZE_MB}m" -ov -format UDZO "$DIST/YT-Grab.dmg" >/dev/null
ditto -c -k --keepParent "$APP" "$DIST/YT-Grab.zip"
(cd "$DIST" && shasum -a 256 YT-Grab.dmg YT-Grab.zip > SHA256SUMS.txt)
ls -la "$DIST"
echo "OK: dist/ готовий для версії $VERSION. Далі: gh release create v$VERSION dist/YT-Grab.dmg dist/YT-Grab.zip dist/SHA256SUMS.txt --title \"YT Grab v$VERSION\" --notes-file macos/release-notes.md"
