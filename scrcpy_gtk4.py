#!/usr/bin/python3
"""
Scrcpy 控制中心 (Native GTK4 + libadwaita · KDE Breeze Dark 風格)
- 裝置導向設計：左側精簡裝置清單與快速工具 (260px)，右側裝置主視圖 + 啟動鏡像按鈕 + 分頁設定
- 預設設定檔：低延遲 / 平衡 / 最高畫質 (可自訂並自動儲存)
- 分類清晰：基本設定 / 進階設定 / 裝置控制 / 視窗設定 / 連線管理
- 底部終端機預設收合、可拖曳高度、支援滑鼠選取與獨立上下滾動
- 應用程式設定 (⚙)：UI 縮放 (優先跟隨系統 DPI) 與繁體中文 / English 切換
"""
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import threading
import time
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

APP_ID = "com.andy.ScrcpyGTK4"
CONFIG_DIR = Path.home() / ".config" / "scrcpy-gtk4"
CONFIG_FILE = CONFIG_DIR / "config.json"

RES_OPTIONS = [
    ("原始解析度", "Original", ""),
    ("2560p 上限", "Max 2560p", "2560"),
    ("1440p 上限", "Max 1440p", "1440"),
    ("1080p 上限", "Max 1080p", "1080"),
    ("720p 上限", "Max 720p", "720"),
]
BITRATE_OPTIONS = [
    ("4 Mbps", "4M"),
    ("8 Mbps", "8M"),
    ("12 Mbps", "12M"),
    ("16 Mbps", "16M"),
    ("24 Mbps", "24M"),
    ("32 Mbps", "32M"),
]
FPS_OPTIONS = [
    ("不限制", "Unlimited", ""),
    ("30 FPS", "30 FPS", "30"),
    ("60 FPS", "60 FPS", "60"),
    ("90 FPS", "90 FPS", "90"),
    ("120 FPS", "120 FPS", "120"),
]
CODEC_OPTIONS = [
    ("H.264", "h264"),
    ("H.265 (HEVC)", "h265"),
    ("AV1", "av1"),
]
AUDIO_CODEC_OPTIONS = [
    ("Opus", "opus"),
    ("AAC", "aac"),
    ("FLAC", "flac"),
    ("RAW", "raw"),
]
MODE_OPTIONS = [
    ("螢幕鏡像", "Screen Mirror", "mirror"),
    ("虛擬桌面 (New Display)", "Virtual Display", "vd"),
    ("鏡頭串流 (Camera)", "Camera", "camera"),
]
INPUT_MODE_OPTIONS = [
    ("預設 (SDK)", "Default (SDK)", ""),
    ("UHID (類實體鍵鼠)", "UHID (Physical HID)", "uhid"),
    ("AOA (USB 專用)", "AOA (USB Only)", "aoa"),
]

I18N = {
    "zh-TW": {
        "app_title": "Scrcpy 控制中心",
        "app_settings": "應用程式設定",
        "ui_scale": "UI 縮放（預設跟隨系統 DPI）",
        "ui_scale_hint": "亦支援 Ctrl + 滾輪微調字體大小",
        "language": "介面語言",
        "my_devices": "我的裝置",
        "refresh_devices": "重新整理裝置",
        "auto_connect_tip": "自動連線 (mDNS)",
        "auto_connect_btn": "+  自動連線裝置",
        "quick_tools": "快速工具",
        "push_file": "傳送檔案",
        "install_apk": "安裝 APK",
        "adb_terminal": "ADB 終端機",
        "conn_mgmt": "連線管理",
        "no_device": "尚未連線裝置",
        "no_device_sub": "請點擊左側「自動連線裝置」或切換至連線管理",
        "no_device_card": "尚未偵測到裝置",
        "connected": "● 已連線",
        "start_mirror": "啟動鏡像",
        "stop_mirror": "停止鏡像",
        "tab_basic": "基本設定",
        "tab_advanced": "進階設定",
        "tab_device": "裝置控制",
        "tab_window": "視窗設定",
        "tab_connection": "連線管理",
        "presets": "設定檔",
        "reset_preset": "重設預設值",
        "preset_low": "低延遲",
        "preset_bal": "平衡",
        "preset_hq": "最高畫質",
        "video_settings": "影像設定",
        "max_res": "最大解析度",
        "bitrate": "影像碼率",
        "max_fps": "最高幀率",
        "video_codec": "視訊編碼",
        "session_mode": "投影模式",
        "vd_spec": "虛擬桌面規格 (寬x高/DPI)",
        "audio_behavior": "音訊與裝置行為",
        "audio_fwd": "轉發裝置音訊",
        "stay_awake": "保持裝置喚醒",
        "turn_off": "連線時關閉裝置螢幕",
        "audio_codec": "音訊編碼",
        "video_encoder": "視訊編碼器 (--video-encoder)",
        "video_buffer": "影像緩衝 (ms)",
        "audio_buffer": "音訊緩衝 (ms)",
        "crop": "畫面裁切 (--crop)",
        "record_path": "錄影儲存路徑 (--record)",
        "extra_args": "額外自訂參數",
        "power_interact": "電源與互動",
        "power_off_close": "關閉鏡像視窗時自動息屏 (--power-off-on-close)",
        "show_touches": "在裝置上顯示觸控點 (--show-touches)",
        "kbd_mode": "鍵盤輸入模式 (--keyboard)",
        "mouse_mode": "滑鼠輸入模式 (--mouse)",
        "win_appear": "視窗外觀",
        "always_on_top": "視窗永遠置頂 (--always-on-top)",
        "borderless": "無邊框視窗 (--window-borderless)",
        "fullscreen": "全螢幕啟動 (--fullscreen)",
        "win_width": "視窗寬度 (--window-width)",
        "win_height": "視窗高度 (--window-height)",
        "win_title": "自訂視窗標題 (--window-title)",
        "wireless_adb": "無線 ADB 連線",
        "mdns_btn": "透過 mDNS 自動搜尋並連線 (adb-auto)",
        "qr_pair_btn": "QR Code 無線配對",
        "qr_pair_title": "無線 ADB QR Code 配對",
        "qr_pair_hint": "請在 Android 裝置開啟：\n設定 → 開發人員選項 → 無線偵錯 → 使用 QR 碼配對裝置",
        "qr_waiting": "● 正在等待裝置掃描 QR 碼...",
        "qr_regen": "重新產生 QR 碼",
        "qr_close": "關閉",
        "manual_ip_lbl": "指定 IP:Port 連線",
        "manual_connect": "手動連線",
        "conn_maint": "進階連線維護",
        "pair_lbl": "Android 11+ 無線偵錯配對 (adb pair)",
        "pair_btn": "配對",
        "enable_5555": "開啟固定 Port 5555 (tcpip)",
        "restart_adb": "重啟 ADB 伺服器",
        "update_adb": "一鍵升級最新版 ADB",
        "term_title": "終端輸出與 ADB 指令",
        "term_btn": "終端輸出",
        "copy_cmd": "複製 scrcpy 指令",
        "copy_log": "複製全部 Log",
        "clear": "清除",
        "adb_ready": "● ADB 就緒",
        "conn_mdns": "無線連線 (mDNS 自動) · ADB",
        "conn_wifi": "無線連線 · ADB",
        "conn_usb": "USB 連線 · ADB",
    },
    "en": {
        "app_title": "Scrcpy Control Center",
        "app_settings": "Application Settings",
        "ui_scale": "UI Scale (follows system DPI by default)",
        "ui_scale_hint": "Also supports Ctrl + Scroll to adjust font size",
        "language": "Language",
        "my_devices": "My Devices",
        "refresh_devices": "Refresh Devices",
        "auto_connect_tip": "Auto Connect (mDNS)",
        "auto_connect_btn": "+  Auto Connect Device",
        "quick_tools": "Quick Tools",
        "push_file": "Send File",
        "install_apk": "Install APK",
        "adb_terminal": "ADB Terminal",
        "conn_mgmt": "Connections",
        "no_device": "No Device Connected",
        "no_device_sub": "Click Auto Connect on the left or open Connections",
        "no_device_card": "No devices detected",
        "connected": "● Connected",
        "start_mirror": "Start Mirroring",
        "stop_mirror": "Stop Mirroring",
        "tab_basic": "Basic",
        "tab_advanced": "Advanced",
        "tab_device": "Device",
        "tab_window": "Window",
        "tab_connection": "Connections",
        "presets": "Presets",
        "reset_preset": "Reset Defaults",
        "preset_low": "Low Latency",
        "preset_bal": "Balanced",
        "preset_hq": "Max Quality",
        "video_settings": "Video Settings",
        "max_res": "Max Resolution",
        "bitrate": "Video Bitrate",
        "max_fps": "Max FPS",
        "video_codec": "Video Codec",
        "session_mode": "Session Mode",
        "vd_spec": "Virtual Display (WxH/DPI)",
        "audio_behavior": "Audio & Device Behavior",
        "audio_fwd": "Forward Device Audio",
        "stay_awake": "Keep Device Awake",
        "turn_off": "Turn Screen Off on Connect",
        "audio_codec": "Audio Codec",
        "video_encoder": "Video Encoder (--video-encoder)",
        "video_buffer": "Video Buffer (ms)",
        "audio_buffer": "Audio Buffer (ms)",
        "crop": "Crop (--crop)",
        "record_path": "Record Path (--record)",
        "extra_args": "Extra Custom Arguments",
        "power_interact": "Power & Input",
        "power_off_close": "Power Off Screen on Close (--power-off-on-close)",
        "show_touches": "Show Touches (--show-touches)",
        "kbd_mode": "Keyboard Mode (--keyboard)",
        "mouse_mode": "Mouse Mode (--mouse)",
        "win_appear": "Window Appearance",
        "always_on_top": "Always on Top (--always-on-top)",
        "borderless": "Borderless Window (--window-borderless)",
        "fullscreen": "Start Fullscreen (--fullscreen)",
        "win_width": "Window Width (--window-width)",
        "win_height": "Window Height (--window-height)",
        "win_title": "Custom Window Title (--window-title)",
        "wireless_adb": "Wireless ADB",
        "mdns_btn": "Auto-Discover & Connect via mDNS (adb-auto)",
        "qr_pair_btn": "QR Code Pairing",
        "qr_pair_title": "Wireless ADB QR Code Pairing",
        "qr_pair_hint": "On your Android device, open:\nSettings → Developer options → Wireless debugging → Pair device with QR code",
        "qr_waiting": "● Waiting for device to scan QR code...",
        "qr_regen": "Regenerate QR Code",
        "qr_close": "Close",
        "manual_ip_lbl": "Connect by IP:Port",
        "manual_connect": "Connect",
        "conn_maint": "Advanced Maintenance",
        "pair_lbl": "Android 11+ Wireless Pairing (adb pair)",
        "pair_btn": "Pair",
        "enable_5555": "Enable Fixed Port 5555 (tcpip)",
        "restart_adb": "Restart ADB Server",
        "update_adb": "Update ADB to Latest",
        "term_title": "Terminal Output & ADB Console",
        "term_btn": "Terminal",
        "copy_cmd": "Copy scrcpy Command",
        "copy_log": "Copy All Logs",
        "clear": "Clear",
        "adb_ready": "● ADB Ready",
        "conn_mdns": "Wireless (mDNS Auto) · ADB",
        "conn_wifi": "Wireless · ADB",
        "conn_usb": "USB · ADB",
    },
}

BUILTIN_PRESETS = {
    "low_latency": {
        "max_size": 3,   # 1080p
        "bitrate": 1,    # 8 Mbps
        "fps": 4,        # 120 FPS
        "codec": 0,      # H.264
    },
    "balanced": {
        "max_size": 2,   # 1440p
        "bitrate": 3,    # 16 Mbps
        "fps": 2,        # 60 FPS
        "codec": 0,      # H.264
    },
    "high_quality": {
        "max_size": 0,   # 原始解析度
        "bitrate": 5,    # 32 Mbps
        "fps": 4,        # 120 FPS
        "codec": 1,      # H.265
    },
}

DEFAULT_DEVICE_PROFILE = {
    "active_preset": "balanced",
    "custom_presets": BUILTIN_PRESETS,
    # Basic
    "mode": 0,
    "vd_spec": "1920x1080/320",
    "max_size": 2,
    "bitrate": 3,
    "fps": 2,
    "codec": 0,
    "audio_enabled": True,
    # Advanced
    "audio_codec": 0,
    "video_buffer": "",
    "audio_buffer": "",
    "video_encoder": "",
    "crop": "",
    "record_path": "",
    "extra_args": "",
    # Device control
    "stay_awake": True,
    "turn_screen_off": False,
    "power_off_on_close": False,
    "show_touches": False,
    "keyboard_mode": 1,
    "mouse_mode": 0,
    # Window
    "always_on_top": False,
    "borderless": False,
    "fullscreen": False,
    "window_width_arg": "",
    "window_height_arg": "",
    "window_title": "",
}

DEFAULT_CONFIG = {
    "lang": "zh-TW",
    "font_scale": 100,
    "window_width": 1000,
    "window_height": 700,
    "last_ip": "",
    "device_ips": {},
    "device_profiles": {},
    **DEFAULT_DEVICE_PROFILE,
}


def make_default_profile() -> dict:
    return json.loads(json.dumps(DEFAULT_DEVICE_PROFILE))


def find_bin(name: str) -> str:
    local = Path.home() / ".local" / "bin" / name
    if local.exists():
        return str(local)
    bundled = Path(__file__).resolve().parent / name
    if bundled.exists():
        return str(bundled)
    return shutil.which(name) or name


# ------------------------------------------------ Pure-Python QR Code (ISO 18004)
_QR_CAP_L = {1: 17, 2: 32, 3: 53, 4: 78, 5: 106, 6: 134}
_QR_EC_L = {1: 7, 2: 10, 3: 15, 4: 20, 5: 26, 6: 18}
_QR_BLK_L = {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 2}
_QR_TOTAL = {1: 26, 2: 44, 3: 70, 4: 100, 5: 134, 6: 172}
_QR_ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34]}


def _qr_gf_mul(x: int, y: int) -> int:
    r = 0
    for _ in range(8):
        if y & 1:
            r ^= x
        hi = x & 0x80
        x = (x << 1) & 0xFF
        if hi:
            x ^= 0x1D
        y >>= 1
    return r


def _qr_rs_rem(data: list[int], deg: int) -> list[int]:
    gen = [1]
    p = 1
    for _ in range(deg):
        ng = [0] * (len(gen) + 1)
        for i, c in enumerate(gen):
            ng[i] ^= c
            ng[i + 1] ^= _qr_gf_mul(c, p)
        gen = ng
        p = _qr_gf_mul(p, 2)
    rem = [0] * deg
    for b in data:
        f = b ^ rem[0]
        rem = rem[1:] + [0]
        for i in range(deg):
            rem[i] ^= _qr_gf_mul(gen[i + 1], f)
    return rem


def make_qr_matrix(text: str) -> list[list[bool]]:
    """純 Python QR Code 產生器 (Byte mode, ECC Level L, Version 1..6)，零外部依賴"""
    raw = text.encode("utf-8")
    ver = next(v for v in range(1, 7) if len(raw) <= _QR_CAP_L[v])
    size = 17 + 4 * ver
    total_cw = _QR_TOTAL[ver]
    ec_cw = _QR_EC_L[ver]
    blocks = _QR_BLK_L[ver]
    data_cw = total_cw - ec_cw * blocks

    bits = [0, 1, 0, 0]
    for i in range(7, -1, -1):
        bits.append((len(raw) >> i) & 1)
    for b in raw:
        for i in range(7, -1, -1):
            bits.append((b >> i) & 1)
    bits += [0] * min(4, data_cw * 8 - len(bits))
    while len(bits) % 8:
        bits.append(0)
    cw = [sum(bits[i + j] << (7 - j) for j in range(8)) for i in range(0, len(bits), 8)]
    pad = (0xEC, 0x11)
    idx = 0
    while len(cw) < data_cw:
        cw.append(pad[idx & 1])
        idx += 1

    blk_len = data_cw // blocks
    d_blocks = [cw[i * blk_len:(i + 1) * blk_len] for i in range(blocks)]
    e_blocks = [_qr_rs_rem(b, ec_cw) for b in d_blocks]
    final_cw = [b[i] for i in range(blk_len) for b in d_blocks] + [b[i] for i in range(ec_cw) for b in e_blocks]

    mat = [[False] * size for _ in range(size)]
    is_func = [[False] * size for _ in range(size)]

    def set_f(r: int, c: int, val: bool):
        if 0 <= r < size and 0 <= c < size:
            mat[r][c] = bool(val)
            is_func[r][c] = True

    for fr, fc in ((0, 0), (0, size - 7), (size - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = fr + dr, fc + dc
                if 0 <= r < size and 0 <= c < size:
                    in_outer = 0 <= dr <= 6 and 0 <= dc <= 6
                    on_border = dr in (0, 6) or dc in (0, 6)
                    in_center = 2 <= dr <= 4 and 2 <= dc <= 4
                    set_f(r, c, in_outer and (on_border or in_center))

    for i in range(8, size - 8):
        set_f(6, i, i % 2 == 0)
        set_f(i, 6, i % 2 == 0)

    for ar in _QR_ALIGN[ver]:
        for ac in _QR_ALIGN[ver]:
            if is_func[ar][ac]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    set_f(ar + dr, ac + dc, max(abs(dr), abs(dc)) != 1)

    for i in range(9):
        if not is_func[8][i]:
            set_f(8, i, False)
        if not is_func[i][8]:
            set_f(i, 8, False)
    for i in range(8):
        set_f(8, size - 1 - i, False)
        set_f(size - 1 - i, 8, False)
    set_f(size - 8, 8, True)

    all_bits = [(b >> i) & 1 for b in final_cw for i in range(7, -1, -1)]
    bi = 0
    up = True
    c = size - 1
    while c > 0:
        if c == 6:
            c -= 1
        rows = range(size - 1, -1, -1) if up else range(size)
        for r in rows:
            for dc in (0, -1):
                cc = c + dc
                if not is_func[r][cc]:
                    mat[r][cc] = bool(all_bits[bi]) if bi < len(all_bits) else False
                    bi += 1
        up = not up
        c -= 2

    for r in range(size):
        for c in range(size):
            if not is_func[r][c] and (r + c) % 2 == 0:
                mat[r][c] = not mat[r][c]

    fmt = 0b111011111000100  # ECC L + Mask 0
    fc1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8), (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    fc2 = [(size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8), (size - 5, 8), (size - 6, 8), (size - 7, 8),
           (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5), (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1)]
    for i in range(15):
        bit = bool((fmt >> (14 - i)) & 1)
        mat[fc1[i][0]][fc1[i][1]] = bit
        mat[fc2[i][0]][fc2[i][1]] = bit
    return mat


def load_config() -> dict:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    try:
        if CONFIG_FILE.exists():
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cfg.update(data)
    except Exception:
        pass
    return cfg


def save_config(cfg: dict) -> None:
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def build_breeze_css(font_scale: int) -> str:
    px = round(13.5 * font_scale / 100.0, 1)
    mono = max(10.5, round(px * 0.88, 1))
    return f"""
    window, .breeze-root {{
        background-color: #1e2124;
        color: #eff0f1;
        font-size: {px}px;
    }}
    headerbar {{
        background-color: #232629;
        border-bottom: 1px solid #31363b;
        box-shadow: none;
        min-height: 44px;
    }}
    .sidebar-pane {{
        background-color: #1a1d20;
        border-right: 1px solid #2c3136;
    }}
    .section-title {{
        color: #9da5ad;
        font-size: 0.85em;
        font-weight: 600;
    }}
    .device-card {{
        background-color: #232629;
        border: 1px solid #31363b;
        border-radius: 8px;
        padding: 10px 12px;
    }}
    .device-card:hover {{
        background-color: #292d32;
        border-color: #424950;
    }}
    .device-card-active {{
        background-color: #24384c;
        border: 1px solid #3daee9;
        border-radius: 8px;
        padding: 10px 12px;
    }}
    .device-status-ok {{
        color: #2ecc71;
        font-size: 0.82em;
        font-weight: 600;
    }}
    .device-sub {{
        color: #9da5ad;
        font-size: 0.82em;
    }}
    .add-device-btn {{
        background-color: transparent;
        border: 1px solid #3b4046;
        border-radius: 7px;
        min-height: 36px;
        color: #d8dce0;
    }}
    .add-device-btn:hover {{
        background-color: #272b30;
        border-color: #3daee9;
    }}
    .tool-nav-btn {{
        background-color: transparent;
        border: none;
        border-radius: 6px;
        min-height: 36px;
        padding: 0 10px;
        color: #d8dce0;
    }}
    .tool-nav-btn:hover {{
        background-color: #272b30;
    }}
    .tool-nav-btn-active {{
        background-color: #24384c;
        color: #eff0f1;
    }}
    .hero-title {{
        font-size: 1.45em;
        font-weight: 700;
        color: #fcfcfc;
    }}
    .hero-sub {{
        color: #9da5ad;
        font-size: 0.9em;
    }}
    .start-btn {{
        background-color: #2980b9;
        background-image: linear-gradient(to bottom, #3498db, #2980b9);
        color: #ffffff;
        font-weight: 600;
        border-radius: 8px;
        min-height: 40px;
        padding: 0 20px;
        border: none;
    }}
    .start-btn:hover {{
        background-image: linear-gradient(to bottom, #3daee9, #2e8ece);
    }}
    .stop-btn {{
        background-color: #c0392b;
        background-image: linear-gradient(to bottom, #e74c3c, #c0392b);
        color: #ffffff;
        font-weight: 600;
        border-radius: 8px;
        min-height: 40px;
        padding: 0 20px;
        border: none;
    }}
    .tab-btn {{
        background: transparent;
        border: none;
        border-bottom: 2px solid transparent;
        border-radius: 0;
        padding: 6px 2px 8px 2px;
        color: #9da5ad;
        font-weight: 500;
    }}
    .tab-btn:hover {{
        color: #eff0f1;
    }}
    .tab-btn-active {{
        color: #3daee9;
        border-bottom: 2px solid #3daee9;
        font-weight: 600;
    }}
    .preset-card {{
        background-color: #232629;
        border: 1px solid #363c42;
        border-radius: 8px;
        padding: 12px 10px;
    }}
    .preset-card:hover {{
        background-color: #2a2e33;
        border-color: #4d555e;
    }}
    .preset-card-active {{
        background-color: #24384c;
        border: 1px solid #3daee9;
        border-radius: 8px;
        padding: 12px 10px;
    }}
    .preset-desc {{
        color: #9da5ad;
        font-size: 0.8em;
    }}
    .field-label {{
        color: #b5bcc4;
        font-size: 0.88em;
        margin-bottom: 4px;
    }}
    .breeze-dropdown > button, entry.breeze-entry {{
        background-color: #25292d;
        border: 1px solid #383e45;
        border-radius: 7px;
        min-height: 38px;
        color: #eff0f1;
    }}
    .breeze-dropdown > button:hover, entry.breeze-entry:focus {{
        border-color: #3daee9;
    }}
    .switch-row {{
        min-height: 40px;
        padding: 2px 0;
    }}
    .status-bar {{
        background-color: #191c1f;
        border-top: 1px solid #2c3136;
        min-height: 34px;
        padding: 0 12px;
    }}
    .term-drawer {{
        background-color: #14171a;
        border-top: 1px solid #2c3136;
    }}
    .mono-log {{
        font-family: monospace;
        font-size: {mono}px;
        background-color: #111417;
        color: #d8dce0;
    }}
    .muted-ver {{
        color: #8b949e;
        font-size: 0.86em;
        margin-right: 6px;
    }}
    .card-panel {{
        background-color: #232629;
        border: 1px solid #31363b;
        border-radius: 8px;
        padding: 16px;
    }}
    """


class ScrcpyWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application):
        super().__init__(application=app)
        self.cfg = load_config()
        self.lang = self.cfg.get("lang", "zh-TW")
        if self.lang not in I18N:
            self.lang = "zh-TW"
        self.adb_bin = find_bin("adb")
        self.scrcpy_bin = find_bin("scrcpy")
        self.adb_auto_bin = find_bin("adb-auto")

        self.devices: list[tuple[str, str, str, str, bool]] = []  # (serial, friendly, model, display_addr, is_tablet)
        self.device_info_cache: dict[str, tuple[str, bool]] = {}
        self.device_caps: dict[str, dict] = {}  # friendly -> {"sdk": int, "manufacturer": str}
        self.selected_serial: str | None = None
        self.current_profile_key: str = "_default"
        self.scrcpy_procs: dict[str, subprocess.Popen] = {}
        self.active_tab = "basic"
        self.terminal_open = False
        self._suppress_change = False

        # Prefer dark theme natively
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)

        self.set_default_size(
            int(self.cfg.get("window_width", 1000)),
            int(self.cfg.get("window_height", 700)),
        )
        self.set_size_request(820, 600)
        self.connect("close-request", self._on_close_request)

        # Breeze Dark CSS
        self.css_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            self.css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
        self._apply_font_scale(int(self.cfg.get("font_scale", 100)))

        # Ctrl+Scroll & Ctrl+/-/0 shortcuts
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self._on_key_pressed)
        self.add_controller(key_ctrl)
        scroll_ctrl = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)
        scroll_ctrl.connect("scroll", self._on_scroll)
        self.add_controller(scroll_ctrl)

        self._build_ui()
        self._refresh_devices_async(silent=True)
        GLib.timeout_add_seconds(8, self._periodic_refresh)
        GLib.timeout_add(600, self._check_adb_version_startup)

    # ------------------------------------------------------------------ styling
    def _apply_font_scale(self, pct: int):
        pct = max(85, min(150, pct))
        self.cfg["font_scale"] = pct
        self.css_provider.load_from_string(build_breeze_css(pct))
        if hasattr(self, "scale_value_label"):
            self.scale_value_label.set_label(f"{pct}%")

    def _on_key_pressed(self, _ctrl, keyval, _keycode, state):
        if state & Gdk.ModifierType.CONTROL_MASK:
            if keyval in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add):
                self._apply_font_scale(self.cfg["font_scale"] + 5)
                save_config(self.cfg)
                return True
            if keyval in (Gdk.KEY_minus, Gdk.KEY_KP_Subtract):
                self._apply_font_scale(self.cfg["font_scale"] - 5)
                save_config(self.cfg)
                return True
            if keyval in (Gdk.KEY_0, Gdk.KEY_KP_0):
                self._apply_font_scale(100)
                save_config(self.cfg)
                return True
        return False

    def _on_scroll(self, ctrl, _dx, dy):
        if ctrl.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK:
            self._apply_font_scale(self.cfg["font_scale"] + (5 if dy < 0 else -5))
            save_config(self.cfg)
            return True
        return False

    def _detect_scrcpy_version(self) -> str:
        try:
            out = subprocess.check_output([self.scrcpy_bin, "--version"], text=True, timeout=3)
            parts = out.splitlines()[0].split()
            return parts[1] if len(parts) >= 2 else "scrcpy"
        except Exception:
            return "scrcpy"

    def tr(self, key: str) -> str:
        return I18N[self.lang][key]

    def _opt_labels(self, opts) -> list[str]:
        idx = 0 if self.lang == "zh-TW" else 1
        return [x[idx] if len(x) == 3 else x[0] for x in opts]

    def _opt_val(self, opts, sel: int) -> str:
        return opts[sel][-1]

    # ------------------------------------------------------------------ UI build
    def _build_ui(self):
        self.set_title(self.tr("app_title"))
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.add_css_class("breeze-root")
        self.set_content(root)

        # --- HEADER BAR ---
        header = Adw.HeaderBar()
        header.set_show_title(False)
        brand_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        brand_icon = Gtk.Image.new_from_icon_name("phone-symbolic")
        brand_label = Gtk.Label(label=self.tr("app_title"))
        brand_label.add_css_class("heading")
        brand_box.append(brand_icon)
        brand_box.append(brand_label)
        header.pack_start(brand_box)

        ver_label = Gtk.Label(label=self._detect_scrcpy_version())
        ver_label.add_css_class("muted-ver")
        settings_btn = Gtk.MenuButton()
        settings_btn.set_icon_name("emblem-system-symbolic")
        settings_btn.set_tooltip_text(self.tr("app_settings"))
        settings_btn.add_css_class("flat")
        settings_btn.set_popover(self._build_app_settings_popover())
        header.pack_end(settings_btn)
        header.pack_end(ver_label)
        root.append(header)

        # --- VERTICAL PANED: Top Main Workspace + Bottom Collapsible Terminal ---
        self.vpaned = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL)
        self.vpaned.set_vexpand(True)
        self.vpaned.set_shrink_start_child(False)
        self.vpaned.set_shrink_end_child(False)
        root.append(self.vpaned)

        # --- MAIN WORKSPACE (Left 260px Sidebar + Right Content) ---
        workspace = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        workspace.set_vexpand(True)
        self.vpaned.set_start_child(workspace)

        workspace.append(self._build_sidebar())
        workspace.append(self._build_main_content())

        # --- COLLAPSIBLE TERMINAL DRAWER (hidden by default) ---
        self.term_drawer = self._build_terminal_drawer()
        self.term_drawer.set_visible(False)
        self.vpaned.set_end_child(self.term_drawer)

        # --- BOTTOM STATUS BAR ---
        root.append(self._build_status_bar())

    def _build_app_settings_popover(self) -> Gtk.Popover:
        pop = Gtk.Popover()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(12)
        box.set_margin_bottom(12)
        box.set_margin_start(14)
        box.set_margin_end(14)
        box.set_size_request(250, -1)

        # Language switcher
        lang_lbl = Gtk.Label(label=self.tr("language"), xalign=0)
        lang_lbl.add_css_class("section-title")
        box.append(lang_lbl)

        lang_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        lang_row.set_homogeneous(True)
        btn_tw = Gtk.Button(label="繁體中文")
        btn_en = Gtk.Button(label="English")
        btn_tw.add_css_class("preset-card-active" if self.lang == "zh-TW" else "add-device-btn")
        btn_en.add_css_class("preset-card-active" if self.lang == "en" else "add-device-btn")
        btn_tw.connect("clicked", lambda *_: (pop.popdown(), self._set_language("zh-TW")))
        btn_en.connect("clicked", lambda *_: (pop.popdown(), self._set_language("en")))
        lang_row.append(btn_tw)
        lang_row.append(btn_en)
        box.append(lang_row)

        box.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))

        lbl = Gtk.Label(label=self.tr("ui_scale"), xalign=0)
        lbl.add_css_class("section-title")
        box.append(lbl)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_m = Gtk.Button(label="−")
        btn_m.connect("clicked", lambda *_: (self._apply_font_scale(self.cfg["font_scale"] - 5), save_config(self.cfg)))
        self.scale_value_label = Gtk.Button(label=f"{self.cfg['font_scale']}%")
        self.scale_value_label.set_hexpand(True)
        self.scale_value_label.set_tooltip_text("100%")
        self.scale_value_label.connect("clicked", lambda *_: (self._apply_font_scale(100), save_config(self.cfg)))
        btn_p = Gtk.Button(label="+")
        btn_p.connect("clicked", lambda *_: (self._apply_font_scale(self.cfg["font_scale"] + 5), save_config(self.cfg)))
        row.append(btn_m)
        row.append(self.scale_value_label)
        row.append(btn_p)
        box.append(row)

        hint = Gtk.Label(label=self.tr("ui_scale_hint"), xalign=0)
        hint.add_css_class("preset-desc")
        box.append(hint)

        pop.set_child(box)
        return pop

    def _set_language(self, new_lang: str):
        if new_lang == self.lang or new_lang not in I18N:
            return
        self._save_current_config()
        self.lang = new_lang
        self.cfg["lang"] = new_lang
        save_config(self.cfg)
        prev_tab = self.active_tab
        prev_term = self.terminal_open
        self._build_ui()
        self._load_device_profile(self.current_profile_key)
        self._render_devices()
        self._switch_tab(prev_tab)
        if prev_term:
            self.terminal_open = False
            self._toggle_terminal()

    def _build_sidebar(self) -> Gtk.Widget:
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        sidebar.add_css_class("sidebar-pane")
        sidebar.set_size_request(260, -1)
        sidebar.set_hexpand(False)
        sidebar.set_margin_top(0)
        sidebar.set_margin_bottom(0)

        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        inner.set_margin_top(16)
        inner.set_margin_bottom(16)
        inner.set_margin_start(14)
        inner.set_margin_end(14)
        inner.set_vexpand(True)
        sidebar.append(inner)

        # Devices header
        dev_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        lbl_dev = Gtk.Label(label=self.tr("my_devices"), xalign=0)
        lbl_dev.add_css_class("section-title")
        lbl_dev.set_hexpand(True)
        btn_ref = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_ref.add_css_class("flat")
        btn_ref.set_tooltip_text(self.tr("refresh_devices"))
        btn_ref.connect("clicked", lambda *_: self._refresh_devices_async(silent=False))
        btn_add_top = Gtk.Button(icon_name="list-add-symbolic")
        btn_add_top.add_css_class("flat")
        btn_add_top.set_tooltip_text(self.tr("auto_connect_tip"))
        btn_add_top.connect("clicked", self._on_auto_connect)
        dev_hdr.append(lbl_dev)
        dev_hdr.append(btn_ref)
        dev_hdr.append(btn_add_top)
        inner.append(dev_hdr)

        # Device cards container
        self.device_cards_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        inner.append(self.device_cards_box)

        # + Add Device button
        btn_add = Gtk.Button(label=self.tr("auto_connect_btn"))
        btn_add.add_css_class("add-device-btn")
        btn_add.connect("clicked", self._on_auto_connect)
        inner.append(btn_add)

        sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        sep.set_margin_top(6)
        sep.set_margin_bottom(4)
        inner.append(sep)

        # Quick tools
        lbl_tools = Gtk.Label(label=self.tr("quick_tools"), xalign=0)
        lbl_tools.add_css_class("section-title")
        inner.append(lbl_tools)

        tools_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.nav_conn_btn = None
        for icon, text, cb, is_conn in [
            ("document-send-symbolic", self.tr("push_file"), self._on_push_any_file, False),
            ("package-x-generic-symbolic", self.tr("install_apk"), self._on_install_apk, False),
            ("utilities-terminal-symbolic", self.tr("adb_terminal"), self._toggle_terminal, False),
            ("network-wireless-symbolic", self.tr("conn_mgmt"), lambda *_: self._switch_tab("connection"), True),
        ]:
            b = Gtk.Button()
            b.add_css_class("tool-nav-btn")
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            row.append(Gtk.Image.new_from_icon_name(icon))
            row.append(Gtk.Label(label=text, xalign=0))
            b.set_child(row)
            b.connect("clicked", cb)
            tools_box.append(b)
            if is_conn:
                self.nav_conn_btn = b
        inner.append(tools_box)

        return sidebar

    def _build_main_content(self) -> Gtk.Widget:
        scroll = Gtk.ScrolledWindow()
        scroll.set_hexpand(True)
        scroll.set_vexpand(True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        clamp = Adw.Clamp(maximum_size=900)
        clamp.set_margin_top(24)
        clamp.set_margin_bottom(24)
        clamp.set_margin_start(28)
        clamp.set_margin_end(28)
        scroll.set_child(clamp)

        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        clamp.set_child(col)

        # --- HERO HEADER (Device name + Primary Start Mirroring button) ---
        hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        hero_left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        hero_left.set_hexpand(True)
        hero_title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.hero_icon = Gtk.Image.new_from_icon_name("phone-symbolic")
        self.hero_icon.set_pixel_size(24)
        self.hero_title = Gtk.Label(label=self.tr("no_device"), xalign=0)
        self.hero_title.add_css_class("hero-title")
        hero_title_row.append(self.hero_icon)
        hero_title_row.append(self.hero_title)
        self.hero_sub = Gtk.Label(label=self.tr("no_device_sub"), xalign=0)
        self.hero_sub.add_css_class("hero-sub")
        hero_left.append(hero_title_row)
        hero_left.append(self.hero_sub)

        self.btn_start = Gtk.Button()
        self.btn_start.add_css_class("start-btn")
        self.btn_start.set_valign(Gtk.Align.CENTER)
        self._set_start_btn_content(False)
        self.btn_start.connect("clicked", self._on_toggle_scrcpy)

        hero.append(hero_left)
        hero.append(self.btn_start)
        col.append(hero)

        # --- UNDERLINE TAB BAR ---
        tab_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=22)
        self.tab_buttons: dict[str, Gtk.Button] = {}
        for tab_id, label in [
            ("basic", self.tr("tab_basic")),
            ("advanced", self.tr("tab_advanced")),
            ("device", self.tr("tab_device")),
            ("window", self.tr("tab_window")),
            ("connection", self.tr("tab_connection")),
        ]:
            tb = Gtk.Button(label=label)
            tb.add_css_class("tab-btn")
            tb.connect("clicked", lambda _b, tid=tab_id: self._switch_tab(tid))
            tab_bar.append(tb)
            self.tab_buttons[tab_id] = tb
        col.append(tab_bar)

        # --- TAB STACK ---
        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.NONE)
        self.stack.add_named(self._build_tab_basic(), "basic")
        self.stack.add_named(self._build_tab_advanced(), "advanced")
        self.stack.add_named(self._build_tab_device(), "device")
        self.stack.add_named(self._build_tab_window(), "window")
        self.stack.add_named(self._build_tab_connection(), "connection")
        col.append(self.stack)

        self._switch_tab("basic")
        return scroll

    def _set_start_btn_content(self, running: bool):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        box.append(Gtk.Image.new_from_icon_name("media-playback-stop-symbolic" if running else "media-playback-start-symbolic"))
        box.append(Gtk.Label(label=self.tr("stop_mirror") if running else self.tr("start_mirror")))
        self.btn_start.set_child(box)
        if running:
            self.btn_start.remove_css_class("start-btn")
            self.btn_start.add_css_class("stop-btn")
        else:
            self.btn_start.remove_css_class("stop-btn")
            self.btn_start.add_css_class("start-btn")

    def _switch_tab(self, tab_id: str):
        self.active_tab = tab_id
        self.stack.set_visible_child_name(tab_id)
        for tid, btn in self.tab_buttons.items():
            if tid == tab_id:
                btn.add_css_class("tab-btn-active")
            else:
                btn.remove_css_class("tab-btn-active")
        if self.nav_conn_btn:
            if tab_id == "connection":
                self.nav_conn_btn.add_css_class("tool-nav-btn-active")
            else:
                self.nav_conn_btn.remove_css_class("tool-nav-btn-active")

    # --------------------------------------------------------------- Tab 1: Basic
    def _build_tab_basic(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)

        # Presets section
        p_sec = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        p_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        p_lbl = Gtk.Label(label=self.tr("presets"), xalign=0)
        p_lbl.add_css_class("section-title")
        p_lbl.set_hexpand(True)
        btn_reset_preset = Gtk.Button(label=self.tr("reset_preset"))
        btn_reset_preset.add_css_class("flat")
        btn_reset_preset.connect("clicked", self._on_reset_preset)
        p_hdr.append(p_lbl)
        p_hdr.append(btn_reset_preset)
        p_sec.append(p_hdr)

        p_grid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        p_grid.set_homogeneous(True)
        self.preset_buttons: dict[str, Gtk.Button] = {}
        self.preset_desc_labels: dict[str, Gtk.Label] = {}
        for pid, icon, title, desc in [
            ("low_latency", "weather-storm-symbolic", self.tr("preset_low"), "1080p · 8M · 120FPS · H.264"),
            ("balanced", "preferences-system-symbolic", self.tr("preset_bal"), "1440p · 16M · 60FPS · H.264"),
            ("high_quality", "video-display-symbolic", self.tr("preset_hq"), "原始 · 32M · 120FPS · H.265"),
        ]:
            btn = Gtk.Button()
            btn.add_css_class("preset-card")
            vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            vb.set_halign(Gtk.Align.CENTER)
            vb.append(Gtk.Image.new_from_icon_name(icon))
            t = Gtk.Label(label=title)
            t.add_css_class("heading")
            d = Gtk.Label(label=desc)
            d.add_css_class("preset-desc")
            vb.append(t)
            vb.append(d)
            btn.set_child(vb)
            btn.connect("clicked", lambda _b, p=pid: self._apply_preset(p))
            p_grid.append(btn)
            self.preset_buttons[pid] = btn
            self.preset_desc_labels[pid] = d
        p_sec.append(p_grid)
        page.append(p_sec)

        # Video settings 2x2 grid
        v_sec = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        v_lbl = Gtk.Label(label=self.tr("video_settings"), xalign=0)
        v_lbl.add_css_class("section-title")
        v_sec.append(v_lbl)

        grid = Gtk.Grid(column_spacing=18, row_spacing=14)
        grid.set_column_homogeneous(True)

        self.dd_res = self._make_dropdown(self._opt_labels(RES_OPTIONS), int(self.cfg["max_size"]))
        self.dd_bitrate = self._make_dropdown(self._opt_labels(BITRATE_OPTIONS), int(self.cfg["bitrate"]))
        self.dd_fps = self._make_dropdown(self._opt_labels(FPS_OPTIONS), int(self.cfg["fps"]))
        self.dd_codec = self._make_dropdown(self._opt_labels(CODEC_OPTIONS), int(self.cfg["codec"]))
        self.dd_mode = self._make_dropdown(self._opt_labels(MODE_OPTIONS), int(self.cfg["mode"]))
        self.en_vd = self._make_entry(self.cfg["vd_spec"], "1920x1080/320")

        grid.attach(self._labeled(self.tr("max_res"), self.dd_res), 0, 0, 1, 1)
        grid.attach(self._labeled(self.tr("bitrate"), self.dd_bitrate), 1, 0, 1, 1)
        grid.attach(self._labeled(self.tr("max_fps"), self.dd_fps), 0, 1, 1, 1)
        grid.attach(self._labeled(self.tr("video_codec"), self.dd_codec), 1, 1, 1, 1)
        grid.attach(self._labeled(self.tr("session_mode"), self.dd_mode), 0, 2, 1, 1)
        self.vd_field = self._labeled(self.tr("vd_spec"), self.en_vd)
        grid.attach(self.vd_field, 1, 2, 1, 1)
        v_sec.append(grid)
        page.append(v_sec)

        # Audio & quick device behavior (clean borderless switch rows)
        a_sec = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        a_lbl = Gtk.Label(label=self.tr("audio_behavior"), xalign=0)
        a_lbl.add_css_class("section-title")
        a_lbl.set_margin_bottom(4)
        a_sec.append(a_lbl)

        self.sw_audio = self._make_switch_row(a_sec, self.tr("audio_fwd"), bool(self.cfg["audio_enabled"]))
        self.sw_stay_awake = self._make_switch_row(a_sec, self.tr("stay_awake"), bool(self.cfg["stay_awake"]))
        self.sw_turn_off = self._make_switch_row(a_sec, self.tr("turn_off"), bool(self.cfg["turn_screen_off"]))
        page.append(a_sec)

        self._highlight_preset(self.cfg.get("active_preset", "balanced"))
        self._update_vd_visibility()
        return page

    # ------------------------------------------------------------ Tab 2: Advanced
    def _build_tab_advanced(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        grid = Gtk.Grid(column_spacing=18, row_spacing=14)
        grid.set_column_homogeneous(True)

        self.dd_audio_codec = self._make_dropdown(self._opt_labels(AUDIO_CODEC_OPTIONS), int(self.cfg["audio_codec"]))
        self.en_vbuf = self._make_entry(self.cfg["video_buffer"], "50")
        self.en_abuf = self._make_entry(self.cfg["audio_buffer"], "50")
        self.en_vencoder = self._make_entry(self.cfg["video_encoder"], "auto")
        self.en_crop = self._make_entry(self.cfg["crop"], "1224:1440:0:0")
        self.en_record = self._make_entry(self.cfg["record_path"], "~/Videos/rec.mp4")

        grid.attach(self._labeled(self.tr("audio_codec"), self.dd_audio_codec), 0, 0, 1, 1)
        grid.attach(self._labeled(self.tr("video_encoder"), self.en_vencoder), 1, 0, 1, 1)
        grid.attach(self._labeled(self.tr("video_buffer"), self.en_vbuf), 0, 1, 1, 1)
        grid.attach(self._labeled(self.tr("audio_buffer"), self.en_abuf), 1, 1, 1, 1)
        grid.attach(self._labeled(self.tr("crop"), self.en_crop), 0, 2, 1, 1)
        grid.attach(self._labeled(self.tr("record_path"), self.en_record), 1, 2, 1, 1)
        page.append(grid)

        self.en_extra = self._make_entry(self.cfg["extra_args"], "scrcpy CLI args")
        page.append(self._labeled(self.tr("extra_args"), self.en_extra))
        return page

    # -------------------------------------------------------------- Tab 3: Device
    def _build_tab_device(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)

        sec1 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        l1 = Gtk.Label(label=self.tr("power_interact"), xalign=0)
        l1.add_css_class("section-title")
        sec1.append(l1)
        self.sw_power_off = self._make_switch_row(sec1, self.tr("power_off_close"), bool(self.cfg["power_off_on_close"]))
        self.sw_touches = self._make_switch_row(sec1, self.tr("show_touches"), bool(self.cfg["show_touches"]))
        page.append(sec1)

        grid = Gtk.Grid(column_spacing=18, row_spacing=14)
        grid.set_column_homogeneous(True)
        self.dd_kbd = self._make_dropdown(self._opt_labels(INPUT_MODE_OPTIONS), int(self.cfg["keyboard_mode"]))
        self.dd_mouse = self._make_dropdown(self._opt_labels(INPUT_MODE_OPTIONS), int(self.cfg["mouse_mode"]))
        grid.attach(self._labeled(self.tr("kbd_mode"), self.dd_kbd), 0, 0, 1, 1)
        grid.attach(self._labeled(self.tr("mouse_mode"), self.dd_mouse), 1, 0, 1, 1)
        page.append(grid)
        return page

    # -------------------------------------------------------------- Tab 4: Window
    def _build_tab_window(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)

        sec1 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        l1 = Gtk.Label(label=self.tr("win_appear"), xalign=0)
        l1.add_css_class("section-title")
        sec1.append(l1)
        self.sw_on_top = self._make_switch_row(sec1, self.tr("always_on_top"), bool(self.cfg["always_on_top"]))
        self.sw_borderless = self._make_switch_row(sec1, self.tr("borderless"), bool(self.cfg["borderless"]))
        self.sw_fullscreen = self._make_switch_row(sec1, self.tr("fullscreen"), bool(self.cfg["fullscreen"]))
        page.append(sec1)

        grid = Gtk.Grid(column_spacing=18, row_spacing=14)
        grid.set_column_homogeneous(True)
        self.en_win_w = self._make_entry(self.cfg["window_width_arg"], "auto")
        self.en_win_h = self._make_entry(self.cfg["window_height_arg"], "auto")
        grid.attach(self._labeled(self.tr("win_width"), self.en_win_w), 0, 0, 1, 1)
        grid.attach(self._labeled(self.tr("win_height"), self.en_win_h), 1, 0, 1, 1)
        page.append(grid)

        self.en_win_title = self._make_entry(self.cfg["window_title"], "")
        page.append(self._labeled(self.tr("win_title"), self.en_win_title))
        return page

    # ---------------------------------------------------------- Tab 5: Connection
    def _build_tab_connection(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)

        # Card 1: Auto mDNS & Manual IP
        c1 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        c1.add_css_class("card-panel")
        t1 = Gtk.Label(label=self.tr("wireless_adb"), xalign=0)
        t1.add_css_class("heading")
        c1.append(t1)

        row_auto = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        btn_mdns = Gtk.Button(label=self.tr("mdns_btn"))
        btn_mdns.add_css_class("start-btn")
        btn_mdns.connect("clicked", self._on_auto_connect)
        btn_qr = Gtk.Button(label=self.tr("qr_pair_btn"))
        btn_qr.add_css_class("add-device-btn")
        btn_qr.connect("clicked", self._on_qr_pair)
        row_auto.append(btn_mdns)
        row_auto.append(btn_qr)
        c1.append(row_auto)

        row_ip = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.en_ip = self._make_entry(self.cfg.get("last_ip", ""), "192.168.x.x:5555")
        self.en_ip.set_hexpand(True)
        self.en_ip.connect("activate", self._on_manual_connect)
        btn_ip = Gtk.Button(label=self.tr("manual_connect"))
        btn_ip.add_css_class("add-device-btn")
        btn_ip.connect("clicked", self._on_manual_connect)
        row_ip.append(self.en_ip)
        row_ip.append(btn_ip)
        c1.append(self._labeled(self.tr("manual_ip_lbl"), row_ip))
        page.append(c1)

        # Card 2: Maintenance (5555, Pairing, Restart ADB)
        c2 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        c2.add_css_class("card-panel")
        t2 = Gtk.Label(label=self.tr("conn_maint"), xalign=0)
        t2.add_css_class("heading")
        c2.append(t2)

        pair_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.en_pair_ip = self._make_entry("", "IP:Port")
        self.en_pair_ip.set_hexpand(True)
        self.en_pair_code = self._make_entry("", "6-digit code")
        self.en_pair_code.set_size_request(130, -1)
        btn_pair = Gtk.Button(label=self.tr("pair_btn"))
        btn_pair.add_css_class("add-device-btn")
        btn_pair.connect("clicked", self._on_adb_pair)
        pair_row.append(self.en_pair_ip)
        pair_row.append(self.en_pair_code)
        pair_row.append(btn_pair)
        c2.append(self._labeled(self.tr("pair_lbl"), pair_row))

        maint_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        btn_5555 = Gtk.Button(label=self.tr("enable_5555"))
        btn_5555.add_css_class("add-device-btn")
        btn_5555.connect("clicked", self._on_enable_tcpip)
        btn_upd_adb = Gtk.Button(label=self.tr("update_adb"))
        btn_upd_adb.add_css_class("add-device-btn")
        btn_upd_adb.connect("clicked", self._on_update_adb)
        btn_restart = Gtk.Button(label=self.tr("restart_adb"))
        btn_restart.add_css_class("destructive-action")
        btn_restart.connect("clicked", self._on_restart_adb)
        maint_row.append(btn_5555)
        maint_row.append(btn_upd_adb)
        maint_row.append(btn_restart)
        c2.append(maint_row)
        page.append(c2)

        return page

    # ------------------------------------------------- Bottom Terminal & Status
    def _build_terminal_drawer(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.add_css_class("term-drawer")
        box.set_size_request(-1, 190)

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        hdr.set_margin_top(6)
        hdr.set_margin_start(12)
        hdr.set_margin_end(12)
        t_lbl = Gtk.Label(label="終端輸出與 ADB 指令", xalign=0)
        t_lbl.add_css_class("section-title")
        t_lbl.set_hexpand(True)

        btn_copy_cmd = Gtk.Button(label="複製 scrcpy 指令")
        btn_copy_cmd.add_css_class("flat")
        btn_copy_cmd.connect("clicked", self._on_copy_cmd)
        btn_copy_log = Gtk.Button(label="複製全部 Log")
        btn_copy_log.add_css_class("flat")
        btn_copy_log.connect("clicked", self._on_copy_logs)
        btn_clear = Gtk.Button(label="清除")
        btn_clear.add_css_class("flat")
        btn_clear.connect("clicked", lambda *_: self.log_buf.set_text(""))
        btn_close = Gtk.Button(icon_name="pan-down-symbolic")
        btn_close.add_css_class("flat")
        btn_close.set_tooltip_text("收合終端機")
        btn_close.connect("clicked", self._toggle_terminal)

        for w in (t_lbl, btn_copy_cmd, btn_copy_log, btn_clear, btn_close):
            hdr.append(w)
        box.append(hdr)

        self.log_scroll = Gtk.ScrolledWindow()
        self.log_scroll.set_vexpand(True)
        self.log_scroll.set_hexpand(True)
        self.log_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.log_scroll.set_margin_start(12)
        self.log_scroll.set_margin_end(12)

        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_cursor_visible(True)
        self.log_view.set_monospace(True)
        self.log_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.log_view.set_left_margin(8)
        self.log_view.set_right_margin(8)
        self.log_view.set_top_margin(6)
        self.log_view.set_bottom_margin(6)
        self.log_view.add_css_class("mono-log")
        self.log_buf = self.log_view.get_buffer()
        self.log_scroll.set_child(self.log_view)
        box.append(self.log_scroll)

        self.term_entry = Gtk.Entry()
        self.term_entry.set_placeholder_text("輸入 adb 指令（例如 devices / shell wm size），按 Enter 執行")
        self.term_entry.add_css_class("breeze-entry")
        self.term_entry.set_margin_start(12)
        self.term_entry.set_margin_end(12)
        self.term_entry.set_margin_bottom(8)
        self.term_entry.connect("activate", self._on_run_adb_cmd)
        box.append(self.term_entry)

        return box

    def _build_status_bar(self) -> Gtk.Widget:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        bar.add_css_class("status-bar")

        self.term_toggle_btn = Gtk.Button()
        self.term_toggle_btn.add_css_class("flat")
        self._update_term_toggle_label()
        self.term_toggle_btn.connect("clicked", self._toggle_terminal)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)

        self.status_label = Gtk.Label(label="● ADB 就緒", xalign=1)
        self.status_label.add_css_class("device-status-ok")

        bar.append(self.term_toggle_btn)
        bar.append(spacer)
        bar.append(self.status_label)
        return bar

    def _update_term_toggle_label(self):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.append(Gtk.Image.new_from_icon_name("utilities-terminal-symbolic"))
        box.append(Gtk.Label(label="終端輸出"))
        box.append(Gtk.Image.new_from_icon_name("pan-down-symbolic" if self.terminal_open else "pan-up-symbolic"))
        self.term_toggle_btn.set_child(box)

    def _toggle_terminal(self, *_):
        self.terminal_open = not self.terminal_open
        self.term_drawer.set_visible(self.terminal_open)
        self._update_term_toggle_label()
        if self.terminal_open:
            h = self.get_height()
            if h > 300:
                self.vpaned.set_position(max(260, h - 240))

    # --------------------------------------------------------------- UI helpers
    def _labeled(self, title: str, widget: Gtk.Widget) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        lbl = Gtk.Label(label=title, xalign=0)
        lbl.add_css_class("field-label")
        box.append(lbl)
        box.append(widget)
        return box

    def _make_dropdown(self, labels: list[str], selected: int) -> Gtk.DropDown:
        dd = Gtk.DropDown.new_from_strings(labels)
        dd.add_css_class("breeze-dropdown")
        dd.set_selected(max(0, min(len(labels) - 1, selected)))
        dd.connect("notify::selected", self._on_setting_changed)
        return dd

    def _make_entry(self, text: str, placeholder: str) -> Gtk.Entry:
        en = Gtk.Entry()
        en.add_css_class("breeze-entry")
        en.set_text(str(text or ""))
        en.set_placeholder_text(placeholder)
        en.connect("changed", self._on_setting_changed)
        return en

    def _make_switch_row(self, parent: Gtk.Box, title: str, active: bool) -> Gtk.Switch:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        row.add_css_class("switch-row")
        lbl = Gtk.Label(label=title, xalign=0)
        lbl.set_hexpand(True)
        sw = Gtk.Switch()
        sw.set_active(active)
        sw.set_valign(Gtk.Align.CENTER)
        sw.connect("notify::active", self._on_setting_changed)
        row.append(lbl)
        row.append(sw)
        parent.append(row)
        return sw

    # ---------------------------------------------------------- per-device profiles
    def _is_onyx(self, key: str) -> bool:
        caps = self.device_caps.get(key, {})
        return "onyx" in caps.get("manufacturer", "").lower() or "notex" in key.lower() or "boox" in key.lower()

    def _builtin_presets_for(self, key: str) -> dict:
        presets = json.loads(json.dumps(BUILTIN_PRESETS))
        # 文石 (ONYX / NoteX) 適合 H.264 + 30 FPS + 4M (避免高頻寬與 --stay-awake 觸發 USB 斷線)
        if self._is_onyx(key):
            for p in presets.values():
                p["codec"] = 0
                p["fps"] = 1      # 30 FPS
                p["bitrate"] = 0  # 4 Mbps
        return presets

    def _get_profile(self, key: str) -> dict:
        profiles = self.cfg.setdefault("device_profiles", {})
        device_presets = self._builtin_presets_for(key)
        if key not in profiles or not isinstance(profiles[key], dict):
            prof = make_default_profile()
            prof["custom_presets"] = device_presets
            caps = self.device_caps.get(key, {})
            # Android 11 以下不支援 scrcpy 音訊轉發；文石 (ONYX) 停用 --stay-awake 避免重置 USB
            if caps.get("sdk", 99) < 31:
                prof["audio_enabled"] = False
            if self._is_onyx(key):
                prof["audio_enabled"] = False
                prof["stay_awake"] = False
                prof["video_encoder"] = ""
                prof["codec"] = 0
                prof["fps"] = 1
                prof["bitrate"] = 0
            profiles[key] = prof
        else:
            # 補齊任何缺漏的新欄位
            base = make_default_profile()
            base.update(profiles[key])
            if not isinstance(base.get("custom_presets"), dict):
                base["custom_presets"] = device_presets
            else:
                for pid, pdef in device_presets.items():
                    base["custom_presets"].setdefault(pid, dict(pdef))
            caps = self.device_caps.get(key, {})
            if caps.get("sdk", 99) < 31:
                base["audio_enabled"] = False
            if self._is_onyx(key):
                base["audio_enabled"] = False
                base["stay_awake"] = False
            profiles[key] = base
        return profiles[key]

    def _format_preset_desc(self, p: dict) -> str:
        res_labels = self._opt_labels(RES_OPTIONS)
        fps_labels = self._opt_labels(FPS_OPTIONS)
        res_lbl = res_labels[min(len(res_labels) - 1, max(0, int(p.get("max_size", 0))))].replace(" 上限", "").replace("解析度", "").replace("Max ", "")
        br_lbl = BITRATE_OPTIONS[min(len(BITRATE_OPTIONS) - 1, max(0, int(p.get("bitrate", 0))))][1]
        fps_lbl = fps_labels[min(len(fps_labels) - 1, max(0, int(p.get("fps", 0))))].replace(" ", "")
        cod_lbl = CODEC_OPTIONS[min(len(CODEC_OPTIONS) - 1, max(0, int(p.get("codec", 0))))][0].split()[0]
        return f"{res_lbl} · {br_lbl} · {fps_lbl} · {cod_lbl}"

    def _refresh_preset_labels(self, profile: dict):
        presets = profile.get("custom_presets", BUILTIN_PRESETS)
        for pid, lbl in self.preset_desc_labels.items():
            p = presets.get(pid, BUILTIN_PRESETS[pid])
            lbl.set_label(self._format_preset_desc(p))

    def _load_device_profile(self, key: str):
        self.current_profile_key = key
        prof = self._get_profile(key)
        self._suppress_change = True
        try:
            self.dd_mode.set_selected(int(prof["mode"]))
            self.en_vd.set_text(str(prof["vd_spec"]))
            self.dd_res.set_selected(int(prof["max_size"]))
            self.dd_bitrate.set_selected(int(prof["bitrate"]))
            self.dd_fps.set_selected(int(prof["fps"]))
            self.dd_codec.set_selected(int(prof["codec"]))
            self.sw_audio.set_active(bool(prof["audio_enabled"]))
            self.dd_audio_codec.set_selected(int(prof["audio_codec"]))
            self.en_vbuf.set_text(str(prof["video_buffer"]))
            self.en_abuf.set_text(str(prof["audio_buffer"]))
            self.en_vencoder.set_text(str(prof["video_encoder"]))
            self.en_crop.set_text(str(prof["crop"]))
            self.en_record.set_text(str(prof["record_path"]))
            self.en_extra.set_text(str(prof["extra_args"]))
            self.sw_stay_awake.set_active(bool(prof["stay_awake"]))
            self.sw_turn_off.set_active(bool(prof["turn_screen_off"]))
            self.sw_power_off.set_active(bool(prof["power_off_on_close"]))
            self.sw_touches.set_active(bool(prof["show_touches"]))
            self.dd_kbd.set_selected(int(prof["keyboard_mode"]))
            self.dd_mouse.set_selected(int(prof["mouse_mode"]))
            self.sw_on_top.set_active(bool(prof["always_on_top"]))
            self.sw_borderless.set_active(bool(prof["borderless"]))
            self.sw_fullscreen.set_active(bool(prof["fullscreen"]))
            self.en_win_w.set_text(str(prof["window_width_arg"]))
            self.en_win_h.set_text(str(prof["window_height_arg"]))
            self.en_win_title.set_text(str(prof["window_title"]))
        finally:
            self._suppress_change = False
        self._refresh_preset_labels(prof)
        self._highlight_preset(prof.get("active_preset", "balanced"))
        self._update_vd_visibility()

    # ------------------------------------------------------------------ presets
    def _highlight_preset(self, pid: str | None):
        for k, btn in self.preset_buttons.items():
            if k == pid:
                btn.remove_css_class("preset-card")
                btn.add_css_class("preset-card-active")
            else:
                btn.remove_css_class("preset-card-active")
                btn.add_css_class("preset-card")

    def _apply_preset(self, pid: str):
        prof = self._get_profile(self.current_profile_key)
        presets = prof.get("custom_presets", BUILTIN_PRESETS)
        p = presets.get(pid, BUILTIN_PRESETS[pid])
        self._suppress_change = True
        try:
            self.dd_res.set_selected(int(p["max_size"]))
            self.dd_bitrate.set_selected(int(p["bitrate"]))
            self.dd_fps.set_selected(int(p["fps"]))
            self.dd_codec.set_selected(int(p["codec"]))
        finally:
            self._suppress_change = False
        prof["active_preset"] = pid
        self._highlight_preset(pid)
        self._save_current_config()
        dev_name = "" if self.current_profile_key == "_default" else f"（{self.current_profile_key}）"
        self._set_status(f"已套用設定檔{dev_name}")

    def _on_reset_preset(self, *_):
        prof = self._get_profile(self.current_profile_key)
        pid = prof.get("active_preset") or "balanced"
        device_presets = self._builtin_presets_for(self.current_profile_key)
        presets = dict(prof.get("custom_presets", device_presets))
        presets[pid] = dict(device_presets[pid])
        prof["custom_presets"] = presets

        caps = self.device_caps.get(self.current_profile_key, {})
        self._suppress_change = True
        try:
            if caps.get("sdk", 99) < 31 or self._is_onyx(self.current_profile_key):
                self.sw_audio.set_active(False)
                prof["audio_enabled"] = False
            if self._is_onyx(self.current_profile_key):
                self.sw_stay_awake.set_active(False)
                prof["stay_awake"] = False
                self.en_vencoder.set_text("")
                prof["video_encoder"] = ""
        finally:
            self._suppress_change = False

        self._apply_preset(pid)
        self._refresh_preset_labels(prof)

    def _update_vd_visibility(self):
        self.vd_field.set_visible(self.dd_mode.get_selected() == 1)

    def _on_setting_changed(self, *_):
        if self._suppress_change:
            return
        self._update_vd_visibility()
        # 即時同步目前設定檔的畫質 / 碼率 / FPS / 編碼與卡片底下文字
        prof = self._get_profile(self.current_profile_key)
        pid = prof.get("active_preset") or "balanced"
        presets = dict(prof.get("custom_presets", BUILTIN_PRESETS))
        presets[pid] = {
            "max_size": self.dd_res.get_selected(),
            "bitrate": self.dd_bitrate.get_selected(),
            "fps": self.dd_fps.get_selected(),
            "codec": self.dd_codec.get_selected(),
        }
        prof["custom_presets"] = presets
        self._refresh_preset_labels(prof)
        self._save_current_config()

    def _save_current_config(self):
        w, h = self.get_default_size()
        self.cfg["window_width"] = w
        self.cfg["window_height"] = h
        self.cfg["last_ip"] = self.en_ip.get_text().strip()
        prof = self._get_profile(self.current_profile_key)
        prof.update({
            "mode": self.dd_mode.get_selected(),
            "vd_spec": self.en_vd.get_text().strip(),
            "max_size": self.dd_res.get_selected(),
            "bitrate": self.dd_bitrate.get_selected(),
            "fps": self.dd_fps.get_selected(),
            "codec": self.dd_codec.get_selected(),
            "audio_enabled": self.sw_audio.get_active(),
            "audio_codec": self.dd_audio_codec.get_selected(),
            "video_buffer": self.en_vbuf.get_text().strip(),
            "audio_buffer": self.en_abuf.get_text().strip(),
            "video_encoder": self.en_vencoder.get_text().strip(),
            "crop": self.en_crop.get_text().strip(),
            "record_path": self.en_record.get_text().strip(),
            "extra_args": self.en_extra.get_text().strip(),
            "stay_awake": self.sw_stay_awake.get_active(),
            "turn_screen_off": self.sw_turn_off.get_active(),
            "power_off_on_close": self.sw_power_off.get_active(),
            "show_touches": self.sw_touches.get_active(),
            "keyboard_mode": self.dd_kbd.get_selected(),
            "mouse_mode": self.dd_mouse.get_selected(),
            "always_on_top": self.sw_on_top.get_active(),
            "borderless": self.sw_borderless.get_active(),
            "fullscreen": self.sw_fullscreen.get_active(),
            "window_width_arg": self.en_win_w.get_text().strip(),
            "window_height_arg": self.en_win_h.get_text().strip(),
            "window_title": self.en_win_title.get_text().strip(),
        })
        save_config(self.cfg)

    # ------------------------------------------------------------ scrcpy command
    def _build_scrcpy_cmd(self) -> list[str]:
        cmd = [self.scrcpy_bin]
        if self.selected_serial:
            cmd += ["-s", self.selected_serial]

        mode = self._opt_val(MODE_OPTIONS, self.dd_mode.get_selected())
        if mode == "vd":
            spec = self.en_vd.get_text().strip()
            cmd.append(f"--new-display={spec}" if spec else "--new-display")
        elif mode == "camera":
            cmd.append("--video-source=camera")

        res_val = self._opt_val(RES_OPTIONS, self.dd_res.get_selected())
        if res_val:
            cmd += ["-m", res_val]
        br_val = self._opt_val(BITRATE_OPTIONS, self.dd_bitrate.get_selected())
        if br_val:
            cmd += ["-b", br_val]
        fps_val = self._opt_val(FPS_OPTIONS, self.dd_fps.get_selected())
        if fps_val:
            cmd += ["--max-fps", fps_val]
        codec_val = self._opt_val(CODEC_OPTIONS, self.dd_codec.get_selected())
        if codec_val:
            cmd += [f"--video-codec={codec_val}"]

        caps = self.device_caps.get(self.current_profile_key, {})
        is_onyx = self._is_onyx(self.current_profile_key)
        audio_ok = self.sw_audio.get_active() and caps.get("sdk", 99) >= 31 and not is_onyx
        if not audio_ok:
            cmd.append("--no-audio")
        else:
            ac = self._opt_val(AUDIO_CODEC_OPTIONS, self.dd_audio_codec.get_selected())
            if ac:
                cmd += [f"--audio-codec={ac}"]

        if self.en_vbuf.get_text().strip():
            cmd += [f"--video-buffer={self.en_vbuf.get_text().strip()}"]
        if self.en_abuf.get_text().strip():
            cmd += [f"--audio-buffer={self.en_abuf.get_text().strip()}"]
        vencoder = self.en_vencoder.get_text().strip()
        if vencoder:
            cmd += [f"--video-encoder={vencoder}"]
        if self.en_crop.get_text().strip():
            cmd += [f"--crop={self.en_crop.get_text().strip()}"]
        if self.en_record.get_text().strip():
            cmd += [f"--record={self.en_record.get_text().strip()}"]

        if self.sw_stay_awake.get_active() and not is_onyx:
            cmd.append("--stay-awake")
        if self.sw_turn_off.get_active():
            cmd.append("--turn-screen-off")
        if self.sw_power_off.get_active():
            cmd.append("--power-off-on-close")
        if self.sw_touches.get_active():
            cmd.append("--show-touches")

        kbd = self._opt_val(INPUT_MODE_OPTIONS, self.dd_kbd.get_selected())
        if kbd:
            cmd += [f"--keyboard={kbd}"]
        mouse = self._opt_val(INPUT_MODE_OPTIONS, self.dd_mouse.get_selected())
        if mouse:
            cmd += [f"--mouse={mouse}"]

        if self.sw_on_top.get_active():
            cmd.append("--always-on-top")
        if self.sw_borderless.get_active():
            cmd.append("--window-borderless")
        if self.sw_fullscreen.get_active():
            cmd.append("--fullscreen")
        if self.en_win_w.get_text().strip():
            cmd += [f"--window-width={self.en_win_w.get_text().strip()}"]
        if self.en_win_h.get_text().strip():
            cmd += [f"--window-height={self.en_win_h.get_text().strip()}"]
        if self.en_win_title.get_text().strip():
            cmd += [f"--window-title={self.en_win_title.get_text().strip()}"]

        extra = self.en_extra.get_text().strip()
        if extra:
            try:
                cmd += shlex.split(extra)
            except ValueError:
                cmd += extra.split()
        return cmd

    # --------------------------------------------------------- device discovery
    def _periodic_refresh(self):
        self._refresh_devices_async(silent=True)
        return True

    def _get_device_info(self, serial: str, fallback_model: str) -> tuple[str, bool]:
        """單次 adb shell 查詢並快取裝置名稱與是否為平板 (依 ro.build.characteristics 與最小寬度 >= 600dp 判斷)"""
        if serial in self.device_info_cache:
            return self.device_info_cache[serial]
        name = ""
        is_tablet = False
        try:
            out = subprocess.check_output(
                [
                    self.adb_bin, "-s", serial, "shell",
                    "getprop ro.product.marketname; echo ---; "
                    "getprop ro.product.vendor.marketname; echo ---; "
                    "getprop persist.sys.device_name; echo ---; "
                    "settings get global device_name; echo ---; "
                    "getprop ro.product.manufacturer; echo ---; "
                    "getprop ro.build.characteristics; echo ---; "
                    "wm size; echo ---; "
                    "wm density; echo ---; "
                    "getprop ro.build.version.sdk",
                ],
                text=True,
                timeout=4,
            )
            parts = [p.strip() for p in out.split("---")]
            for cand in parts[:4]:
                if cand and cand.lower() != "null":
                    name = cand
                    break
            if not name and len(parts) >= 5 and parts[4]:
                name = f"{parts[4]} {fallback_model}".strip()
            mfg = parts[4] if len(parts) >= 5 else ""
            sdk = int(parts[8]) if len(parts) >= 9 and parts[8].isdigit() else 99

            # 1. Android 系統屬性明確標示 tablet
            chars = parts[5].lower() if len(parts) >= 6 else ""
            if "tablet" in chars:
                is_tablet = True

            # 2. 依實體最小寬度 sw >= 600dp 判斷 (Android 官方平板標準，精準區分大螢幕手機與平板/電紙書)
            if not is_tablet and len(parts) >= 8:
                import re
                m_sz = re.search(r"(\d+)x(\d+)", parts[6])
                m_dn = re.search(r"(\d+)", parts[7])
                if m_sz and m_dn:
                    w, h = int(m_sz.group(1)), int(m_sz.group(2))
                    dpi = int(m_dn.group(1))
                    if dpi > 0:
                        sw_dp = min(w, h) * 160.0 / dpi
                        if sw_dp >= 600.0:
                            is_tablet = True
        except Exception:
            pass

        final = name or fallback_model or serial
        if not is_tablet:
            low = f"{final} {fallback_model}".lower()
            if any(k in low for k in ("pad", "tab", "tablet", "notex", "note x", "boox")):
                is_tablet = True

        self.device_info_cache[serial] = (final, is_tablet)
        self.device_caps[final] = {"sdk": locals().get("sdk", 99), "manufacturer": locals().get("mfg", "")}
        return final, is_tablet

    def _get_mdns_addr_map(self) -> dict[str, str]:
        """將 mDNS serial (adb-xxx._adb-tls-connect._tcp) 對應到實際 IP:Port 方便顯示"""
        mapping: dict[str, str] = {}
        try:
            out = subprocess.check_output([self.adb_bin, "mdns", "services"], text=True, timeout=3)
            for line in out.splitlines()[1:]:
                parts = line.split()
                if len(parts) >= 3:
                    name, svc, addr = parts[0], parts[1], parts[-1]
                    mapping[f"{name}.{svc}"] = addr
                    mapping[name] = addr
        except Exception:
            pass
        return mapping

    def _refresh_devices_async(self, silent: bool = False):
        def worker():
            found: list[tuple[str, str, str, str, bool]] = []
            try:
                out = subprocess.check_output([self.adb_bin, "devices", "-l"], text=True, timeout=5)
                mdns_map = self._get_mdns_addr_map()
                for line in out.splitlines()[1:]:
                    parts = line.split()
                    if len(parts) >= 2 and parts[1] == "device":
                        serial = parts[0]
                        model = ""
                        for p in parts[2:]:
                            if p.startswith("model:"):
                                model = p.split(":", 1)[1].replace("_", " ")
                                break
                        friendly, is_tablet = self._get_device_info(serial, model)
                        display_addr = mdns_map.get(serial) or mdns_map.get(serial.split(".")[0]) or serial
                        found.append((serial, friendly, model, display_addr, is_tablet))
            except Exception as e:
                if not silent:
                    self._log(f"ADB 讀取失敗：{e}")
            if found != self.devices or not silent:
                self.devices = found
                GLib.idle_add(self._render_devices)
        threading.Thread(target=worker, daemon=True).start()

    def _is_device_running(self, serial: str | None) -> bool:
        if not serial:
            return False
        proc = self.scrcpy_procs.get(serial)
        if proc and proc.poll() is None:
            return True
        if serial in self.scrcpy_procs:
            self.scrcpy_procs.pop(serial, None)
        return False

    def _running_count(self) -> int:
        dead = [s for s, p in self.scrcpy_procs.items() if p.poll() is not None]
        for s in dead:
            self.scrcpy_procs.pop(s, None)
        return len(self.scrcpy_procs)

    def _render_devices(self):
        while (child := self.device_cards_box.get_first_child()) is not None:
            self.device_cards_box.remove(child)

        if not self.devices:
            empty = Gtk.Label(label=self.tr("no_device_card"), xalign=0)
            empty.add_css_class("device-sub")
            self.device_cards_box.append(empty)
            self.selected_serial = None
            self.hero_icon.set_from_icon_name("phone-symbolic")
            self.hero_title.set_label(self.tr("no_device"))
            self.hero_sub.set_label(self.tr("no_device_sub"))
            self._set_start_btn_content(False)
            return False

        serials = [d[0] for d in self.devices]
        if self.selected_serial not in serials:
            self.selected_serial = serials[0]

        for serial, friendly, model, display_addr, is_tablet in self.devices:
            is_sel = serial == self.selected_serial
            is_run = self._is_device_running(serial)
            icon_name = "tablet-symbolic" if is_tablet else "phone-symbolic"
            card = Gtk.Button()
            card.add_css_class("device-card-active" if is_sel else "device-card")
            hb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            dev_img = Gtk.Image.new_from_icon_name(icon_name)
            dev_img.set_pixel_size(20)
            hb.append(dev_img)

            vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            vb.set_hexpand(True)
            t = Gtk.Label(label=friendly, xalign=0)
            t.set_ellipsize(Pango.EllipsizeMode.END)
            t.add_css_class("heading")
            st_txt = f"{self.tr('connected')} · 鏡像中" if is_run else self.tr("connected")
            st = Gtk.Label(label=st_txt, xalign=0)
            st.add_css_class("device-status-ok")
            sub_txt = f"{display_addr} (mDNS)" if "_adb-tls-connect" in serial and display_addr != serial else display_addr
            sub = Gtk.Label(label=sub_txt, xalign=0)
            sub.set_ellipsize(Pango.EllipsizeMode.END)
            sub.add_css_class("device-sub")
            vb.append(t)
            vb.append(st)
            vb.append(sub)
            hb.append(vb)
            card.set_child(hb)
            card.connect("clicked", lambda _b, s=serial: self._select_device(s))
            self.device_cards_box.append(card)

            if is_sel:
                self.hero_icon.set_from_icon_name(icon_name)
                self.hero_title.set_label(friendly)
                if "_adb-tls-connect" in serial:
                    conn_kind = self.tr("conn_mdns")
                elif ":" in serial:
                    conn_kind = self.tr("conn_wifi")
                else:
                    conn_kind = self.tr("conn_usb")
                self.hero_sub.set_label(f"{conn_kind} · {display_addr}")
                self._sync_connection_ip(serial, display_addr)
                if self.current_profile_key != friendly:
                    self._load_device_profile(friendly)
                self._set_start_btn_content(is_run)
        return False

    def _sync_connection_ip(self, serial: str, display_addr: str):
        if not hasattr(self, "en_ip"):
            return
        # 若該裝置有解析出的 IP:Port，自動帶入連線管理欄位；否則帶入該裝置上次紀錄的 IP
        target_ip = ""
        if ":" in display_addr and "." in display_addr:
            target_ip = display_addr
        else:
            target_ip = self.cfg.get("device_ips", {}).get(serial, "")
        if target_ip and self.en_ip.get_text().strip() != target_ip:
            self._suppress_change = True
            try:
                self.en_ip.set_text(target_ip)
            finally:
                self._suppress_change = False

    def _select_device(self, serial: str):
        if serial == self.selected_serial:
            return
        # 切換裝置前先儲存原裝置的獨立設定檔
        if self.selected_serial:
            self._save_current_config()
        self.selected_serial = serial
        self._render_devices()

    # ------------------------------------------------------------------ actions
    def _log(self, text: str):
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] {text}\n"
        def _append():
            vadj = self.log_scroll.get_vadjustment()
            at_bottom = (vadj.get_value() + vadj.get_page_size()) >= (vadj.get_upper() - 24)
            end = self.log_buf.get_end_iter()
            self.log_buf.insert(end, line)
            if at_bottom:
                end = self.log_buf.get_end_iter()
                self.log_view.scroll_to_iter(end, 0.0, False, 0.0, 1.0)
            return False
        GLib.idle_add(_append)

    def _set_status(self, text: str):
        GLib.idle_add(self.status_label.set_label, f"● {text}")

    def _on_copy_cmd(self, *_):
        cmd_str = " ".join(shlex.quote(x) for x in self._build_scrcpy_cmd())
        Gdk.Display.get_default().get_clipboard().set(cmd_str)
        self._set_status("已複製 scrcpy 指令")

    def _on_copy_logs(self, *_):
        s, e = self.log_buf.get_bounds()
        Gdk.Display.get_default().get_clipboard().set(self.log_buf.get_text(s, e, True))
        self._set_status("已複製終端輸出")

    def _on_run_adb_cmd(self, entry):
        raw = entry.get_text().strip()
        if not raw:
            return
        entry.set_text("")
        try:
            parts = shlex.split(raw)
        except ValueError:
            parts = raw.split()
        if parts and parts[0] == "adb":
            parts = parts[1:]
        cmd = [self.adb_bin]
        if self.selected_serial and parts and parts[0] not in ("devices", "connect", "disconnect", "pair", "mdns", "kill-server", "start-server"):
            cmd += ["-s", self.selected_serial]
        cmd += parts
        self._log("$ " + " ".join(shlex.quote(x) for x in cmd))
        def worker():
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
                out = (r.stdout + r.stderr).strip()
                if out:
                    for ln in out.splitlines():
                        self._log(ln)
            except Exception as e:
                self._log(f"執行錯誤：{e}")
        threading.Thread(target=worker, daemon=True).start()

    def _on_auto_connect(self, *_):
        self._set_status("正在透過 mDNS 自動連線...")
        def worker():
            try:
                r = subprocess.run([self.adb_auto_bin], capture_output=True, text=True, timeout=12)
                msg = (r.stdout + r.stderr).strip()
                self._log(msg or "adb-auto 完成")
                self._set_status(msg.splitlines()[-1] if msg else "ADB 就緒")
            except Exception as e:
                self._log(f"自動連線失敗：{e}")
                self._set_status("自動連線失敗")
            self._refresh_devices_async(silent=False)
        threading.Thread(target=worker, daemon=True).start()

    def _on_manual_connect(self, *_):
        ip = self.en_ip.get_text().strip()
        if not ip:
            return
        if self.selected_serial:
            dev_ips = dict(self.cfg.get("device_ips", {}))
            dev_ips[self.selected_serial] = ip
            self.cfg["device_ips"] = dev_ips
        self._save_current_config()
        self._set_status(f"正在連線 {ip}...")
        def worker():
            try:
                r = subprocess.run([self.adb_bin, "connect", ip], capture_output=True, text=True, timeout=10)
                msg = (r.stdout + r.stderr).strip()
                self._log(msg)
                self._set_status(msg.splitlines()[-1] if msg else "ADB 就緒")
            except Exception as e:
                self._log(f"連線失敗：{e}")
            self._refresh_devices_async(silent=False)
        threading.Thread(target=worker, daemon=True).start()

    def _on_adb_pair(self, *_):
        ip = self.en_pair_ip.get_text().strip()
        code = self.en_pair_code.get_text().strip()
        if not ip or not code:
            return
        self._set_status(f"正在配對 {ip}...")
        def worker():
            try:
                r = subprocess.run([self.adb_bin, "pair", ip, code], capture_output=True, text=True, timeout=15)
                msg = (r.stdout + r.stderr).strip()
                self._log(msg)
                self._set_status(msg.splitlines()[-1] if msg else "配對完成")
            except Exception as e:
                self._log(f"配對失敗：{e}")
            self._refresh_devices_async(silent=False)
        threading.Thread(target=worker, daemon=True).start()

    def _get_adb_version(self) -> tuple[tuple[int, ...] | None, str]:
        """解析 adb --version 回傳 ((major, minor, patch), version_str)"""
        try:
            r = subprocess.run([self.adb_bin, "--version"], capture_output=True, text=True, timeout=3)
            m = re.search(r"Version\s+(\d+\.\d+\.\d+)", r.stdout)
            if m:
                ver_str = m.group(1)
                return tuple(int(x) for x in ver_str.split(".")), ver_str
        except Exception:
            pass
        return None, ""

    def _discover_pairing_service(self, service_name: str) -> str | None:
        """透過 adb mdns services 與 avahi-browse 搜尋 _adb-tls-pairing._tcp（相容 Android (N) 後綴）"""
        try:
            r = subprocess.run([self.adb_bin, "mdns", "services"], capture_output=True, text=True, timeout=4)
            for line in r.stdout.splitlines()[1:]:
                if line.strip().startswith(service_name):
                    m = re.search(r"_adb-tls-pairing\._tcp\.?\s+(\S+:\d+)", line)
                    if m:
                        return m.group(1)
        except Exception:
            pass

        if shutil.which("avahi-browse"):
            try:
                r = subprocess.run(
                    ["avahi-browse", "-p", "-t", "-r", "_adb-tls-pairing._tcp"],
                    capture_output=True,
                    text=True,
                    timeout=4,
                )
                fallback_addr = None
                for line in r.stdout.splitlines():
                    cols = line.split(";")
                    if len(cols) >= 9 and cols[0] == "=" and cols[3].startswith(service_name):
                        if cols[7] and cols[8]:
                            if "." in cols[7]:
                                return f"{cols[7]}:{cols[8]}"
                            fallback_addr = f"[{cols[7]}]:{cols[8]}"
                if fallback_addr:
                    return fallback_addr
            except Exception:
                pass
        return None

    def _on_qr_pair(self, *_):
        """開啟 Android 11+ 無線偵錯 QR Code 配對視窗並於背景自動完成 adb pair 與連線"""
        dlg = Gtk.Window(transient_for=self, modal=True, title=self.tr("qr_pair_title"))
        dlg.set_default_size(400, 480)
        dlg.set_resizable(False)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_margin_top(20)
        box.set_margin_bottom(20)
        box.set_margin_start(22)
        box.set_margin_end(22)
        dlg.set_child(box)

        hint = Gtk.Label(label=self.tr("qr_pair_hint"), xalign=0.5)
        hint.set_justify(Gtk.Justification.CENTER)
        hint.set_wrap(True)
        hint.add_css_class("device-sub")
        box.append(hint)

        ver_tuple, ver_str = self._get_adb_version()
        if ver_tuple is not None and ver_tuple < (35, 0, 0):
            warn_txt = (
                f"⚠️ 目前 ADB 版本為 {ver_str}，建議升級至 35.0.0 以上（Android Platform-Tools 或 scrcpy 內附 adb），否則 QR 無線配對可能失敗。"
                if self.lang == "zh-TW"
                else f"⚠️ ADB {ver_str} is outdated. Please upgrade to ADB 35.0.0+ (Android Platform-Tools or scrcpy bundled adb) for reliable QR pairing."
            )
            warn_lbl = Gtk.Label(label=warn_txt, xalign=0.5)
            warn_lbl.set_wrap(True)
            warn_lbl.set_justify(Gtk.Justification.CENTER)
            warn_lbl.add_css_class("error")
            box.append(warn_lbl)
            btn_qr_upd = Gtk.Button(label=self.tr("update_adb"))
            btn_qr_upd.add_css_class("start-btn")
            btn_qr_upd.set_halign(Gtk.Align.CENTER)
            btn_qr_upd.connect("clicked", lambda *_: self._on_update_adb(status_cb=lambda m: GLib.idle_add(status_lbl.set_label, m)))
            box.append(btn_qr_upd)
            self._log(warn_txt)

        state: dict[str, object] = {
            "matrix": [],
            "stop": threading.Event(),
        }

        qr_area = Gtk.DrawingArea()
        qr_area.set_content_width(260)
        qr_area.set_content_height(260)
        qr_area.set_halign(Gtk.Align.CENTER)

        def draw_qr(_area, cr, width, height):
            mat = state["matrix"]
            cr.set_source_rgb(1.0, 1.0, 1.0)
            cr.rectangle(0, 0, width, height)
            cr.fill()
            if not mat:
                return
            n = len(mat)
            quiet = 4
            cell = min(width, height) / (n + 2 * quiet)
            ox = (width - cell * (n + 2 * quiet)) / 2.0
            oy = (height - cell * (n + 2 * quiet)) / 2.0
            cr.set_source_rgb(0.0, 0.0, 0.0)
            for r_idx, row in enumerate(mat):
                for c_idx, val in enumerate(row):
                    if val:
                        cr.rectangle(
                            ox + (c_idx + quiet) * cell,
                            oy + (r_idx + quiet) * cell,
                            cell + 0.35,
                            cell + 0.35,
                        )
            cr.fill()

        qr_area.set_draw_func(draw_qr)
        box.append(qr_area)

        status_lbl = Gtk.Label(label=self.tr("qr_waiting"), xalign=0.5)
        status_lbl.set_wrap(True)
        status_lbl.set_justify(Gtk.Justification.CENTER)
        status_lbl.add_css_class("device-status-ok")
        box.append(status_lbl)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        btn_row.set_halign(Gtk.Align.CENTER)
        btn_regen = Gtk.Button(label=self.tr("qr_regen"))
        btn_regen.add_css_class("add-device-btn")
        btn_close = Gtk.Button(label=self.tr("qr_close"))
        btn_close.add_css_class("start-btn")
        btn_row.append(btn_regen)
        btn_row.append(btn_close)
        box.append(btn_row)

        def start_session():
            old_stop = state["stop"]
            if isinstance(old_stop, threading.Event):
                old_stop.set()
            stop_ev = threading.Event()
            state["stop"] = stop_ev
            svc = f"ADB_WIFI_{secrets.token_hex(4)}"
            pwd = secrets.token_hex(4)
            payload = f"WIFI:T:ADB;S:{svc};P:{pwd};;"
            state["matrix"] = make_qr_matrix(payload)
            qr_area.queue_draw()
            status_lbl.set_label(self.tr("qr_waiting"))
            self._log(f"📱 已產生無線配對 QR 碼 ({svc})，等待裝置掃描...")

            def watcher():
                subprocess.run([self.adb_bin, "start-server"], capture_output=True)
                while not stop_ev.is_set():
                    addr = self._discover_pairing_service(svc)
                    if addr:
                        GLib.idle_add(status_lbl.set_label, f"● 偵測到裝置 {addr}，正在配對...")
                        self._log(f"📡 偵測到 QR 配對裝置：{addr}，執行 adb pair...")
                        try:
                            r = subprocess.run(
                                [self.adb_bin, "pair", addr, pwd],
                                capture_output=True,
                                text=True,
                                timeout=15,
                            )
                            msg = (r.stdout + r.stderr).strip()
                            self._log(msg)
                            if "Successfully paired" in msg or r.returncode == 0:
                                GLib.idle_add(status_lbl.set_label, "✅ 配對成功！正在自動連線裝置...")
                                time.sleep(1.5)
                                try:
                                    r2 = subprocess.run([self.adb_auto_bin], capture_output=True, text=True, timeout=12)
                                    out2 = (r2.stdout + r2.stderr).strip()
                                    if out2:
                                        self._log(out2)
                                except Exception:
                                    pass
                                self._refresh_devices_async(silent=False)
                                GLib.idle_add(status_lbl.set_label, "✅ 配對並連線成功！可關閉此視窗")
                                return
                            else:
                                GLib.idle_add(status_lbl.set_label, f"❌ 配對失敗：{msg}")
                                return
                        except Exception as e:
                            self._log(f"QR 配對失敗：{e}")
                            GLib.idle_add(status_lbl.set_label, f"❌ 配對失敗：{e}")
                            return
                    stop_ev.wait(1.2)

            threading.Thread(target=watcher, daemon=True).start()

        def on_close(*_):
            ev = state["stop"]
            if isinstance(ev, threading.Event):
                ev.set()
            dlg.close()

        btn_regen.connect("clicked", lambda *_: start_session())
        btn_close.connect("clicked", on_close)
        dlg.connect("close-request", lambda *_: (state["stop"].set() if isinstance(state["stop"], threading.Event) else None, False)[1])

        start_session()
        dlg.present()

    def _on_enable_tcpip(self, *_):
        if not self.selected_serial:
            self._set_status("請先選擇裝置")
            return
        serial = self.selected_serial
        # 取得目前裝置的實際 IP (支援 mDNS serial 與 IP:Port serial)
        resolved_ip = ""
        for s, _f, _m, addr, _t in self.devices:
            if s == serial and ":" in addr and "." in addr:
                resolved_ip = addr.split(":")[0]
                break
        if not resolved_ip and "." in serial:
            resolved_ip = serial.split(":")[0]
        self._set_status("正在開啟固定 Port 5555...")
        def worker():
            try:
                r = subprocess.run([self.adb_bin, "-s", serial, "tcpip", "5555"], capture_output=True, text=True, timeout=10)
                self._log((r.stdout + r.stderr).strip() or "tcpip 5555 已送出")
                if resolved_ip:
                    time.sleep(1)
                    r2 = subprocess.run([self.adb_bin, "connect", f"{resolved_ip}:5555"], capture_output=True, text=True, timeout=10)
                    msg = (r2.stdout + r2.stderr).strip()
                    self._log(msg)
                    self._set_status(msg or "已切換至 5555")
            except Exception as e:
                self._log(f"tcpip 失敗：{e}")
            self._refresh_devices_async(silent=False)
        threading.Thread(target=worker, daemon=True).start()

    def _check_adb_version_startup(self) -> bool:
        """啟動時背景檢查 ADB 版本；若低於 35.0.0 則彈窗詢問使用者是否立即升級"""
        def worker():
            ver_tuple, ver_str = self._get_adb_version()
            if ver_tuple is not None and ver_tuple < (35, 0, 0):
                GLib.idle_add(self._prompt_adb_update_dialog, ver_str)
        threading.Thread(target=worker, daemon=True).start()
        return False

    def _prompt_adb_update_dialog(self, ver_str: str) -> bool:
        is_zh = self.lang == "zh-TW"
        title = "偵測到 ADB 版本過舊" if is_zh else "Outdated ADB Detected"
        body = (
            f"目前系統的 ADB 版本為 {ver_str}（建議 35.0.0 以上），\n"
            f"舊版 ADB 的 mDNS 與無線 QR 碼配對可能無法正常運作。\n\n"
            f"是否要立即自動下載並升級至 Google 官方最新版 ADB？\n"
            f"（免 sudo，安裝於 ~/.local/bin/adb）"
            if is_zh
            else f"Your current ADB version is {ver_str} (35.0.0+ recommended).\n"
                 f"Older ADB versions may fail with mDNS and Wireless QR Code pairing.\n\n"
                 f"Would you like to automatically download and install the latest\n"
                 f"official Android Platform-Tools? (No sudo, installs to ~/.local/bin/adb)"
        )
        dlg = Gtk.Window(transient_for=self, modal=True, title=title)
        dlg.set_default_size(440, 210)
        dlg.set_resizable(False)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.set_margin_top(22)
        box.set_margin_bottom(20)
        box.set_margin_start(24)
        box.set_margin_end(24)
        dlg.set_child(box)

        lbl = Gtk.Label(label=body, xalign=0)
        lbl.set_wrap(True)
        box.append(lbl)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        btn_row.set_halign(Gtk.Align.END)
        btn_later = Gtk.Button(label="暫不更新" if is_zh else "Not Now")
        btn_later.add_css_class("add-device-btn")
        btn_now = Gtk.Button(label="立即升級 ADB" if is_zh else "Update ADB Now")
        btn_now.add_css_class("start-btn")

        def on_update_now(*_):
            dlg.close()
            if not self.terminal_open:
                self._toggle_terminal()
            self._on_update_adb()

        btn_later.connect("clicked", lambda *_: dlg.close())
        btn_now.connect("clicked", on_update_now)
        btn_row.append(btn_later)
        btn_row.append(btn_now)
        box.append(btn_row)
        dlg.present()
        return False

    def _on_update_adb(self, *_args, status_cb=None):
        """背景下載並安裝 Google 官方最新版 Android Platform-Tools 至 ~/.local/bin/adb"""
        script = find_bin("update-adb.sh")
        if not os.path.exists(script):
            msg = "找不到 update-adb.sh"
            self._log(f"❌ {msg}")
            if status_cb:
                status_cb(f"❌ {msg}")
            return
        self._set_status("正在下載最新版 ADB...")
        self._log("⬇️ 開始更新 Android Platform-Tools (ADB)...")
        if status_cb:
            status_cb("● 正在下載並升級最新版 ADB...")

        def worker():
            try:
                proc = subprocess.Popen(
                    ["bash", script],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                )
                assert proc.stdout is not None
                for line in proc.stdout:
                    s = line.strip()
                    if s:
                        self._log(s)
                rc = proc.wait()
                if rc == 0:
                    self.adb_bin = find_bin("adb")
                    _, new_ver = self._get_adb_version()
                    ok_msg = f"✅ ADB 已升級至 {new_ver or '最新版'}"
                    self._set_status(ok_msg)
                    if status_cb:
                        status_cb(ok_msg)
                    self._refresh_devices_async(silent=False)
                else:
                    err_msg = f"❌ ADB 更新失敗 (exit={rc})"
                    self._set_status(err_msg)
                    if status_cb:
                        status_cb(err_msg)
            except Exception as e:
                err_msg = f"❌ ADB 更新失敗：{e}"
                self._log(err_msg)
                self._set_status("ADB 更新失敗")
                if status_cb:
                    status_cb(err_msg)

        threading.Thread(target=worker, daemon=True).start()

    def _on_restart_adb(self, *_):
        self._set_status("正在重啟 ADB 並重新連線裝置...")
        def worker():
            subprocess.run([self.adb_bin, "kill-server"], capture_output=True)
            subprocess.run([self.adb_bin, "start-server"], capture_output=True)
            time.sleep(1.5)
            r = subprocess.run([self.adb_auto_bin], capture_output=True, text=True, timeout=15)
            msg = (r.stdout + r.stderr).strip()
            self._log("ADB 伺服器已重啟")
            if msg:
                self._log(msg)
            self._set_status("ADB 就緒")
            self._refresh_devices_async(silent=False)
        threading.Thread(target=worker, daemon=True).start()

    def _on_push_any_file(self, *_):
        if not self.selected_serial:
            self._set_status("請先選擇裝置")
            return
        Gtk.FileDialog().open(self, None, lambda d, r: self._handle_file_chosen(d, r, force_apk=False))

    def _on_install_apk(self, *_):
        if not self.selected_serial:
            self._set_status("請先選擇裝置")
            return
        dialog = Gtk.FileDialog()
        f = Gtk.FileFilter()
        f.set_name("Android APK")
        f.add_pattern("*.apk")
        store = Gio.ListStore.new(Gtk.FileFilter)
        store.append(f)
        dialog.set_filters(store)
        dialog.open(self, None, lambda d, r: self._handle_file_chosen(d, r, force_apk=True))

    def _handle_file_chosen(self, dialog, result, force_apk: bool):
        try:
            f = dialog.open_finish(result)
            if not f:
                return
            path = f.get_path()
        except Exception:
            return
        serial = self.selected_serial
        is_apk = force_apk or path.lower().endswith(".apk")
        self._set_status(f"{'正在安裝 APK' if is_apk else '正在傳送檔案'}：{os.path.basename(path)}")
        def worker():
            cmd = [self.adb_bin, "-s", serial, "install", "-r", path] if is_apk else [self.adb_bin, "-s", serial, "push", path, "/sdcard/Download/"]
            r = subprocess.run(cmd, capture_output=True, text=True)
            msg = (r.stdout + r.stderr).strip()
            self._log(msg)
            self._set_status(msg.splitlines()[-1] if msg else "完成")
        threading.Thread(target=worker, daemon=True).start()

    def _on_toggle_scrcpy(self, *_):
        serial = self.selected_serial
        if not serial:
            self._set_status("請先選擇或連線一台裝置")
            return
        if self._is_device_running(serial):
            proc = self.scrcpy_procs.get(serial)
            if proc:
                proc.terminate()
            self._log(f"已停止 Scrcpy ({serial})")
            return

        self._save_current_config()
        cmd = self._build_scrcpy_cmd()
        self._log("$ " + " ".join(shlex.quote(x) for x in cmd))
        env = os.environ.copy()
        for k in ("SDL_IM_MODULE", "XMODIFIERS", "GTK_IM_MODULE", "QT_IM_MODULE"):
            env.pop(k, None)
        # 避開 KDE Wayland text-input-v3 + fcitx5 攔截 SDL2 鍵盤事件，確保英文、數字與 UHID 皆正常
        env["SDL_VIDEODRIVER"] = "x11"
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                env=env,
            )
        except Exception as e:
            self._log(f"啟動失敗：{e}")
            self._set_status("啟動失敗")
            return

        self.scrcpy_procs[serial] = proc
        self._set_start_btn_content(True)
        self._render_devices()
        n = self._running_count()
        self._set_status(f"鏡像執行中（{n} 台）" if n > 1 else "鏡像執行中")

        def monitor(dev_serial: str = serial, dev_proc: subprocess.Popen = proc):
            assert dev_proc.stdout is not None
            for line in dev_proc.stdout:
                self._log(line.rstrip())
            code = dev_proc.wait()
            self._log(f"Scrcpy 已結束 ({dev_serial}, exit={code})")
            def _done():
                if self.scrcpy_procs.get(dev_serial) is dev_proc:
                    self.scrcpy_procs.pop(dev_serial, None)
                self._render_devices()
                cnt = self._running_count()
                if cnt > 0:
                    self._set_status(f"鏡像執行中（{cnt} 台）" if cnt > 1 else "鏡像執行中")
                else:
                    self._set_status("ADB 就緒")
                return False
            GLib.idle_add(_done)
        threading.Thread(target=monitor, daemon=True).start()

    def _on_close_request(self, *_):
        self._save_current_config()
        for proc in list(self.scrcpy_procs.values()):
            if proc and proc.poll() is None:
                try:
                    proc.terminate()
                except Exception:
                    pass
        self.scrcpy_procs.clear()
        return False


class ScrcpyApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_activate(self):
        win = self.props.active_window
        if not win:
            win = ScrcpyWindow(self)
        win.present()


if __name__ == "__main__":
    GLib.set_prgname(APP_ID)
    GLib.set_application_name("Scrcpy GTK4")
    Gtk.Window.set_default_icon_name("scrcpy-gui-v3")
    ScrcpyApp().run(None)
