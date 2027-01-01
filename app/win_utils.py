"""Windows OS integration helpers: shell launching, dialogs, shortcuts, startup."""
import ctypes
import os
import shlex
import subprocess
import sys
import threading
import time
import winreg
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


RUN_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"

# Active launched items tracking for live "اجرای بازی" <-> "بستن بازی" state
_RUNNING_LOCK = threading.Lock()
_RUNNING_ITEMS: Dict[int, Dict[str, Any]] = {}
_STOP_NEVER = {
    "explorer.exe", "svchost.exe", "csrss.exe", "winlogon.exe", "services.exe",
    "lsass.exe", "system", "smss.exe", "wininit.exe", "dwm.exe",
    "midnight launcher.exe", "my hub.exe", "myhub_server.exe", "fpsoverlay.exe",
}
_LAUNCHERS_PROTECTED_FROM_GAME_STOP = {
    "steam.exe", "epicgameslauncher.exe", "ubisoftconnect.exe", "upc.exe",
    "eadesktop.exe", "eabackgroundservice.exe", "galaxyclient.exe",
}


def _register_running(item_id: Optional[int], pid: Optional[int], exe_path: str, kind: str = "game", grace_sec: float = 12.0):
    if item_id is None:
        return
    exe_name = Path(exe_path).name.lower() if exe_path else ""
    with _RUNNING_LOCK:
        _RUNNING_ITEMS[int(item_id)] = {
            "pid": int(pid) if pid else None,
            "exe_name": exe_name,
            "exe_path": exe_path or "",
            "kind": kind or "game",
            "started_at": time.time(),
            "grace_until": time.time() + grace_sec,
        }


def _clear_running(item_id: Optional[int]):
    if item_id is None:
        return
    with _RUNNING_LOCK:
        _RUNNING_ITEMS.pop(int(item_id), None)


def _is_pid_alive(pid: Optional[int]) -> bool:
    if not pid or pid <= 4:
        return False
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    h = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not h:
        return False
    try:
        code = ctypes.c_ulong(0)
        if ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code)):
            return code.value == STILL_ACTIVE
        return False
    finally:
        ctypes.windll.kernel32.CloseHandle(h)


def get_running_item_ids(items: Optional[List[Dict[str, Any]]] = None) -> List[int]:
    """Returns IDs of currently running items (fast single process snapshot)."""
    now = time.time()
    running_names = set()
    try:
        from app.booster import _iter_processes
        for _, name in _iter_processes():
            if name:
                running_names.add(name.lower())
    except Exception:
        pass

    alive_ids = set()
    to_remove = []
    with _RUNNING_LOCK:
        entries = list(_RUNNING_ITEMS.items())
    for iid, info in entries:
        pid = info.get("pid")
        ename = info.get("exe_name") or ""
        in_grace = now < float(info.get("grace_until") or 0.0)
        alive = False
        if pid and _is_pid_alive(pid):
            alive = True
        elif ename and ename in running_names:
            alive = True
        elif in_grace:
            alive = True
        if alive:
            alive_ids.add(iid)
        else:
            to_remove.append(iid)
    if to_remove:
        with _RUNNING_LOCK:
            for iid in to_remove:
                _RUNNING_ITEMS.pop(iid, None)

    # Also detect tracked games launched outside MY HUB by exact exe filename
    if items:
        for it in items:
            iid = it.get("id")
            if iid is None or iid in alive_ids:
                continue
            ep = (it.get("exe_path") or "").strip()
            if not ep or ep.lower().endswith(".lnk"):
                continue
            en = Path(ep).name.lower()
            if en and en in running_names:
                if it.get("kind") == "game" and en in _LAUNCHERS_PROTECTED_FROM_GAME_STOP:
                    continue
                alive_ids.add(int(iid))

    return sorted(alive_ids)


def stop_item(item: Dict[str, Any]) -> Dict[str, Any]:
    """Stops a running game, launcher, or software process cleanly."""
    iid = int(item["id"])
    kind = item.get("kind") or "game"
    exe_path = (item.get("exe_path") or "").strip()
    exe_name = Path(exe_path).name if exe_path else ""
    exe_low = exe_name.lower()

    with _RUNNING_LOCK:
        info = _RUNNING_ITEMS.get(iid) or {}
    pid = info.get("pid")
    if not exe_name and info.get("exe_name"):
        exe_name = info["exe_name"]
        exe_low = exe_name.lower()

    killed_any = False
    # 1. Kill tracked PID process tree first (cleanest)
    if pid and _is_pid_alive(pid):
        r = subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(int(pid))],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=0x08000000,
        )
        if r.returncode == 0:
            killed_any = True

    # 2. Kill by exe image name if still running (handles launcher-spawned games & URI launches)
    safe_for_im_kill = bool(
        exe_low
        and exe_low.endswith(".exe")
        and exe_low not in _STOP_NEVER
        and not (kind == "game" and exe_low in _LAUNCHERS_PROTECTED_FROM_GAME_STOP)
    )
    if safe_for_im_kill and _is_process_running(exe_low):
        r = subprocess.run(
            ["taskkill", "/T", "/F", "/IM", exe_name],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=0x08000000,
        )
        if r.returncode == 0:
            killed_any = True

    _clear_running(iid)
    if killed_any and safe_for_im_kill:
        # Give Windows a brief moment to reap the terminated process handle
        for _ in range(6):
            if not _is_process_running(exe_low):
                break
            time.sleep(0.1)
    if not killed_any and not exe_name:
        return {
            "ok": True,
            "stopped": False,
            "message": "پروسه‌ی مستقیمی برای بستن پیدا نشد (احتمالاً قبلاً بسته شده است).",
        }
    return {
        "ok": True,
        "stopped": killed_any,
        "message": f"«{item.get('title', '')}» بسته شد." if killed_any else f"«{item.get('title', '')}» در حال اجرا نبود.",
    }


def _hidden_startupinfo():
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    return si


def resolve_lnk_batch(lnk_paths: List[str]) -> Dict[str, Dict[str, str]]:
    """Batch-resolves .lnk shortcuts via one fast PowerShell COM call."""
    if not lnk_paths:
        return {}
    # Escape paths safely for PowerShell via env/file
    lines = []
    for p in lnk_paths:
        safe = p.replace("'", "''")
        lines.append(f"'{safe}'")
    ps_script = f"""
$OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$sh = New-Object -ComObject WScript.Shell
$paths = @({','.join(lines)})
$out = @()
foreach ($p in $paths) {{
  try {{
    $sc = $sh.CreateShortcut($p)
    $out += [PSCustomObject]@{{
      lnk = $p
      target = $sc.TargetPath
      args = $sc.Arguments
      workdir = $sc.WorkingDirectory
      icon = $sc.IconLocation
      desc = $sc.Description
    }}
  }} catch {{}}
}}
$out | ConvertTo-Json -Compress -Depth 2
"""
    try:
        res = subprocess.run(
            [_ps_exe(), "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", ps_script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=25,
            startupinfo=_hidden_startupinfo(),
            creationflags=0x08000000,
        )
        raw = (res.stdout or "").strip()
        if not raw:
            return {}
        import json
        data = json.loads(raw)
        if isinstance(data, dict):
            data = [data]
        mapping = {}
        for d in data:
            lnk = d.get("lnk") or ""
            if lnk:
                mapping[lnk] = d
        return mapping
    except Exception:
        return {}


def resolve_lnk(lnk_path: str) -> Dict[str, str]:
    m = resolve_lnk_batch([lnk_path])
    return m.get(lnk_path, {})


_DIALOG_LOCK = threading.Lock()


def is_dialog_open() -> bool:
    return _DIALOG_LOCK.locked()


def _focus_dialog_ps(extra_code: str) -> str:
    return f"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class DlgTop {{
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
}}
"@
$top = New-Object System.Windows.Forms.Form
$top.TopMost = $true
$top.StartPosition = 'CenterScreen'
$top.Width = 1; $top.Height = 1; $top.Opacity = 0; $top.ShowInTaskbar = $false
$top.Show()
$top.BringToFront()
$top.Activate()
[DlgTop]::SetForegroundWindow($top.Handle) | Out-Null
{extra_code}
$top.Close()
"""


def _run_native_picker(mode: str, title: str, filter_str: str = "") -> str:
    """Runs bundled native FilePicker.exe (instant 50ms launch, always TopMost, single-instance)."""
    import tempfile
    import uuid
    picker_exe = Path(sys.executable).resolve().parent / "FilePicker.exe" if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent / "FilePicker.exe"
    if not picker_exe.is_file():
        return ""
    out_file = Path(tempfile.gettempdir()) / f"ml_pick_{uuid.uuid4().hex}.txt"
    try:
        subprocess.run(
            [str(picker_exe), mode, title, filter_str, str(out_file)],
            timeout=180,
        )
        if out_file.is_file():
            return out_file.read_text(encoding="utf-8", errors="ignore").strip()
        return ""
    except Exception:
        return ""
    finally:
        try:
            if out_file.is_file():
                out_file.unlink()
        except Exception:
            pass


def pick_file_dialog(title: str = "انتخاب فایل", filter_str: str = "فایل اجرایی (*.exe;*.lnk)|*.exe;*.lnk|همه فایل‌ها (*.*)|*.*") -> str:
    if not _DIALOG_LOCK.acquire(blocking=False):
        return ""
    try:
        # Prefer instant native FilePicker.exe; fall back to PowerShell only if missing
        native_exe = Path(sys.executable).resolve().parent / "FilePicker.exe" if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent / "FilePicker.exe"
        if native_exe.is_file():
            return _run_native_picker("file", title, filter_str)
        safe_t = title.replace("'", "''")
        safe_f = filter_str.replace("'", "''")
        ps = _focus_dialog_ps(f"""
$f = New-Object System.Windows.Forms.OpenFileDialog
$f.Title = '{safe_t}'
$f.Filter = '{safe_f}'
$f.Multiselect = $false
$res = $f.ShowDialog($top)
if ($res -eq 'OK') {{ Write-Output $f.FileName }}
""")
        r = subprocess.run(
            [_ps_exe(), "-NoProfile", "-STA", "-WindowStyle", "Hidden", "-Command", ps],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=120, creationflags=0x08000000,
        )
        return (r.stdout or "").strip()
    except Exception:
        return ""
    finally:
        _DIALOG_LOCK.release()


def pick_folder_dialog(title: str = "انتخاب پوشه") -> str:
    if not _DIALOG_LOCK.acquire(blocking=False):
        return ""
    try:
        native_exe = Path(sys.executable).resolve().parent / "FilePicker.exe" if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent / "FilePicker.exe"
        if native_exe.is_file():
            return _run_native_picker("folder", title)
        safe_t = title.replace("'", "''")
        ps = _focus_dialog_ps(f"""
$f = New-Object System.Windows.Forms.FolderBrowserDialog
$f.Description = '{safe_t}'
$f.ShowNewFolderButton = $true
$res = $f.ShowDialog($top)
if ($res -eq 'OK') {{ Write-Output $f.SelectedPath }}
""")
        r = subprocess.run(
            [_ps_exe(), "-NoProfile", "-STA", "-WindowStyle", "Hidden", "-Command", ps],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, creationflags=0x08000000,
        )
        return (r.stdout or "").strip()
    except Exception:
        return ""
    finally:
        _DIALOG_LOCK.release()


def _ps_exe() -> str:
    full = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    return full if Path(full).is_file() else "powershell"


def reveal_in_explorer(path: str) -> bool:
    if not path:
        return False
    p = Path(path)
    try:
        if p.is_file():
            subprocess.Popen(["explorer", f"/select,{str(p)}"])
            return True
        elif p.is_dir():
            subprocess.Popen(["explorer", str(p)])
            return True
        elif p.parent.is_dir():
            subprocess.Popen(["explorer", str(p.parent)])
            return True
    except Exception:
        pass
    return False


def get_startup_enabled(app_name: str) -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_READ) as k:
            val, _ = winreg.QueryValueEx(k, app_name)
            return bool(val)
    except FileNotFoundError:
        return False
    except Exception:
        return False


def set_startup_enabled(app_name: str, exe_path: str, enabled: bool) -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if enabled:
                winreg.SetValueEx(k, app_name, 0, winreg.REG_SZ, f'"{exe_path}" --minimized')
            else:
                try:
                    winreg.DeleteValue(k, app_name)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


def _watch_process_and_track(
    proc: Optional[subprocess.Popen],
    exe_path: str,
    on_done: Callable[[int], None],
    item_id: Optional[int] = None,
):
    start = time.time()
    try:
        if proc is not None:
            proc.wait()
            # If the launched exe is a wrapper/launcher that spawned a game with same exe name, wait briefly
            if exe_path:
                exe_name = Path(exe_path).name.lower()
                if exe_name and _is_process_running(exe_name):
                    while _is_process_running(exe_name):
                        time.sleep(2.5)
            elapsed = int(time.time() - start)
            _clear_running(item_id)
            if elapsed >= 5:
                on_done(elapsed)
            return
        # URI / Admin / Shortcut launch fallback: watch by executable name briefly
        if exe_path:
            exe_name = Path(exe_path).name.lower()
            appeared = False
            for _ in range(12):
                time.sleep(2)
                if _is_process_running(exe_name):
                    appeared = True
                    break
            if appeared:
                start = time.time()
                while _is_process_running(exe_name):
                    time.sleep(3)
                elapsed = int(time.time() - start)
                _clear_running(item_id)
                if elapsed >= 5:
                    on_done(elapsed)
                return
        _clear_running(item_id)
    except Exception:
        _clear_running(item_id)


def _is_process_running(exe_name_lower: str) -> bool:
    try:
        from app.booster import _iter_processes
        for _, name in _iter_processes():
            if (name or "").lower() == exe_name_lower:
                return True
    except Exception:
        pass
    return False


def launch_item(
    item: Dict[str, Any],
    on_session_end: Optional[Callable[[int], None]] = None,
    on_process_started: Optional[Callable[[int], None]] = None,
    item_id: Optional[int] = None,
) -> Dict[str, Any]:
    uri = (item.get("launch_uri") or "").strip()
    exe = (item.get("exe_path") or "").strip()
    args = (item.get("launch_args") or "").strip()
    workdir = (item.get("working_dir") or "").strip()
    kind = item.get("kind") or "game"
    run_admin = bool(item.get("run_as_admin")) or (kind == "software")
    iid = item_id if item_id is not None else item.get("id")

    try:
        # Handle direct shortcut (.lnk)
        if exe and exe.lower().endswith(".lnk") and Path(exe).is_file():
            if run_admin:
                rc = ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", exe, args or None, str(Path(exe).parent), 1
                )
                if rc <= 32:
                    return {"ok": False, "error": "اجرا با دسترسی ادمین لغو شد یا ناموفق بود."}
            else:
                os.startfile(exe)
            _register_running(iid, None, "", kind, grace_sec=8.0)
            if on_session_end:
                threading.Thread(
                    target=_watch_process_and_track, args=(None, "", on_session_end, iid), daemon=True
                ).start()
            return {"ok": True, "method": "admin_shortcut" if run_admin else "shortcut"}

        # If URI provided and not running as admin forced on exe
        if uri and not (run_admin and exe and Path(exe).is_file()):
            os.startfile(uri)
            _register_running(iid, None, exe, kind, grace_sec=22.0)
            if on_session_end:
                threading.Thread(
                    target=_watch_process_and_track, args=(None, exe, on_session_end, iid), daemon=True
                ).start()
            return {"ok": True, "method": "uri", "target": uri}

        if not exe:
            return {"ok": False, "error": "مسیر فایل اجرایی تعریف نشده است."}
        if not Path(exe).is_file():
            return {"ok": False, "error": f"فایل پیدا نشد: {exe}"}

        cwd = workdir if (workdir and Path(workdir).is_dir()) else str(Path(exe).parent)

        if run_admin:
            rc = ctypes.windll.shell32.ShellExecuteW(
                None, "runas", exe, args or None, cwd, 1
            )
            if rc <= 32:
                return {"ok": False, "error": "اجرا با دسترسی ادمین لغو شد یا ناموفق بود."}
            _register_running(iid, None, exe, kind, grace_sec=18.0)
            if on_session_end:
                threading.Thread(
                    target=_watch_process_and_track, args=(None, exe, on_session_end, iid), daemon=True
                ).start()
            return {"ok": True, "method": "admin", "target": exe}

        cmd = [exe]
        if args:
            try:
                cmd.extend(shlex.split(args, posix=False))
            except Exception:
                cmd.append(args)

        proc = subprocess.Popen(cmd, cwd=cwd, close_fds=True)
        _register_running(iid, proc.pid, exe, kind, grace_sec=10.0)
        if on_process_started and proc.pid:
            try:
                on_process_started(proc.pid)
            except Exception:
                pass
        if on_session_end:
            threading.Thread(
                target=_watch_process_and_track, args=(proc, exe, on_session_end, iid), daemon=True
            ).start()
        return {"ok": True, "method": "exe", "pid": proc.pid, "target": exe}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def create_desktop_shortcut(item: Dict[str, Any], host_exe: Path) -> Dict[str, Any]:
    """Creates a Desktop .lnk shortcut that launches the item THROUGH Midnight Launcher (--launch <id>)."""
    import re as _re
    title = (item.get("title") or "Game").strip()
    safe_name = _re.sub(r'[<>:"/\\|?*]+', " ", title).strip() or f"Item_{item.get('id')}"
    desktop = Path(os.path.join(os.environ.get("USERPROFILE", ""), "Desktop"))
    if not desktop.is_dir():
        return {"ok": False, "error": "پوشه دسکتاپ پیدا نشد."}
    lnk_path = desktop / f"{safe_name}.lnk"
    icon_src = ""
    if item.get("icon_path") and str(item["icon_path"]).lower().endswith(".ico") and Path(item["icon_path"]).is_file():
        icon_src = str(item["icon_path"])
    elif item.get("exe_path") and Path(item["exe_path"]).is_file():
        icon_src = str(item["exe_path"])
    elif (host_exe.parent / "ui" / "my_games.ico").is_file():
        icon_src = str(host_exe.parent / "ui" / "my_games.ico")

    def _ps_q(s: str) -> str:
        return "'" + s.replace("'", "''") + "'"

    args_str = f"--launch {int(item['id'])}"
    ps = (
        "$sh = New-Object -ComObject WScript.Shell; "
        f"$sc = $sh.CreateShortcut({_ps_q(str(lnk_path))}); "
        f"$sc.TargetPath = {_ps_q(str(host_exe))}; "
        f"$sc.Arguments = {_ps_q(args_str)}; "
        f"$sc.WorkingDirectory = {_ps_q(str(host_exe.parent))}; "
        f"$sc.Description = {_ps_q('Launch ' + title + ' via Midnight Launcher')}; "
        + (f"$sc.IconLocation = {_ps_q(icon_src + ',0')}; " if icon_src else "")
        + "$sc.Save()"
    )
    try:
        r = subprocess.run(
            [_ps_exe(), "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", ps],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=10, creationflags=0x08000000,
        )
        if r.returncode == 0 and lnk_path.is_file():
            return {"ok": True, "path": str(lnk_path), "name": lnk_path.name}
        return {"ok": False, "error": (r.stderr or "ساخت شورتکات ناموفق بود.").strip()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def open_other_app(current_mode: str, project_root: Path) -> Dict[str, Any]:
    target = project_root / ("MY SOFTWARE.exe" if current_mode == "games" else "MY GAMES.exe")
    if target.is_file():
        try:
            subprocess.Popen([str(target)], cwd=str(project_root))
            return {"ok": True, "target": str(target)}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    return {"ok": False, "error": f"برنامه پیدا نشد: {target.name}"}
