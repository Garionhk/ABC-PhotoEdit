#!/usr/bin/env bash
# ============================================================
#  Build ABC-PhotoEdit into a macOS .app with the app icon.
#  Run this ON A MAC (PyInstaller cannot cross-compile):
#
#      chmod +x build.sh
#      ./build.sh
#
#  (Tip: rename to build.command to double-click it in Finder.)
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"

echo
echo "==========================================================="
echo "  Building ABC-PhotoEdit  (macOS .app)"
echo "==========================================================="
echo

# --- 1) Check Python ---
if command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    echo "[ERROR] Python was not found. Install Python 3.9+ first."
    exit 1
fi
echo "Using: $($PY --version)"

# --- 2) Install/update dependencies ---
echo "Installing/updating dependencies..."
"$PY" -m pip install -r requirements.txt

# --- 3) Ensure PyInstaller ---
if ! "$PY" -m pip show pyinstaller >/dev/null 2>&1; then
    echo "Installing PyInstaller..."
    "$PY" -m pip install pyinstaller
fi

# --- 4) Generate the icon pack if missing ---
if [ ! -f abcphotoedit/assets/icon.icns ]; then
    echo "Generating icon pack..."
    "$PY" tools/make_icons.py
fi

# --- 4b) Build a crisp .icns via macOS iconutil (best effort) ---
if command -v iconutil >/dev/null 2>&1 && command -v sips >/dev/null 2>&1; then
    echo "Building high-quality icon.icns with iconutil..."
    SRC="abcphotoedit/assets/icon_source.png"
    TMP="$(mktemp -d)"
    ISET="$TMP/icon.iconset"
    mkdir -p "$ISET"
    for s in 16 32 128 256 512; do
        d=$((s * 2))
        sips -z "$s" "$s" "$SRC" --out "$ISET/icon_${s}x${s}.png"      >/dev/null
        sips -z "$d" "$d" "$SRC" --out "$ISET/icon_${s}x${s}@2x.png"   >/dev/null
    done
    iconutil -c icns "$ISET" -o abcphotoedit/assets/icon.icns
    rm -rf "$TMP"
fi

# --- 5) Clean previous build output ---
rm -rf build dist

# --- 6) Build the .app from the spec (icon + assets baked in) ---
echo
echo "Running PyInstaller..."
"$PY" -m PyInstaller --noconfirm --clean ABC-PhotoEdit.spec

echo
echo "==========================================================="
echo "  SUCCESS"
echo "  Your app:  dist/ABC-PhotoEdit.app"
echo
echo "  First launch: right-click the app > Open (to bypass"
echo "  Gatekeeper on an unsigned build). For distribution,"
echo "  code-sign + notarize the .app."
echo "==========================================================="
echo
