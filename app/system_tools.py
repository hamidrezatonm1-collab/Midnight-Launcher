"""Native Windows system integrations: CPU, drives, Power Plans, DS4Windows/ViGEmBus, Wise Auto Shutdown, FPS/HUD Overlay, Save Backups."""
import ctypes
from ctypes import wintypes
import os
import re
import shutil
import subprocess
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DS4WINDOWS_CANDIDATES = [
    r"C:\Program Files\DS4Windows\DS4Windows.exe",
    r"C:\Program Files (x86)\DS4Windows\DS4Windows.exe",
]
VIGEM_DIR = Path(r"C:\Program Files\Nefarius Software Solutions\ViGEm Bus Driver")
RTSS_PATH = r"C:\Program Files (x86)\RivaTuner Statistics Server\RTSS.exe"
RTSS_GLOBAL_PROFILE = Path(r"C:\Program Files (x86)\RivaTuner Statistics Server\Profiles\Global")
RTSS_URL = "https://ftp.nluug.nl/pub/games/PC/guru3d/afterburner/[Guru3D]-RTSSSetup737Build28314.zip"
RTSS_SHA256 = "9b084a8cb3e53ec1a673894d0b66e22b16c9fd8785636b020b2d422f3f2a820e"


def clear_rtss_osd() -> bool:
    """Immediately wipes all MidnightLauncher OSD slots in RTSSSharedMemoryV2 so F9 ALWAYS hides FPS!"""
    import mmap
    import struct
    try:
        with mmap.mmap(-1, 36, tagname="RTSSSharedMemoryV2", access=mmap.ACCESS_READ) as hdr:
            sig, ver, _, _, _, osd_sz, osd_off, osd_cnt, _ = struct.unpack("<9I", hdr[:36])
        if sig != 0x52545353 or ver < 0x00020000 or osd_sz == 0 or osd_cnt == 0:
            return False
        total_len = osd_off + (min(osd_cnt, 32) * osd_sz)
        with mmap.mmap(-1, total_len, tagname="RTSSSharedMemoryV2", access=mmap.ACCESS_WRITE) as mm:
            changed = False
            for i in range(1, min(osd_cnt, 32)):
                off = osd_off + i * osd_sz
                owner = mm[off + 256: off + 512].split(b"\x00", 1)[0]
                if owner == b"MidnightLauncher":
                    mm[off: off + 256] = b"\x00" * 256
                    mm[off + 256: off + 512] = b"\x00" * 256
                    if ver >= 0x00020007 and osd_sz >= 4608:
                        mm[off + 512: off + 4608] = b"\x00" * 4096
                    changed = True
            if changed:
                frame = struct.unpack("<I", mm[32:36])[0]
                mm[32:36] = struct.pack("<I", (frame + 1) & 0xFFFFFFFF)
            return True
    except Exception:
        return False


def _hex_to_rtss_bgr(hex_color: str) -> str:
    h = (hex_color or "#22c55e").strip().lstrip("#")
    if len(h) != 6:
        h = "22c55e"
    try:
        r, g, b = h[0:2], h[2:4], h[4:6]
        int(h, 16)
        return f"00{b}{g}{r}".upper()
    except Exception:
        return "005EC522"


def apply_rtss_profile(corner: str = "top-left", fps_size: int = 1, fps_color: str = "#22c55e") -> bool:
    """Applies corner, crisp size (ZoomRatio), and color directly to RTSS Global profile and reloads RTSS."""
    if not RTSS_GLOBAL_PROFILE.is_file():
        return False
    pos_map = {
        "top-left": ("1", "1"),
        "top-right": ("-1", "1"),
        "bottom-left": ("1", "-1"),
        "bottom-right": ("-1", "-1"),
    }
    px, py = pos_map.get(corner, ("1", "1"))
    zr = str(max(1, min(3, int(fps_size or 1))))
    bgr = _hex_to_rtss_bgr(fps_color)
    updates = {
        "EnableOSD": "1",
        "EnableStat": "0",
        "PositionX": px,
        "PositionY": py,
        "ZoomRatio": zr,
        "BaseColor": bgr,
        "EnableBgnd": "1",
        "EnableFill": "0",
    }
    try:
        raw = RTSS_GLOBAL_PROFILE.read_text(encoding="utf-8", errors="ignore")
        lines = raw.splitlines()
        new_lines = []
        seen = set()
        changed = False
        for ln in lines:
            if "=" in ln and not ln.strip().startswith("["):
                k, old_v = ln.split("=", 1)
                ks = k.strip()
                if ks in updates:
                    seen.add(ks)
                    if old_v.strip() != updates[ks]:
                        changed = True
                    new_lines.append(f"{ks}={updates[ks]}")
                    continue
            new_lines.append(ln)
        if changed:
            RTSS_GLOBAL_PROFILE.write_text("\r\n".join(new_lines) + "\r\n", encoding="utf-8")
            # Reload RTSS cleanly so new corner/ZoomRatio takes effect immediately!
            if _is_rtss_running():
                subprocess.run(["taskkill", "/F", "/IM", "RTSS.exe"], capture_output=True, creationflags=0x08000000)
                time.sleep(0.45)
                ensure_rtss_running()
        return True
    except Exception:
        return False

_prev_cpu = None
_overlay_proc: Optional[subprocess.Popen] = None
_saved_power_guid: Optional[str] = None
_drives_cache: Tuple[float, List[Dict[str, Any]]] = (0.0, [])
_power_cache: Tuple[float, Dict[str, Any]] = (0.0, {})


class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


def _ft_to_int(ft: FILETIME) -> int:
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


def get_cpu_percent() -> int:
    """Returns real system CPU utilization percentage via Win32 GetSystemTimes."""
    global _prev_cpu
    idle, kernel, user = FILETIME(), FILETIME(), FILETIME()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        return 0
    cur = (_ft_to_int(idle), _ft_to_int(kernel), _ft_to_int(user))
    if _prev_cpu is None:
        _prev_cpu = cur
        return 0
    di = cur[0] - _prev_cpu[0]
    dk = cur[1] - _prev_cpu[1]
    du = cur[2] - _prev_cpu[2]
    _prev_cpu = cur
    total = dk + du
    if total <= 0:
        return 0
    busy = max(0, total - di)
    return int(round(min(100.0, (busy * 100.0) / total)))


def get_drives_info(force: bool = False) -> List[Dict[str, Any]]:
    global _drives_cache
    now = time.time()
    if not force and _drives_cache[1] and (now - _drives_cache[0]) < 30.0:
        return _drives_cache[1]
    out = []
    for letter in "CDEFGHIJ":
        root = f"{letter}:\\"
        if not Path(root).exists():
            continue
        try:
            u = shutil.disk_usage(root)
            total_gb = round(u.total / (1024 ** 3), 1)
            free_gb = round(u.free / (1024 ** 3), 1)
            used_pct = int(round(((u.total - u.free) * 100.0) / max(1, u.total)))
            out.append({
                "drive": f"{letter}:",
                "total_gb": total_gb,
                "free_gb": free_gb,
                "used_percent": used_pct,
            })
        except Exception:
            continue
    _drives_cache = (now, out)
    return out


def _hidden_run(cmd: List[str], timeout: int = 8) -> str:
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=0x08000000,
        )
        return r.stdout or ""
    except Exception:
        return ""


# Official Microsoft Windows Power Plan base GUIDs
ULTIMATE_BASE_GUID = "e9a42b02-d5df-448d-aa00-03f14749eb61"
HIGH_BASE_GUID = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
BALANCED_BASE_GUID = "381b4222-f694-41f0-9685-ff5bb260df2e"

# Official Windows subgroup / setting GUIDs
SUB_PROCESSOR = "54533251-82be-4824-96c1-47b60b740d00"
PROCTHROTTLEMIN = "893dee8e-2bef-41e0-89c6-b55d0929964c"
PROCTHROTTLEMAX = "bc5038f7-23e0-4960-96da-33abaf5935ec"
PERFBOOSTMODE = "be337238-0d82-4146-a960-4f3749d470c7"   # 0=Off, 2=Aggressive, 3=EffEnabled, 4=EffAggressive
CPMINCORES = "0cc5b647-c1df-4637-891a-dec35c318583"      # Core Parking Min %
SUB_PCIEXPRESS = "501a4d13-42af-4429-9fd1-a8218c268e20"
ASPM = "ee12f906-d277-404b-b6da-e5fa1a576df5"            # 0=Off, 1=Moderate
SUB_USB = "2a737441-1930-4402-8d77-b2bebba308a3"
USBSELECTIVE = "48e6b7a6-50f5-4782-a5d4-53bb8f07e226"    # 0=Disabled
SUB_DISK = "0012ee47-9041-4b5d-9b77-535fba8b1442"
DISKIDLE = "6738e2c4-e8a5-4a42-b16a-e040e769756e"        # 0=Never
SUB_VIDEO = "7516b95f-f776-4464-8c53-06167f40cc99"
VIDEOIDLE = "3c0bc021-c8a8-4e07-a973-6b14cbcb2b7e"       # 0=Never

ADVANCED_POWER_PRESETS = [
    {
        "id": "ultra_esports",
        "name": "Midnight Ultra Esports",
        "title": "Ultra Esports ⚡",
        "desc": "حداکثر FPS و کمترین تاخیر ورودی (CPU 100%، بدون Core Parking، PCIe/USB بدون صرفه‌جویی)",
        "tag": "رقابتی / حداکثر FPS",
        "base": BALANCED_BASE_GUID,
        "ac_settings": [
            (SUB_PROCESSOR, PROCTHROTTLEMIN, 100),
            (SUB_PROCESSOR, PROCTHROTTLEMAX, 100),
            (SUB_PROCESSOR, PERFBOOSTMODE, 2),
            (SUB_PROCESSOR, CPMINCORES, 100),
            (SUB_PCIEXPRESS, ASPM, 0),
            (SUB_USB, USBSELECTIVE, 0),
            (SUB_DISK, DISKIDLE, 0),
            (SUB_VIDEO, VIDEOIDLE, 0),
        ],
    },
    {
        "id": "ultimate_max",
        "name": "Midnight Ultimate Max",
        "title": "Ultimate Max 🔥",
        "desc": "بر پایه Microsoft Ultimate Performance — حذف کامل تاخیرهای لحظه‌ای و بیشترین ثبات فریم",
        "tag": "ثبات فریم / AAA سنگین",
        "base": BALANCED_BASE_GUID,
        "ac_settings": [
            (SUB_PROCESSOR, PROCTHROTTLEMIN, 100),
            (SUB_PROCESSOR, PROCTHROTTLEMAX, 100),
            (SUB_PROCESSOR, PERFBOOSTMODE, 2),
            (SUB_PROCESSOR, CPMINCORES, 100),
            (SUB_PCIEXPRESS, ASPM, 0),
            (SUB_USB, USBSELECTIVE, 0),
            (SUB_DISK, DISKIDLE, 0),
            (SUB_VIDEO, VIDEOIDLE, 0),
        ],
    },
    {
        "id": "balanced_pro",
        "name": "Midnight Balanced Pro",
        "title": "Balanced Pro ⚖️",
        "desc": "تعادل هوشمند سرعت و دما — Efficient Aggressive Boost، نصف هسته‌ها آماده، بدون وقفه USB/PCIe",
        "tag": "گیمینگ روزانه و خنک",
        "base": BALANCED_BASE_GUID,
        "ac_settings": [
            (SUB_PROCESSOR, PROCTHROTTLEMIN, 50),
            (SUB_PROCESSOR, PROCTHROTTLEMAX, 100),
            (SUB_PROCESSOR, PERFBOOSTMODE, 4),
            (SUB_PROCESSOR, CPMINCORES, 50),
            (SUB_PCIEXPRESS, ASPM, 0),
            (SUB_USB, USBSELECTIVE, 0),
            (SUB_DISK, DISKIDLE, 0),
        ],
    },
    {
        "id": "thermal_safe",
        "name": "Midnight Thermal Safe",
        "title": "Thermal Safe ❄️",
        "desc": "مخصوص لپ‌تاپ در بازی طولانی — سقف CPU روی 99% برای کاهش شدید دما و جلوگیری از Thermal Throttling",
        "tag": "لپ‌تاپ / دمای پایین",
        "base": BALANCED_BASE_GUID,
        "ac_settings": [
            (SUB_PROCESSOR, PROCTHROTTLEMIN, 25),
            (SUB_PROCESSOR, PROCTHROTTLEMAX, 99),
            (SUB_PROCESSOR, PERFBOOSTMODE, 3),
            (SUB_PROCESSOR, CPMINCORES, 50),
            (SUB_PCIEXPRESS, ASPM, 1),
            (SUB_USB, USBSELECTIVE, 0),
        ],
    },
]


def _extract_guid(txt: str) -> str:
    m = re.search(r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})", txt or "")
    return m.group(1) if m else ""


def _build_preset_status(plans: List[Dict[str, Any]], active_guid: str) -> List[Dict[str, Any]]:
    by_name = {p["name"].strip().lower(): p for p in plans}
    out = []
    for pr in ADVANCED_POWER_PRESETS:
        existing = by_name.get(pr["name"].lower())
        guid = existing["guid"] if existing else ""
        out.append({
            "id": pr["id"],
            "name": pr["name"],
            "title": pr["title"],
            "desc": pr["desc"],
            "tag": pr["tag"],
            "installed_guid": guid,
            "is_active": bool(guid and guid.lower() == (active_guid or "").lower()),
        })
    return out


def list_power_plans(force: bool = False) -> Dict[str, Any]:
    global _power_cache
    now = time.time()
    if not force and _power_cache[1] and (now - _power_cache[0]) < 20.0:
        return _power_cache[1]
    raw = _hidden_run(["powercfg", "/list"])
    plans = []
    active_guid = ""
    for line in raw.splitlines():
        m = re.search(r"Power Scheme GUID:\s*([0-9a-fA-F\-]+)\s*\(([^)]+)\)\s*(\*?)", line)
        if m:
            guid, name, star = m.group(1), m.group(2).strip(), m.group(3).strip()
            is_active = star == "*"
            if is_active:
                active_guid = guid
            plans.append({
                "guid": guid,
                "name": name,
                "active": is_active,
                "is_custom": name.lower().startswith("midnight "),
            })
    rec = ""
    for p in plans:
        low = p["name"].lower()
        if any(k in low for k in ("ultra esports", "ultimate max", "xtreme", "gaming", "ultimate", "high")):
            rec = p["guid"]
            break
    result = {
        "plans": plans,
        "active_guid": active_guid,
        "recommended_gaming_guid": rec,
        "advanced_presets": _build_preset_status(plans, active_guid),
    }
    _power_cache = (now, result)
    return result


def apply_advanced_power_preset(preset_id: str) -> Dict[str, Any]:
    """Creates (or reuses) a real Windows gaming Power Plan with tuned powercfg indices and activates it."""
    preset = next((p for p in ADVANCED_POWER_PRESETS if p["id"] == preset_id), None)
    if not preset:
        return {"ok": False, "error": "پاورپلن انتخاب‌شده نامعتبر است."}

    info = list_power_plans(force=True)
    target_guid = ""
    for p in info["plans"]:
        if p["name"].strip().lower() == preset["name"].lower():
            target_guid = p["guid"]
            break

    if not target_guid:
        # Clone preferred Microsoft base (fall back cleanly to High / Balanced / active GUID)
        for base in (preset["base"], HIGH_BASE_GUID, BALANCED_BASE_GUID, info.get("active_guid") or ""):
            if not base:
                continue
            r = subprocess.run(
                ["powercfg", "/duplicatescheme", base],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                creationflags=0x08000000,
            )
            g = _extract_guid((r.stdout or "") + " " + (r.stderr or ""))
            if r.returncode == 0 and g:
                target_guid = g
                break
        if not target_guid:
            return {"ok": False, "error": "امکان ساخت پاورپلن جدید در این سیستم وجود نداشت."}
        subprocess.run(
            ["powercfg", "/changename", target_guid, preset["name"], preset["desc"]],
            capture_output=True, creationflags=0x08000000,
        )

    # Apply real official AC power settings (safely ignore unsupported indices on specific CPUs)
    applied = 0
    for sub, setting, val in preset["ac_settings"]:
        rr = subprocess.run(
            ["powercfg", "/setacvalueindex", target_guid, sub, setting, str(int(val))],
            capture_output=True, creationflags=0x08000000,
        )
        if rr.returncode == 0:
            applied += 1

    res = set_power_plan(target_guid)
    return {
        "ok": bool(res.get("ok")),
        "guid": target_guid,
        "preset_id": preset["id"],
        "name": preset["name"],
        "applied_settings": applied,
        **res,
    }


def delete_custom_power_plan(guid: str) -> Dict[str, Any]:
    """Safely deletes only custom Midnight* power plans."""
    if not guid or not re.match(r"^[0-9a-fA-F\-]{30,40}$", guid):
        return {"ok": False, "error": "شناسه پاورپلن نامعتبر است."}
    info = list_power_plans(force=True)
    target = next((p for p in info["plans"] if p["guid"].lower() == guid.lower()), None)
    if not target or not target.get("is_custom"):
        return {"ok": False, "error": "فقط پاورپلن‌های ساخته‌شده توسط Midnight Launcher قابل حذف هستند."}
    if info["active_guid"].lower() == guid.lower():
        fallback = next((p["guid"] for p in info["plans"] if p["guid"].lower() != guid.lower()), BALANCED_BASE_GUID)
        set_power_plan(fallback)
    subprocess.run(["powercfg", "/delete", guid], capture_output=True, creationflags=0x08000000)
    return {"ok": True, **list_power_plans(force=True)}


def set_power_plan(guid: str) -> Dict[str, Any]:
    if not guid or not re.match(r"^[0-9a-fA-F\-]{30,40}$", guid):
        return {"ok": False, "error": "شناسه Power Plan نامعتبر است."}
    subprocess.run(["powercfg", "/setactive", guid], creationflags=0x08000000, capture_output=True)
    info = list_power_plans(force=True)
    ok = info["active_guid"].lower() == guid.lower()
    return {"ok": ok, **info}


def activate_gaming_power_plan(preferred_guid: str = "") -> Dict[str, Any]:
    global _saved_power_guid
    info = list_power_plans()
    target = preferred_guid or info.get("recommended_gaming_guid") or ""
    if not target:
        return {"ok": False, "reason": "no_gaming_plan"}
    if info["active_guid"].lower() == target.lower():
        return {"ok": True, "already_active": True, "guid": target}
    _saved_power_guid = info["active_guid"]
    res = set_power_plan(target)
    return {"ok": res["ok"], "guid": target, "previous_guid": _saved_power_guid}


def restore_previous_power_plan() -> Dict[str, Any]:
    global _saved_power_guid
    if not _saved_power_guid:
        return {"ok": False, "reason": "nothing_saved"}
    prev = _saved_power_guid
    _saved_power_guid = None
    return set_power_plan(prev)


def get_controller_tools_status() -> Dict[str, Any]:
    ds4_path = ""
    for c in DS4WINDOWS_CANDIDATES:
        if Path(c).is_file():
            ds4_path = c
            break
    if not ds4_path:
        la = Path(os.environ.get("LOCALAPPDATA", "")) / "DS4Windows" / "DS4Windows.exe"
        if la.is_file():
            ds4_path = str(la)
    return {
        "ds4windows_installed": bool(ds4_path),
        "ds4windows_path": ds4_path,
        "vigem_installed": VIGEM_DIR.is_dir(),
        "rtss_installed": Path(RTSS_PATH).is_file(),
        "rtss_running": _is_rtss_running(),
    }


def _is_rtss_running() -> bool:
    try:
        from app.booster import _iter_processes
        for _, nm in _iter_processes():
            if (nm or "").lower() == "rtss.exe":
                return True
    except Exception:
        pass
    return False


def ensure_rtss_running() -> bool:
    if not Path(RTSS_PATH).is_file():
        return False
    if _is_rtss_running():
        return True
    try:
        subprocess.Popen([RTSS_PATH], cwd=str(Path(RTSS_PATH).parent), close_fds=True)
        time.sleep(0.8)
        return True
    except Exception:
        return False


def install_rtss_official() -> Dict[str, Any]:
    """Downloads verified official Guru3D RTSS 7.3.7 (SHA256 checked) and launches its installer."""
    import hashlib
    import tempfile
    import urllib.request
    if Path(RTSS_PATH).is_file():
        ensure_rtss_running()
        return {"ok": True, "already_installed": True, "message": "RTSS روی سیستمت نصب است و اجرا شد ✅"}
    tmp_dir = Path(tempfile.gettempdir()) / "midnight_rtss_install"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    zip_path = tmp_dir / "RTSSSetup737.zip"
    try:
        r = subprocess.run(
            ["curl.exe", "-L", "-sS", "--max-time", "90", "-g", "-o", str(zip_path), RTSS_URL],
            capture_output=True, text=True, creationflags=0x08000000, timeout=100,
        )
        if r.returncode != 0 or not zip_path.is_file():
            return {"ok": False, "error": "دانلود RTSS ناموفق بود. اینترنت را بررسی کنید."}
        digest = hashlib.sha256(zip_path.read_bytes()).hexdigest().lower()
        if digest != RTSS_SHA256:
            zip_path.unlink(missing_ok=True)
            return {"ok": False, "error": "تایید امنیتی SHA256 فایل RTSS ناموفق بود."}
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(tmp_dir)
        setup = next(tmp_dir.glob("*.exe"), None)
        if not setup:
            return {"ok": False, "error": "فایل نصب داخل آرشیو RTSS پیدا نشد."}
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", str(setup), "", str(tmp_dir), 1)
        if rc <= 32:
            return {"ok": False, "error": "اجرای نصاب RTSS لغو شد."}
        return {"ok": True, "message": "نصاب رسمی RTSS 7.3.7 باز شد! بعد از نصب، Midnight Launcher خودکار به آن وصل می‌شود."}
    except Exception as e:
        return {"ok": False, "error": f"خطا در نصب RTSS: {e}"}


def launch_ds4windows() -> Dict[str, Any]:
    st = get_controller_tools_status()
    if not st["ds4windows_path"]:
        return {"ok": False, "error": "DS4Windows روی سیستم پیدا نشد."}
    try:
        subprocess.Popen(
            [st["ds4windows_path"]],
            cwd=str(Path(st["ds4windows_path"]).parent),
            close_fds=True,
        )
        return {"ok": True, "path": st["ds4windows_path"]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def is_overlay_running() -> bool:
    global _overlay_proc
    if _overlay_proc is not None and _overlay_proc.poll() is None:
        return True
    return False


OVERLAY_CORNERS = ["top-left", "top-right", "bottom-right", "bottom-left"]
OVERLAY_CORNER_LABELS = {
    "top-left": "بالا-چپ",
    "top-right": "بالا-راست",
    "bottom-right": "پایین-راست",
    "bottom-left": "پایین-چپ",
}


def toggle_fps_overlay(
    install_root: Path,
    enable: Optional[bool] = None,
    corner: str = "top-left",
    style: str = "full",
    opacity: int = 84,
    restart_if_running: bool = False,
    target_exe: str = "",
    gpu_enabled: bool = False,
    fps_color: str = "#22c55e",
    fps_size: int = 1,
) -> Dict[str, Any]:
    global _overlay_proc
    running = is_overlay_running()
    want = (not running) if enable is None else bool(enable)

    if (not want) or (restart_if_running and running):
        if _overlay_proc is not None and _overlay_proc.poll() is None:
            try:
                _overlay_proc.terminate()
                _overlay_proc.wait(timeout=1.5)
            except Exception:
                try:
                    _overlay_proc.kill()
                except Exception:
                    pass
        _overlay_proc = None
        try:
            subprocess.run(["taskkill", "/F", "/IM", "FpsOverlay.exe"], capture_output=True, creationflags=0x08000000)
            subprocess.run(["taskkill", "/F", "/IM", "PresentMon.exe"], capture_output=True, creationflags=0x08000000)
            subprocess.run(["logman", "stop", "MyHubFPS", "-ets"], capture_output=True, creationflags=0x08000000)
        except Exception:
            pass
        # Always wipe RTSS OSD slot immediately so F9 turns FPS OFF in <5ms!
        clear_rtss_osd()
        if not want:
            return {"ok": True, "running": False, "corner": corner, "style": style, "opacity": opacity}

    exe = install_root / "FpsOverlay.exe"
    if not exe.is_file():
        return {"ok": False, "running": False, "error": "فایل FpsOverlay.exe پیدا نشد."}
    if is_overlay_running() and not restart_if_running:
        return {"ok": True, "running": True, "corner": corner, "style": style, "opacity": opacity}

    # Prevent duplicate FpsOverlay.exe instances
    try:
        subprocess.run(["taskkill", "/F", "/IM", "FpsOverlay.exe"], capture_output=True, creationflags=0x08000000)
    except Exception:
        pass

    safe_corner = corner if corner in OVERLAY_CORNERS else "top-left"
    safe_style = style if style in ("full", "compact") else "full"
    safe_op = str(max(35, min(100, int(opacity or 84))))
    safe_color = (fps_color or "#22c55e").strip()
    if not safe_color.startswith("#") or len(safe_color) != 7:
        safe_color = "#22c55e"
    safe_size = max(1, min(3, int(fps_size or 1)))

    # Apply profile & start RTSS when installed so FPS works on 100% of games with crisp size/corner!
    if Path(RTSS_PATH).is_file():
        ensure_rtss_running()
        apply_rtss_profile(safe_corner, safe_size, safe_color)
        clear_rtss_osd()

    cmd = [
        str(exe), safe_corner, safe_style, safe_op,
        Path(target_exe).name if target_exe else "game.exe",
        "gpu=0",
        f"color={safe_color}",
        f"size={safe_size}",
    ]
    try:
        _overlay_proc = subprocess.Popen(
            cmd,
            cwd=str(install_root),
            close_fds=True,
        )
        return {"ok": True, "running": True, "corner": safe_corner, "fps_color": safe_color, "fps_size": safe_size}
    except Exception as e:
        return {"ok": False, "running": False, "error": str(e)}


def cycle_overlay_corner(
    install_root: Path,
    current_corner: str = "top-left",
    style: str = "full",
    opacity: int = 84,
    fps_color: str = "#22c55e",
    fps_size: int = 1,
) -> Dict[str, Any]:
    try:
        idx = OVERLAY_CORNERS.index(current_corner)
    except ValueError:
        idx = 0
    next_corner = OVERLAY_CORNERS[(idx + 1) % len(OVERLAY_CORNERS)]
    res = toggle_fps_overlay(
        install_root,
        enable=True,
        corner=next_corner,
        style=style,
        opacity=opacity,
        restart_if_running=True,
        fps_color=fps_color,
        fps_size=fps_size,
    )
    res["corner"] = next_corner
    res["corner_label"] = OVERLAY_CORNER_LABELS.get(next_corner, next_corner)
    return res


# Safe Pre-Game Kill Switch: never list critical OS/host processes
KILL_PROTECTED = {
    "system", "idle", "registry", "smss.exe", "csrss.exe", "wininit.exe",
    "services.exe", "lsass.exe", "svchost.exe", "winlogon.exe", "dwm.exe",
    "fontdrvhost.exe", "explorer.exe", "audiodg.exe", "memory compression",
    "sihost.exe", "ctfmon.exe", "shellexperiencehost.exe", "startmenuexperiencehost.exe",
    "taskhostw.exe", "runtimebroker.exe", "searchhost.exe", "applicationframehost.exe",
    "securityhealthservice.exe", "securityhealthsystray.exe", "defender", "msmpeng.exe",
    "my hub.exe", "fpsoverlay.exe", "python.exe", "pythonw.exe", "msedge.exe",
    "ds4windows.exe", "rtss.exe", "nvcontainer.exe", "nvidia overlay.exe",
    "powershell.exe", "cmd.exe", "conhost.exe", "windowsterminal.exe",
}

KILL_FRIENDLY_LABELS = {
    "chrome.exe": "Google Chrome",
    "firefox.exe": "Mozilla Firefox",
    "brave.exe": "Brave Browser",
    "opera.exe": "Opera",
    "discord.exe": "Discord",
    "telegram.exe": "Telegram",
    "spotify.exe": "Spotify",
    "whatsapp.exe": "WhatsApp",
    "teams.exe": "Microsoft Teams",
    "slack.exe": "Slack",
    "obs64.exe": "OBS Studio",
    "code.exe": "VS Code",
    "steamwebhelper.exe": "Steam Web Helper",
    "epicwebhelper.exe": "Epic Web Helper",
    "onedrive.exe": "OneDrive",
    "dropbox.exe": "Dropbox",
    "idman.exe": "Internet Download Manager",
    "vlc.exe": "VLC Player",
}


def list_killable_apps(limit: int = 16) -> List[Dict[str, Any]]:
    from app.booster import _iter_processes, PROCESS_MEMORY_COUNTERS, PROCESS_QUERY_LIMITED_INFORMATION, PROCESS_VM_READ, kernel32, psapi

    grouped: Dict[str, Dict[str, Any]] = {}
    for pid, name in _iter_processes():
        if pid <= 4 or not name:
            continue
        low = name.lower()
        if low in KILL_PROTECTED or low.startswith("system"):
            continue
        h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, pid)
        if not h:
            continue
        try:
            pmc = PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(pmc)
            if psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
                mb = pmc.WorkingSetSize / (1024 * 1024)
                if low not in grouped:
                    grouped[low] = {
                        "exe": name,
                        "label": KILL_FRIENDLY_LABELS.get(low, Path(name).stem),
                        "mb": 0.0,
                        "count": 0,
                        "is_recommended": low in KILL_FRIENDLY_LABELS,
                    }
                grouped[low]["mb"] += mb
                grouped[low]["count"] += 1
        finally:
            kernel32.CloseHandle(h)

    # Filter out tiny background stubs (<15MB unless explicitly known user app)
    items = [v for v in grouped.values() if v["mb"] >= 15.0 or v["is_recommended"]]
    items.sort(key=lambda x: (not x["is_recommended"], -x["mb"]))
    for it in items:
        it["mb"] = round(it["mb"], 1)
    return items[:limit]


def kill_selected_apps(exe_names: List[str]) -> Dict[str, Any]:
    from app.booster import get_memory_stats
    before = get_memory_stats()
    killed = 0
    closed_names = []
    for raw in exe_names or []:
        name = Path(str(raw).strip()).name
        if not name or name.lower() in KILL_PROTECTED:
            continue
        r = subprocess.run(
            ["taskkill", "/F", "/IM", name],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=0x08000000,
        )
        if r.returncode == 0:
            killed += 1
            closed_names.append(name)
    time.sleep(0.35)
    after = get_memory_stats()
    freed_mb = round(max(0.0, before["used_mb"] - after["used_mb"]), 1)
    return {
        "ok": True,
        "killed_count": killed,
        "closed": closed_names,
        "freed_mb": freed_mb,
        "memory": after,
    }


def compute_gamer_profile(items: List[Dict[str, Any]], settings: Dict[str, Any], boost_logs: List[Dict[str, Any]]) -> Dict[str, Any]:
    games = [x for x in items if x.get("kind") == "game"]
    launchers = [x for x in items if x.get("kind") == "launcher"]
    software = [x for x in items if x.get("kind") == "software"]
    completed = [x for x in games if x.get("status") == "completed"]
    total_play_sec = sum(int(x.get("playtime_seconds") or 0) for x in games)
    total_play_hrs = total_play_sec / 3600.0
    total_launches = sum(int(x.get("launch_count") or 0) for x in items)
    total_boosts = len(boost_logs or [])

    # Transparent, motivating XP formula
    xp = (
        len(games) * 40
        + len(completed) * 250
        + int(total_play_hrs * 120)
        + total_launches * 15
        + len(software) * 15
        + total_boosts * 25
    )
    level = max(1, (xp // 500) + 1)
    xp_in_level = xp % 500
    xp_pct = int(round((xp_in_level * 100.0) / 500.0))

    if level >= 20:
        rank = "اسطوره گیمینگ 👑"
    elif level >= 12:
        rank = "افسانه‌ای 🔥"
    elif level >= 8:
        rank = "استاد گیم ⚡"
    elif level >= 5:
        rank = "گیمر حرفه‌ای 💎"
    elif level >= 3:
        rank = "بازیکن باتجربه 🛡"
    else:
        rank = "تازه‌کار 🎯"

    badges = [
        {"id": "first_game", "icon": "🎮", "title": "شروع ماجراجویی", "desc": "حداقل ۱ بازی در کتابخانه", "unlocked": len(games) >= 1},
        {"id": "collector_10", "icon": "🏆", "title": "کلکسیونر حرفه‌ای", "desc": "۱۰ بازی یا بیشتر", "unlocked": len(games) >= 10},
        {"id": "finisher", "icon": "✅", "title": "تمام‌کننده", "desc": "تکمیل حداقل ۱ بازی", "unlocked": len(completed) >= 1},
        {"id": "hours_5", "icon": "⏱", "title": "ماراثون گیم", "desc": "۵ ساعت مجموع بازی", "unlocked": total_play_hrs >= 5},
        {"id": "booster", "icon": "⚡", "title": "شکارچی رم", "desc": "حداقل ۱ بار Boost رم", "unlocked": total_boosts >= 1},
        {"id": "launcher_hub", "icon": "🚀", "title": "هاب کامل", "desc": "۳ لانچر یا بیشتر", "unlocked": len(launchers) >= 3},
    ]

    return {
        "name": (settings.get("gamer_name") or "GAMER").strip() or "GAMER",
        "emoji": (settings.get("gamer_emoji") or "🎮").strip() or "🎮",
        "has_avatar": bool(settings.get("gamer_avatar") and Path(settings["gamer_avatar"]).is_file()),
        "xp": xp,
        "level": level,
        "xp_in_level": xp_in_level,
        "xp_next": 500,
        "xp_pct": xp_pct,
        "rank": rank,
        "badges": badges,
        "unlocked_badges": sum(1 for b in badges if b["unlocked"]),
        "total_games": len(games),
        "completed_games": len(completed),
        "total_playtime_seconds": total_play_sec,
        "total_launches": total_launches,
    }


def backup_save_folder(title: str, save_dir: str, backup_root: Path) -> Dict[str, Any]:
    sd = Path((save_dir or "").strip().strip('"'))
    if not sd.is_dir():
        return {"ok": False, "error": "پوشه سیو وجود ندارد."}
    backup_root.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^a-zA-Z0-9]+", "_", title).strip("_")[:40] or "game"
    stamp = time.strftime("%Y%m%d_%H%M%S")
    out_zip = backup_root / f"{safe}_{stamp}.zip"
    try:
        count = 0
        with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for p in sd.rglob("*"):
                if p.is_file():
                    zf.write(p, p.relative_to(sd).as_posix())
                    count += 1
        return {
            "ok": True,
            "path": str(out_zip),
            "files": count,
            "size_kb": round(out_zip.stat().st_size / 1024, 1),
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def list_save_backups(backup_root: Path) -> List[Dict[str, Any]]:
    if not backup_root.is_dir():
        return []
    out = []
    for p in sorted(backup_root.glob("*.zip"), key=lambda x: x.stat().st_mtime, reverse=True)[:30]:
        st = p.stat()
        out.append({
            "name": p.name,
            "path": str(p),
            "size_kb": round(st.st_size / 1024, 1),
            "created_at": int(st.st_mtime),
        })
    return out
