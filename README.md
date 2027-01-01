<div align="center">

# 🌌 Midnight Launcher `v1.0.0`

**Unified PC Game Launcher • Game Booster • Real-Time In-Game FPS • Bilingual (FA / EN)**  
**لانچر یکپارچه‌ی بازی‌ها، لانچرها و نرم‌افزارها • بهینه‌سازی گیمینگ • FPS واقعی داخل بازی • دوزبانه (فارسی / انگلیسی)**

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011%20(64--bit)-0284c7?style=for-the-badge&logo=windows)](#)
[![Version](https://img.shields.io/badge/Version-1.0.0-7c3aed?style=for-the-badge)](#)
[![Languages](https://img.shields.io/badge/UI-English%20%7C%20فارسی-10b981?style=for-the-badge)](#)
[![License](https://img.shields.io/badge/License-MIT-fbbf24?style=for-the-badge)](LICENSE)

**Created by [Hamidrezatonm](https://github.com/hamidrezatonm1-collab)**  
[Telegram](https://t.me/Hamidrezatonm) • [Instagram](https://instagram.com/Hamidrezatonm)

[🇬🇧 English](#-english) • [🇮🇷 فارسی](#-فارسی)

</div>

---

## 🇬🇧 English

**Midnight Launcher** is a sleek, ultra-fast, standalone Windows desktop launcher that unifies your **Games**, **Launchers**, **Software**, and a **reversible Game Booster** — complete with **real in-game FPS**, **GPU temperature monitoring**, **PS5-style Big Picture mode**, and instant **English (LTR) ↔ Persian (RTL)** switching.

### ✨ Highlights
- **🌐 Bilingual UI & Installer (`EN / FA`):** Switch instantly between English (`LTR`) and Persian (`RTL`) from the topbar, Settings, or Setup Wizard — saved permanently.
- **🎮 Unified Library:** Manage **Games**, **Launchers** (manual control — deleted launchers never re-appear), and **Software** with custom categories.
- **🎯 Real In-Game FPS (`F9` / `Shift+F9`):** Integrates seamlessly with **RTSS 7.3.7** (pure FPS number with zero duplicate lines, live 16:9 corner/color/size preview) and **Intel PresentMon 2.6.1** (built-in fallback).
- **⚡ Reversible Game Booster (`Optimizer`):**
  - Real Windows registry tweaks with full Snapshot/Restore (`boost_snapshot.json`)
  - Safe Windows & non-Windows service manager + background process killer + temporary `explorer.exe` toggle
  - **4 Advanced Gaming Power Plans** (`Ultra Esports`, `Ultimate Max`, `Balanced Pro`, `Thermal Safe`)
  - **Live GPU Monitor** (`nvidia-smi` temp / usage / VRAM with ON/OFF toggle)
  - **Startup Apps Manager**, **Gaming Ping Checker**, and **Smart Junk/Cache Cleaner** (`%TEMP%`, `NVIDIA DXCache/GLCache`, `Steam`, `Epic`, `Edge`)
- **▶️ Live Play ⇄ Close Toggle:** Buttons update live across Detail, Grid, List, and Big Picture views.
- **🔗 Desktop Shortcuts (`--launch <id>`):** Launch any game directly through Midnight Launcher with auto-boost and FPS tracking.
- **🖼️ Smart Steam Artwork:** Fetches modern hashed Steam assets (`IStoreBrowseService`) with multi-CDN fallback, plus in-app cover/hero picker.
- **📁 In-App File & Folder Browser:** Sleek overlay modal directly inside the launcher — no messy Windows popup dialogs.
- **📊 Post-Game Summary & Global Game Watcher:** Tracks session duration, average FPS, `1% Low`, CPU/RAM peak, and auto-detects games launched outside Midnight Launcher.
- **🕹️ Controller Center:** `PS4 / Xbox` profile support with `DS4Windows` / `ViGEmBus` status detection & live haptic rumble tester.
- **🎨 Themes & Big Picture:** **Winter Snow (live animated snow)**, **Christmas Gaming**, **Midnight Purple**, **Cyberpunk Neon**, **Custom Theme Builder**, and a PS5-style **Big Picture Mode**.
- **🛡️ Strict Single-Instance & Maximized Launch:** Never opens duplicate windows; always launches maximized with Administrator privileges.

### 📥 Installation (No Python Required!)
1. Download **`Midnight Launcher Setup.exe`** from the [**Releases**](../../releases) page.
2. Run the installer (one single UAC prompt).
3. It automatically detects installed prerequisites and helps install what you need:
   - **`RTSS 7.3.7`** *(required for real FPS — verified official Guru3D download with `SHA256`, or offline via `prereqs\`)*
   - **`Microsoft VC++ 2015–2022 x64`** *(recommended)*
   - **`ViGEmBus v1.22.0`** & **`DS4Windows v3.9.9` + `.NET 8`** *(optional, for PS4/Xbox controller emulation)*
   - **`Intel PresentMon 2.6.1`** *(already bundled inside)*
4. **System Requirements:** Windows 10 / 11 (64-bit) + **Microsoft Edge** (pre-installed on Windows) or **Google Chrome**.

### 🛠️ Build from Source
Place `PresentMon.exe` (Intel PresentMon 2.6.1 x64) inside `native/bin/PresentMon.exe`, then run:
```bash
pip install -r requirements.txt
python build_hub.py --mode standard
```
To build the offline All-in-One installer (`prereqs\` folder required), run `python build_hub.py --mode offline` (or `--mode both`).

---

<div dir="rtl">

## 🇮🇷 فارسی

**`Midnight Launcher`** یک لانچر دسکتاپ مدرن، سریع و کاملاً مستقل برای ویندوز ۱۰/۱۱ است که **بازی‌ها**، **لانچرها**، **نرم‌افزارها** و یک **Game Booster واقعی و قابل بازگشت** را با **نمایش `FPS` واقعی داخل بازی**، **مانیتور دمای کارت گرافیک**، **حالت Big Picture (شبیه PS5)** و تغییر آنی زبان **فارسی (RTL) ↔ انگلیسی (LTR)** در یک برنامه جمع می‌کند.

### ✨ ویژگی‌های کلیدی
- **🌐 دوزبانه (فارسی / انگلیسی):** تغییر فوری زبان رابط کاربری و نصاب با ذخیره‌ی دائمی در تنظیمات.
- **🎮 کتابخانه یکپارچه:** مدیریت **بازی‌ها**، **لانچرها** (مدیریت کاملاً دستی — موارد حذف‌شده برنمی‌گردند) و **نرم‌افزارها** همراه با دسته‌بندی سفارشی.
- **🎯 نمایش `FPS` واقعی داخل بازی (`F9` / `Shift+F9`):** هماهنگ‌شده با **RTSS 7.3.7** (فقط عدد خالص FPS بدون خط تکراری، با پیش‌نمایش زنده‌ی ۱۶:۹ برای انتخاب رنگ، اندازه و گوشه) + **Intel PresentMon 2.6.1** داخلی.
- **⚡ بخش `بهینه سازی` (Game Booster قابل بازگشت):**
  - تنظیمات واقعی رجیستری همراه با Snapshot/Restore (`boost_snapshot.json`)
  - توقف سرویس‌های امن ویندوزی و غیرویندوزی + بستن برنامه‌های پس‌زمینه + بستن موقت `explorer.exe`
  - **۴ پاورپلن گیمینگ پیشرفته** (`Ultra Esports`, `Ultimate Max`, `Balanced Pro`, `Thermal Safe`)
  - **مانیتور زنده‌ی GPU** (`nvidia-smi` با کلید `ON / OFF`)
  - **مدیریت استارتاپ ویندوز**، **تست پینگ گیمینگ** و **پاک‌ساز کش** (`%TEMP%`, `NVIDIA DXCache/GLCache`, `Steam`, `Epic`, `Edge`)
- **▶️ دکمه‌ی زنده `اجرای بازی` ⇄ `بستن بازی`** در تمامی نماها (جزئیات، شبکه‌ای، لیستی و Big Picture).
- **🔗 شورتکات اختصاصی دسکتاپ (`--launch <id>`):** اجرای مستقیم بازی از طریق `Midnight Launcher`.
- **🖼️ دریافت خودکار کاور و بک‌گراند جدید Steam:** پشتیبانی از آدرس‌های هش‌شده‌ی جدید (`IStoreBrowseService`) + ۳ CDN پشتیبان.
- **📁 مرورگر فایل و پوشه‌ی داخل خود لانچر:** تمام بخش‌های انتخاب پوشه و فایل داخل خود برنامه باز می‌شوند (بدون پنجره‌ی جداگانه‌ی ویندوز).
- **📊 گزارش بعد از بازی و `Global Game Watcher`:** ثبت مدت جلسه، میانگین `FPS`، `1% Low`، اوج `CPU`/`RAM` و تشخیص خودکار بازی‌های اجرا‌شده بیرون از لانچر.
- **🕹️ مرکز کنترلر:** پروفایل `PS4 / Xbox` با تشخیص `DS4Windows` / `ViGEmBus` و تست زنده‌ی ویبره.
- **🎨 تم‌ها و Big Picture:** تم **زمستون برفی (برف لایو)**، **کریسمس گیمینگ**، **Midnight Purple**، **Cyberpunk Neon**، **تم‌ساز اختصاصی** و **Big Picture**.
- **🛡️ جلوگیری از اجرای تکراری و اجرا با حالت Maximize:** هیچ‌وقت دو پنجره‌ی همزمان باز نمی‌شود و همیشه تمام‌صفحه با دسترسی Administrator اجرا می‌شود.

### 📥 نصب و استفاده (بدون نیاز به Python!)
1. فایل **`Midnight Launcher Setup.exe`** را از بخش [**Releases**](../../releases) دانلود و اجرا کنید.
2. نصاب خودکار پیش‌نیازهای نصب‌نشده را تشخیص می‌دهد و با یک‌بار مجوز Administrator همه‌چیز را آماده می‌کند:
   - **`RTSS 7.3.7`** *(الزامی برای FPS واقعی — دانلود رسمی تایید‌شده با `SHA256` یا آفلاین از پوشه‌ی `prereqs\`)*
   - **`Microsoft VC++ 2015–2022 x64`** *(پیشنهادی)*
   - **`ViGEmBus v1.22.0`** و **`DS4Windows v3.9.9` + `.NET 8`** *(اختیاری — برای کنترلر)*
   - **`Intel PresentMon 2.6.1`** *(داخلی داخل فایل نصبی)*
3. **سیستم مورد نیاز:** ویندوز ۱۰/۱۱ (۶۴ بیت) + مرورگر **Microsoft Edge** یا **Chrome**.

### 🛠️ بیلد از سورس
فایل `PresentMon.exe` (نسخه‌ی `2.6.1` x64) را در `native/bin/PresentMon.exe` قرار دهید و اجرا کنید:
```bash
pip install -r requirements.txt
python build_hub.py --mode standard
```

### 📄 مجوز و سازنده
منتشرشده تحت مجوز [MIT](LICENSE) — **ساخت: Hamidrezatonm**  
Telegram: [@Hamidrezatonm](https://t.me/Hamidrezatonm) • Instagram: [@Hamidrezatonm](https://instagram.com/Hamidrezatonm)

</div>
