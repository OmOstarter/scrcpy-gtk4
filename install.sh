#!/bin/bash
# 一鍵安裝 Scrcpy GTK4 控制中心至 ~/.local/bin 與系統應用程式選單
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"

mkdir -p "$BIN_DIR" "$APP_DIR"
chmod +x "$DIR/scrcpy_gtk4.py" "$DIR/adb-auto" "$DIR/update-adb.sh"
ln -sf "$DIR/scrcpy_gtk4.py" "$BIN_DIR/scrcpy-gtk4"
ln -sf "$DIR/adb-auto" "$BIN_DIR/adb-auto"
ln -sf "$DIR/update-adb.sh" "$BIN_DIR/update-adb.sh"

cat > "$APP_DIR/com.andy.ScrcpyGTK4.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Scrcpy 控制中心
Name[en]=Scrcpy Control Center
Comment=Native GTK4 + libadwaita GUI for scrcpy
Exec=$BIN_DIR/scrcpy-gtk4
Icon=phone
Terminal=false
Categories=Utility;RemoteAccess;
StartupWMClass=com.andy.ScrcpyGTK4
EOF

chmod +x "$APP_DIR/com.andy.ScrcpyGTK4.desktop"
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
fi

echo "✅ 安裝完成！現在可從應用程式選單啟動「Scrcpy 控制中心」，或於終端執行：scrcpy-gtk4"
