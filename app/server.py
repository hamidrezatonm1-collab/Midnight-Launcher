"""Unified local HTTP + JSON API server for MY HUB (Games + Launchers + Software)."""
import argparse
import base64
import hashlib
import json
import mimetypes
import os
import re
import shutil
import socket
import sqlite3
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional

if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.artwork import (
    download_art_url,
    extract_exe_icon,
    fetch_steam_metadata_by_title,
    fetch_steamgriddb_art,
    generate_branded_card,
    pick_brand_color,
    search_art_options,
)
from app.booster import (
    get_memory_stats,
    get_top_processes,
)
from app.cortex_booster import (
    apply_cortex_boost,
    apply_game_process_boost,
    check_gaming_pings,
    clean_system_junk,
    get_cortex_status,
    get_gpu_stats,
    is_admin,
    list_non_windows_services,
    list_startup_apps,
    list_windows_services,
    load_snapshot,
    recover_abandoned_snapshot,
    restart_explorer_process,
    restore_cortex_boost,
    set_startup_app_enabled,
)
from app.db import Database
from app.scanners import (
    categorize_software,
    scan_ea_games,
    scan_epic_games,
    scan_gog_games,
    scan_standalone_games_folder,
    scan_steam_games,
    scan_ubisoft_games,
    scan_windows_software_candidates,
)
from app.system_tools import (
    activate_gaming_power_plan,
    apply_advanced_power_preset,
    apply_rtss_profile,
    backup_save_folder,
    clear_rtss_osd,
    compute_gamer_profile,
    cycle_overlay_corner,
    delete_custom_power_plan,
    get_controller_tools_status,
    get_cpu_percent,
    get_drives_info,
    install_rtss_official,
    is_overlay_running,
    kill_selected_apps,
    launch_ds4windows,
    list_killable_apps,
    list_power_plans,
    list_save_backups,
    restore_previous_power_plan,
    set_power_plan,
    toggle_fps_overlay,
)
from app.updater import (
    APP_BUILD,
    APP_VERSION,
    apply_update_package,
    check_for_updates,
    download_and_apply_update,
)
from app.win_utils import (
    create_desktop_shortcut,
    get_running_item_ids,
    get_startup_enabled,
    is_dialog_open,
    launch_item,
    pick_file_dialog,
    pick_folder_dialog,
    resolve_lnk,
    reveal_in_explorer,
    set_startup_enabled,
    stop_item,
)


MIME_MAP = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".ttf": "font/ttf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}

_STATIC_CACHE: Dict[str, Any] = {}


def _safe_slug(s: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", (s or "item").lower()).strip("_")
    h = hashlib.md5((s or "").encode("utf-8", errors="ignore")).hexdigest()[:6]
    return f"{clean[:36] or 'item'}_{h}"


class AppContext:
    def __init__(self, mode: str, root: Path):
        self.mode = mode  # unified: "hub"
        self.root = root
        self.ui_dir = root / "ui"
        self.data_dir = root / "data"
        self.media_dir = self.data_dir / "media" / "hub"
        self.media_dir.mkdir(parents=True, exist_ok=True)
        self.db = Database(self.data_dir / "hub.db", "hub")
        self.app_name = "Midnight Launcher"
        self.exe_path = str(root / "Midnight Launcher.exe")
        self.last_boost: Optional[Dict[str, Any]] = None
        self.snapshot_path = self.data_dir / "boost_snapshot.json"
        self.fps_summary_path = self.data_dir / "fps_session.json"
        snap = load_snapshot(self.snapshot_path)
        self.is_boosted: bool = bool(snap and snap.get("active"))
        self.auto_overlay_active: bool = False
        self.pending_toast: Optional[Dict[str, Any]] = None
        self.pending_summary: Optional[Dict[str, Any]] = None
        self.active_sessions: Dict[int, Dict[str, Any]] = {}
        self.scan_lock = threading.Lock()
        self.last_heartbeat = time.time()
        self._migrate_legacy_dbs_if_empty()
        self.db.deduplicate_items()

    def _migrate_legacy_dbs_if_empty(self):
        """One-time automatic migration from old games.db / software.db into unified hub.db."""
        try:
            if len(self.db.list_items(include_hidden=True)) > 0:
                return
            for legacy_name in ("games.db", "software.db"):
                legacy_db = self.data_dir / legacy_name
                if not legacy_db.is_file():
                    continue
                con = sqlite3.connect(str(legacy_db))
                con.row_factory = sqlite3.Row
                try:
                    rows = con.execute("SELECT * FROM items").fetchall()
                    for r in rows:
                        d = dict(r)
                        d.pop("id", None)
                        if not d.get("kind"):
                            d["kind"] = "software" if legacy_name == "software.db" else "game"
                        if not self.db.find_existing(d.get("platform", "manual"), d.get("external_id", ""), d.get("exe_path", "")):
                            self.db.add_item(d)
                except Exception:
                    pass
                try:
                    ws_rows = con.execute("SELECT * FROM workspaces").fetchall()
                    for w in ws_rows:
                        wd = dict(w)
                        wd.pop("id", None)
                        try:
                            wd["item_ids"] = json.loads(wd.get("item_ids_json") or "[]")
                        except Exception:
                            wd["item_ids"] = []
                        self.db.save_workspace(wd)
                except Exception:
                    pass
                con.close()
        except Exception:
            pass


CTX: Optional[AppContext] = None


def _item_for_api(item: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(item)
    iid = item.get("id")
    for slot in ("cover", "hero", "logo", "icon"):
        p = item.get(f"{slot}_path") or ""
        if p and Path(p).is_file():
            mtime = int(Path(p).stat().st_mtime)
            out[f"{slot}_url"] = f"/api/media?id={iid}&slot={slot}&v={mtime}"
        else:
            out[f"{slot}_url"] = ""
    return out


def _is_placeholder_art(path_str: str) -> bool:
    if not path_str:
        return True
    p = Path(path_str)
    if not p.is_file():
        return True
    nm = p.name.lower()
    return nm.startswith(("cracked_", "manual_")) or nm.endswith(("_card.jpg", "_bg.jpg"))


def _enrich_item_art_bg(item_id: int):
    if not CTX:
        return
    item = CTX.db.get_item(item_id)
    if not item or item.get("kind") != "game":
        return
    settings = CTX.db.get_settings()
    if not settings.get("auto_fetch_art", True):
        return
    has_real_cover = not _is_placeholder_art(item.get("cover_path", ""))
    has_real_hero = not _is_placeholder_art(item.get("hero_path", ""))
    if has_real_cover and has_real_hero and item.get("description"):
        return
    slug = _safe_slug(f"{item['platform']}_{item['title']}")
    patch: Dict[str, Any] = {}
    sgdb_key = (settings.get("steamgriddb_api_key") or "").strip()
    if sgdb_key:
        patch.update(fetch_steamgriddb_art(item["title"], sgdb_key, CTX.media_dir, slug))
    if not (patch.get("cover_path") and patch.get("hero_path")):
        steam_id = item["external_id"] if item.get("platform") == "steam" else ""
        st = fetch_steam_metadata_by_title(item["title"], CTX.media_dir, slug, steam_id)
        for k, v in st.items():
            if k in ("cover_path", "hero_path", "logo_path"):
                if _is_placeholder_art(item.get(k, "")) or not patch.get(k):
                    if k not in patch:
                        patch[k] = v
            elif not item.get(k) and not patch.get(k):
                patch[k] = v
    if patch:
        CTX.db.update_item(item_id, patch)


def run_games_scan(fetch_online: bool = True) -> Dict[str, Any]:
    """Scans ONLY games (never auto-scans or re-adds deleted launchers)."""
    with CTX.scan_lock:
        added_games = 0
        updated = 0
        bg_ids = []

        all_games = []
        for fn in (scan_steam_games, scan_epic_games, scan_ubisoft_games, scan_ea_games, scan_gog_games):
            try:
                all_games.extend(fn(CTX.media_dir))
            except Exception:
                continue

        for g in all_games:
            existing = CTX.db.find_existing(g["platform"], g.get("external_id", ""), g.get("exe_path", ""), g.get("title", ""), "game")
            if existing:
                patch = {}
                for k in ("cover_path", "hero_path", "logo_path", "icon_path", "exe_path", "launch_uri"):
                    if g.get(k) and (not existing.get(k) or not Path(existing[k]).is_file()):
                        patch[k] = g[k]
                if patch:
                    CTX.db.update_item(existing["id"], patch)
                    updated += 1
                if not existing.get("cover_path") or not Path(existing.get("cover_path", "")).is_file():
                    bg_ids.append(existing["id"])
            else:
                if not g.get("cover_path"):
                    slug = _safe_slug(f"{g['platform']}_{g['title']}")
                    cov = CTX.media_dir / f"{slug}_card.jpg"
                    hero = CTX.media_dir / f"{slug}_bg.jpg"
                    ic = Path(g["icon_path"]) if g.get("icon_path") else None
                    generate_branded_card(g["title"], g.get("accent_color", "#a855f7"), ic, cov, hero, subtitle=g.get("subtitle", ""))
                    g["cover_path"] = str(cov)
                    if not g.get("hero_path"):
                        g["hero_path"] = str(hero)
                created = CTX.db.add_item(g)
                added_games += 1
                if created and (g["platform"] != "steam" or not g.get("logo_path")):
                    bg_ids.append(created["id"])

        if fetch_online and bg_ids:
            def _worker(ids):
                for iid in ids[:25]:
                    try:
                        _enrich_item_art_bg(iid)
                    except Exception:
                        pass
            threading.Thread(target=_worker, args=(bg_ids,), daemon=True).start()

        return {
            "ok": True,
            "added_games": added_games,
            "added_launchers": 0,
            "updated": updated,
            "fetching_online": len(bg_ids) if fetch_online else 0,
        }


def run_software_import(candidates: list) -> Dict[str, Any]:
    added = 0
    skipped = 0
    for c in candidates:
        exe = (c.get("exe_path") or "").strip()
        title = (c.get("title") or "").strip()
        if not title or not exe:
            continue
        existing = CTX.db.find_existing(c.get("platform", "windows"), "", exe, title, "software")
        if existing:
            skipped += 1
            continue
        slug = _safe_slug(title)
        color = c.get("accent_color") or pick_brand_color(title)
        cat = c.get("category") or categorize_software(title, exe)
        icon_p = CTX.media_dir / f"sw_{slug}_icon.png"
        cover_p = CTX.media_dir / f"sw_{slug}_cover.jpg"
        hero_p = CTX.media_dir / f"sw_{slug}_hero.jpg"
        has_icon = extract_exe_icon(exe, icon_p)
        generate_branded_card(title, color, icon_p if has_icon else None, cover_p, hero_p, subtitle=cat)
        CTX.db.add_item({
            "kind": "software",
            "title": title,
            "subtitle": cat,
            "exe_path": exe,
            "working_dir": c.get("working_dir") or str(Path(exe).parent),
            "launch_args": c.get("launch_args") or "",
            "platform": c.get("platform") or "windows",
            "category": cat,
            "icon_path": str(icon_p) if has_icon else "",
            "cover_path": str(cover_p),
            "hero_path": str(hero_p),
            "accent_color": color,
        })
        added += 1
    return {"ok": True, "added": added, "skipped": skipped}


def add_item_from_path(raw_path: str, kind_override: str = "", category_override: str = "", title_override: str = "") -> Dict[str, Any]:
    p = Path((raw_path or "").strip().strip('"'))
    if not p.is_file():
        return {"ok": False, "error": "فایل انتخاب‌شده وجود ندارد."}

    exe = str(p)
    args = ""
    workdir = str(p.parent)
    title = title_override.strip() or p.stem

    if p.suffix.lower() == ".lnk":
        info = resolve_lnk(str(p))
        if info.get("target") and Path(info["target"]).is_file():
            exe = info["target"]
            args = info.get("args") or ""
            workdir = info.get("workdir") or str(Path(exe).parent)

    kind = kind_override if kind_override in ("game", "launcher", "software") else "game"
    if category_override:
        cat = category_override
    elif kind == "launcher":
        cat = "لانچرها"
    elif kind == "software":
        cat = categorize_software(title, exe)
    else:
        cat = "بازی‌ها"

    platform = "portable" if kind == "software" else "manual"
    existing = CTX.db.find_existing(platform, "", exe, title, kind)
    if existing:
        return {"ok": False, "duplicate": True, "error": f"«{existing['title']}» قبلاً در لیست وجود دارد!"}

    color = pick_brand_color(title)
    slug = _safe_slug(f"{kind}_{title}")
    icon_p = CTX.media_dir / f"manual_{slug}_icon.png"
    cover_p = CTX.media_dir / f"manual_{slug}_cover.jpg"
    hero_p = CTX.media_dir / f"manual_{slug}_hero.jpg"
    has_icon = extract_exe_icon(exe, icon_p)
    generate_branded_card(title, color, icon_p if has_icon else None, cover_p, hero_p, subtitle=cat)

    item = CTX.db.add_item({
        "kind": kind,
        "title": title,
        "subtitle": "دستی" if kind != "software" else cat,
        "exe_path": exe,
        "working_dir": workdir,
        "launch_args": args,
        "platform": platform,
        "category": cat,
        "icon_path": str(icon_p) if has_icon else "",
        "cover_path": str(cover_p),
        "hero_path": str(hero_p),
        "accent_color": color,
    })
    if kind == "game":
        threading.Thread(target=_enrich_item_art_bg, args=(item["id"],), daemon=True).start()
    return {"ok": True, "item": _item_for_api(item)}


def _start_session_record(item: Dict[str, Any], ram_freed_mb: float = 0.0, external: bool = False):
    if not CTX or item.get("kind") != "game":
        return
    iid = int(item["id"])
    CTX.active_sessions[iid] = {
        "item_id": iid,
        "title": item.get("title") or "Game",
        "started_at": time.time(),
        "cpu_samples": [],
        "ram_samples": [],
        "ram_freed_mb": float(ram_freed_mb or 0.0),
        "external": external,
    }


def _finalize_session_record(item: Dict[str, Any], elapsed_sec: int, restored: Optional[Dict[str, Any]] = None):
    if not CTX or item.get("kind") != "game":
        return
    iid = int(item["id"])
    sess = CTX.active_sessions.pop(iid, None)
    if not sess and elapsed_sec < 5:
        return
    dur = max(int(elapsed_sec or 0), int(time.time() - (sess["started_at"] if sess else time.time())))
    cpus = sess["cpu_samples"] if sess else []
    rams = sess["ram_samples"] if sess else []
    fps_avg = None
    fps_low1 = None
    try:
        fp = CTX.fps_summary_path
        if fp.is_file():
            finfo = json.loads(fp.read_text(encoding="utf-8", errors="ignore"))
            if finfo.get("avg_fps"):
                fps_avg = int(finfo["avg_fps"])
            if finfo.get("low1_fps"):
                fps_low1 = int(finfo["low1_fps"])
    except Exception:
        pass
    CTX.pending_summary = {
        "title": item.get("title") or "Game",
        "duration_sec": dur,
        "avg_cpu": int(round(sum(cpus) / len(cpus))) if cpus else get_cpu_percent(),
        "peak_cpu": max(cpus) if cpus else get_cpu_percent(),
        "avg_ram_pct": int(round(sum(rams) / len(rams))) if rams else int(get_memory_stats().get("percent") or 0),
        "peak_ram_pct": max(rams) if rams else int(get_memory_stats().get("percent") or 0),
        "ram_freed_mb": round(float(sess.get("ram_freed_mb") or 0.0), 1) if sess else 0.0,
        "fps_avg": fps_avg,
        "fps_low1": fps_low1,
        "restored_keys": int((restored or {}).get("restored_keys") or 0),
        "external": bool(sess.get("external")) if sess else False,
    }


def _global_game_watcher():
    """Background daemon detecting games launched outside Midnight Launcher + sampling live CPU/RAM."""
    known_external: set = set()
    while True:
        time.sleep(4.0)
        if not CTX:
            continue
        try:
            settings = CTX.db.get_settings()
            raw_items = CTX.db.list_items(include_hidden=False)
            running_ids = set(get_running_item_ids(raw_items))
            cpu_now = get_cpu_percent()
            ram_now = int(get_memory_stats().get("percent") or 0)

            # Sample CPU/RAM for active game sessions
            for iid, sess in list(CTX.active_sessions.items()):
                if iid in running_ids:
                    sess["cpu_samples"].append(cpu_now)
                    sess["ram_samples"].append(ram_now)
                    if len(sess["cpu_samples"]) > 600:
                        sess["cpu_samples"] = sess["cpu_samples"][-600:]
                        sess["ram_samples"] = sess["ram_samples"][-600:]

            if not settings.get("global_game_watcher", True):
                continue

            item_map = {int(it["id"]): it for it in raw_items if it.get("kind") == "game"}
            # Newly started external game
            for iid in running_ids:
                if iid not in item_map or iid in CTX.active_sessions or iid in known_external:
                    continue
                it = item_map[iid]
                known_external.add(iid)
                freed = 0.0
                if settings.get("auto_boost_on_play", False) and not CTX.is_boosted:
                    br = perform_boost(trigger_source=f"تشخیص خودکار {it['title']}")
                    freed = float(br.get("freed_mb") or 0.0)
                if settings.get("auto_overlay_on_play", True) and not is_overlay_running():
                    CTX.auto_overlay_active = True
                    toggle_fps_overlay(
                        CTX.root,
                        enable=True,
                        corner=settings.get("overlay_corner", "top-left"),
                        style=settings.get("overlay_style", "full"),
                        opacity=int(settings.get("overlay_opacity", 84)),
                        restart_if_running=False,
                        target_exe=it.get("exe_path", ""),
                        gpu_enabled=False,
                        fps_color=settings.get("fps_color", "#22c55e"),
                        fps_size=int(settings.get("fps_size", 1)),
                    )
                _start_session_record(it, ram_freed_mb=freed, external=True)
                CTX.pending_toast = {
                    "type": "boost",
                    "title": f"بازی شناسایی شد: {it['title']} 👁",
                    "message": "پایش جلسه و FPS خودکار فعال شد.",
                }

            # External games that just exited
            for iid in list(known_external):
                if iid not in running_ids:
                    known_external.discard(iid)
                    it = item_map.get(iid)
                    if not it:
                        continue
                    sess = CTX.active_sessions.get(iid)
                    elapsed = int(time.time() - sess["started_at"]) if sess else 0
                    if elapsed >= 5:
                        CTX.db.add_playtime(iid, elapsed)
                    if CTX.auto_overlay_active:
                        CTX.auto_overlay_active = False
                        toggle_fps_overlay(CTX.root, enable=False)
                    rr = None
                    if settings.get("auto_boost_after_play", False) and CTX.is_boosted:
                        rr = restore_cortex_boost(CTX.snapshot_path)
                        CTX.is_boosted = False
                    _finalize_session_record(it, elapsed, rr)
        except Exception:
            pass


def perform_boost(
    trigger_source: str = "بهینه‌سازی",
    selected_tweaks: Optional[list] = None,
    close_exes: Optional[list] = None,
    stop_services: Optional[list] = None,
    stop_win_services: Optional[list] = None,
) -> Dict[str, Any]:
    settings = CTX.db.get_settings()
    stats = apply_cortex_boost(
        settings=settings,
        snapshot_path=CTX.snapshot_path,
        trigger_source=trigger_source,
        selected_tweaks=selected_tweaks,
        close_exes=close_exes,
        stop_services=stop_services,
        stop_win_services=stop_win_services,
    )
    CTX.is_boosted = bool(stats.get("is_boosted", True))
    CTX.db.log_boost(stats)
    CTX.last_boost = stats
    return stats


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send_json(self, obj: Any, status: int = 200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8", errors="ignore"))

    def _serve_file(self, path: Path, cache: bool = False):
        if not path.is_file():
            self.send_error(404)
            return
        ext = path.suffix.lower()
        ct = MIME_MAP.get(ext) or mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        key = str(path)
        mtime = int(path.stat().st_mtime)
        cached = _STATIC_CACHE.get(key)
        if cached and cached[0] == mtime:
            data = cached[1]
        else:
            data = path.read_bytes()
            if len(data) <= 2_500_000:
                _STATIC_CACHE[key] = (mtime, data)
        self.send_response(200)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "public, max-age=86400" if cache else "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/api/heartbeat":
            CTX.last_heartbeat = time.time()
            toast = CTX.pending_toast
            CTX.pending_toast = None
            summary = CTX.pending_summary
            CTX.pending_summary = None
            settings = CTX.db.get_settings()
            raw_items = CTX.db.list_items(include_hidden=False)
            return self._send_json({
                "ok": True,
                "toast": toast,
                "summary": summary,
                "memory": get_memory_stats(),
                "cpu": get_cpu_percent(),
                "gpu": get_gpu_stats(enabled=bool(settings.get("gpu_monitor_enabled", True))),
                "overlay_running": is_overlay_running(),
                "running_ids": get_running_item_ids(raw_items),
            })

        if path == "/api/bootstrap":
            settings = CTX.db.get_settings()
            settings["auto_start"] = get_startup_enabled(CTX.app_name)
            items = [_item_for_api(it) for it in CTX.db.list_items(include_hidden=bool(settings.get("show_hidden")))]
            boost_logs = CTX.db.get_boost_logs(40)
            raw_items = CTX.db.list_items(include_hidden=bool(settings.get("show_hidden")))
            return self._send_json({
                "ok": True,
                "mode": "hub",
                "app_name": CTX.app_name,
                "version": APP_VERSION,
                "build": APP_BUILD,
                "items": [_item_for_api(it) for it in raw_items],
                "running_ids": get_running_item_ids(raw_items),
                "workspaces": [],
                "settings": settings,
                "gamer_profile": compute_gamer_profile(raw_items, settings, boost_logs),
                "memory": get_memory_stats(),
                "is_boosted": CTX.is_boosted,
                "boost_logs": boost_logs[:10],
                "top_processes": [],
                "system": {
                    "cpu": get_cpu_percent(),
                    "gpu": get_gpu_stats(enabled=bool(settings.get("gpu_monitor_enabled", True))),
                    "drives": get_drives_info(),
                    "power": list_power_plans(),
                    "controller_tools": get_controller_tools_status(),
                    "overlay_running": is_overlay_running(),
                    "is_admin": is_admin(),
                },
            })

        if path == "/api/profile":
            s = CTX.db.get_settings()
            return self._send_json({
                "ok": True,
                "profile": compute_gamer_profile(CTX.db.list_items(), s, CTX.db.get_boost_logs(50)),
            })

        if path == "/api/profile/avatar":
            av = CTX.db.get_settings().get("gamer_avatar", "")
            if av and Path(av).is_file():
                return self._serve_file(Path(av), cache=False)
            self.send_error(404)
            return

        if path == "/api/system/kill_list":
            return self._send_json({"ok": True, "apps": list_killable_apps(16)})

        if path == "/api/system/status":
            return self._send_json({
                "ok": True,
                "cpu": get_cpu_percent(),
                "memory": get_memory_stats(),
                "drives": get_drives_info(),
                "power": list_power_plans(),
                "controller_tools": get_controller_tools_status(),
                "overlay_running": is_overlay_running(),
                "save_backups": list_save_backups(CTX.data_dir / "save_backups"),
            })

        if path == "/api/stats":
            items = CTX.db.list_items()
            games = [x for x in items if x.get("kind") == "game"]
            total_play = sum(int(x.get("playtime_seconds") or 0) for x in games)
            total_launches = sum(int(x.get("launch_count") or 0) for x in items)
            top_games = sorted(games, key=lambda x: (x.get("playtime_seconds") or 0, x.get("launch_count") or 0), reverse=True)[:8]
            plat_counts: Dict[str, int] = {}
            for g in games:
                pk = g.get("platform") or "manual"
                plat_counts[pk] = plat_counts.get(pk, 0) + 1
            logs = CTX.db.get_boost_logs(50)
            total_freed = round(sum(float(l.get("freed_mb") or 0) for l in logs), 1)
            return self._send_json({
                "ok": True,
                "total_games": len(games),
                "total_launchers": len([x for x in items if x.get("kind") == "launcher"]),
                "total_software": len([x for x in items if x.get("kind") == "software"]),
                "total_playtime_seconds": total_play,
                "total_launches": total_launches,
                "total_ram_freed_mb": total_freed,
                "platform_counts": plat_counts,
                "top_games": [{"id": g["id"], "title": g["title"], "playtime_seconds": g.get("playtime_seconds", 0), "launch_count": g.get("launch_count", 0)} for g in top_games],
                "drives": get_drives_info(),
            })

        if path == "/api/cracked/candidates":
            folder = (qs.get("folder", [""])[0] or CTX.db.get_settings().get("cracked_scan_folder", r"D:\Games")).strip()
            existing = {it.get("exe_path") or "" for it in CTX.db.list_items(include_hidden=True)}
            cands = scan_standalone_games_folder(folder, existing)
            return self._send_json({"ok": True, "folder": folder, "candidates": cands})

        if path == "/api/items":
            inc = qs.get("hidden", ["0"])[0] == "1"
            items = [_item_for_api(it) for it in CTX.db.list_items(include_hidden=inc)]
            return self._send_json({"ok": True, "items": items})

        if path == "/api/media":
            iid = qs.get("id", [""])[0]
            slot = qs.get("slot", ["cover"])[0]
            if slot not in ("cover", "hero", "logo", "icon") or not iid.isdigit():
                self.send_error(400)
                return
            item = CTX.db.get_item(int(iid))
            if not item:
                self.send_error(404)
                return
            fp = item.get(f"{slot}_path") or ""
            if not fp or not Path(fp).is_file():
                self.send_error(404)
                return
            return self._serve_file(Path(fp), cache=True)

        if path == "/api/boost/status" or path == "/api/optimize/status":
            if qs.get("force", ["0"])[0] == "1":
                list_non_windows_services(force=True)
                list_windows_services(force=True)
            s = CTX.db.get_settings()
            return self._send_json(get_cortex_status(
                settings=s,
                snapshot_path=CTX.snapshot_path,
                logs=CTX.db.get_boost_logs(20),
                last_boost=CTX.last_boost,
                overlay_running=is_overlay_running(),
            ))

        if path == "/api/software/candidates":
            cands = scan_windows_software_candidates()
            existing_exes = {(it.get("exe_path") or "").lower().replace("/", "\\") for it in CTX.db.list_items(include_hidden=True)}
            for c in cands:
                c["already_added"] = c["exe_path"].lower().replace("/", "\\") in existing_exes
            return self._send_json({"ok": True, "candidates": cands})

        if path == "/api/workspaces":
            return self._send_json({"ok": True, "workspaces": CTX.db.list_workspaces()})

        if path == "/api/settings":
            s = CTX.db.get_settings()
            s["auto_start"] = get_startup_enabled(CTX.app_name)
            return self._send_json({"ok": True, "settings": s})

        if path == "/api/backup/export":
            return self._send_json(CTX.db.export_backup())

        if path == "/api/update/info":
            s = CTX.db.get_settings()
            return self._send_json({
                "ok": True,
                "version": APP_VERSION,
                "build": APP_BUILD,
                "update_manifest_url": s.get("update_manifest_url", ""),
            })

        if path == "/api/optimize/gpu":
            s = CTX.db.get_settings()
            return self._send_json({"ok": True, "gpu": get_gpu_stats(enabled=bool(s.get("gpu_monitor_enabled", True)), force=True)})

        if path == "/api/fs/list":
            raw_path = (qs.get("path", [""])[0] or "").strip().strip('"').strip("'")
            if len(raw_path) == 2 and raw_path[0].isalpha() and raw_path[1] == ":":
                raw_path = raw_path + "\\"
            kind = (qs.get("kind", ["folder"])[0] or "folder").strip().lower()
            ext_map = {
                "exe": (".exe", ".lnk"),
                "image": (".png", ".jpg", ".jpeg", ".webp", ".ico"),
                "update": (".exe", ".zip"),
                "folder": (),
            }
            want_exts = ext_map.get(kind, ())
            shortcuts = []
            home = Path(os.environ.get("USERPROFILE", ""))
            for lbl, p in [
                ("Desktop", home / "Desktop"),
                ("Downloads", home / "Downloads"),
                ("Documents", home / "Documents"),
                ("D:\\Games", Path(r"D:\Games")),
                ("C:\\Games", Path(r"C:\Games")),
            ]:
                if p.is_dir():
                    shortcuts.append({"label": lbl, "path": str(p)})
            drives = []
            for letter in "CDEFGHIJKL":
                dr = Path(f"{letter}:\\")
                if dr.exists():
                    drives.append({"name": f"{letter}:\\", "path": f"{letter}:\\"})

            if not raw_path:
                return self._send_json({
                    "ok": True,
                    "current": "",
                    "parent": "",
                    "is_root": True,
                    "shortcuts": shortcuts,
                    "dirs": drives,
                    "files": [],
                })

            target = Path(raw_path)
            if not target.is_dir():
                return self._send_json({"ok": False, "error": "پوشه پیدا نشد.", "shortcuts": shortcuts, "dirs": drives, "files": []})

            # Parent directory (or empty string to return to Drives view)
            parent_str = ""
            if target.parent != target:
                parent_str = str(target.parent)

            skip_names = {"$recycle.bin", "system volume information", "recovery", "perflogs"}
            dirs = []
            files = []
            try:
                with os.scandir(target) as it:
                    for entry in it:
                        nm = entry.name
                        if nm.lower() in skip_names:
                            continue
                        try:
                            if entry.is_dir(follow_symlinks=False):
                                dirs.append({"name": nm, "path": entry.path})
                            elif want_exts and entry.is_file(follow_symlinks=False):
                                if nm.lower().endswith(want_exts):
                                    sz_kb = round(entry.stat().st_size / 1024, 1)
                                    files.append({"name": nm, "path": entry.path, "size_kb": sz_kb})
                        except Exception:
                            continue
            except Exception as e:
                return self._send_json({"ok": False, "error": f"عدم دسترسی به پوشه: {e}", "current": str(target), "parent": parent_str, "shortcuts": shortcuts, "dirs": [], "files": []})

            dirs.sort(key=lambda x: x["name"].lower())
            files.sort(key=lambda x: x["name"].lower())
            return self._send_json({
                "ok": True,
                "current": str(target),
                "parent": parent_str,
                "is_root": False,
                "shortcuts": shortcuts,
                "dirs": dirs[:250],
                "files": files[:250],
            })

        if path == "/api/pick_file":
            if is_dialog_open():
                return self._send_json({"ok": False, "busy": True, "path": "", "error": "پنجره‌ی انتخاب از قبل باز است."})
            kind = qs.get("kind", ["exe"])[0]
            if kind == "folder":
                chosen = pick_folder_dialog("انتخاب پوشه")
            elif kind == "image":
                chosen = pick_file_dialog("انتخاب تصویر", "تصاویر (*.png;*.jpg;*.jpeg;*.webp;*.ico)|*.png;*.jpg;*.jpeg;*.webp;*.ico")
            elif kind == "update":
                chosen = pick_file_dialog("انتخاب فایل آپدیت", "بسته آپدیت (*.exe;*.zip)|*.exe;*.zip|همه فایل‌ها (*.*)|*.*")
            else:
                chosen = pick_file_dialog("انتخاب فایل اجرایی یا شورتکات", "فایل اجرایی (*.exe;*.lnk)|*.exe;*.lnk|همه فایل‌ها (*.*)|*.*")
            return self._send_json({"ok": True, "path": chosen})

        if path == "/favicon.ico":
            return self._serve_file(CTX.ui_dir / "my_games.ico", cache=True)

        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        safe_path = (CTX.ui_dir / rel).resolve()
        if not str(safe_path).startswith(str(CTX.ui_dir.resolve())):
            self.send_error(403)
            return
        if safe_path.is_file():
            return self._serve_file(safe_path, cache=safe_path.suffix.lower() in (".woff2", ".png", ".ico"))
        return self._serve_file(CTX.ui_dir / "index.html")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json()
        except Exception:
            return self._send_json({"ok": False, "error": "داده نامعتبر است."}, 400)

        if path == "/api/items":
            kind = body.get("kind") or "game"
            existing = CTX.db.find_existing(body.get("platform", "manual"), body.get("external_id", ""), body.get("exe_path", ""), body.get("title", ""), kind)
            if existing:
                return self._send_json({"ok": False, "duplicate": True, "error": f"«{existing['title']}» قبلاً در لیست وجود دارد!"}, 409)
            it = CTX.db.add_item(body)
            if kind == "game":
                threading.Thread(target=_enrich_item_art_bg, args=(it["id"],), daemon=True).start()
            return self._send_json({"ok": True, "item": _item_for_api(it)})

        if path == "/api/items/add_from_path":
            res = add_item_from_path(
                body.get("path", ""),
                body.get("kind", ""),
                body.get("category", ""),
                body.get("title", ""),
            )
            return self._send_json(res, 200 if res.get("ok") else 400)

        m = re.match(r"^/api/items/(\d+)/launch$", path)
        if m:
            iid = int(m.group(1))
            item = CTX.db.get_item(iid)
            if not item:
                return self._send_json({"ok": False, "error": "آیتم پیدا نشد."}, 404)
            settings = CTX.db.get_settings()
            is_game = item.get("kind") == "game"
            boost_before = None
            if is_game and settings.get("auto_boost_on_play", False):
                boost_before = perform_boost(trigger_source=f"قبل از اجرای {item['title']}")
            elif is_game and settings.get("auto_power_plan", False):
                activate_gaming_power_plan(settings.get("gaming_power_plan_guid", ""))
            if is_game and settings.get("auto_ds4windows", False):
                launch_ds4windows()
            if is_game and settings.get("auto_overlay_on_play", True):
                if not is_overlay_running():
                    CTX.auto_overlay_active = True
                try:
                    if CTX.fps_summary_path.is_file():
                        CTX.fps_summary_path.unlink()
                except Exception:
                    pass
                toggle_fps_overlay(
                    CTX.root,
                    enable=True,
                    corner=settings.get("overlay_corner", "top-left"),
                    style=settings.get("overlay_style", "full"),
                    opacity=int(settings.get("overlay_opacity", 84)),
                    restart_if_running=True,
                    target_exe=item.get("exe_path", ""),
                    gpu_enabled=False,
                    fps_color=settings.get("fps_color", "#22c55e"),
                    fps_size=int(settings.get("fps_size", 1)),
                )

            if is_game:
                _start_session_record(item, ram_freed_mb=float((boost_before or {}).get("freed_mb") or 0.0), external=False)

            def _on_end(elapsed_sec: int):
                CTX.db.add_playtime(iid, elapsed_sec)
                if is_game and CTX.auto_overlay_active:
                    CTX.auto_overlay_active = False
                    toggle_fps_overlay(CTX.root, enable=False)
                rr = None
                if is_game and settings.get("auto_boost_after_play", False):
                    rr = restore_cortex_boost(CTX.snapshot_path)
                    CTX.is_boosted = False
                if is_game:
                    _finalize_session_record(item, elapsed_sec, rr)

            def _on_started(pid: int):
                if is_game:
                    apply_game_process_boost(pid, settings)

            res = launch_item(item, on_session_end=_on_end, on_process_started=_on_started, item_id=iid)
            if res.get("ok"):
                updated = CTX.db.record_launch(iid)
                return self._send_json({
                    "ok": True,
                    "launch": res,
                    "boost": boost_before,
                    "item": _item_for_api(updated),
                    "running_ids": get_running_item_ids(CTX.db.list_items(include_hidden=False)),
                    "minimize": bool(settings.get("minimize_on_launch", False)) if is_game else False,
                })
            return self._send_json({"ok": False, "error": res.get("error", "خطا در اجرا")}, 400)

        m = re.match(r"^/api/items/(\d+)/stop$", path)
        if m:
            iid = int(m.group(1))
            item = CTX.db.get_item(iid)
            if not item:
                return self._send_json({"ok": False, "error": "آیتم پیدا نشد."}, 404)
            res = stop_item(item)
            settings = CTX.db.get_settings()
            if item.get("kind") == "game" and CTX.auto_overlay_active:
                CTX.auto_overlay_active = False
                toggle_fps_overlay(CTX.root, enable=False)
            restored = None
            if item.get("kind") == "game" and settings.get("auto_boost_after_play", False) and CTX.is_boosted:
                restored = restore_cortex_boost(CTX.snapshot_path)
                CTX.is_boosted = False
            if item.get("kind") == "game":
                _finalize_session_record(item, 0, restored)
            res["running_ids"] = [x for x in get_running_item_ids(CTX.db.list_items(include_hidden=False)) if x != iid]
            res["restored"] = restored
            return self._send_json(res)

        m = re.match(r"^/api/items/(\d+)/shortcut$", path)
        if m:
            item = CTX.db.get_item(int(m.group(1)))
            if not item:
                return self._send_json({"ok": False, "error": "آیتم پیدا نشد."}, 404)
            host_exe = CTX.root / "Midnight Launcher.exe"
            return self._send_json(create_desktop_shortcut(item, host_exe))

        m = re.match(r"^/api/items/(\d+)/reveal$", path)
        if m:
            item = CTX.db.get_item(int(m.group(1)))
            if not item:
                return self._send_json({"ok": False}, 404)
            return self._send_json({"ok": reveal_in_explorer(item.get("exe_path") or item.get("working_dir") or "")})

        m = re.match(r"^/api/items/(\d+)/fetch_art$", path)
        if m:
            iid = int(m.group(1))
            item = CTX.db.get_item(iid)
            if not item:
                return self._send_json({"ok": False}, 404)
            settings = CTX.db.get_settings()
            query = (body.get("query") or item["title"]).strip()
            slug = _safe_slug(f"{item['platform']}_{query}")
            patch: Dict[str, Any] = {}
            sgdb_key = (settings.get("steamgriddb_api_key") or "").strip()
            if sgdb_key:
                patch.update(fetch_steamgriddb_art(query, sgdb_key, CTX.media_dir, slug))
            steam_id = item["external_id"] if (item.get("platform") == "steam" and query == item["title"]) else ""
            st = fetch_steam_metadata_by_title(query, CTX.media_dir, slug, steam_id)
            for k, v in st.items():
                if k not in patch:
                    patch[k] = v
            if patch:
                updated = CTX.db.update_item(iid, patch)
                return self._send_json({"ok": True, "updated_fields": list(patch.keys()), "item": _item_for_api(updated)})
            return self._send_json({"ok": False, "error": "تصویر یا اطلاعات جدیدی برای این عنوان پیدا نشد."})

        m = re.match(r"^/api/items/(\d+)/upload_art$", path)
        if m:
            iid = int(m.group(1))
            item = CTX.db.get_item(iid)
            if not item:
                return self._send_json({"ok": False}, 404)
            slot = body.get("slot", "cover")
            if slot not in ("cover", "hero", "logo", "icon"):
                return self._send_json({"ok": False, "error": "نوع تصویر نامعتبر است."}, 400)
            dest_ext = ".png" if slot in ("logo", "icon") else ".jpg"
            dest = CTX.media_dir / f"custom_{iid}_{slot}_{int(time.time())}{dest_ext}"
            if body.get("data_url"):
                header, b64 = body["data_url"].split(",", 1)
                if "png" in header:
                    dest = dest.with_suffix(".png")
                elif "webp" in header:
                    dest = dest.with_suffix(".webp")
                dest.write_bytes(base64.b64decode(b64))
            elif body.get("path") and Path(body["path"]).is_file():
                src = Path(body["path"])
                dest = dest.with_suffix(src.suffix.lower() or ".jpg")
                dest.write_bytes(src.read_bytes())
            else:
                return self._send_json({"ok": False, "error": "تصویری دریافت نشد."}, 400)
            updated = CTX.db.update_item(iid, {f"{slot}_path": str(dest)})
            return self._send_json({"ok": True, "item": _item_for_api(updated)})

        if path == "/api/scan":
            return self._send_json(run_games_scan(fetch_online=bool(body.get("fetch_online", True))))

        if path == "/api/software/import":
            return self._send_json(run_software_import(body.get("candidates") or []))

        m = re.match(r"^/api/items/(\d+)/search_art$", path)
        if m:
            item = CTX.db.get_item(int(m.group(1)))
            if not item:
                return self._send_json({"ok": False}, 404)
            s = CTX.db.get_settings()
            q = (body.get("query") or item["title"]).strip()
            return self._send_json({"ok": True, **search_art_options(q, s.get("steamgriddb_api_key", ""))})

        m = re.match(r"^/api/items/(\d+)/apply_art_url$", path)
        if m:
            iid = int(m.group(1))
            item = CTX.db.get_item(iid)
            if not item:
                return self._send_json({"ok": False}, 404)
            slot = body.get("slot", "cover")
            url = (body.get("url") or "").strip()
            if slot not in ("cover", "hero", "logo") or not url:
                return self._send_json({"ok": False, "error": "درخواست نامعتبر"}, 400)
            ext = ".png" if slot == "logo" else ".jpg"
            dest = CTX.media_dir / f"picked_{iid}_{slot}_{int(time.time())}{ext}"
            if not download_art_url(url, dest):
                return self._send_json({"ok": False, "error": "دانلود تصویر ناموفق بود."}, 400)
            updated = CTX.db.update_item(iid, {f"{slot}_path": str(dest)})
            return self._send_json({"ok": True, "item": _item_for_api(updated)})

        m = re.match(r"^/api/items/(\d+)/backup_save$", path)
        if m:
            item = CTX.db.get_item(int(m.group(1)))
            if not item:
                return self._send_json({"ok": False}, 404)
            sdir = (body.get("save_dir") or item.get("save_dir") or "").strip()
            if not sdir:
                return self._send_json({"ok": False, "error": "ابتدا پوشه سیو بازی را انتخاب کنید."}, 400)
            CTX.db.update_item(item["id"], {"save_dir": sdir})
            return self._send_json(backup_save_folder(item["title"], sdir, CTX.data_dir / "save_backups"))

        if path == "/api/cracked/import":
            cands = body.get("candidates") or []
            added = 0
            bg_ids = []
            for c in cands:
                exe = (c.get("exe_path") or "").strip()
                title = (c.get("title") or "").strip()
                if not exe or not title:
                    continue
                if CTX.db.find_existing("manual", "", exe, title, "game"):
                    continue
                slug = _safe_slug(f"cracked_{title}")
                color = c.get("accent_color") or pick_brand_color(title)
                icon_p = CTX.media_dir / f"{slug}_icon.png"
                cover_p = CTX.media_dir / f"{slug}_cover.jpg"
                hero_p = CTX.media_dir / f"{slug}_hero.jpg"
                has_ic = extract_exe_icon(exe, icon_p)
                generate_branded_card(title, color, icon_p if has_ic else None, cover_p, hero_p, subtitle="بازی دستی / بدون استور")
                created = CTX.db.add_item({
                    "kind": "game",
                    "title": title,
                    "subtitle": "دستی / مستقل",
                    "exe_path": exe,
                    "working_dir": c.get("working_dir") or str(Path(exe).parent),
                    "platform": "manual",
                    "category": "بازی‌ها",
                    "icon_path": str(icon_p) if has_ic else "",
                    "cover_path": str(cover_p),
                    "hero_path": str(hero_p),
                    "accent_color": color,
                })
                added += 1
                bg_ids.append(created["id"])
            if bg_ids:
                threading.Thread(target=lambda ids: [_enrich_item_art_bg(i) for i in ids], args=(bg_ids,), daemon=True).start()
            return self._send_json({"ok": True, "added": added, "fetching_online": len(bg_ids)})

        if path == "/api/system/power":
            guid = (body.get("guid") or "").strip()
            res = set_power_plan(guid)
            if res.get("ok"):
                CTX.db.update_settings({"gaming_power_plan_guid": guid})
            return self._send_json(res)

        if path == "/api/system/power/preset":
            pid = str(body.get("id") or "").strip()
            res = apply_advanced_power_preset(pid)
            if res.get("ok") and res.get("guid"):
                CTX.db.update_settings({"gaming_power_plan_guid": res["guid"]})
            return self._send_json(res)

        if path == "/api/system/power/delete":
            return self._send_json(delete_custom_power_plan(str(body.get("guid") or "").strip()))

        if path == "/api/profile":
            patch = {}
            if "name" in body:
                patch["gamer_name"] = str(body.get("name") or "GAMER").strip()[:24]
            if "emoji" in body:
                patch["gamer_emoji"] = str(body.get("emoji") or "🎮").strip()[:4]
            if body.get("clear_avatar"):
                patch["gamer_avatar"] = ""
            if patch:
                CTX.db.update_settings(patch)
            s = CTX.db.get_settings()
            return self._send_json({
                "ok": True,
                "settings": s,
                "profile": compute_gamer_profile(CTX.db.list_items(), s, CTX.db.get_boost_logs(50)),
            })

        if path == "/api/profile/avatar":
            av_path = (body.get("path") or "").strip()
            if not av_path or not Path(av_path).is_file():
                return self._send_json({"ok": False, "error": "فایل تصویر انتخاب نشد."}, 400)
            src = Path(av_path)
            dest = CTX.media_dir / f"gamer_avatar_{int(time.time())}{src.suffix.lower() or '.png'}"
            dest.write_bytes(src.read_bytes())
            CTX.db.update_settings({"gamer_avatar": str(dest)})
            s = CTX.db.get_settings()
            return self._send_json({
                "ok": True,
                "profile": compute_gamer_profile(CTX.db.list_items(), s, CTX.db.get_boost_logs(50)),
            })

        if path == "/api/system/kill_apps":
            res = kill_selected_apps(body.get("exes") or [])
            res["apps"] = list_killable_apps(16)
            return self._send_json(res)

        if path == "/api/system/overlay":
            s = CTX.db.get_settings()
            corner = body.get("corner") or s.get("overlay_corner", "top-left")
            style = body.get("style") or s.get("overlay_style", "full")
            opacity = int(body.get("opacity") if body.get("opacity") is not None else s.get("overlay_opacity", 84))
            fps_color = str(body.get("fps_color") or s.get("fps_color", "#22c55e"))
            fps_size = int(body.get("fps_size") if body.get("fps_size") is not None else s.get("fps_size", 1))
            restart = bool(body.get("restart", False))
            patch = {}
            for k, v in (("overlay_corner", corner), ("overlay_style", style), ("overlay_opacity", opacity), ("fps_color", fps_color), ("fps_size", fps_size)):
                if k in body or (k == "overlay_corner" and "corner" in body) or (k == "overlay_style" and "style" in body) or (k == "overlay_opacity" and "opacity" in body):
                    patch[k] = v
            if patch:
                CTX.db.update_settings(patch)
            if body.get("enable") is False:
                CTX.auto_overlay_active = False
            elif body.get("enable") is None and is_overlay_running():
                CTX.auto_overlay_active = False
            return self._send_json(toggle_fps_overlay(
                CTX.root, body.get("enable"), corner, style, opacity, restart,
                gpu_enabled=False, fps_color=fps_color, fps_size=fps_size,
            ))

        if path == "/api/system/fps_style":
            s = CTX.db.get_settings()
            corner = str(body.get("corner") or s.get("overlay_corner", "top-left"))
            if corner not in ("top-left", "top-right", "bottom-left", "bottom-right"):
                corner = "top-left"
            fps_color = str(body.get("fps_color") or s.get("fps_color", "#22c55e")).strip()
            if not fps_color.startswith("#") or len(fps_color) != 7:
                fps_color = "#22c55e"
            fps_size = max(1, min(3, int(body.get("fps_size") or s.get("fps_size", 1))))
            CTX.db.update_settings({"overlay_corner": corner, "fps_color": fps_color, "fps_size": fps_size})
            apply_rtss_profile(corner, fps_size, fps_color)
            if is_overlay_running():
                toggle_fps_overlay(CTX.root, enable=True, corner=corner, restart_if_running=True, gpu_enabled=False, fps_color=fps_color, fps_size=fps_size)
            return self._send_json({"ok": True, "overlay_corner": corner, "fps_color": fps_color, "fps_size": fps_size})

        if path == "/api/system/overlay/cycle":
            s = CTX.db.get_settings()
            res = cycle_overlay_corner(
                CTX.root,
                s.get("overlay_corner", "top-left"),
                s.get("overlay_style", "full"),
                int(s.get("overlay_opacity", 84)),
                fps_color=s.get("fps_color", "#22c55e"),
                fps_size=int(s.get("fps_size", 1)),
            )
            if res.get("corner"):
                CTX.db.update_settings({"overlay_corner": res["corner"]})
            CTX.pending_toast = {
                "type": "boost",
                "title": "موقعیت FPS تغییر کرد",
                "message": f"گوشه: {res.get('corner_label', res.get('corner'))} (Shift+F9)",
            }
            return self._send_json(res)

        if path == "/api/system/ds4windows":
            return self._send_json(launch_ds4windows())

        if path == "/api/system/install_rtss":
            return self._send_json(install_rtss_official())

        if path == "/api/boost" or path == "/api/optimize/boost":
            res = perform_boost(
                trigger_source=body.get("trigger_source") or "بهینه‌سازی گیمینگ",
                selected_tweaks=body.get("selected_tweaks"),
                close_exes=body.get("close_exes") if "close_exes" in body else None,
                stop_services=body.get("stop_services") if "stop_services" in body else None,
                stop_win_services=body.get("stop_win_services") if "stop_win_services" in body else None,
            )
            s = CTX.db.get_settings()
            out = dict(res)
            last_copy = dict(CTX.last_boost) if CTX.last_boost else None
            out["status"] = get_cortex_status(s, CTX.snapshot_path, CTX.db.get_boost_logs(20), last_copy, is_overlay_running())
            return self._send_json(out)

        if path == "/api/optimize/selections":
            patch: Dict[str, Any] = {}
            if "cortex_close_exes" in body and isinstance(body["cortex_close_exes"], list):
                patch["cortex_close_exes"] = [str(x) for x in body["cortex_close_exes"]]
            if "cortex_stop_services" in body and isinstance(body["cortex_stop_services"], list):
                patch["cortex_stop_services"] = [str(x) for x in body["cortex_stop_services"]]
            if "cortex_stop_win_services" in body and isinstance(body["cortex_stop_win_services"], list):
                patch["cortex_stop_win_services"] = [str(x) for x in body["cortex_stop_win_services"]]
            if "cpu_affinity_mode" in body:
                mode = str(body["cpu_affinity_mode"]).strip().lower()
                patch["cpu_affinity_mode"] = mode if mode in ("all", "skip_core0") else "all"
            s = CTX.db.update_settings(patch) if patch else CTX.db.get_settings()
            return self._send_json({"ok": True, "settings": s})

        if path == "/api/optimize/restart_explorer":
            ok = restart_explorer_process()
            return self._send_json({"ok": ok, "explorer_running": True if ok else False})

        if path == "/api/optimize/ping":
            return self._send_json(check_gaming_pings())

        if path == "/api/optimize/startup":
            return self._send_json(set_startup_app_enabled(str(body.get("name") or ""), bool(body.get("enabled", True))))

        if path == "/api/system/restart_admin":
            import ctypes
            host_exe = CTX.root / "Midnight Launcher.exe"
            if not host_exe.is_file():
                return self._send_json({"ok": False, "error": "فایل Midnight Launcher.exe پیدا نشد."}, 404)
            rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", str(host_exe), "--restart-admin", str(CTX.root), 1)
            if rc <= 32:
                return self._send_json({"ok": False, "error": "مجوز Administrator لغو شد یا در دسترس نبود."}, 400)
            self._send_json({"ok": True, "message": "در حال راه‌اندازی مجدد با دسترسی Administrator..."})
            threading.Thread(target=lambda: (time.sleep(0.35), os._exit(0)), daemon=True).start()
            return

        if path == "/api/optimize/restore":
            rr = restore_cortex_boost(CTX.snapshot_path)
            CTX.is_boosted = False
            s = CTX.db.get_settings()
            rr["status"] = get_cortex_status(s, CTX.snapshot_path, CTX.db.get_boost_logs(20), CTX.last_boost, is_overlay_running())
            return self._send_json(rr)

        if path == "/api/optimize/clean":
            return self._send_json(clean_system_junk(body.get("categories") or []))

        if path == "/api/optimize/tweak":
            tid = str(body.get("id") or "")
            val = bool(body.get("enabled", True))
            s = CTX.db.get_settings()
            cmap = dict(s.get("cortex_tweaks") or {})
            cmap[tid] = val
            CTX.db.update_settings({"cortex_tweaks": cmap})
            return self._send_json({"ok": True, "cortex_tweaks": cmap})

        if path == "/api/workspaces":
            ws = CTX.db.save_workspace(body)
            return self._send_json({"ok": True, "workspace": ws, "workspaces": CTX.db.list_workspaces()})

        m = re.match(r"^/api/workspaces/(\d+)/launch$", path)
        if m:
            ws_id = int(m.group(1))
            ws = next((w for w in CTX.db.list_workspaces() if w["id"] == ws_id), None)
            if not ws:
                return self._send_json({"ok": False, "error": "پروفایل پیدا نشد."}, 404)
            launched = 0
            errors = []
            for iid in ws.get("item_ids", []):
                it = CTX.db.get_item(int(iid))
                if not it:
                    continue
                r = launch_item(it)
                if r.get("ok"):
                    CTX.db.record_launch(it["id"])
                    launched += 1
                else:
                    errors.append(f"{it['title']}: {r.get('error')}")
            CTX.db.record_workspace_launch(ws_id)
            return self._send_json({"ok": True, "launched": launched, "errors": errors})

        if path == "/api/settings":
            if "auto_start" in body:
                set_startup_enabled(CTX.app_name, CTX.exe_path, bool(body["auto_start"]))
            s = CTX.db.update_settings(body)
            s["auto_start"] = get_startup_enabled(CTX.app_name)
            return self._send_json({"ok": True, "settings": s})

        if path == "/api/backup/import":
            res = CTX.db.import_backup(body.get("data") or {}, merge=bool(body.get("merge", True)))
            return self._send_json({"ok": True, **res})

        if path == "/api/update/check":
            s = CTX.db.get_settings()
            url = body.get("manifest_url")
            if url is None:
                url = s.get("update_manifest_url", "")
            return self._send_json(check_for_updates(url, CTX.root))

        if path == "/api/update/apply_local":
            pkg = body.get("path", "")
            if not pkg:
                pkg = pick_file_dialog("انتخاب فایل آپدیت", "بسته آپدیت (*.exe;*.zip)|*.exe;*.zip")
            if not pkg:
                return self._send_json({"ok": False, "cancelled": True, "error": "فایلی انتخاب نشد."})
            return self._send_json(apply_update_package(pkg, CTX.root, "Midnight Launcher.exe"))

        if path == "/api/update/apply_url":
            return self._send_json(download_and_apply_update((body.get("url") or "").strip(), CTX.root, "Midnight Launcher.exe"))

        if path == "/api/shutdown":
            self._send_json({"ok": True})
            threading.Thread(target=lambda: (time.sleep(0.2), os._exit(0)), daemon=True).start()
            return

        return self._send_json({"ok": False, "error": "مسیر یافت نشد."}, 404)

    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        m = re.match(r"^/api/items/(\d+)$", parsed.path)
        if m:
            iid = int(m.group(1))
            updated = CTX.db.update_item(iid, self._read_json())
            if not updated:
                return self._send_json({"ok": False}, 404)
            return self._send_json({"ok": True, "item": _item_for_api(updated)})
        return self._send_json({"ok": False}, 404)

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        m = re.match(r"^/api/items/(\d+)$", parsed.path)
        if m:
            return self._send_json({"ok": CTX.db.delete_item(int(m.group(1)))})
        m = re.match(r"^/api/workspaces/(\d+)$", parsed.path)
        if m:
            return self._send_json({"ok": CTX.db.delete_workspace(int(m.group(1)))})
        return self._send_json({"ok": False}, 404)


def pick_free_port(preferred: int) -> int:
    for port in (preferred, preferred + 1, preferred + 2, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    return preferred


def main():
    global CTX
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="hub")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()

    CTX = AppContext("hub", PROJECT_ROOT)
    recover_abandoned_snapshot(CTX.snapshot_path)
    get_cpu_percent()  # Pre-warm CPU counter for accurate first reading
    threading.Thread(target=_global_game_watcher, daemon=True).start()
    port = pick_free_port(args.port or 47320)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"READY http://127.0.0.1:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
