"""
Razer Cortex-grade reversible Windows Game Booster engine for MY HUB.
Supports real Specials/Explorer registry tweaks with full JSON snapshot restore,
background process termination, non-Windows service inspection/stopping,
multi-category junk scanning/cleaning, DNS flush, clipboard clear, Power Plan switching,
and real Win32 RAM working-set trimming.
"""
import ctypes
import json
import os
import re
import subprocess
import tempfile
import time
import winreg
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.booster import clear_clipboard, get_memory_stats, optimize_ram
from app.system_tools import (
    activate_gaming_power_plan,
    get_cpu_percent,
    get_drives_info,
    kill_selected_apps,
    list_killable_apps,
    list_power_plans,
    restore_previous_power_plan,
    set_power_plan,
)

# Registry tweaks modeled directly after Razer Cortex -> Booster -> Game Booster
TWEAK_SPECS = [
    {
        "id": "game_dvr",
        "group": "specials",
        "title": "غیرفعال‌سازی Xbox Game Bar & DVR",
        "desc": "توقف ضبط پس‌زمینه بازی‌ها برای کاهش لگ و افزایش پایداری FPS",
        "default": True,
        "keys": [
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\GameConfigStore", "GameDVR_Enabled", winreg.REG_DWORD, 0),
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", winreg.REG_DWORD, 0),
        ],
    },
    {
        "id": "transparency",
        "group": "explorer",
        "title": "غیرفعال‌سازی شفافیت ویندوز (Transparency)",
        "desc": "کاهش بار GPU روی دسکتاپ و تسک‌بار هنگام اجرای بازی",
        "default": True,
        "keys": [
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", winreg.REG_DWORD, 0),
        ],
    },
    {
        "id": "taskbar_anim",
        "group": "explorer",
        "title": "غیرفعال‌سازی انیمیشن‌های تسک‌بار",
        "desc": "پاسخ‌دهی سریع‌تر سیستم و آزادسازی منابع گرافیکی",
        "default": True,
        "keys": [
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "TaskbarAnimations", winreg.REG_DWORD, 0),
        ],
    },
    {
        "id": "notifications",
        "group": "specials",
        "title": "بی‌صدا کردن اعلان‌های ویندوز (Focus Mode)",
        "desc": "جلوگیری از قطع تمرکز و صداهای اعلان ویندوز وسط بازی",
        "default": True,
        "keys": [
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Notifications\Settings", "NOC_GLOBAL_SETTING_ALLOW_NOTIFICATION_SOUND", winreg.REG_DWORD, 0),
        ],
    },
    {
        "id": "sticky_keys",
        "group": "specials",
        "title": "غیرفعال‌سازی پاپ‌آپ Sticky Keys",
        "desc": "جلوگیری از خروج ناگهانی بازی با ۵ بار زدن کلید Shift",
        "default": True,
        "keys": [
            (winreg.HKEY_CURRENT_USER, r"Control Panel\Accessibility\StickyKeys", "Flags", winreg.REG_SZ, "506"),
        ],
    },
    {
        "id": "hide_icons",
        "group": "explorer",
        "title": "مخفی کردن آیکون‌های دسکتاپ",
        "desc": "تمیز کردن دسکتاپ هنگام گیم و بازگردانی خودکار در Restore",
        "default": False,
        "keys": [
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "HideIcons", winreg.REG_DWORD, 1),
        ],
    },
]

NON_REG_TWEAKS = [
    {"id": "ram_trim", "group": "specials", "title": "آزادسازی حافظه رم (RAM Trim)", "desc": "تخلیه حافظه بلااستفاده پروسه‌های پس‌زمینه با API بومی ویندوز", "default": True},
    {"id": "power_plan", "group": "specials", "title": "سوییچ پاورپلن به حالت گیمینگ", "desc": "فعال‌سازی TUF Xtreme Gaming / High Performance و بازگردانی بعد از بازی", "default": True},
    {"id": "game_priority_high", "group": "specials", "title": "اولویت بالای CPU برای بازی (High Priority)", "desc": "تنظیم خودکار اولویت پروسه‌ی بازی روی High (ایمن، بدون Realtime)", "default": True},
    {"id": "flush_dns", "group": "explorer", "title": "پاکسازی کش DNS شبکه", "desc": "اجرای ipconfig /flushdns برای تازه‌سازی اتصال شبکه قبل از بازی آنلاین", "default": True},
    {"id": "clear_clipboard", "group": "specials", "title": "خالی کردن کلیپ‌بورد سیستم", "desc": "پاکسازی متن/تصاویر کپی‌شده در حافظه موقت", "default": False},
    {"id": "kill_explorer", "group": "explorer", "title": "بستن موقت explorer.exe", "desc": "⚠ دسکتاپ و تسک‌بار هنگام بازی بسته می‌شوند و با RESTORE یا پایان بازی خودکار بازمی‌گردند", "default": False},
]

# Curated safe-to-pause Windows services (modeled after Razer Cortex -> Services)
WINDOWS_SERVICES_CATALOG = [
    ("SysMain", "SysMain (Superfetch)", "پیش‌بارگذاری برنامه‌ها روی دیسک؛ توقفش هنگام بازی فشار دیسک را کم می‌کند"),
    ("WSearch", "Windows Search", "ایندکس‌کردن فایل‌ها در پس‌زمینه؛ توقف موقت بار CPU/SSD را کاهش می‌دهد"),
    ("Spooler", "Print Spooler", "سرویس چاپگر؛ اگر موقع بازی پرینت نمی‌گیرید می‌توانید موقتاً متوقف کنید"),
    ("DiagTrack", "Connected User Experiences & Telemetry", "ارسال گزارش و تله‌متری ویندوز در پس‌زمینه"),
    ("WerSvc", "Windows Error Reporting", "گزارش خطای برنامه‌ها به مایکروسافت"),
    ("Fax", "Fax", "سرویس فکس ویندوز (معمولاً بدون استفاده)"),
    ("MapsBroker", "Downloaded Maps Manager", "مدیریت نقشه‌های آفلاین ویندوز"),
    ("RetailDemo", "Retail Demo Service", "سرویس حالت نمایشگاهی فروشگاه‌ها"),
    ("TrkWks", "Distributed Link Tracking Client", "ردیابی لینک فایل‌ها در شبکه محلی"),
    ("lfsvc", "Geolocation Service", "سرویس موقعیت‌یابی جغرافیایی ویندوز"),
    ("RemoteRegistry", "Remote Registry", "دسترسی از راه دور به رجیستری"),
    ("WpnService", "Windows Push Notifications System", "ارسال نوتیفیکیشن‌های سیستمی ویندوز"),
    ("TabletInputService", "Touch Keyboard & Handwriting", "کیبورد لمسی (در صورت نداشتن صفحه لمسی)"),
    ("dmwappushservice", "WAP Push Message Routing", "سرویس مسیریابی پیام‌های تله‌متری"),
    ("XblAuthManager", "Xbox Live Auth Manager", "احراز هویت Xbox Live (اگر بازی Xbox/Microsoft Store ندارید)"),
    ("XblGameSave", "Xbox Live Game Save", "همگام‌سازی سیو ابری Xbox (اگر بازی Xbox ندارید)"),
]
SAFE_WIN_SERVICE_NAMES = {name.lower() for name, _, _ in WINDOWS_SERVICES_CATALOG}

PROTECTED_SERVICE_RE = (
    "windefend", "wdnis", "securityhealth", "mpssvc", "rpc", "dcom",
    "nvdisplay", "nvcontainer", "nvidia", "vigem", "audio", "plugplay",
    "winmgmt", "eventlog", "dhcp", "dnscache", "netman", "bfe", "wuauserv",
)

_services_cache: Tuple[float, List[Dict[str, Any]]] = (0.0, [])
_win_services_cache: Tuple[float, List[Dict[str, Any]]] = (0.0, [])
_junk_cache: Tuple[float, Dict[str, Any]] = (0.0, {})


def _ps_exe() -> str:
    full = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    return full if Path(full).is_file() else "powershell"


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _is_safe_service_name(name: str) -> bool:
    return bool(name and re.match(r"^[A-Za-z0-9_.\-]{1,80}$", name))


def is_explorer_running() -> bool:
    try:
        from app.booster import _iter_processes
        for _, nm in _iter_processes():
            if (nm or "").lower() == "explorer.exe":
                return True
    except Exception:
        return True
    return False


def restart_explorer_process() -> bool:
    if is_explorer_running():
        return True
    try:
        exe = r"C:\Windows\explorer.exe"
        if not Path(exe).is_file():
            exe = "explorer.exe"
        subprocess.Popen([exe], close_fds=True)
        time.sleep(0.4)
        return True
    except Exception:
        return False


def recover_abandoned_snapshot(snapshot_path: Path) -> bool:
    """Safety net on startup: if MY HUB closed while explorer.exe was paused, bring explorer back."""
    snap = load_snapshot(snapshot_path)
    if snap and snap.get("explorer_closed") and not is_explorer_running():
        return restart_explorer_process()
    return False


def apply_game_process_boost(pid: int, settings: Dict[str, Any]) -> Dict[str, Any]:
    """Applies safe Win32 HIGH_PRIORITY_CLASS and optional skip_core0 CPU affinity to a launched game PID."""
    res = {"ok": False, "pid": pid, "priority_set": False, "affinity_set": False, "affinity_mode": "all"}
    if not pid or pid <= 4:
        return res
    cmap = settings.get("cortex_tweaks") or {}
    want_high = bool(cmap.get("game_priority_high", True))
    aff_mode = str(settings.get("cpu_affinity_mode") or "all").strip().lower()
    res["affinity_mode"] = aff_mode
    if not want_high and aff_mode != "skip_core0":
        res["ok"] = True
        return res

    PROCESS_SET_INFORMATION = 0x0200
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    HIGH_PRIORITY_CLASS = 0x00000080

    h = ctypes.windll.kernel32.OpenProcess(PROCESS_SET_INFORMATION | PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not h:
        return res
    try:
        if want_high:
            if ctypes.windll.kernel32.SetPriorityClass(h, HIGH_PRIORITY_CLASS):
                res["priority_set"] = True
        if aff_mode == "skip_core0":
            cores = os.cpu_count() or 1
            if cores >= 4:
                # Mask off CPU 0 so Windows interrupts/background tasks stay off the game's primary cores
                mask = ((1 << min(cores, 63)) - 1) & ~1
                if mask > 0 and ctypes.windll.kernel32.SetProcessAffinityMask(h, ctypes.c_size_t(mask)):
                    res["affinity_set"] = True
        res["ok"] = True
    except Exception:
        pass
    finally:
        ctypes.windll.kernel32.CloseHandle(h)
    return res


def _read_reg_value(hive, subkey: str, name: str):
    try:
        with winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ) as k:
            val, rtype = winreg.QueryValueEx(k, name)
            return True, val, rtype
    except FileNotFoundError:
        return False, None, None
    except Exception:
        return False, None, None


def _write_reg_value(hive, subkey: str, name: str, rtype: int, value):
    try:
        with winreg.CreateKeyEx(hive, subkey, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, name, 0, rtype, value)
        return True
    except Exception:
        return False


def _delete_reg_value(hive, subkey: str, name: str):
    try:
        with winreg.OpenKey(hive, subkey, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, name)
        return True
    except Exception:
        return False


def _refresh_shell():
    try:
        # SHCNE_ASSOCCHANGED to nudge desktop/explorer visually
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)
    except Exception:
        pass


def load_snapshot(snapshot_path: Path) -> Optional[Dict[str, Any]]:
    if not snapshot_path.is_file():
        return None
    try:
        return json.loads(snapshot_path.read_text(encoding="utf-8"))
    except Exception:
        return None


def save_snapshot(snapshot_path: Path, data: Dict[str, Any]):
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    snapshot_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def get_tweaks_status(settings: Dict[str, Any]) -> List[Dict[str, Any]]:
    enabled_map = settings.get("cortex_tweaks") or {}
    out = []
    for t in TWEAK_SPECS:
        # Check if currently applied in registry
        applied_now = True
        for hive, subkey, name, _, target in t["keys"]:
            exists, cur, _ = _read_reg_value(hive, subkey, name)
            if (not exists) or str(cur) != str(target):
                applied_now = False
                break
        out.append({
            "id": t["id"],
            "group": t["group"],
            "title": t["title"],
            "desc": t["desc"],
            "enabled": bool(enabled_map.get(t["id"], t["default"])),
            "applied_now": applied_now,
            "reversible": True,
        })
    for t in NON_REG_TWEAKS:
        out.append({
            "id": t["id"],
            "group": t["group"],
            "title": t["title"],
            "desc": t["desc"],
            "enabled": bool(enabled_map.get(t["id"], t["default"])),
            "applied_now": False,
            "reversible": t["id"] == "power_plan",
        })
    return out


def list_non_windows_services(force: bool = False) -> List[Dict[str, Any]]:
    global _services_cache
    now = time.time()
    if not force and _services_cache[1] and (now - _services_cache[0]) < 25.0:
        return _services_cache[1]

    ps = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Get-CimInstance Win32_Service -Filter "State='Running'" -ErrorAction SilentlyContinue |
  Where-Object { $_.PathName -and $_.PathName -notmatch 'C:\\Windows\\' } |
  Select-Object Name, DisplayName, StartMode |
  Sort-Object DisplayName |
  ConvertTo-Json -Compress -Depth 2
"""
    out: List[Dict[str, Any]] = []
    try:
        r = subprocess.run(
            [_ps_exe(), "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", ps],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10, creationflags=0x08000000,
        )
        raw = (r.stdout or "").strip()
        if raw:
            data = json.loads(raw)
            if isinstance(data, dict):
                data = [data]
            for s in data:
                nm = str(s.get("Name") or "")
                low = nm.lower()
                if any(p in low for p in PROTECTED_SERVICE_RE):
                    continue
                out.append({
                    "name": nm,
                    "display_name": str(s.get("DisplayName") or nm),
                    "start_mode": str(s.get("StartMode") or "Auto"),
                    "status": "Running",
                })
    except Exception:
        pass
    _services_cache = (now, out[:28])
    return _services_cache[1]


def list_windows_services(force: bool = False) -> List[Dict[str, Any]]:
    global _win_services_cache
    now = time.time()
    if not force and _win_services_cache[1] and (now - _win_services_cache[0]) < 25.0:
        return _win_services_cache[1]

    names_ps = ",".join(f"'{n}'" for n, _, _ in WINDOWS_SERVICES_CATALOG)
    ps = f"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Get-Service -Name {names_ps} -ErrorAction SilentlyContinue |
  Where-Object {{ $_.Status -eq 'Running' }} |
  Select-Object Name, DisplayName, StartType |
  ConvertTo-Json -Compress -Depth 2
"""
    running_map: Dict[str, Dict[str, Any]] = {}
    try:
        r = subprocess.run(
            [_ps_exe(), "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", ps],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10, creationflags=0x08000000,
        )
        raw = (r.stdout or "").strip()
        if raw:
            data = json.loads(raw)
            if isinstance(data, dict):
                data = [data]
            for s in data:
                nm = str(s.get("Name") or "")
                if nm:
                    running_map[nm.lower()] = s
    except Exception:
        pass

    out: List[Dict[str, Any]] = []
    for name, title, desc in WINDOWS_SERVICES_CATALOG:
        info = running_map.get(name.lower())
        if not info:
            continue
        out.append({
            "name": name,
            "display_name": title,
            "desc": desc,
            "start_mode": str(info.get("StartType") or "Manual"),
            "status": "Running",
            "is_windows": True,
        })
    _win_services_cache = (now, out)
    return out


def _folder_size(folder: Path, limit_files: int = 800) -> Tuple[float, int]:
    if not folder.is_dir():
        return 0.0, 0
    total = 0
    cnt = 0
    try:
        for p in folder.rglob("*"):
            if cnt >= limit_files:
                break
            try:
                if p.is_file():
                    total += p.stat().st_size
                    cnt += 1
            except Exception:
                continue
    except Exception:
        pass
    return round(total / (1024 * 1024), 1), cnt


def _clean_folder(folder: Path, skip_substr: Tuple[str, ...] = ()) -> Tuple[float, int]:
    if not folder.is_dir():
        return 0.0, 0
    freed = 0
    removed = 0
    for p in list(folder.iterdir()):
        low = p.name.lower()
        if any(s in low for s in skip_substr):
            continue
        try:
            if p.is_file():
                sz = p.stat().st_size
                p.unlink()
                freed += sz
                removed += 1
        except Exception:
            continue
    return round(freed / (1024 * 1024), 1), removed


def _junk_categories() -> List[Dict[str, Any]]:
    local = Path(os.environ.get("LOCALAPPDATA", ""))
    return [
        {"id": "temp", "title": "فایل‌های موقت ویندوز (%TEMP%)", "desc": "فایل‌های موقت آزاد و بلااستفاده کاربر", "path": Path(tempfile.gettempdir()), "default": True, "skip": ("myhub", "midnight")},
        {"id": "crashdumps", "title": "گزارش‌های کرش (CrashDumps)", "desc": "فایل‌های لاگ خطای برنامه‌ها و بازی‌ها", "path": local / "CrashDumps", "default": True, "skip": ()},
        {"id": "d3dscache", "title": "کش شیدر DirectX (D3DSCache)", "desc": "فایل‌های کش قدیمی گرافیک (به‌صورت ایمن دوباره ساخته می‌شوند)", "path": local / "D3DSCache", "default": False, "skip": ()},
        {"id": "nvidia_dxcache", "title": "کش شیدر NVIDIA (DXCache)", "desc": "فایل‌های کش شیدر کارت گرافیک انویدیا (ایمن؛ فایل‌های باز رد می‌شوند)", "path": local / "NVIDIA" / "DXCache", "default": False, "skip": ()},
        {"id": "nvidia_glcache", "title": "کش OpenGL انویدیا (GLCache)", "desc": "کش شیدر OpenGL/Vulkan انویدیا", "path": local / "NVIDIA" / "GLCache", "default": False, "skip": ()},
        {"id": "steam_cache", "title": "کش وب Steam (htmlcache)", "desc": "فایل‌های کش مرورگر داخلی Steam بدون حذف لاگین یا بازی‌ها", "path": local / "Steam" / "htmlcache" / "Cache" / "Cache_Data", "default": False, "skip": ()},
        {"id": "epic_cache", "title": "کش وب Epic Games", "desc": "فایل‌های کش موقت لانچر Epic بدون حذف بازی‌ها یا حساب", "path": local / "EpicGamesLauncher" / "Saved" / "webcache_4430" / "Cache" / "Cache_Data", "default": False, "skip": ()},
        {"id": "edge_cache", "title": "کش مرورگر Edge (Unlocked)", "desc": "فایل‌های کش موقت وب بدون حذف پسورد یا تاریخچه", "path": local / "Microsoft" / "Edge" / "User Data" / "Default" / "Cache" / "Cache_Data", "default": False, "skip": ()},
    ]


_gpu_cache: Tuple[float, Dict[str, Any]] = (0.0, {})


def _find_nvidia_smi() -> str:
    candidates = [
        "nvidia-smi",
        r"C:\Windows\System32\nvidia-smi.exe",
        r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe",
    ]
    for c in candidates:
        if c == "nvidia-smi":
            return c
        if Path(c).is_file():
            return c
    return "nvidia-smi"


def get_gpu_stats(enabled: bool = True, force: bool = False) -> Dict[str, Any]:
    """Reads real NVIDIA GPU utilization, temperature, and VRAM via nvidia-smi (with ON/OFF toggle)."""
    global _gpu_cache
    if not enabled:
        return {"available": False, "enabled": False}
    now = time.time()
    if not force and _gpu_cache[1] and (now - _gpu_cache[0]) < 2.5:
        out = dict(_gpu_cache[1])
        out["enabled"] = True
        return out
    res: Dict[str, Any] = {"available": False, "enabled": True}
    try:
        r = subprocess.run(
            [_find_nvidia_smi(), "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=3, creationflags=0x08000000,
        )
        line = (r.stdout or "").strip().splitlines()
        if r.returncode == 0 and line:
            parts = [x.strip() for x in line[0].split(",")]
            if len(parts) >= 5:
                res = {
                    "available": True,
                    "enabled": True,
                    "name": parts[0],
                    "util": int(float(parts[1] or 0)),
                    "temp": int(float(parts[2] or 0)),
                    "vram_used_mb": int(float(parts[3] or 0)),
                    "vram_total_mb": int(float(parts[4] or 0)),
                }
    except Exception:
        pass
    _gpu_cache = (now, res)
    return res


STARTUP_RUN_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
STARTUP_APPROVED_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"


def list_startup_apps() -> List[Dict[str, Any]]:
    """Lists HKCU Run startup entries with official Windows Task Manager enabled/disabled state."""
    approved: Dict[str, bool] = {}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_APPROVED_KEY, 0, winreg.KEY_READ) as k:
            idx = 0
            while True:
                try:
                    nm, val, _ = winreg.EnumValue(k, idx)
                    idx += 1
                    if isinstance(val, (bytes, bytearray)) and len(val) >= 1:
                        approved[nm.lower()] = (val[0] in (0x02, 0x06))
                except OSError:
                    break
    except Exception:
        pass

    out: List[Dict[str, Any]] = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_RUN_KEY, 0, winreg.KEY_READ) as k:
            idx = 0
            while True:
                try:
                    nm, cmd, _ = winreg.EnumValue(k, idx)
                    idx += 1
                    if not nm:
                        continue
                    en = approved.get(nm.lower(), True)
                    out.append({
                        "name": nm,
                        "command": str(cmd),
                        "enabled": bool(en),
                    })
                except OSError:
                    break
    except Exception:
        pass
    out.sort(key=lambda x: (not x["enabled"], x["name"].lower()))
    return out


def set_startup_app_enabled(name: str, enabled: bool) -> Dict[str, Any]:
    r"""Toggles a startup entry safely using Windows Explorer StartupApproved\Run binary flag."""
    if not name:
        return {"ok": False, "error": "نام برنامه نامعتبر است."}
    # 0x02 = Enabled, 0x03 = Disabled (official 12-byte Windows StartupApproved format)
    flag = b"\x02" if enabled else b"\x03"
    data = flag + (b"\x00" * 11)
    try:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, STARTUP_APPROVED_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, name, 0, winreg.REG_BINARY, data)
        return {"ok": True, "name": name, "enabled": bool(enabled), "startup_apps": list_startup_apps()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


PING_TARGETS = [
    ("Cloudflare DNS", "1.1.1.1", "عمومی / گیمینگ اروپا"),
    ("Google DNS", "8.8.8.8", "عمومی"),
    ("Shecan DNS", "178.22.122.100", "DNS گیمینگ / داخلی"),
    ("Electro DNS", "78.157.42.100", "DNS گیمینگ / داخلی"),
    ("Steam Store", "store.steampowered.com", "سرویس استیم"),
    ("Cloudflare Alt", "1.0.0.1", "پایداری شبکه"),
]


def _ping_one(label: str, host: str, desc: str) -> Dict[str, Any]:
    try:
        r = subprocess.run(
            ["ping", "-n", "2", "-w", "1000", host],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=5, creationflags=0x08000000,
        )
        out = r.stdout or ""
        times = [int(x) for x in re.findall(r"time[=<]\s*(\d+)\s*ms", out, flags=re.IGNORECASE)]
        loss_m = re.search(r"(\d+)%\s*loss", out, flags=re.IGNORECASE)
        loss = int(loss_m.group(1)) if loss_m else (0 if times else 100)
        avg = round(sum(times) / len(times)) if times else None
        status = "good" if (avg is not None and avg <= 85 and loss == 0) else ("warn" if (avg is not None and avg <= 160) else "bad")
        return {
            "label": label,
            "host": host,
            "desc": desc,
            "avg_ms": avg,
            "min_ms": min(times) if times else None,
            "max_ms": max(times) if times else None,
            "loss_pct": loss,
            "status": status,
        }
    except Exception:
        return {"label": label, "host": host, "desc": desc, "avg_ms": None, "min_ms": None, "max_ms": None, "loss_pct": 100, "status": "bad"}


def check_gaming_pings() -> Dict[str, Any]:
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(_ping_one, lbl, host, desc) for lbl, host, desc in PING_TARGETS]
        results = [f.result() for f in futs]
    reachable = [x for x in results if x["avg_ms"] is not None]
    best = min(reachable, key=lambda x: x["avg_ms"]) if reachable else None
    return {"ok": True, "results": results, "best": best}


def scan_system_junk(force: bool = False) -> Dict[str, Any]:
    global _junk_cache
    now = time.time()
    if not force and _junk_cache[1] and (now - _junk_cache[0]) < 35.0:
        return _junk_cache[1]
    cats = []
    total_mb = 0.0
    total_files = 0
    for c in _junk_categories():
        mb, cnt = _folder_size(c["path"])
        total_mb += mb
        total_files += cnt
        cats.append({
            "id": c["id"],
            "title": c["title"],
            "desc": c["desc"],
            "mb": mb,
            "files": cnt,
            "default": c["default"],
        })
    res = {"total_mb": round(total_mb, 1), "total_files": total_files, "categories": cats}
    _junk_cache = (now, res)
    return res


def clean_system_junk(category_ids: List[str]) -> Dict[str, Any]:
    selected = set(category_ids or ["temp", "crashdumps"])
    freed = 0.0
    removed = 0
    details = []
    for c in _junk_categories():
        if c["id"] not in selected:
            continue
        mb, cnt = _clean_folder(c["path"], c["skip"])
        freed += mb
        removed += cnt
        details.append({"id": c["id"], "title": c["title"], "cleaned_mb": mb, "removed_files": cnt})
    scan = scan_system_junk(force=True)
    return {
        "ok": True,
        "cleaned_mb": round(freed, 1),
        "removed_files": removed,
        "details": details,
        "remaining": scan,
    }


def _enrich_kill_apps(apps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    browsers = ("chrome", "firefox", "brave", "opera")
    chat = ("discord", "telegram", "whatsapp", "teams", "slack")
    media = ("spotify", "vlc", "obs")
    for a in apps:
        low = a["exe"].lower()
        if any(k in low for k in browsers):
            a["group"] = "مرورگر"
        elif any(k in low for k in chat):
            a["group"] = "پیام‌رسان"
        elif any(k in low for k in media):
            a["group"] = "مالتی‌مدیا"
        else:
            a["group"] = "پس‌زمینه"
    return apps


def compute_readiness_score(mem: Dict[str, Any], cpu: int, tweaks: List[Dict[str, Any]], junk_mb: float, is_boosted: bool) -> int:
    score = 45
    if is_boosted:
        score += 22
    mem_pct = int(mem.get("percent") or 50)
    if mem_pct < 40:
        score += 14
    elif mem_pct < 60:
        score += 8
    elif mem_pct < 75:
        score += 3
    if cpu < 20:
        score += 10
    elif cpu < 45:
        score += 5
    applied = sum(1 for t in tweaks if t.get("applied_now"))
    score += min(12, applied * 3)
    if junk_mb < 80:
        score += 4
    return int(max(10, min(100, score)))


def get_cortex_status(settings: Dict[str, Any], snapshot_path: Path, logs: List[Dict[str, Any]], last_boost: Optional[Dict[str, Any]], overlay_running: bool) -> Dict[str, Any]:
    mem = get_memory_stats()
    cpu = get_cpu_percent()
    apps = _enrich_kill_apps(list_killable_apps(22))
    tweaks = get_tweaks_status(settings)
    junk = scan_system_junk(force=False)
    power = list_power_plans()
    snap = load_snapshot(snapshot_path)
    is_boosted = bool(snap and snap.get("active"))
    services = list_non_windows_services(force=False)
    win_services = list_windows_services(force=False)
    est_kill_mb = sum(a["mb"] for a in apps if a.get("is_recommended"))
    est_trim_mb = round(max(180.0, mem["used_mb"] * 0.14), 1)
    score = compute_readiness_score(mem, cpu, tweaks, junk["total_mb"], is_boosted)
    gpu_on = bool(settings.get("gpu_monitor_enabled", True))

    return {
        "ok": True,
        "is_boosted": is_boosted,
        "is_admin": is_admin(),
        "cpu_cores": os.cpu_count() or 1,
        "cpu_affinity_mode": str(settings.get("cpu_affinity_mode") or "all"),
        "explorer_running": is_explorer_running(),
        "readiness_score": score,
        "estimated_release_mb": round(est_kill_mb + est_trim_mb, 1),
        "memory": mem,
        "cpu": cpu,
        "gpu": get_gpu_stats(enabled=gpu_on),
        "gpu_monitor_enabled": gpu_on,
        "startup_apps": list_startup_apps(),
        "drives": get_drives_info(),
        "power": power,
        "tweaks": tweaks,
        "kill_apps": apps,
        "services": services,
        "windows_services": win_services,
        "saved_close_exes": settings.get("cortex_close_exes"),
        "saved_stop_services": settings.get("cortex_stop_services") or [],
        "saved_stop_win_services": settings.get("cortex_stop_win_services") or [],
        "junk": junk,
        "logs": logs,
        "last_boost": last_boost,
        "snapshot_time": snap.get("created_at") if snap else None,
        "overlay_running": overlay_running,
    }


def apply_cortex_boost(
    settings: Dict[str, Any],
    snapshot_path: Path,
    trigger_source: str = "بهینه‌سازی گیمینگ",
    selected_tweaks: Optional[List[str]] = None,
    close_exes: Optional[List[str]] = None,
    stop_services: Optional[List[str]] = None,
    stop_win_services: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Applies selected Razer Cortex-style tweaks with full reversible snapshot backup."""
    before_mem = get_memory_stats()
    enabled_map = settings.get("cortex_tweaks") or {}

    if selected_tweaks is not None:
        want_ids = set(selected_tweaks)
    else:
        want_ids = set()
        for t in TWEAK_SPECS + NON_REG_TWEAKS:
            if enabled_map.get(t["id"], t["default"]):
                want_ids.add(t["id"])

    # Fall back to persisted user selections when invoked from Auto-Boost!
    if close_exes is None:
        saved_exes = settings.get("cortex_close_exes")
        close_exes = list(saved_exes) if isinstance(saved_exes, list) else []
    if stop_services is None:
        saved_svcs = settings.get("cortex_stop_services")
        stop_services = list(saved_svcs) if isinstance(saved_svcs, list) else []
    if stop_win_services is None:
        saved_wsvcs = settings.get("cortex_stop_win_services")
        stop_win_services = list(saved_wsvcs) if isinstance(saved_wsvcs, list) else []

    # Create snapshot only if not already boosted so original OS state is never overwritten!
    snap = load_snapshot(snapshot_path)
    if not snap or not snap.get("active"):
        snap = {
            "active": True,
            "created_at": int(time.time()),
            "reg_backup": [],
            "previous_power_guid": list_power_plans(force=True).get("active_guid", ""),
            "stopped_services": [],
            "explorer_closed": False,
        }

    tweaks_applied = []
    # 1. Apply reversible registry tweaks
    existing_keys = {(x["subkey"], x["name"]) for x in snap.get("reg_backup", [])}
    for t in TWEAK_SPECS:
        if t["id"] not in want_ids:
            continue
        changed_any = False
        for hive, subkey, name, rtype, target_val in t["keys"]:
            if (subkey, name) not in existing_keys:
                existed, old_val, old_type = _read_reg_value(hive, subkey, name)
                snap["reg_backup"].append({
                    "subkey": subkey,
                    "name": name,
                    "existed": existed,
                    "old_val": old_val,
                    "old_type": old_type,
                })
                existing_keys.add((subkey, name))
            if _write_reg_value(hive, subkey, name, rtype, target_val):
                changed_any = True
        if changed_any:
            tweaks_applied.append(t["title"])
    if "hide_icons" in want_ids or "transparency" in want_ids or "taskbar_anim" in want_ids:
        _refresh_shell()

    # 2. Close selected background apps
    closed_count = 0
    if close_exes:
        kr = kill_selected_apps(close_exes)
        closed_count = int(kr.get("killed_count") or 0)

    # 3. Stop selected Non-Windows & safe Windows services (best effort — skips if non-admin)
    stopped_svcs = []
    svc_errors = []
    combined_svcs = list(dict.fromkeys(list(stop_services or []) + [s for s in (stop_win_services or []) if str(s).lower() in SAFE_WIN_SERVICE_NAMES]))
    for svc_name in combined_svcs:
        if not _is_safe_service_name(svc_name):
            continue
        low = svc_name.lower()
        if any(p in low for p in PROTECTED_SERVICE_RE):
            continue
        r = subprocess.run(
            [_ps_exe(), "-NoProfile", "-Command", f"Stop-Service -Name '{svc_name}' -Force -ErrorAction Stop"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=0x08000000,
        )
        if r.returncode == 0:
            stopped_svcs.append(svc_name)
            if svc_name not in snap["stopped_services"]:
                snap["stopped_services"].append(svc_name)
        else:
            svc_errors.append(svc_name)

    # 3b. Optional real explorer.exe suspension (Razer Cortex Specials -> explorer.exe)
    explorer_closed = False
    if "kill_explorer" in want_ids and is_explorer_running():
        snap["explorer_closed"] = True
        save_snapshot(snapshot_path, snap)  # Persist BEFORE killing explorer so crash recovery always works
        rk = subprocess.run(["taskkill", "/F", "/IM", "explorer.exe"], capture_output=True, creationflags=0x08000000)
        if rk.returncode == 0:
            explorer_closed = True
            tweaks_applied.append("بستن موقت explorer.exe")
        else:
            snap["explorer_closed"] = False

    # 4. Flush DNS
    dns_flushed = False
    if "flush_dns" in want_ids:
        r = subprocess.run(["ipconfig", "/flushdns"], capture_output=True, creationflags=0x08000000)
        dns_flushed = r.returncode == 0
        if dns_flushed:
            tweaks_applied.append("پاکسازی کش DNS")

    # 5. Clear clipboard
    clip_cleared = False
    if "clear_clipboard" in want_ids:
        clip_cleared = clear_clipboard()
        if clip_cleared:
            tweaks_applied.append("خالی کردن کلیپ‌بورد")

    # 6. Switch Power Plan to Gaming
    power_switched = False
    if "power_plan" in want_ids:
        pr = activate_gaming_power_plan(settings.get("gaming_power_plan_guid", ""))
        power_switched = bool(pr.get("ok"))
        if power_switched:
            tweaks_applied.append("پاورپلن گیمینگ")

    # 7. Real Win32 RAM trim
    trimmed = 0
    if "ram_trim" in want_ids:
        ram_res = optimize_ram(trigger_source=trigger_source)
        trimmed = int(ram_res.get("processes_trimmed") or 0)
        tweaks_applied.append("آزادسازی رم")

    after_mem = get_memory_stats()
    freed_mb = round(max(0.0, before_mem["used_mb"] - after_mem["used_mb"]), 1)

    save_snapshot(snapshot_path, snap)

    return {
        "ok": True,
        "is_boosted": True,
        "trigger_source": trigger_source,
        "freed_mb": freed_mb,
        "before_used_mb": before_mem["used_mb"],
        "after_used_mb": after_mem["used_mb"],
        "before_percent": before_mem["percent"],
        "after_percent": after_mem["percent"],
        "total_mb": after_mem["total_mb"],
        "avail_mb": after_mem["avail_mb"],
        "processes_trimmed": trimmed,
        "closed_apps": closed_count,
        "stopped_services": stopped_svcs,
        "service_admin_required": len(svc_errors),
        "explorer_closed": explorer_closed,
        "dns_flushed": dns_flushed,
        "clipboard_cleared": clip_cleared,
        "power_switched": power_switched,
        "tweaks_applied": tweaks_applied,
        "tweaks_count": len(tweaks_applied),
    }


def restore_cortex_boost(snapshot_path: Path) -> Dict[str, Any]:
    """Faithfully restores every registry key, Power Plan, and stopped service from boost_snapshot.json."""
    snap = load_snapshot(snapshot_path)
    restored_keys = 0
    restored_svcs = []
    power_restored = False
    explorer_restored = False

    if snap:
        for entry in snap.get("reg_backup", []):
            subkey = entry["subkey"]
            name = entry["name"]
            if entry.get("existed"):
                if _write_reg_value(winreg.HKEY_CURRENT_USER, subkey, name, int(entry["old_type"]), entry["old_val"]):
                    restored_keys += 1
            else:
                if _delete_reg_value(winreg.HKEY_CURRENT_USER, subkey, name):
                    restored_keys += 1
        _refresh_shell()

        prev_guid = snap.get("previous_power_guid", "")
        if prev_guid:
            pr = set_power_plan(prev_guid)
            power_restored = bool(pr.get("ok"))
        else:
            pr = restore_previous_power_plan()
            power_restored = bool(pr.get("ok"))

        for svc in snap.get("stopped_services", []):
            if not _is_safe_service_name(svc):
                continue
            r = subprocess.run(
                [_ps_exe(), "-NoProfile", "-Command", f"Start-Service -Name '{svc}' -ErrorAction Stop"],
                capture_output=True, creationflags=0x08000000,
            )
            if r.returncode == 0:
                restored_svcs.append(svc)

        if snap.get("explorer_closed") or not is_explorer_running():
            explorer_restored = restart_explorer_process()

        snap["active"] = False
        try:
            snapshot_path.unlink()
        except Exception:
            save_snapshot(snapshot_path, snap)
    else:
        pr = restore_previous_power_plan()
        power_restored = bool(pr.get("ok"))
        if not is_explorer_running():
            explorer_restored = restart_explorer_process()

    return {
        "ok": True,
        "is_boosted": False,
        "restored_keys": restored_keys,
        "restored_services": restored_svcs,
        "power_restored": power_restored,
        "explorer_restored": explorer_restored,
    }
