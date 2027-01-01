"""Auto-detectors for Steam, Epic Games, Ubisoft Connect, EA App, GOG, Game Launchers, and Windows Software."""
import json
import os
import re
import shutil
import winreg
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.artwork import (
    extract_exe_icon,
    find_steam_local_art,
    generate_branded_card,
    pick_brand_color,
)
from app.win_utils import resolve_lnk_batch


STEAM_SKIP_APPIDS = {
    "228980",  # Steamworks Common Redistributables
    "1070560", "1391110", "1628350",  # Steam Linux Runtimes
    "1493710", "1161040", "1887720",  # Proton / redist
}


def _reg_read(root, path: str, value_name: str) -> str:
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_READ) as k:
            val, _ = winreg.QueryValueEx(k, value_name)
            return str(val or "").strip()
    except Exception:
        return ""


def _parse_vdf_paths(vdf_path: Path) -> List[Path]:
    paths: List[Path] = []
    if not vdf_path.is_file():
        return paths
    try:
        txt = vdf_path.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
            p = m.group(1).replace("\\\\", "\\")
            pp = Path(p)
            if pp.is_dir() and pp not in paths:
                paths.append(pp)
    except Exception:
        pass
    return paths


def _parse_acf(acf_path: Path) -> Dict[str, str]:
    out: Dict[str, str] = {}
    try:
        txt = acf_path.read_text(encoding="utf-8", errors="ignore")
        for k in ("appid", "name", "installdir", "SizeOnDisk"):
            m = re.search(rf'"{k}"\s+"([^"]*)"', txt, re.IGNORECASE)
            if m:
                out[k.lower()] = m.group(1)
    except Exception:
        pass
    return out


def _find_main_exe(folder: Path, hint_name: str = "") -> str:
    if not folder.is_dir():
        return ""
    skip_words = (
        "unins", "crash", "report", "setup", "redist", "vcredist",
        "dxsetup", "updater", "helper", "easyanticheat", "battleye",
        "vc_redist", "benchmark", "config", "dotnet", "installer",
        "launcherhelper", "errorreporter",
    )
    candidates: List[Tuple[int, str]] = []
    hint_clean = re.sub(r"[^a-z0-9]", "", (hint_name or "").lower())

    # Search root and up to 2 levels deep
    for root, dirs, files in os.walk(folder):
        rel_depth = len(Path(root).relative_to(folder).parts)
        if rel_depth > 2:
            dirs[:] = []
            continue
        for fn in files:
            if not fn.lower().endswith(".exe"):
                continue
            low = fn.lower()
            if any(sw in low for sw in skip_words):
                continue
            full = Path(root) / fn
            try:
                sz = full.stat().st_size
            except Exception:
                continue
            if sz < 100_000:
                continue
            score = 0
            stem_clean = re.sub(r"[^a-z0-9]", "", full.stem.lower())
            if hint_clean and (hint_clean in stem_clean or stem_clean in hint_clean):
                score += 100
            if rel_depth == 0:
                score += 20
            if "bin" in str(root).lower():
                score += 10
            score += min(40, int(sz / (1024 * 1024)))
            candidates.append((score, str(full)))
    if not candidates:
        return ""
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1]


def _copy_if_exists(src: str, dest: Path) -> str:
    if not src:
        return ""
    sp = Path(src)
    if not sp.is_file():
        return ""
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sp, dest)
        return str(dest)
    except Exception:
        return str(sp)


def _slug(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", (text or "item").lower()).strip("_")
    return s[:48] or "item"


def scan_steam_games(media_dir: Path) -> List[Dict[str, Any]]:
    games: List[Dict[str, Any]] = []
    steam_dir_str = (
        _reg_read(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Valve\Steam", "SteamPath")
        or _reg_read(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath")
        or r"C:\Program Files (x86)\Steam"
    )
    steam_root = Path(steam_dir_str)
    if not steam_root.is_dir():
        return games

    libs = [steam_root]
    vdf = steam_root / "steamapps" / "libraryfolders.vdf"
    for p in _parse_vdf_paths(vdf):
        if p not in libs:
            libs.append(p)

    seen = set()
    for lib in libs:
        sapps = lib / "steamapps"
        if not sapps.is_dir():
            continue
        for acf in sapps.glob("appmanifest_*.acf"):
            info = _parse_acf(acf)
            appid = info.get("appid", "").strip()
            name = info.get("name", "").strip()
            installdir = info.get("installdir", "").strip()
            if not appid or not name or appid in STEAM_SKIP_APPIDS or appid in seen:
                continue
            if "redistributable" in name.lower() or "steamworks" in name.lower():
                continue
            seen.add(appid)
            game_folder = sapps / "common" / installdir if installdir else Path("")
            exe = _find_main_exe(game_folder, name) if game_folder.is_dir() else ""

            art = find_steam_local_art(steam_root, appid)
            prefix = f"steam_{appid}"
            cover = _copy_if_exists(art.get("cover", ""), media_dir / f"{prefix}_cover.jpg")
            hero = _copy_if_exists(art.get("hero", ""), media_dir / f"{prefix}_hero.jpg")
            logo = _copy_if_exists(art.get("logo", ""), media_dir / f"{prefix}_logo.png")
            icon = ""
            if exe:
                icon_p = media_dir / f"{prefix}_icon.png"
                if extract_exe_icon(exe, icon_p):
                    icon = str(icon_p)

            games.append({
                "kind": "game",
                "title": name,
                "subtitle": "Steam",
                "exe_path": exe,
                "working_dir": str(game_folder) if game_folder.is_dir() else "",
                "launch_uri": f"steam://rungameid/{appid}",
                "platform": "steam",
                "external_id": appid,
                "category": "بازی‌ها",
                "cover_path": cover,
                "hero_path": hero,
                "logo_path": logo,
                "icon_path": icon,
                "accent_color": pick_brand_color(name),
            })
    return games


def scan_epic_games(media_dir: Path) -> List[Dict[str, Any]]:
    games: List[Dict[str, Any]] = []
    manifest_dir = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"
    if not manifest_dir.is_dir():
        return games
    seen = set()
    for item_file in manifest_dir.glob("*.item"):
        try:
            d = json.loads(item_file.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        name = (d.get("DisplayName") or "").strip()
        install_loc = (d.get("InstallLocation") or "").strip()
        launch_exe = (d.get("LaunchExecutable") or "").strip()
        app_name = (d.get("AppName") or "").strip()
        catalog_ns = (d.get("CatalogNamespace") or "").strip()
        catalog_id = (d.get("CatalogItemId") or "").strip()
        if not name or not install_loc or app_name in seen:
            continue
        if not Path(install_loc).is_dir():
            continue
        seen.add(app_name)
        exe = str(Path(install_loc) / launch_exe) if launch_exe else _find_main_exe(Path(install_loc), name)
        uri = f"com.epicgames.launcher://apps/{catalog_ns}%3A{catalog_id}%3A{app_name}?action=launch&silent=true" if (catalog_ns and catalog_id and app_name) else ""
        icon_p = media_dir / f"epic_{_slug(app_name)}_icon.png"
        icon = str(icon_p) if (exe and extract_exe_icon(exe, icon_p)) else ""
        games.append({
            "kind": "game",
            "title": name,
            "subtitle": "Epic Games",
            "exe_path": exe if (exe and Path(exe).is_file()) else "",
            "working_dir": install_loc,
            "launch_uri": uri,
            "platform": "epic",
            "external_id": app_name,
            "category": "بازی‌ها",
            "icon_path": icon,
            "accent_color": pick_brand_color(name),
        })
    return games


def _prettify_title(raw: str) -> str:
    # Split CamelCase like "RidersRepublic" -> "Riders Republic"
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", raw or "")
    s = s.replace("_", " ").replace("-", " ").strip()
    return re.sub(r"\s+", " ", s)


def scan_ubisoft_games(media_dir: Path) -> List[Dict[str, Any]]:
    games: List[Dict[str, Any]] = []
    key_path = r"SOFTWARE\WOW6432Node\Ubisoft\Launcher\Installs"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0, winreg.KEY_READ) as root_k:
            i = 0
            while True:
                try:
                    sub_id = winreg.EnumKey(root_k, i)
                    i += 1
                except OSError:
                    break
                install_dir = _reg_read(winreg.HKEY_LOCAL_MACHINE, f"{key_path}\\{sub_id}", "InstallDir")
                if not install_dir:
                    continue
                folder = Path(install_dir)
                if not folder.is_dir():
                    continue
                name = _prettify_title(folder.name)
                exe = _find_main_exe(folder, folder.name)
                icon_p = media_dir / f"ubisoft_{sub_id}_icon.png"
                icon = str(icon_p) if (exe and extract_exe_icon(exe, icon_p)) else ""
                games.append({
                    "kind": "game",
                    "title": name,
                    "subtitle": "Ubisoft Connect",
                    "exe_path": exe,
                    "working_dir": str(folder),
                    "launch_uri": f"uplay://launch/{sub_id}/0",
                    "platform": "ubisoft",
                    "external_id": str(sub_id),
                    "category": "بازی‌ها",
                    "icon_path": icon,
                    "accent_color": pick_brand_color(name),
                })
    except FileNotFoundError:
        pass
    except Exception:
        pass
    return games


def scan_ea_games(media_dir: Path) -> List[Dict[str, Any]]:
    games: List[Dict[str, Any]] = []
    seen = set()

    # Check registry EA Games keys
    reg_roots = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\EA Games"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\EA Games"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Electronic Arts\EA Games"),
    ]
    for root, kp in reg_roots:
        try:
            with winreg.OpenKey(root, kp, 0, winreg.KEY_READ) as rk:
                i = 0
                while True:
                    try:
                        sub = winreg.EnumKey(rk, i)
                        i += 1
                    except OSError:
                        break
                    sk = f"{kp}\\{sub}"
                    install_dir = _reg_read(root, sk, "Install Dir") or _reg_read(root, sk, "InstallDir")
                    title = _reg_read(root, sk, "DisplayName") or sub
                    if not install_dir or title.lower() in seen:
                        continue
                    folder = Path(install_dir)
                    if not folder.is_dir():
                        continue
                    seen.add(title.lower())
                    exe = _find_main_exe(folder, title)
                    icon_p = media_dir / f"ea_{_slug(title)}_icon.png"
                    icon = str(icon_p) if (exe and extract_exe_icon(exe, icon_p)) else ""
                    games.append({
                        "kind": "game",
                        "title": title,
                        "subtitle": "EA App",
                        "exe_path": exe,
                        "working_dir": str(folder),
                        "platform": "ea",
                        "external_id": _slug(title),
                        "category": "بازی‌ها",
                        "icon_path": icon,
                        "accent_color": pick_brand_color(title),
                    })
        except Exception:
            continue

    # Check ProgramData\EA Desktop\InstallData manifests
    ea_install_data = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "EA Desktop" / "InstallData"
    if ea_install_data.is_dir():
        for xml_file in ea_install_data.rglob("installerdata.xml"):
            try:
                tree = ET.parse(xml_file)
                root_el = tree.getroot()
                title_el = root_el.find(".//gameTitle")
                title = (title_el.text or "").strip() if title_el is not None else ""
                if not title or title.lower() in seen:
                    continue
                folder = xml_file.parent.parent if xml_file.parent.name == "__Installer" else xml_file.parent
                exe = _find_main_exe(folder, title) if folder.is_dir() else ""
                seen.add(title.lower())
                games.append({
                    "kind": "game",
                    "title": title,
                    "subtitle": "EA App",
                    "exe_path": exe,
                    "working_dir": str(folder) if folder.is_dir() else "",
                    "platform": "ea",
                    "external_id": _slug(title),
                    "category": "بازی‌ها",
                    "accent_color": pick_brand_color(title),
                })
            except Exception:
                continue
    return games


def scan_gog_games(media_dir: Path) -> List[Dict[str, Any]]:
    games: List[Dict[str, Any]] = []
    kp = r"SOFTWARE\WOW6432Node\GOG.com\Games"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, kp, 0, winreg.KEY_READ) as rk:
            i = 0
            while True:
                try:
                    gid = winreg.EnumKey(rk, i)
                    i += 1
                except OSError:
                    break
                sk = f"{kp}\\{gid}"
                title = _reg_read(winreg.HKEY_LOCAL_MACHINE, sk, "gameName")
                exe = _reg_read(winreg.HKEY_LOCAL_MACHINE, sk, "exe")
                folder = _reg_read(winreg.HKEY_LOCAL_MACHINE, sk, "path")
                if not title:
                    continue
                if exe and not Path(exe).is_file() and folder:
                    exe = _find_main_exe(Path(folder), title)
                icon_p = media_dir / f"gog_{gid}_icon.png"
                icon = str(icon_p) if (exe and extract_exe_icon(exe, icon_p)) else ""
                games.append({
                    "kind": "game",
                    "title": title,
                    "subtitle": "GOG",
                    "exe_path": exe,
                    "working_dir": folder,
                    "platform": "gog",
                    "external_id": str(gid),
                    "category": "بازی‌ها",
                    "icon_path": icon,
                    "accent_color": pick_brand_color(title),
                })
    except Exception:
        pass
    return games


def scan_game_launchers(media_dir: Path) -> List[Dict[str, Any]]:
    """Detects installed PC game launchers for the dedicated Launchers section in MY GAMES."""
    defs = [
        {
            "id": "steam",
            "title": "Steam",
            "subtitle": "فروشگاه و لانچر Valve",
            "platform": "steam",
            "color": "#3b82f6",
            "paths": [
                _reg_read(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Valve\Steam", "SteamExe").replace("/", "\\"),
                r"C:\Program Files (x86)\Steam\steam.exe",
            ],
        },
        {
            "id": "epic",
            "title": "Epic Games Launcher",
            "subtitle": "لانچر Epic Games",
            "platform": "epic",
            "color": "#a855f7",
            "paths": [
                str(Path(os.environ.get("LOCALAPPDATA", "")) / "Epic Games" / "Launcher" / "EpicGamesLauncher.exe"),
                r"C:\Program Files (x86)\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe",
                r"C:\Program Files (x86)\Epic Games\Launcher\Portal\Binaries\Win32\EpicGamesLauncher.exe",
                r"C:\Program Files\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe",
            ],
        },
        {
            "id": "ubisoft",
            "title": "Ubisoft Connect",
            "subtitle": "لانچر Ubisoft",
            "platform": "ubisoft",
            "color": "#0ea5e9",
            "paths": [
                str(Path(_reg_read(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Ubisoft\Launcher", "InstallDir")) / "UbisoftConnect.exe")
                if _reg_read(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Ubisoft\Launcher", "InstallDir") else "",
                r"C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\UbisoftConnect.exe",
                r"C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\Uplay.exe",
            ],
        },
        {
            "id": "ea",
            "title": "EA App",
            "subtitle": "لانچر Electronic Arts",
            "platform": "ea",
            "color": "#ef4444",
            "paths": [
                _reg_read(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Electronic Arts\EA Desktop", "DesktopAppPath"),
                _reg_read(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Electronic Arts\EA Desktop", "DesktopAppPath"),
                r"C:\Program Files\Electronic Arts\EA Desktop\EA Desktop\EADesktop.exe",
            ],
        },
        {
            "id": "battlenet",
            "title": "Battle.net",
            "subtitle": "لانچر Blizzard",
            "platform": "battlenet",
            "color": "#00a8ff",
            "paths": [
                r"C:\Program Files (x86)\Battle.net\Battle.net Launcher.exe",
                r"C:\Program Files (x86)\Battle.net\Battle.net.exe",
            ],
        },
        {
            "id": "gog",
            "title": "GOG Galaxy",
            "subtitle": "لانچر GOG",
            "platform": "gog",
            "color": "#c084fc",
            "paths": [
                r"C:\Program Files (x86)\GOG Galaxy\GalaxyClient.exe",
            ],
        },
        {
            "id": "rockstar",
            "title": "Rockstar Games Launcher",
            "subtitle": "لانچر Rockstar",
            "platform": "manual",
            "color": "#f59e0b",
            "paths": [
                r"C:\Program Files\Rockstar Games\Launcher\Launcher.exe",
                r"C:\Program Files\Rockstar Games\Launcher\LauncherPatcher.exe",
            ],
        },
        {
            "id": "riot",
            "title": "Riot Client",
            "subtitle": "لانچر Riot Games",
            "platform": "manual",
            "color": "#f43f5e",
            "paths": [
                r"C:\Riot Games\Riot Client\RiotClientServices.exe",
            ],
        },
        {
            "id": "nvidia",
            "title": "NVIDIA App",
            "subtitle": "کنترل‌پنل و بهینه‌ساز گرافیک NVIDIA",
            "platform": "manual",
            "color": "#76b900",
            "paths": [
                r"C:\Program Files\NVIDIA Corporation\NVIDIA App\CEF\NVIDIA App.exe",
                r"C:\Program Files\NVIDIA Corporation\NVIDIA app\CEF\NVIDIA app.exe",
            ],
        },
    ]

    found: List[Dict[str, Any]] = []
    for d in defs:
        exe = ""
        for p in d["paths"]:
            if p and Path(p).is_file():
                exe = str(Path(p))
                break
        if not exe:
            continue
        slug = f"launcher_{d['id']}"
        icon_p = media_dir / f"{slug}_icon.png"
        cover_p = media_dir / f"{slug}_cover.jpg"
        hero_p = media_dir / f"{slug}_hero.jpg"
        has_icon = extract_exe_icon(exe, icon_p)
        generate_branded_card(
            d["title"],
            d["color"],
            icon_p if has_icon else None,
            cover_p,
            hero_p,
            subtitle=d["subtitle"],
        )
        found.append({
            "kind": "launcher",
            "title": d["title"],
            "subtitle": d["subtitle"],
            "exe_path": exe,
            "working_dir": str(Path(exe).parent),
            "platform": d["platform"],
            "external_id": slug,
            "category": "لانچرها",
            "icon_path": str(icon_p) if has_icon else "",
            "cover_path": str(cover_p),
            "hero_path": str(hero_p),
            "accent_color": d["color"],
        })
    return found


def categorize_software(title: str, exe_path: str = "") -> str:
    low = f"{title} {exe_path}".lower()
    rules = [
        ("تدوین و گرافیک", ["photoshop", "illustrator", "premiere", "after effects", "blender", "figma", "gimp", "krita", "inkscape", "davinci", "capcut", "lightroom", "canva", "paint", "affinity", "cinema 4d", "audacity", "fl studio"]),
        ("برنامه‌نویسی", ["visual studio", "vs code", "code", "pycharm", "intellij", "webstorm", "goland", "android studio", "python", "git", "docker", "postman", "sublime", "notepad++", "cursor", "nodejs", "sql", "mongodb", "wsl", "powershell", "terminal"]),
        ("مرورگرها", ["chrome", "firefox", "edge", "brave", "opera", "vivaldi", "arc"]),
        ("صوت و تصویر", ["spotify", "vlc", "potplayer", "mpc", "kmplayer", "obs", "music", "audio", "video", "player", "mpv", "foobar"]),
        ("ارتباطی", ["telegram", "discord", "whatsapp", "slack", "teams", "zoom", "skype", "thunderbird", "signal"]),
        ("اداری و اسناد", ["word", "excel", "powerpoint", "outlook", "onenote", "acrobat", "pdf", "libreoffice", "notion", "obsidian", "foxit", "sumatra"]),
        ("ابزار سیستم", ["winrar", "7-zip", "wise", "ccleaner", "hwinfo", "cpu-z", "gpu-z", "msi afterburner", "driver", "nvidia", "amd", "intel", "everything", "powertoys", "rufus", "sharex", "idm", "internet download"]),
    ]
    for cat, kws in rules:
        if any(kw in low for kw in kws):
            return cat
    return "سایر"


def scan_windows_software_candidates() -> List[Dict[str, Any]]:
    """
    Scans Start Menu shortcuts (.lnk) and returns a deduplicated, clean list of
    installed Windows software for MY SOFTWARE. Fast & low-noise.
    """
    skip_words = (
        "uninstall", "remove", "help", "manual", "readme", "website",
        "documentation", "release notes", "license", "changelog",
        "feedback", "report", "troubleshoot", "redistributable", "update",
        "steam", "epic games", "ubisoft", "ea app", "origin", "battle.net",
        "gog galaxy", "riot client", "rockstar games", "حذف", "راهنما",
    )
    roots = [
        Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
        Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs",
    ]
    lnk_files: List[Path] = []
    for r in roots:
        if not r.is_dir():
            continue
        for p in r.rglob("*.lnk"):
            low = p.stem.lower()
            if any(sw in low for sw in skip_words):
                continue
            lnk_files.append(p)

    # Limit batch for speed
    lnk_strs = [str(p) for p in lnk_files[:180]]
    resolved = resolve_lnk_batch(lnk_strs)

    seen_targets = set()
    seen_titles = set()
    out: List[Dict[str, Any]] = []

    for lnk in lnk_files[:180]:
        info = resolved.get(str(lnk)) or {}
        target = (info.get("target") or "").strip()
        if not target or not target.lower().endswith(".exe"):
            continue
        tp = Path(target)
        if not tp.is_file():
            continue
        t_low = target.lower()
        if any(x in t_low for x in ("unins", "updater", "installer", "msiexec", "cmd.exe", "regedit")):
            continue
        if t_low in seen_targets:
            continue
        title = lnk.stem.strip()
        if title.lower() in seen_titles or len(title) < 2:
            continue
        seen_targets.add(t_low)
        seen_titles.add(title.lower())
        out.append({
            "title": title,
            "exe_path": target,
            "working_dir": (info.get("workdir") or str(tp.parent)),
            "launch_args": (info.get("args") or ""),
            "category": categorize_software(title, target),
            "platform": "windows",
            "accent_color": pick_brand_color(title),
        })

    out.sort(key=lambda x: (x["category"], x["title"].lower()))
    return out


def _clean_cracked_title(folder_name: str) -> str:
    s = folder_name or ""
    # Strip common site/release tags in parentheses or brackets
    s = re.sub(r"\([^)]*(team|dl|repack|fitgirl|dodi|gold|par30|yasdl|ir|com|net|codex|rune|elamigos)[^)]*\)", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\[[^\]]*\]", "", s)
    s = s.replace("_", " ").replace(".", " ").strip(" -_")
    # Split trailing year attached like StickFightTheGame2021
    s = re.sub(r"([a-zA-Z])((?:19|20)\d{2})$", r"\1 \2", s)
    s = _prettify_title(s)
    return re.sub(r"\s+", " ", s).strip() or folder_name


def scan_standalone_games_folder(folder_path: str, existing_exes: Optional[set] = None) -> List[Dict[str, Any]]:
    """
    Scans a folder (e.g. D:\\Games) for standalone / cracked / non-store games.
    Skips Steam/Epic library subfolders and already-imported games.
    """
    root = Path((folder_path or "").strip())
    if not root.is_dir():
        return []
    existing = {e.lower().replace("/", "\\") for e in (existing_exes or set()) if e}
    skip_dirs = {
        "steam", "steamapps", "epic games", "epicgames", "ubisoft", "ubisoft game launcher",
        "ea games", "ea desktop", "origin games", "gog galaxy", "__installer", "redist",
        "_commonredist", "directx", "support", "cache", "logs", "bonus", "soundtrack",
    }
    found: List[Dict[str, Any]] = []
    for sub in sorted(root.iterdir()):
        if not sub.is_dir():
            continue
        if sub.name.lower() in skip_dirs:
            continue
        exe = _find_main_exe(sub, sub.name)
        if not exe:
            continue
        norm_exe = exe.lower().replace("/", "\\")
        # Also skip if any existing exe lives inside this subfolder
        sub_prefix = str(sub).lower().replace("/", "\\") + "\\"
        already = (norm_exe in existing) or any(e.startswith(sub_prefix) for e in existing)
        title = _clean_cracked_title(sub.name)
        found.append({
            "title": title,
            "folder": str(sub),
            "exe_path": exe,
            "working_dir": str(sub),
            "platform": "manual",
            "category": "بازی‌ها",
            "already_added": already,
            "accent_color": pick_brand_color(title),
        })
    return found
