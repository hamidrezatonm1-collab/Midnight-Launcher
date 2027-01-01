"""Artwork detection, Win32 high-res icon extraction, online metadata fetch, and branded card generation."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
import re
import ssl
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont


user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32
gdi32 = ctypes.windll.gdi32


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class ICONINFO(ctypes.Structure):
    _fields_ = [
        ("fIcon", wintypes.BOOL),
        ("xHotspot", wintypes.DWORD),
        ("yHotspot", wintypes.DWORD),
        ("hbmMask", wintypes.HBITMAP),
        ("hbmColor", wintypes.HBITMAP),
    ]


class BITMAP(ctypes.Structure):
    _fields_ = [
        ("bmType", wintypes.LONG),
        ("bmWidth", wintypes.LONG),
        ("bmHeight", wintypes.LONG),
        ("bmWidthBytes", wintypes.LONG),
        ("bmPlanes", wintypes.WORD),
        ("bmBitsPixel", wintypes.WORD),
        ("bmBits", ctypes.c_void_p),
    ]


BRAND_COLORS = {
    "photoshop": "#31a8ff",
    "illustrator": "#ff9a00",
    "premiere": "#9999ff",
    "after effects": "#9999ff",
    "lightroom": "#31a8ff",
    "audition": "#9999ff",
    "vs code": "#007acc",
    "visual studio": "#8b5cf6",
    "code": "#007acc",
    "pycharm": "#21d789",
    "intellij": "#fe315d",
    "blender": "#ea7600",
    "unity": "#94a3b8",
    "unreal": "#6366f1",
    "figma": "#a259ff",
    "spotify": "#1db954",
    "discord": "#5865f2",
    "telegram": "#26a5e4",
    "chrome": "#38bdf8",
    "edge": "#0ea5e9",
    "firefox": "#f97316",
    "brave": "#fb542b",
    "opera": "#ef4444",
    "obs": "#8b5cf6",
    "vlc": "#f97316",
    "winrar": "#a855f7",
    "7-zip": "#94a3b8",
    "steam": "#3b82f6",
    "epic": "#a855f7",
    "ubisoft": "#0ea5e9",
    "ea ": "#ef4444",
    "battle.net": "#00a8ff",
    "gog": "#c084fc",
    "riot": "#ef4444",
    "rockstar": "#f59e0b",
    "wise": "#22c55e",
    "word": "#2563eb",
    "excel": "#16a34a",
    "powerpoint": "#ea580c",
    "notion": "#e2e8f0",
    "postman": "#ff6c37",
    "docker": "#2496ed",
    "git": "#f05032",
    "python": "#3776ab",
    "notepad": "#84cc16",
}


def pick_brand_color(title: str) -> str:
    low = (title or "").lower()
    for k, col in BRAND_COLORS.items():
        if k in low:
            return col
    palette = ["#a855f7", "#8b5cf6", "#c084fc", "#ec4899", "#6366f1", "#7c3aed", "#38bdf8", "#818cf8"]
    idx = int(hashlib.md5(low.encode("utf-8", errors="ignore")).hexdigest(), 16) % len(palette)
    return palette[idx]


def _hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    h = (hex_str or "#8b5cf6").lstrip("#")
    if len(h) != 6:
        return (139, 92, 246)
    try:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except Exception:
        return (139, 92, 246)


def _hicon_to_pil(hicon) -> Optional[Image.Image]:
    if not hicon:
        return None
    ii = ICONINFO()
    if not user32.GetIconInfo(hicon, ctypes.byref(ii)):
        return None
    try:
        hbm = ii.hbmColor
        if not hbm:
            return None
        bm = BITMAP()
        if not gdi32.GetObjectW(hbm, ctypes.sizeof(BITMAP), ctypes.byref(bm)):
            return None
        w, h = bm.bmWidth, bm.bmHeight
        if w <= 0 or h <= 0 or w > 512 or h > 512:
            return None
        hdc = user32.GetDC(0)
        bmi = BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.biWidth = w
        bmi.biHeight = -h  # top-down
        bmi.biPlanes = 1
        bmi.biBitCount = 32
        bmi.biCompression = 0
        buf = ctypes.create_string_buffer(w * h * 4)
        got = gdi32.GetDIBits(hdc, hbm, 0, h, buf, ctypes.byref(bmi), 0)
        user32.ReleaseDC(0, hdc)
        if got == 0:
            return None
        img = Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).copy()
        # Check if alpha channel is all zero (legacy icons)
        alpha = img.getchannel("A")
        if alpha.getextrema() == (0, 0) and ii.hbmMask:
            mbm = BITMAP()
            if gdi32.GetObjectW(ii.hbmMask, ctypes.sizeof(BITMAP), ctypes.byref(mbm)):
                mw, mh = mbm.bmWidth, mbm.bmHeight
                if mw == w and mh >= h:
                    mbmi = BITMAPINFOHEADER()
                    mbmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
                    mbmi.biWidth = w
                    mbmi.biHeight = -h
                    mbmi.biPlanes = 1
                    mbmi.biBitCount = 32
                    mbuf = ctypes.create_string_buffer(w * h * 4)
                    hdc2 = user32.GetDC(0)
                    if gdi32.GetDIBits(hdc2, ii.hbmMask, 0, h, mbuf, ctypes.byref(mbmi), 0):
                        mask_img = Image.frombuffer("RGBA", (w, h), mbuf.raw, "raw", "BGRA", 0, 1)
                        inv_alpha = mask_img.getchannel("R").point(lambda v: 0 if v > 127 else 255)
                        img.putalpha(inv_alpha)
                    user32.ReleaseDC(0, hdc2)
        return img
    finally:
        if ii.hbmColor:
            gdi32.DeleteObject(ii.hbmColor)
        if ii.hbmMask:
            gdi32.DeleteObject(ii.hbmMask)


def extract_exe_icon(exe_path: str, out_png: Path, size: int = 256) -> bool:
    """Extracts the highest-resolution icon from an .exe / .ico / .dll into a PNG."""
    if not exe_path:
        return False
    src = exe_path.strip().strip('"')
    # Handle iconLocation format like "C:\path\app.exe,0"
    icon_index = 0
    if "," in src:
        parts = src.rsplit(",", 1)
        if parts[1].lstrip("-").isdigit() and Path(parts[0].strip('"')).exists():
            src = parts[0].strip('"')
            icon_index = int(parts[1])
    p = Path(src)
    if not p.is_file():
        return False

    out_png.parent.mkdir(parents=True, exist_ok=True)

    # If .ico directly, try Pillow first
    if p.suffix.lower() == ".ico":
        try:
            im = Image.open(p)
            im = im.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
            im.save(out_png)
            return True
        except Exception:
            pass

    # Try PrivateExtractIconsW for large crisp icons (256 -> 128 -> 64 -> 48)
    for try_size in (256, 128, 64, 48):
        try:
            hicons = (wintypes.HICON * 1)()
            icon_ids = (wintypes.UINT * 1)()
            extracted = user32.PrivateExtractIconsW(
                str(p), icon_index, try_size, try_size, hicons, icon_ids, 1, 0
            )
            if extracted > 0 and hicons[0]:
                img = _hicon_to_pil(hicons[0])
                user32.DestroyIcon(hicons[0])
                if img is not None:
                    # Ensure not empty
                    bbox = img.getbbox()
                    if bbox:
                        img = img.resize((size, size), Image.Resampling.LANCZOS) if img.size != (size, size) else img
                        img.save(out_png)
                        return True
        except Exception:
            pass

    # Fallback: ExtractIconExW
    try:
        large = (wintypes.HICON * 1)()
        cnt = shell32.ExtractIconExW(str(p), icon_index, large, None, 1)
        if cnt > 0 and large[0]:
            img = _hicon_to_pil(large[0])
            user32.DestroyIcon(large[0])
            if img is not None and img.getbbox():
                img.resize((size, size), Image.Resampling.LANCZOS).save(out_png)
                return True
    except Exception:
        pass

    return False


def generate_branded_card(
    title: str,
    accent_hex: str,
    icon_png: Optional[Path],
    out_cover: Path,
    out_hero: Optional[Path] = None,
    subtitle: str = "",
):
    """Generates a sleek Midnight Purple glass-style cover (600x900) and hero (1600x700) using icon + brand glow."""
    r, g, b = _hex_to_rgb(accent_hex or pick_brand_color(title))
    out_cover.parent.mkdir(parents=True, exist_ok=True)

    # Cover 600x900
    W, H = 600, 900
    img = Image.new("RGBA", (W, H), (14, 10, 24, 255))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-120, -100, 560, 560], fill=(r, g, b, 115))
    gd.ellipse([180, 420, 760, 1020], fill=(124, 58, 237, 85))
    glow = glow.filter(ImageFilter.GaussianBlur(95))
    img = Image.alpha_composite(img, glow)

    # Subtle grid pattern
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for x in range(0, W, 60):
        od.line([(x, 0), (x, H)], fill=(255, 255, 255, 9), width=1)
    for y in range(0, H, 60):
        od.line([(0, y), (W, y)], fill=(255, 255, 255, 9), width=1)
    img = Image.alpha_composite(img, overlay)

    # Center icon medallion
    icon_placed = False
    if icon_png and Path(icon_png).is_file():
        try:
            ic = Image.open(icon_png).convert("RGBA")
            ic.thumbnail((220, 220), Image.Resampling.LANCZOS)
            # soft shadow behind icon
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse(
                [W // 2 - 140, 230, W // 2 + 140, 510],
                fill=(r, g, b, 75),
            )
            sh = sh.filter(ImageFilter.GaussianBlur(40))
            img = Image.alpha_composite(img, sh)
            ix = (W - ic.width) // 2
            iy = 365 - ic.height // 2
            img.alpha_composite(ic, (ix, iy))
            icon_placed = True
        except Exception:
            pass

    d = ImageDraw.Draw(img)
    if not icon_placed:
        initials = "".join([w[0] for w in re.split(r"[\s\-_]+", title.strip()) if w])[:2].upper() or "★"
        d.rounded_rectangle([W // 2 - 105, 260, W // 2 + 105, 470], radius=48, fill=(r, g, b, 190))
        try:
            f_big = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 92)
        except Exception:
            f_big = ImageFont.load_default()
        bbox = d.textbbox((0, 0), initials, font=f_big)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.text(((W - tw) // 2, 365 - th // 2 - 12), initials, fill=(255, 255, 255, 245), font=f_big)

    # Title at bottom
    try:
        f_title = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 40)
        f_sub = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 24)
    except Exception:
        f_title = ImageFont.load_default()
        f_sub = f_title

    short_title = title.strip()[:26]
    tb = d.textbbox((0, 0), short_title, font=f_title)
    tw = tb[2] - tb[0]
    d.text(((W - tw) // 2, 660), short_title, fill=(248, 245, 255, 245), font=f_title)
    if subtitle:
        sb = d.textbbox((0, 0), subtitle[:32], font=f_sub)
        sw = sb[2] - sb[0]
        d.text(((W - sw) // 2, 725), subtitle[:32], fill=(216, 180, 254, 210), font=f_sub)

    img.convert("RGB").save(out_cover, "JPEG", quality=88)

    # Optional Hero 1600x700
    if out_hero:
        HW, HH = 1600, 700
        himg = Image.new("RGBA", (HW, HH), (12, 8, 22, 255))
        hg = Image.new("RGBA", (HW, HH), (0, 0, 0, 0))
        hgd = ImageDraw.Draw(hg)
        hgd.ellipse([-120, -180, 960, 760], fill=(r, g, b, 115))
        hgd.ellipse([820, 60, 1780, 920], fill=(88, 28, 135, 110))
        hgd.ellipse([480, 200, 1280, 780], fill=(236, 72, 153, 35))
        hg = hg.filter(ImageFilter.GaussianBlur(120))
        himg = Image.alpha_composite(himg, hg)
        if icon_png and Path(icon_png).is_file():
            try:
                ic = Image.open(icon_png).convert("RGBA")
                ic.thumbnail((340, 340), Image.Resampling.LANCZOS)
                ic_blur = ic.copy().filter(ImageFilter.GaussianBlur(28))
                ic_blur.putalpha(ic_blur.getchannel("A").point(lambda a: int(a * 0.28)))
                himg.alpha_composite(ic_blur, (180, (HH - ic_blur.height) // 2))
            except Exception:
                pass
        himg.convert("RGB").save(out_hero, "JPEG", quality=86)


def _ssl_ctx():
    return ssl.create_default_context()


def _http_get_bytes(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = 4) -> Optional[bytes]:
    req = urllib.request.Request(
        url,
        headers=headers or {"User-Agent": "MidnightLauncher/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_ssl_ctx()) as resp:
            if resp.status == 200:
                return resp.read()
    except Exception:
        return None
    return None


def find_steam_local_art(steam_root: Path, appid: str) -> Dict[str, str]:
    """Checks Steam's local appcache/librarycache/<appid>/ for cover, hero, logo, header."""
    cache_dir = steam_root / "appcache" / "librarycache" / str(appid)
    if not cache_dir.is_dir():
        return {}
    out: Dict[str, str] = {}
    candidates = {
        "cover": ["library_600x900.jpg", "library_600x900.png", "library_capsule.jpg", "header.jpg"],
        "hero": ["library_hero.jpg", "library_hero.png", "page_bg_generated_v6b.jpg", "header.jpg"],
        "logo": ["logo.png"],
        "header": ["header.jpg", "header.png"],
    }
    for key, names in candidates.items():
        for name in names:
            p = cache_dir / name
            if p.is_file() and p.stat().st_size > 1000:
                out[key] = str(p)
                break
        if key not in out:
            # Check nested hash folders (newer Steam layout)
            for p in cache_dir.rglob(names[0]):
                if p.is_file() and p.stat().st_size > 1000:
                    out[key] = str(p)
                    break
    return out


def _steam_browse_assets(appids: List[str]) -> Dict[str, Dict[str, str]]:
    """Uses official keyless IStoreBrowseService/GetItems API to resolve hashed 2024-2026 Steam artwork URLs."""
    clean_ids = []
    for a in appids:
        s = str(a or "").strip()
        if s.isdigit():
            clean_ids.append(int(s))
    if not clean_ids:
        return {}
    payload = {
        "ids": [{"appid": x} for x in clean_ids[:10]],
        "context": {"language": "english", "country_code": "US"},
        "data_request": {"include_assets": True},
    }
    inp = urllib.parse.quote(json.dumps(payload))
    raw = _http_get_bytes(f"https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?input_json={inp}", timeout=7)
    if not raw:
        return {}
    out: Dict[str, Dict[str, str]] = {}
    try:
        data = json.loads(raw.decode("utf-8", errors="ignore"))
        for st in (data.get("response", {}).get("store_items") or []):
            aid = str(st.get("appid") or "")
            assets = st.get("assets") or {}
            fmt = str(assets.get("asset_url_format") or f"steam/apps/{aid}/${{FILENAME}}")
            if not aid:
                continue

            def _url_for(key: str) -> str:
                fn = assets.get(key)
                if not fn:
                    return ""
                path = fmt.replace("${FILENAME}", str(fn))
                return f"https://shared.cloudflare.steamstatic.com/store_item_assets/{path}"

            out[aid] = {
                "cover": _url_for("library_capsule_2x") or _url_for("library_capsule") or _url_for("header_2x") or _url_for("header"),
                "cover_alt": _url_for("library_capsule") or _url_for("header"),
                "hero": _url_for("library_hero_2x") or _url_for("library_hero") or _url_for("raw_page_background") or _url_for("header_2x") or _url_for("header"),
                "header": _url_for("header_2x") or _url_for("header"),
                "logo": _url_for("library_logo_2x") or _url_for("library_logo"),
            }
    except Exception:
        pass
    return out


def fetch_steam_metadata_by_title(
    title: str, media_dir: Path, slug: str, steam_appid: str = ""
) -> Dict[str, Any]:
    """Searches Steam Store public API (no key needed) using modern IStoreBrowseService hashed URLs + CDN fallbacks."""
    result: Dict[str, Any] = {}
    appid = steam_appid.strip()
    if not appid and title:
        clean = re.sub(r"[®™©]", "", title).strip()
        queries = [clean]
        no_year = re.sub(r"\s+(?:19|20)\d{2}$", "", clean).strip()
        if no_year and no_year.lower() != clean.lower():
            queries.append(no_year)
        for q_try in queries:
            q = urllib.parse.quote(q_try)
            raw = _http_get_bytes(f"https://store.steampowered.com/api/storesearch/?term={q}&l=english&cc=US", timeout=6)
            if raw:
                try:
                    data = json.loads(raw.decode("utf-8", errors="ignore"))
                    items = data.get("items") or []
                    if items:
                        appid = str(items[0].get("id") or "")
                        if appid:
                            break
                except Exception:
                    pass
    if not appid:
        return result

    media_dir.mkdir(parents=True, exist_ok=True)
    modern = _steam_browse_assets([appid]).get(str(appid), {})

    cover_urls = [u for u in [
        modern.get("cover", ""),
        modern.get("cover_alt", ""),
        f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900_2x.jpg",
        f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900.jpg",
        f"https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{appid}/library_600x900.jpg",
        modern.get("header", ""),
        f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg",
    ] if u]
    hero_urls = [u for u in [
        modern.get("hero", ""),
        f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/library_hero.jpg",
        f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}/library_hero.jpg",
        modern.get("header", ""),
        f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/header.jpg",
    ] if u]
    logo_urls = [u for u in [
        modern.get("logo", ""),
        f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{appid}/logo.png",
        f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}/logo.png",
    ] if u]

    for url in cover_urls:
        b = _http_get_bytes(url, timeout=8)
        if b and len(b) > 4000:
            p = media_dir / f"{slug}_cover.jpg"
            p.write_bytes(b)
            result["cover_path"] = str(p)
            break

    for url in hero_urls:
        b = _http_get_bytes(url, timeout=8)
        if b and len(b) > 4000:
            p = media_dir / f"{slug}_hero.jpg"
            p.write_bytes(b)
            result["hero_path"] = str(p)
            break

    for url in logo_urls:
        b = _http_get_bytes(url, timeout=7)
        if b and len(b) > 1500:
            p = media_dir / f"{slug}_logo.png"
            p.write_bytes(b)
            result["logo_path"] = str(p)
            break

    # Fetch rich metadata
    det_raw = _http_get_bytes(f"https://store.steampowered.com/api/appdetails?appids={appid}&l=english")
    if det_raw:
        try:
            det = json.loads(det_raw.decode("utf-8", errors="ignore"))
            entry = det.get(str(appid), {})
            if entry.get("success") and entry.get("data"):
                d = entry["data"]
                if d.get("short_description"):
                    result["description"] = re.sub(r"<[^>]+>", "", d["short_description"]).strip()
                genres = [g.get("description", "") for g in (d.get("genres") or []) if g.get("description")]
                if genres:
                    result["genre"] = "، ".join(genres[:3])
                devs = d.get("developers") or []
                if devs:
                    result["developer"] = ", ".join(devs[:2])
                rd = (d.get("release_date") or {}).get("date") or ""
                m = re.search(r"(19|20)\d{2}", rd)
                if m:
                    result["release_year"] = m.group(0)
        except Exception:
            pass
    return result


def fetch_steamgriddb_art(title: str, api_key: str, media_dir: Path, slug: str) -> Dict[str, str]:
    """Optional SteamGridDB fetcher when user provides a free API key in Settings."""
    out: Dict[str, str] = {}
    if not api_key or not title:
        return out

    headers = {"Authorization": f"Bearer {api_key.strip()}", "User-Agent": "MidnightLauncher/1.0"}
    q = urllib.parse.quote(title.strip())
    raw = _http_get_bytes(f"https://www.steamgriddb.com/api/v2/search/autocomplete/{q}", headers=headers)
    if not raw:
        return out

    try:
        data = json.loads(raw.decode("utf-8", errors="ignore"))
        if not data.get("data"):
            return out

        gid = data["data"][0]["id"]
    except Exception:
        return out


    media_dir.mkdir(parents=True, exist_ok=True)
    for kind, ep, ext in [
        ("cover_path", f"grids/game/{gid}?dimensions=600x900", "jpg"),
        ("hero_path", f"heroes/game/{gid}", "jpg"),
        ("logo_path", f"logos/game/{gid}", "png"),
    ]:
        r = _http_get_bytes(f"https://www.steamgriddb.com/api/v2/{ep}", headers=headers)
        if not r:
            continue
        try:
            d = json.loads(r.decode("utf-8", errors="ignore"))
            if d.get("data"):
                url = d["data"][0].get("url")
                if url:
                    img_b = _http_get_bytes(url)
                    if img_b and len(img_b) > 2000:
                        p = media_dir / f"{slug}_{kind.replace('_path', '')}_sgdb.{ext}"
                        p.write_bytes(img_b)
                        out[kind] = str(p)
        except Exception:
            continue
    return out


def search_art_options(title: str, api_key: str = "") -> Dict[str, Any]:
    """Returns multiple cover & hero artwork URL options from Steam Store + optional SteamGridDB."""
    covers: List[Dict[str, str]] = []
    heroes: List[Dict[str, str]] = []
    clean = re.sub(r"[®™©]", "", (title or "")).strip()
    if not clean:
        return {"covers": [], "heroes": []}

    q = urllib.parse.quote(clean)
    raw = _http_get_bytes(f"https://store.steampowered.com/api/storesearch/?term={q}&l=english&cc=US", timeout=6)
    if raw:
        try:
            data = json.loads(raw.decode("utf-8", errors="ignore"))
            items = (data.get("items") or [])[:5]
            appids = [str(it.get("id") or "") for it in items if it.get("id")]
            modern_map = _steam_browse_assets(appids)
            for item in items:
                aid = str(item.get("id") or "")
                nm = str(item.get("name") or "")
                if not aid:
                    continue
                mod = modern_map.get(aid, {})
                cov_u = mod.get("cover") or f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{aid}/library_600x900.jpg"
                hero_u = mod.get("hero") or f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{aid}/library_hero.jpg"
                head_u = mod.get("header") or f"https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{aid}/header.jpg"
                covers.append({"url": cov_u, "label": f"{nm} (Steam Cover)", "source": "steam"})
                heroes.append({"url": hero_u, "label": f"{nm} (Hero)", "source": "steam"})
                if head_u and head_u != hero_u:
                    heroes.append({"url": head_u, "label": f"{nm} (Header)", "source": "steam"})
        except Exception:
            pass

    if api_key.strip():
        headers = {"Authorization": f"Bearer {api_key.strip()}", "User-Agent": "MYHUB/3.0"}
        sraw = _http_get_bytes(f"https://www.steamgriddb.com/api/v2/search/autocomplete/{q}", headers=headers, timeout=5)
        if sraw:
            try:
                sd = json.loads(sraw.decode("utf-8", errors="ignore"))
                if sd.get("data"):
                    gid = sd["data"][0]["id"]
                    for target, ep in [
                        (covers, f"grids/game/{gid}?dimensions=600x900"),
                        (heroes, f"heroes/game/{gid}"),
                    ]:
                        araw = _http_get_bytes(f"https://www.steamgriddb.com/api/v2/{ep}", headers=headers, timeout=5)
                        if not araw:
                            continue
                        ad = json.loads(araw.decode("utf-8", errors="ignore"))
                        for entry in (ad.get("data") or [])[:6]:
                            u = entry.get("url")
                            if u:
                                target.insert(0, {"url": u, "label": "SteamGridDB", "source": "sgdb"})
            except Exception:
                pass

    return {"covers": covers[:8], "heroes": heroes[:8]}


def download_art_url(url: str, dest: Path) -> bool:
    """Downloads artwork URL with automatic Steam CDN mirror fallback (cloudflare -> fastly -> akamai)."""
    candidates = [url]
    if "shared.cloudflare.steamstatic.com" in url:
        candidates.append(url.replace("shared.cloudflare.steamstatic.com", "shared.fastly.steamstatic.com"))
        candidates.append(url.replace("shared.cloudflare.steamstatic.com", "shared.akamai.steamstatic.com"))
    elif "shared.akamai.steamstatic.com" in url:
        candidates.append(url.replace("shared.akamai.steamstatic.com", "shared.cloudflare.steamstatic.com"))
        candidates.append(url.replace("shared.akamai.steamstatic.com", "shared.fastly.steamstatic.com"))
    elif "shared.fastly.steamstatic.com" in url:
        candidates.append(url.replace("shared.fastly.steamstatic.com", "shared.cloudflare.steamstatic.com"))
        candidates.append(url.replace("shared.fastly.steamstatic.com", "shared.akamai.steamstatic.com"))

    for u in candidates:
        b = _http_get_bytes(u, timeout=10)
        if b and len(b) > 1500:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b)
            return True
    return False
