#!/bin/bash
# Buduje „Our Little Christmas.app” na macOS (Apple Silicon: M1/M2/M3/M4).
# Uruchamiane automatycznie przez GitHub Actions; można też ręcznie na Macu:  bash build_mac.sh
set -euo pipefail
cd "$(dirname "$0")"
APP="dist/Our Little Christmas.app"
BIN="$APP/Contents/MacOS/OurLittleChristmas"

echo "== Architektura Pythona: $(python -c 'import platform; print(platform.machine())')"

echo "== 1/6 Ikona (.icns)"
if [ -f assets/icons/icon.png ] && command -v iconutil >/dev/null 2>&1; then
  ICONSET="build/icon.iconset"
  rm -rf "$ICONSET"; mkdir -p "$ICONSET"
  for size in 16 32 128 256 512; do
    sips -z $size $size assets/icons/icon.png --out "$ICONSET/icon_${size}x${size}.png" >/dev/null
    sips -z $((size*2)) $((size*2)) assets/icons/icon.png --out "$ICONSET/icon_${size}x${size}@2x.png" >/dev/null
  done
  iconutil -c icns "$ICONSET" -o assets/icons/icon.icns
else
  echo "(pomijam ikonę)"
fi

echo "== 2/6 Budowanie aplikacji (PyInstaller) — to potrwa kilka minut"
python -m PyInstaller --noconfirm --clean OurLittleChristmas.spec

echo "== 3/6 Podpis lokalny (wymagany na procesorach Apple)"
codesign --force --deep --sign - "$APP"
codesign --verify --deep --strict "$APP"

echo "== 4/6 Architektura aplikacji"
ARCHS="$(lipo -archs "$BIN")"
echo "Architektura: $ARCHS"
if [[ "$ARCHS" != *arm64* ]]; then
  echo "BŁĄD: aplikacja nie jest zbudowana pod procesory Apple (arm64)!"; exit 1
fi

echo "== 5/6 Samotest zbudowanej aplikacji"
SELFTEST_OK=1
if QT_QPA_PLATFORM=offscreen OLC_DISABLE_VIDEO=1 "$BIN" --selftest; then
  echo "SAMOTEST: OK"
else
  SELFTEST_OK=0
  echo "SAMOTEST: NIEPOWODZENIE (aplikacja powstała, ale coś w niej może nie działać — zajrzyj do logu powyżej)"
fi
echo "$SELFTEST_OK" > dist/selftest_ok.txt

echo "== 6/6 Pakowanie do ZIP (zachowuje uprawnienia i podpis)"
rm -f dist/OurLittleChristmas-mac.zip
ditto -c -k --sequesterRsrc --keepParent "$APP" dist/OurLittleChristmas-mac.zip
ls -lh dist/OurLittleChristmas-mac.zip
if [ "${STRICT_SELFTEST:-0}" = "1" ] && [ "$SELFTEST_OK" = "0" ]; then exit 1; fi
echo "GOTOWE."
