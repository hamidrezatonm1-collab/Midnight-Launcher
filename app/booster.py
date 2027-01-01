"""Razer Cortex-style native Windows Game Booster engine for MY HUB (Optimization / بهینه سازی)."""
import ctypes
from ctypes import wintypes
import gc
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


# Processes that should never be trimmed
SKIP_NAMES = {
    "system", "idle", "registry", "smss.exe", "csrss.exe", "wininit.exe",
    "services.exe", "lsass.exe", "svchost.exe", "winlogon.exe", "dwm.exe",
    "fontdrvhost.exe", "explorer.exe", "audiodg.exe", "memory compression",
    "sihost.exe", "ctfmon.exe", "shellexperiencehost.exe", "startmenuexperiencehost.exe",
    "my hub.exe", "fpsoverlay.exe",
}


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_uint64),
        ("ullAvailPhys", ctypes.c_uint64),
        ("ullTotalPageFile", ctypes.c_uint64),
        ("ullAvailPageFile", ctypes.c_uint64),
        ("ullTotalVirtual", ctypes.c_uint64),
        ("ullAvailVirtual", ctypes.c_uint64),
        ("sullAvailExtendedVirtual", ctypes.c_uint64),
    ]


class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


kernel32 = ctypes.windll.kernel32
psapi = ctypes.windll.psapi

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_SET_QUOTA = 0x0100
PROCESS_VM_READ = 0x0010
TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value


def get_memory_stats() -> Dict[str, Any]:
    ms = MEMORYSTATUSEX()
    ms.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
        return {"total_mb": 0, "used_mb": 0, "avail_mb": 0, "percent": 0}
    total_mb = ms.ullTotalPhys / (1024 * 1024)
    avail_mb = ms.ullAvailPhys / (1024 * 1024)
    used_mb = max(0.0, total_mb - avail_mb)
    return {
        "total_mb": round(total_mb, 1),
        "used_mb": round(used_mb, 1),
        "avail_mb": round(avail_mb, 1),
        "percent": int(ms.dwMemoryLoad),
    }


def _iter_processes():
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == INVALID_HANDLE_VALUE or snap == 0:
        return
    try:
        pe = PROCESSENTRY32W()
        pe.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        if not kernel32.Process32FirstW(snap, ctypes.byref(pe)):
            return
        while True:
            yield int(pe.th32ProcessID), pe.szExeFile
            if not kernel32.Process32NextW(snap, ctypes.byref(pe)):
                break
    finally:
        kernel32.CloseHandle(snap)


def get_top_processes(limit: int = 8) -> List[Dict[str, Any]]:
    grouped: Dict[str, Dict[str, Any]] = {}
    for pid, name in _iter_processes():
        if pid <= 4 or not name:
            continue
        h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, pid)
        if not h:
            continue
        try:
            pmc = PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(pmc)
            if psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
                mb = pmc.WorkingSetSize / (1024 * 1024)
                key = name.lower()
                if key not in grouped:
                    grouped[key] = {"name": name, "mb": 0.0, "count": 0}
                grouped[key]["mb"] += mb
                grouped[key]["count"] += 1
        finally:
            kernel32.CloseHandle(h)
    items = sorted(grouped.values(), key=lambda x: x["mb"], reverse=True)[:limit]
    for it in items:
        it["mb"] = round(it["mb"], 1)
    return items


def measure_temp_junk_mb() -> Dict[str, Any]:
    """Safely measures size of user %TEMP% files without modifying anything."""
    temp_dir = Path(tempfile.gettempdir())
    total_bytes = 0
    file_count = 0
    try:
        for p in temp_dir.rglob("*"):
            if file_count > 1200:
                break
            try:
                if p.is_file():
                    total_bytes += p.stat().st_size
                    file_count += 1
            except Exception:
                continue
    except Exception:
        pass
    return {"mb": round(total_bytes / (1024 * 1024), 1), "files": file_count}


def clean_temp_junk() -> Dict[str, Any]:
    """Safely deletes unlocked temporary files inside user %TEMP%."""
    temp_dir = Path(tempfile.gettempdir())
    freed_bytes = 0
    removed_files = 0
    try:
        for p in list(temp_dir.iterdir()):
            if "myhub" in p.name.lower() or "midnight" in p.name.lower():
                continue
            try:
                if p.is_file():
                    sz = p.stat().st_size
                    p.unlink()
                    freed_bytes += sz
                    removed_files += 1
            except Exception:
                continue
    except Exception:
        pass
    return {"cleaned_mb": round(freed_bytes / (1024 * 1024), 1), "removed_files": removed_files}


def clear_clipboard() -> bool:
    try:
        user32 = ctypes.windll.user32
        if user32.OpenClipboard(0):
            user32.EmptyClipboard()
            user32.CloseClipboard()
            return True
    except Exception:
        pass
    return False


def optimize_ram(
    trigger_source: str = "بهینه‌سازی",
    exclude_pids: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Safely trims working sets of user-accessible background processes and reports real MB freed."""
    exclude = set(exclude_pids or [])
    exclude.add(os.getpid())

    before = get_memory_stats()
    trimmed = 0

    for pid, name in _iter_processes():
        if pid <= 4 or pid in exclude:
            continue
        lname = (name or "").lower()
        if lname in SKIP_NAMES:
            continue
        h = kernel32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            continue
        try:
            ok = False
            try:
                if psapi.EmptyWorkingSet(h):
                    ok = True
            except Exception:
                pass
            if not ok:
                try:
                    if kernel32.SetProcessWorkingSetSize(h, ctypes.c_size_t(-1), ctypes.c_size_t(-1)):
                        ok = True
                except Exception:
                    pass
            if ok:
                trimmed += 1
        finally:
            kernel32.CloseHandle(h)

    gc.collect()
    time.sleep(0.25)
    after = get_memory_stats()
    freed_mb = round(max(0.0, before["used_mb"] - after["used_mb"]), 1)

    return {
        "ok": True,
        "trigger_source": trigger_source,
        "freed_mb": freed_mb,
        "before_used_mb": before["used_mb"],
        "after_used_mb": after["used_mb"],
        "before_percent": before["percent"],
        "after_percent": after["percent"],
        "total_mb": after["total_mb"],
        "avail_mb": after["avail_mb"],
        "processes_trimmed": trimmed,
    }
