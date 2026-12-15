# Scrcpy GTK4 控制中心 (Scrcpy Control Center)

一個專為 Linux（特別是 KDE Plasma Wayland / 高 DPI 4K 螢幕）打造的原生 **GTK4 + libadwaita** `scrcpy` 圖形化控制中心。採用 **KDE Breeze Dark** 視覺風格與**裝置導向**設計，取代傳統純 CLI 表單，提供流暢的多裝置投影與獨立設定檔體驗。

## ✨ 主要特色 (Features)

- **原生 GTK4 + libadwaita 效能**：告別慢速重繪與縮放卡頓，支援原生 Wayland  fractional scaling（4K 高 DPI 螢幕清晰銳利）與 `Ctrl + 滾輪` 即時微調字體縮放。
- **多裝置同時投影**：依裝置序號獨立管理每台設備的 `scrcpy` 行程，可同時鏡像手機與多台平板，並個別啟動／停止。
- **裝置導向與獨立設定檔**：
  - 自動偵測裝置為**手機或平板**並顯示對應圖示。
  - 每台裝置擁有獨立的設定與三大快速預設檔（**低延遲 / 平衡 / 最高畫質**），切換裝置互不覆蓋；修改解析度、碼率、FPS 或編碼時預設卡片摘要即時同步更新。
- **無線 ADB 與連線管理**：支援 **Android 11+ QR Code 掃碼無線配對**（內建純 Python 向量 QR 碼產生器，零額外依賴，掃碼後自動完成 `adb pair` 並連線）、mDNS (`_adb-tls-connect._tcp`) 自動探索與連線、IP:Port 連線、開啟 5555、重啟 ADB，並依目前選取裝置自動帶入對應 IP。
- **完整進階與實用功能**：
  - 支援螢幕鏡像、虛擬桌面 (`--new-display`)、鏡頭串流 (`--video-source=camera`)、音訊轉發、畫面裁切、錄影。
  - 內建可收合的底部 **ADB 終端機**（支援滑鼠選取、捲動與一鍵複製指令）。
  - 內建 **繁體中文 / English** 介面即時切換。
  - 針對 **KDE Wayland + fcitx5** 自動處理 SDL2 鍵盤環境變數，避免英數與 `UHID` 實體鍵盤輸入被輸入法攔截。
  - 內建 **ONYX BOOX（文石電子紙平板）** 相容性最佳化。

## 📦 系統需求 (Requirements)

- Linux（Ubuntu / Debian / Arch / Fedora 等，建議 Wayland 或 X11）
- `scrcpy`（建議 3.x / 5.x 以上）與 **`adb >= 35.0.0`**（重要：Ubuntu / Debian `apt` 預設的 `adb 34.0.5` mDNS 探索不穩定，無線 QR 碼配對與自動連線請升級至 `35.0.0` 以上，建議直接使用新版 `scrcpy` 內附的 `adb` 或官方 Android Platform-Tools）
- Python 3.10+ 與 PyGObject (`GTK4` + `libadwaita`)

### 安裝依賴 (Ubuntu / Debian)
```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1 adb avahi-utils
```

### 安裝依賴 (Arch Linux)
```bash
sudo pacman -S python-gobject gtk4 libadwaita android-tools scrcpy avahi
```

> `install.sh` 會一併安裝隨附的 `adb-auto`（mDNS 自動探索連線）與 `update-adb.sh`（免 `sudo` 一鍵下載 Google 官方最新版 `adb` 至 `~/.local/bin/adb`）。您也可以直接在軟體內的「**連線管理 → 一鍵升級最新版 ADB**」或於終端執行 `./update-adb.sh` 完成升級。

## 🚀 安裝與執行 (Installation & Usage)

```bash
git clone https://github.com/OmOstarter/scrcpy-gtk4.git
cd scrcpy-gtk4
chmod +x install.sh
./install.sh
```

安裝完成後即可直接從桌面應用程式選單開啟 **「Scrcpy 控制中心」**，或在終端執行：

```bash
scrcpy-gtk4
```

也可以不安裝直接執行：

```bash
/usr/bin/python3 scrcpy_gtk4.py
```

## 📄 授權條款 (License)

本專案採用 [MIT License](LICENSE) 開源授權。
