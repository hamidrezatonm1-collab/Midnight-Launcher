"""SQLite local database layer shared by MY GAMES and MY SOFTWARE."""
import json
import re
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_SETTINGS_GAMES = {
    "auto_boost_on_play": True,
    "auto_boost_after_play": True,
    "boost_trim_ram": True,
    "boost_clean_temp": True,
    "boost_clear_clipboard": False,
    "minimize_on_launch": True,
    "auto_start": False,
    "auto_fetch_art": True,
    "steamgriddb_api_key": "",
    "default_view": "detail",
    "card_size": "medium",
    "bg_blur": 14,
    "bg_opacity": 42,
    "accent_color": "#ef4444",
    "show_hidden": False,
    "update_manifest_url": "",
    "snow_enabled": True,
    "custom_categories": [],
    "custom_game_categories": [],
    "theme": "christmas",
    "sfx_enabled": True,
    "controller_profile": "ps4",
    "auto_power_plan": True,
    "gaming_power_plan_guid": "",
    "auto_ds4windows": False,
    "overlay_corner": "top-left",
    "overlay_style": "full",
    "overlay_opacity": 84,
    "gamer_name": "GAMER",
    "gamer_emoji": "🎮",
    "gamer_avatar": "",
    "cracked_scan_folder": r"D:\Games",
    "language": "fa",
}

DEFAULT_SETTINGS_SOFTWARE = {
    "auto_boost_on_play": False,
    "auto_boost_after_play": False,
    "minimize_on_launch": False,
    "auto_start": False,
    "auto_fetch_art": False,
    "steamgriddb_api_key": "",
    "default_view": "grid",
    "card_size": "medium",
    "bg_blur": 18,
    "bg_opacity": 30,
    "accent_color": "#8b5cf6",
    "show_hidden": False,
    "update_manifest_url": "",
}


DEFAULT_SETTINGS_HUB = {
    "auto_boost_on_play": True,
    "auto_boost_after_play": True,
    "boost_trim_ram": True,
    "boost_clean_temp": True,
    "boost_clear_clipboard": False,
    "minimize_on_launch": True,
    "auto_start": False,
    "auto_fetch_art": True,
    "steamgriddb_api_key": "",
    "default_view": "detail",
    "card_size": "medium",
    "bg_blur": 14,
    "bg_opacity": 42,
    "accent_color": "#ef4444",
    "show_hidden": False,
    "update_manifest_url": "",
    "snow_enabled": True,
    "custom_categories": [],
    "custom_game_categories": [],
    "theme": "christmas",
    "sfx_enabled": True,
    "controller_profile": "ps4",
    "auto_power_plan": True,
    "gaming_power_plan_guid": "",
    "auto_ds4windows": False,
    "overlay_corner": "top-left",
    "overlay_style": "full",
    "overlay_opacity": 84,
    "gamer_name": "GAMER",
    "gamer_emoji": "🎮",
    "gamer_avatar": "",
    "cracked_scan_folder": r"D:\Games",
    "language": "fa",
}


class Database:
    def __init__(self, db_path: Path, mode: str):
        self.db_path = Path(db_path)
        self.mode = mode
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        with self._lock:
            cur = self._conn.cursor()
            cur.executescript(
                """
                PRAGMA journal_mode=WAL;
                PRAGMA synchronous=NORMAL;
                PRAGMA temp_store=MEMORY;
                PRAGMA cache_size=-8000;
                PRAGMA foreign_keys=ON;

                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL DEFAULT 'game',
                    title TEXT NOT NULL,
                    subtitle TEXT DEFAULT '',
                    exe_path TEXT DEFAULT '',
                    working_dir TEXT DEFAULT '',
                    launch_args TEXT DEFAULT '',
                    launch_uri TEXT DEFAULT '',
                    platform TEXT DEFAULT 'manual',
                    external_id TEXT DEFAULT '',
                    category TEXT DEFAULT '',
                    status TEXT DEFAULT 'none',
                    genre TEXT DEFAULT '',
                    release_year TEXT DEFAULT '',
                    developer TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    notes TEXT DEFAULT '',
                    rating REAL DEFAULT 0,
                    is_favorite INTEGER DEFAULT 0,
                    is_pinned INTEGER DEFAULT 0,
                    run_as_admin INTEGER DEFAULT 0,
                    playtime_seconds INTEGER DEFAULT 0,
                    launch_count INTEGER DEFAULT 0,
                    last_played INTEGER DEFAULT 0,
                    cover_path TEXT DEFAULT '',
                    hero_path TEXT DEFAULT '',
                    logo_path TEXT DEFAULT '',
                    icon_path TEXT DEFAULT '',
                    accent_color TEXT DEFAULT '#8b5cf6',
                    hidden INTEGER DEFAULT 0,
                    created_at INTEGER NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_items_platform_ext
                    ON items(platform, external_id);
                CREATE INDEX IF NOT EXISTS idx_items_exe
                    ON items(exe_path);

                CREATE TABLE IF NOT EXISTS workspaces (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    icon_color TEXT DEFAULT '#a855f7',
                    item_ids_json TEXT DEFAULT '[]',
                    launch_count INTEGER DEFAULT 0,
                    last_used INTEGER DEFAULT 0,
                    created_at INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS boost_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    freed_mb REAL DEFAULT 0,
                    before_used_mb REAL DEFAULT 0,
                    after_used_mb REAL DEFAULT 0,
                    total_mb REAL DEFAULT 0,
                    processes_trimmed INTEGER DEFAULT 0,
                    trigger_source TEXT DEFAULT 'manual',
                    wise_used INTEGER DEFAULT 0,
                    created_at INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL
                );
                """
            )
            defaults = (
                DEFAULT_SETTINGS_HUB
                if self.mode == "hub"
                else (DEFAULT_SETTINGS_GAMES if self.mode == "games" else DEFAULT_SETTINGS_SOFTWARE)
            )
            for k, v in defaults.items():
                cur.execute(
                    "INSERT OR IGNORE INTO settings (key, value_json) VALUES (?, ?)",
                    (k, json.dumps(v, ensure_ascii=False)),
                )
            self._conn.commit()
            # Migrate save_dir column if upgrading from earlier DB
            cols = {r[1] for r in self._conn.execute("PRAGMA table_info(items)").fetchall()}
            if "save_dir" not in cols:
                self._conn.execute("ALTER TABLE items ADD COLUMN save_dir TEXT DEFAULT ''")
                self._conn.commit()

    def _row_to_dict(self, row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
        if row is None:
            return None
        d = dict(row)
        d["is_favorite"] = bool(d.get("is_favorite"))
        d["is_pinned"] = bool(d.get("is_pinned"))
        d["run_as_admin"] = bool(d.get("run_as_admin"))
        d["hidden"] = bool(d.get("hidden"))
        return d

    def list_items(self, include_hidden: bool = False) -> List[Dict[str, Any]]:
        with self._lock:
            if include_hidden:
                rows = self._conn.execute(
                    "SELECT * FROM items ORDER BY is_pinned DESC, is_favorite DESC, last_played DESC, title COLLATE NOCASE ASC"
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM items WHERE hidden = 0 ORDER BY is_pinned DESC, is_favorite DESC, last_played DESC, title COLLATE NOCASE ASC"
                ).fetchall()
            return [self._row_to_dict(r) for r in rows]

    def get_item(self, item_id: int) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM items WHERE id = ?", (item_id,)
            ).fetchone()
            return self._row_to_dict(row)

    @staticmethod
    def _norm_title(title: str) -> str:
        s = (title or "").lower()
        s = re.sub(r"[™®©:\-_\.\(\)\[\]]+", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
        return s

    def find_existing(
        self, platform: str, external_id: str, exe_path: str, title: str = "", kind: str = ""
    ) -> Optional[Dict[str, Any]]:
        with self._lock:
            if external_id:
                row = self._conn.execute(
                    "SELECT * FROM items WHERE platform = ? AND external_id = ? LIMIT 1",
                    (platform, str(external_id)),
                ).fetchone()
                if row:
                    return self._row_to_dict(row)
            if exe_path:
                norm = exe_path.strip().lower().replace("/", "\\")
                rows = self._conn.execute(
                    "SELECT * FROM items WHERE LOWER(REPLACE(exe_path, '/', '\\')) = ? LIMIT 1",
                    (norm,),
                ).fetchall()
                if rows:
                    return self._row_to_dict(rows[0])
            nt = self._norm_title(title)
            if nt and len(nt) >= 3:
                sql = "SELECT * FROM items WHERE kind = ?" if kind else "SELECT * FROM items"
                params = (kind,) if kind else ()
                for r in self._conn.execute(sql, params).fetchall():
                    if self._norm_title(r["title"]) == nt:
                        return self._row_to_dict(r)
            return None

    def deduplicate_items(self) -> int:
        """Removes duplicate items keeping the oldest/most complete entry (with playtime/art)."""
        removed = 0
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM items ORDER BY playtime_seconds DESC, launch_count DESC, id ASC"
            ).fetchall()
            seen_exe = set()
            seen_title = set()
            to_delete = []
            for r in rows:
                exe = (r["exe_path"] or "").strip().lower().replace("/", "\\")
                tkey = (r["kind"] or "", self._norm_title(r["title"]))
                if (exe and exe in seen_exe) or (tkey[1] and tkey in seen_title):
                    to_delete.append(r["id"])
                else:
                    if exe:
                        seen_exe.add(exe)
                    if tkey[1]:
                        seen_title.add(tkey)
            for iid in to_delete:
                self._conn.execute("DELETE FROM items WHERE id = ?", (iid,))
                removed += 1
            if removed:
                self._conn.commit()
        return removed

    def add_item(self, data: Dict[str, Any]) -> Dict[str, Any]:
        fields = [
            "kind", "title", "subtitle", "exe_path", "working_dir", "launch_args",
            "launch_uri", "platform", "external_id", "category", "status", "genre",
            "release_year", "developer", "description", "notes", "rating",
            "is_favorite", "is_pinned", "run_as_admin", "playtime_seconds",
            "launch_count", "last_played", "cover_path", "hero_path", "logo_path",
            "icon_path", "accent_color", "hidden", "created_at",
        ]
        now = int(time.time())
        values = []
        for f in fields:
            if f == "created_at":
                values.append(int(data.get(f) or now))
            elif f in ("is_favorite", "is_pinned", "run_as_admin", "hidden"):
                values.append(1 if data.get(f) else 0)
            elif f in ("playtime_seconds", "launch_count", "last_played"):
                values.append(int(data.get(f) or 0))
            elif f == "rating":
                values.append(float(data.get(f) or 0))
            elif f == "kind":
                values.append(data.get(f) or ("game" if self.mode == "games" else "software"))
            elif f == "accent_color":
                values.append(data.get(f) or "#8b5cf6")
            else:
                values.append(str(data.get(f) or ""))

        placeholders = ",".join(["?"] * len(fields))
        cols = ",".join(fields)
        with self._lock:
            cur = self._conn.execute(
                f"INSERT INTO items ({cols}) VALUES ({placeholders})", values
            )
            self._conn.commit()
            return self.get_item(cur.lastrowid)

    def update_item(self, item_id: int, patch: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        allowed = {
            "kind", "title", "subtitle", "exe_path", "working_dir", "launch_args",
            "launch_uri", "platform", "external_id", "category", "status", "genre",
            "release_year", "developer", "description", "notes", "rating",
            "is_favorite", "is_pinned", "run_as_admin", "playtime_seconds",
            "launch_count", "last_played", "cover_path", "hero_path", "logo_path",
            "icon_path", "accent_color", "hidden", "save_dir",
        }
        sets = []
        vals = []
        for k, v in patch.items():
            if k not in allowed:
                continue
            sets.append(f"{k} = ?")
            if k in ("is_favorite", "is_pinned", "run_as_admin", "hidden"):
                vals.append(1 if v else 0)
            elif k in ("playtime_seconds", "launch_count", "last_played"):
                vals.append(int(v or 0))
            elif k == "rating":
                vals.append(float(v or 0))
            else:
                vals.append(str(v) if v is not None else "")
        if not sets:
            return self.get_item(item_id)
        vals.append(item_id)
        with self._lock:
            self._conn.execute(
                f"UPDATE items SET {', '.join(sets)} WHERE id = ?", vals
            )
            self._conn.commit()
            return self.get_item(item_id)

    def delete_item(self, item_id: int) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
            self._conn.commit()
            return cur.rowcount > 0

    def record_launch(self, item_id: int) -> Optional[Dict[str, Any]]:
        now = int(time.time())
        with self._lock:
            self._conn.execute(
                "UPDATE items SET launch_count = launch_count + 1, last_played = ? WHERE id = ?",
                (now, item_id),
            )
            self._conn.commit()
            return self.get_item(item_id)

    def add_playtime(self, item_id: int, seconds: int):
        if seconds <= 0:
            return
        with self._lock:
            self._conn.execute(
                "UPDATE items SET playtime_seconds = playtime_seconds + ? WHERE id = ?",
                (int(seconds), item_id),
            )
            self._conn.commit()

    # Workspaces (MY SOFTWARE)
    def list_workspaces(self) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM workspaces ORDER BY last_used DESC, id DESC"
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                try:
                    d["item_ids"] = json.loads(d.pop("item_ids_json", "[]") or "[]")
                except Exception:
                    d["item_ids"] = []
                out.append(d)
            return out

    def save_workspace(self, data: Dict[str, Any]) -> Dict[str, Any]:
        ws_id = data.get("id")
        name = str(data.get("name") or "پروفایل جدید").strip()
        desc = str(data.get("description") or "").strip()
        color = str(data.get("icon_color") or "#a855f7")
        item_ids = [int(x) for x in (data.get("item_ids") or [])]
        with self._lock:
            if ws_id:
                self._conn.execute(
                    "UPDATE workspaces SET name=?, description=?, icon_color=?, item_ids_json=? WHERE id=?",
                    (name, desc, color, json.dumps(item_ids), int(ws_id)),
                )
            else:
                cur = self._conn.execute(
                    "INSERT INTO workspaces (name, description, icon_color, item_ids_json, created_at) VALUES (?, ?, ?, ?, ?)",
                    (name, desc, color, json.dumps(item_ids), int(time.time())),
                )
                ws_id = cur.lastrowid
            self._conn.commit()
        for w in self.list_workspaces():
            if w["id"] == int(ws_id):
                return w
        return {}

    def record_workspace_launch(self, ws_id: int):
        with self._lock:
            self._conn.execute(
                "UPDATE workspaces SET launch_count = launch_count + 1, last_used = ? WHERE id = ?",
                (int(time.time()), int(ws_id)),
            )
            self._conn.commit()

    def delete_workspace(self, ws_id: int) -> bool:
        with self._lock:
            cur = self._conn.execute("DELETE FROM workspaces WHERE id = ?", (int(ws_id),))
            self._conn.commit()
            return cur.rowcount > 0

    # Boost logs
    def log_boost(self, stats: Dict[str, Any]):
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO boost_logs
                (freed_mb, before_used_mb, after_used_mb, total_mb, processes_trimmed, trigger_source, wise_used, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    float(stats.get("freed_mb", 0)),
                    float(stats.get("before_used_mb", 0)),
                    float(stats.get("after_used_mb", 0)),
                    float(stats.get("total_mb", 0)),
                    int(stats.get("processes_trimmed", 0)),
                    str(stats.get("trigger_source", "manual")),
                    1 if stats.get("wise_used") else 0,
                    int(time.time()),
                ),
            )
            self._conn.execute(
                "DELETE FROM boost_logs WHERE id NOT IN (SELECT id FROM boost_logs ORDER BY id DESC LIMIT 40)"
            )
            self._conn.commit()

    def get_boost_logs(self, limit: int = 12) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM boost_logs ORDER BY id DESC LIMIT ?", (int(limit),)
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["wise_used"] = bool(d.get("wise_used"))
                out.append(d)
            return out

    # Settings
    def get_settings(self) -> Dict[str, Any]:
        with self._lock:
            rows = self._conn.execute("SELECT key, value_json FROM settings").fetchall()
            out = {}
            for r in rows:
                try:
                    out[r["key"]] = json.loads(r["value_json"])
                except Exception:
                    out[r["key"]] = r["value_json"]
            return out

    def update_settings(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            for k, v in patch.items():
                self._conn.execute(
                    "INSERT INTO settings (key, value_json) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value_json=excluded.value_json",
                    (str(k), json.dumps(v, ensure_ascii=False)),
                )
            self._conn.commit()
        return self.get_settings()

    # Backup / Restore
    def export_backup(self) -> Dict[str, Any]:
        return {
            "app": self.mode,
            "version": 1,
            "exported_at": int(time.time()),
            "items": self.list_items(include_hidden=True),
            "workspaces": self.list_workspaces(),
            "settings": self.get_settings(),
        }

    def import_backup(self, payload: Dict[str, Any], merge: bool = True) -> Dict[str, int]:
        added = 0
        updated = 0
        if not merge:
            with self._lock:
                self._conn.execute("DELETE FROM items")
                self._conn.execute("DELETE FROM workspaces")
                self._conn.commit()
        for item in payload.get("items") or []:
            item_copy = dict(item)
            item_copy.pop("id", None)
            existing = self.find_existing(
                item_copy.get("platform", "manual"),
                item_copy.get("external_id", ""),
                item_copy.get("exe_path", ""),
            )
            if existing and merge:
                self.update_item(existing["id"], item_copy)
                updated += 1
            else:
                self.add_item(item_copy)
                added += 1
        for ws in payload.get("workspaces") or []:
            ws_copy = dict(ws)
            ws_copy.pop("id", None)
            self.save_workspace(ws_copy)
        if isinstance(payload.get("settings"), dict):
            self.update_settings(payload["settings"])
        return {"added": added, "updated": updated}
