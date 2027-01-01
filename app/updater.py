"""Version metadata and safe in-place / installer-based updater for Midnight Launcher."""
import json
import re
import shutil
import ssl
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Dict, Tuple


APP_VERSION = "1.0.0"
APP_BUILD = 100


def parse_version(v: str) -> Tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", str(v or "0"))]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums[:4])


def is_newer_version(latest: str, current: str = APP_VERSION) -> bool:
    return parse_version(latest) > parse_version(current)


def _ssl_ctx():
    return ssl.create_default_context()


def check_for_updates(manifest_url: str = "", root_dir: Path = None) -> Dict[str, Any]:
    """Checks for newer updates from a remote manifest URL or local update_manifest.json."""
    manifest = None
    source = ""
    url = (manifest_url or "").strip()

    if url:
        if url.lower().startswith(("http://", "https://")):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "MidnightLauncher/" + APP_VERSION})
                with urllib.request.urlopen(req, timeout=6, context=_ssl_ctx()) as resp:
                    if resp.status == 200:
                        manifest = json.loads(resp.read().decode("utf-8", errors="ignore"))
                        source = "remote"
            except Exception as e:
                return {
                    "ok": False,
                    "current_version": APP_VERSION,
                    "error": f"خطا در اتصال به آدرس آپدیت: {e}",
                }
        elif Path(url).is_file():
            try:
                manifest = json.loads(Path(url).read_text(encoding="utf-8", errors="ignore"))
                source = "local"
            except Exception as e:
                return {"ok": False, "current_version": APP_VERSION, "error": f"فایل مانیفست نامعتبر است: {e}"}

    if manifest is None and root_dir:
        local_mf = Path(root_dir) / "update_manifest.json"
        if local_mf.is_file():
            try:
                manifest = json.loads(local_mf.read_text(encoding="utf-8", errors="ignore"))
                source = "local"
            except Exception:
                pass

    if manifest is None:
        return {
            "ok": True,
            "current_version": APP_VERSION,
            "current_build": APP_BUILD,
            "has_update": False,
            "configured": bool(url),
            "message": "برنامه به‌روز است. می‌توانید فایل آپدیت محلی (.zip / Setup.exe) انتخاب کنید یا آدرس مانیفست آپدیت را وارد نمایید.",
        }

    latest = str(manifest.get("version") or APP_VERSION).strip()
    latest_build = int(manifest.get("build") or 0)
    newer = is_newer_version(latest, APP_VERSION) or (latest == APP_VERSION and latest_build > APP_BUILD)

    return {
        "ok": True,
        "source": source,
        "configured": True,
        "current_version": APP_VERSION,
        "current_build": APP_BUILD,
        "latest_version": latest,
        "latest_build": latest_build,
        "has_update": newer,
        "changelog": str(manifest.get("changelog") or "").strip(),
        "download_url": str(manifest.get("download_url") or "").strip(),
        "message": f"نسخه جدید {latest} آماده نصب است!" if newer else f"شما از آخرین نسخه ({APP_VERSION}) استفاده می‌کنید.",
    }


def apply_update_package(package_path: str, install_dir: Path, app_exe_name: str = "Midnight Launcher.exe") -> Dict[str, Any]:
    """Applies a local update file (.exe Setup installer OR .zip update bundle) without touching data/."""
    p = Path((package_path or "").strip().strip('"'))
    if not p.is_file():
        return {"ok": False, "error": "فایل آپدیت پیدا نشد."}

    ext = p.suffix.lower()
    if ext == ".exe":
        try:
            subprocess.Popen([str(p)], cwd=str(p.parent), close_fds=True)
            return {
                "ok": True,
                "method": "installer",
                "message": "فایل نصاب نسخه جدید اجرا شد. تمام اطلاعات و بازی‌ها حفظ می‌شوند.",
            }
        except Exception as e:
            return {"ok": False, "error": f"خطا در اجرای نصاب: {e}"}

    if ext == ".zip":
        updated_files = 0
        try:
            with zipfile.ZipFile(p, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    arc = info.filename.replace("\\", "/").lstrip("/")
                    if arc.lower().startswith("data/") or "/data/" in arc.lower():
                        continue
                    if ".." in arc:
                        continue
                    dest = install_dir / arc
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if dest.suffix.lower() == ".exe" and dest.is_file():
                        old = dest.with_suffix(".exe.old")
                        try:
                            if old.exists():
                                old.unlink()
                            dest.rename(old)
                        except Exception:
                            continue
                    with zf.open(info) as src, open(dest, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    updated_files += 1
            return {
                "ok": True,
                "method": "zip",
                "updated_files": updated_files,
                "message": f"آپدیت انجام شد ({updated_files} فایل بروزرسانی شد). لطفاً برنامه را مجدداً باز کنید.",
            }
        except Exception as e:
            return {"ok": False, "error": f"خطا در اعمال فایل zip: {e}"}

    return {"ok": False, "error": "فرمت فایل آپدیت باید .exe (Setup) یا .zip باشد."}


def download_and_apply_update(url: str, install_dir: Path, app_exe_name: str = "Midnight Launcher.exe") -> Dict[str, Any]:
    u = (url or "").strip()
    if not u:
        return {"ok": False, "error": "آدرس دانلود تعریف نشده است."}
    if Path(u).is_file():
        return apply_update_package(u, install_dir, app_exe_name)

    ext = ".zip" if ".zip" in u.lower().split("?")[0] else ".exe"
    tmp_path = Path(tempfile.gettempdir()) / f"MidnightLauncher_update_{int(time.time())}{ext}"
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "MidnightLauncher/" + APP_VERSION})
        with urllib.request.urlopen(req, timeout=45, context=_ssl_ctx()) as resp:
            if resp.status != 200:
                return {"ok": False, "error": f"خطا در دانلود آپدیت (HTTP {resp.status})"}
            with open(tmp_path, "wb") as out:
                shutil.copyfileobj(resp, out)
    except Exception as e:
        return {"ok": False, "error": f"دانلود آپدیت ناموفق بود: {e}"}

    return apply_update_package(str(tmp_path), install_dir, app_exe_name)
