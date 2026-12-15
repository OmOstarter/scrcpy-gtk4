#!/bin/bash
# 免 sudo 一鍵下載並安裝 Google 官方最新版 Android Platform-Tools (adb / fastboot) 至 ~/.local/bin
set -euo pipefail

URL="https://dl.google.com/android/repository/platform-tools-latest-linux.zip"
INSTALL_DIR="$HOME/.local/share/platform-tools"
BIN_DIR="$HOME/.local/bin"
TMP_DIR="$(mktemp -d)"

cleanup() {
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT

echo "⬇️ 正在下載 Google 官方最新版 Android Platform-Tools..."
if command -v curl >/dev/null 2>&1; then
    curl -fL --progress-bar "$URL" -o "$TMP_DIR/platform-tools.zip"
elif command -v wget >/dev/null 2>&1; then
    wget -q --show-progress "$URL" -O "$TMP_DIR/platform-tools.zip"
else
    echo "❌ 找不到 curl 或 wget，請先安裝其中一個工具。" >&2
    exit 1
fi

echo "📦 正在解壓縮..."
if command -v unzip >/dev/null 2>&1; then
    unzip -q -o "$TMP_DIR/platform-tools.zip" -d "$TMP_DIR"
else
    python3 -m zipfile -e "$TMP_DIR/platform-tools.zip" "$TMP_DIR"
fi

if [ ! -f "$TMP_DIR/platform-tools/adb" ]; then
    echo "❌ 解壓後找不到 adb 執行檔，下載檔可能不完整。" >&2
    exit 1
fi

# 先停止舊版 adb daemon，避免版本衝突
if command -v adb >/dev/null 2>&1; then
    adb kill-server >/dev/null 2>&1 || true
fi

mkdir -p "$HOME/.local/share" "$BIN_DIR"
rm -rf "$INSTALL_DIR"
mv "$TMP_DIR/platform-tools" "$INSTALL_DIR"
chmod +x "$INSTALL_DIR/adb"
[ -f "$INSTALL_DIR/fastboot" ] && chmod +x "$INSTALL_DIR/fastboot"

ln -sf "$INSTALL_DIR/adb" "$BIN_DIR/adb"
[ -f "$INSTALL_DIR/fastboot" ] && ln -sf "$INSTALL_DIR/fastboot" "$BIN_DIR/fastboot"

"$BIN_DIR/adb" start-server >/dev/null 2>&1 || true
VER="$("$BIN_DIR/adb" --version | grep -m1 'Version' || true)"
echo "✅ ADB 已更新完成：$BIN_DIR/adb ($VER)"
