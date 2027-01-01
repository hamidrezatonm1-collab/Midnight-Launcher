/* ===== Midnight Launcher i18n Engine (Persian FA / English EN) ===== */
(() => {
  "use strict";

  const FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
  const faToEnDigits = (s) => String(s ?? "").replace(/[۰-۹]/g, (d) => String(FA_DIGITS.indexOf(d)));
  const hasPersian = (s) => /[\u0600-\u06FF]/.test(String(s || ""));

  // Comprehensive exact phrase dictionary (longest phrases first during replacement)
  const DICT = {
    // Brand & Shell
    "لانچر شخصی بازی‌ها": "Personal Game Launcher",
    "بازی‌ها • لانچرها • نرم‌افزارها": "Games • Launchers • Software",
    "فایل را اینجا رها کنید": "Drop file here",
    "برای افزودن فایل": "To add a file",
    "یا تصویر کاور": "or cover image",
    "کارت پروفایل گیمر، لول، XP و نشان‌ها": "Gamer Profile Card, Level, XP & Badges",
    "تازه‌کار": "Rookie",
    "فیلترها": "Filters",
    "پلتفرم‌ها": "Platforms",
    "سیستم (CPU / رم)": "System (CPU / RAM)",
    "باز کردن بخش بهینه سازی": "Open Optimizer",
    "باز کردن صفحه بهینه سازی": "Open Optimizer Page",
    "در حال بررسی...": "Checking...",
    "جابه‌جایی سریع": "Quick Switch",
    "رفتن به MY SOFTWARE": "Switch to MY SOFTWARE",
    "بررسی آپدیت": "Check for Updates",
    "نسخه نهایی ۱.۰.۰": "Final Release v1.0.0",
    "نسخه نهایی": "Final Release",
    "ساخت:": "By:",
    "ساخت": "By",

    // Topbar & Subbar
    "جستجو در کتابخانه... (Ctrl+Space)": "Search library... (Ctrl+Space)",
    "اسم بازی، لانچر یا نرم‌افزار را تایپ کن...": "Type game, launcher, or app name...",
    "پاک کردن": "Clear",
    "مرتب‌سازی": "Sort",
    "آخرین اجرا": "Recently Played",
    "حروف الفبا": "Alphabetical",
    "بیشترین زمان": "Most Played",
    "پربازدیدترین": "Most Launched",
    "بالاترین امتیاز": "Highest Rated",
    "جدیدترین": "Newest",
    "حالت نمایش": "View Mode",
    "نمای جزئیات (Playnite)": "Detail View (Playnite)",
    "نمای شبکه‌ای": "Grid View",
    "نمای لیستی": "List View",
    "اسکن خودکار": "Auto Scan",
    "اسکن بازی‌های کرک‌شده و بدون استور (D:\\Games)": "Scan standalone / cracked games (D:\\Games)",
    "بازی‌های کرک‌شده": "Cracked Games",
    "افزودن دستی .exe": "Add .exe Manually",
    "افزودن": "Add",
    "بهینه سازی": "Optimizer",
    "آمار و نمودار گیمینگ": "Gaming Stats & Charts",
    "تنظیمات دسته (PS4 / Xbox & DS4Windows)": "Controller Settings (PS4 / Xbox & DS4Windows)",
    "نمایش/مخفی HUD و FPS Overlay (کلید میانبر: F9)": "Toggle HUD & FPS Overlay (Hotkey: F9)",
    "صداهای رابط کاربری": "UI Sound Effects",
    "تغییر تم (کریسمس / Midnight Purple / Cyberpunk / زمستون / سفارشی)": "Change Theme (Winter / Christmas / Midnight Purple / Cyberpunk / Custom)",
    "حالت Big Picture (شبیه PS5)": "Big Picture Mode (PS5-Style)",
    "تنظیمات": "Settings",
    "همه بازی‌ها": "All Games",
    "همه لانچرها": "All Launchers",
    "همه نرم‌افزارها": "All Software",
    "همه": "All",
    "اندازه کارت": "Card Size",
    "تاریخ و شمارش معکوس": "Date & Countdown",
    "وضعیت اتصال و باتری دسته": "Controller Connection & Battery",
    "بهینه‌سازی خودکار رم فعال است": "Auto RAM Optimization Active",
    "خروج": "Exit",
    "شروع": "Launch",
    "رم: --٪": "RAM: --%",
    "روز تا کریسمس": "days to Christmas",
    "کریسمس مبارک!": "Merry Christmas!",

    // Primary Tabs, Categories, Platforms, Status
    "بازی‌ها": "Games",
    "لانچرها": "Launchers",
    "نرم‌افزارها": "Software",
    "نرم‌افزار": "Software",
    "بازی": "Game",
    "دستی / کرک‌شده": "Manual / Cracked",
    "نصب‌شده ویندوز": "Windows Installed",
    "نسخه‌های Portable": "Portable Apps",
    "بدون وضعیت": "No Status",
    "در حال بازی": "Playing",
    "تمام‌شده": "Completed",
    "صف انتظار": "Backlog",
    "متوقف‌شده": "On Hold",
    "رها‌شده": "Dropped",
    "تدوین و گرافیک": "Video & Graphics",
    "برنامه‌نویسی": "Development",
    "مرورگرها": "Browsers",
    "صوت و تصویر": "Media & Audio",
    "ارتباطی": "Communication",
    "اداری و اسناد": "Office & Docs",
    "ابزار سیستم": "System Tools",
    "سایر": "Other",
    "داستانی": "Story",
    "آنلاین": "Online",
    "ماشینی": "Racing",
    "ورزشی / دونفره": "Sports / Co-op",
    "اکشن": "Action",
    "دسته‌بندی‌ها": "Categories",
    "دسته‌بندی": "Category",
    "دسته‌بندی بازی": "Game Category",
    "دسته‌بندی نرم‌افزار": "Software Category",
    "افزودن دسته‌بندی": "Add Category",
    "نام دسته‌بندی": "Category Name",
    "دسته‌بندی اضافه شد": "Category added",
    "دسته‌بندی حذف شد": "Category removed",
    "مثال: آنلاین، داستانی، طراحی...": "e.g. Online, Story, Design...",

    // Item Actions & Details
    "اجرای بازی": "Play Game",
    "بستن بازی": "Close Game",
    "اجرای نرم‌افزار": "Launch App",
    "بستن نرم‌افزار": "Close App",
    "باز کردن لانچر": "Open Launcher",
    "بستن لانچر": "Close Launcher",
    "اجرا": "Launch",
    "بستن": "Close",
    "بسته شد": "Closed",
    "اجرا شد": "Launched",
    "در حال اجرا": "Running",
    "در حال اجرای": "Launching",
    "امکان اجرا وجود نداشت.": "Could not launch.",
    "امکان بستن وجود نداشت.": "Could not close.",
    "خطا در اجرا": "Launch error",
    "خطا در بستن": "Close error",
    "ویرایش": "Edit",
    "حذف": "Delete",
    "حذف از لیست": "Remove from list",
    "حذف شد": "Removed",
    "حذف شود؟": "Delete?",
    "از لیست حذف شود؟": "remove from list?",
    "خطا در حذف": "Delete error",
    "باز کردن پوشه": "Open Folder",
    "باز کردن": "Open",
    "انتخاب کاور": "Choose Cover",
    "انتخاب کاور و بک‌گراند": "Choose Cover & Background",
    "تنظیم FPS": "FPS Settings",
    "تنظیم و پیش‌نمایش عدد FPS داخل بازی": "Configure & Preview In-Game FPS",
    "تنظیم رنگ، اندازه و مکان FPS با پیش‌نمایش": "Customize FPS color, size & corner with preview",
    "پیش‌نمایش صفحه‌ی بازی (فقط عدد FPS)": "Game Screen Preview (FPS Number Only)",
    "مکان روی صفحه (کلید سریع: Shift+F9)": "Screen Corner (Hotkey: Shift+F9)",
    "اندازه‌ی عدد FPS": "FPS Number Size",
    "رنگ عدد FPS": "FPS Number Color",
    "کوچک (پیشنهادی)": "Small (Recommended)",
    "متوسط": "Medium",
    "بزرگ": "Large",
    "بالا-چپ": "Top-Left",
    "بالا-راست": "Top-Right",
    "پایین-چپ": "Bottom-Left",
    "پایین-راست": "Bottom-Right",
    "بالا": "Top",
    "تنظیمات FPS ذخیره و روی RTSS اعمال شد": "FPS settings saved and applied to RTSS",
    "شورتکات": "Shortcut",
    "ساخت شورتکات روی دسکتاپ (اجرا با Midnight Launcher)": "Create Desktop Shortcut (launches via Midnight Launcher)",
    "شورتکات روی دسکتاپ ساخته شد": "Desktop shortcut created",
    "با کلیک روش از داخل Midnight Launcher باز می‌شه!": "Click it to launch through Midnight Launcher!",
    "خطا در ساخت شورتکات": "Shortcut creation failed",
    "بکاپ سیو": "Backup Saves",
    "بکاپ سیو ذخیره شد": "Save backup created",
    "خطا در بکاپ": "Backup error",
    "پوشه سیو بازی (برای Save Backup)": "Game Save Folder (for Save Backup)",
    "پوشه سیو بازی را انتخاب کن": "Select the game save folder",
    "زمان بازی": "Playtime",
    "زمان استفاده": "Usage Time",
    "مدت زمان": "Duration",
    "تعداد اجرا": "Launches",
    "امتیاز": "Rating",
    "ژانر": "Genre",
    "سازنده": "Developer",
    "وضعیت": "Status",
    "منبع": "Source",
    "منبع / دسته": "Source / Category",
    "پلتفرم و دسته": "Platform & Category",
    "مسیر فایل (.exe)": "Executable Path (.exe)",
    "مسیر فایل": "File Path",
    "آرگومان خط فرمان": "Command-Line Arguments",
    "عنوان": "Title",
    "مشخصات": "Details",
    "ثبت نشده": "Not recorded",
    "کمتر از ۱ دقیقه": "Less than 1 min",
    "ساعت و": "h",
    "ساعت": "h",
    "دقیقه": "min",
    "هرگز": "Never",
    "بار": "times",
    "بازی‌ای در این فیلتر نیست": "No games match this filter",
    "لانچری در لیست نیست": "No launchers in list",
    "نرم‌افزاری اضافه نشده": "No software added",
    "لیست خالی است": "List is empty",
    "لانچرها اسکن خودکار ندارند و موارد حذف‌شده برنمی‌گردند.": "Launchers do not auto-scan; removed items won't come back.",
    "لانچرها مدیریت دستی دارند.": "Launchers are managed manually.",
    "مدیریت دستی": "Manual Management",
    "ذخیره تغییرات": "Save Changes",
    "ذخیره تنظیمات": "Save Settings",
    "ذخیره و اعمال": "Save & Apply",
    "ذخیره پروفایل": "Save Profile",
    "ذخیره شد": "Saved",
    "انصراف": "Cancel",
    "عالی!": "Awesome!",
    "بروزرسانی": "Refresh",
    "عملیات": "Action",
    "تغییر کرد": "Updated",
    "تغییر بک‌گراند": "Change Background",
    "تغییر کاور": "Change Cover",
    "تغییر لوگو": "Change Icon",
    "حذف عکس": "Remove Image",
    "انتخاب عکس...": "Browse Image...",
    "تصویر انتخاب و ذخیره شد": "Image selected and saved",
    "در حال دانلود و اعمال تصویر...": "Downloading and applying image...",
    "در حال دانلود خودکار بک‌گراند و کاور...": "Auto-downloading background & cover...",
    "در حال دریافت پیشنهادها از Steam / SteamGridDB...": "Fetching artwork from Steam / SteamGridDB...",
    "کاورها (روی هرکدام کلیک کن تا انتخاب شود)": "Covers (click any to apply)",
    "بک‌گراندها (Hero)": "Backgrounds (Hero)",
    "تصویری پیدا نشد. می‌توانی نام انگلیسی دقیق‌تر بازی را جستجو کنی.": "No artwork found. Try searching the exact English game title.",
    "بازی اضافه شد (دانلود خودکار بک‌گراند در حال انجام)": "Game added (auto-fetching background artwork)",
    "بازی جدید": "New Game",
    "تکراری است": "Already exists",
    "اضافه شد": "Added",
    "بازی‌ها اضافه شدند": "games added",
    "مسیر خالی است": "Path is empty",

    // In-App File & Folder Picker
    "انتخاب پوشه (داخل لانچر)": "Select Folder (In-App)",
    "انتخاب فایل اجرایی (.exe / .lnk)": "Select Executable (.exe / .lnk)",
    "انتخاب تصویر (.png / .jpg / .webp)": "Select Image (.png / .jpg / .webp)",
    "انتخاب فایل آپدیت (.exe / .zip)": "Select Update Package (.exe / .zip)",
    "انتخاب همین پوشه": "Select This Folder",
    "انتخاب فایل": "Select File",
    "انتخاب پوشه": "Select Folder",
    "انتخاب...": "Browse...",
    "انتخاب": "Select",
    "انتخاب همه": "Select All",
    "انتخاب‌شده": "Selected",
    "پوشه قبلی": "Parent Folder",
    "درایوها": "Drives",
    "درایو": "Drive",
    "درایوها (مثلاً D:\\Games)": "Drives (e.g. D:\\Games)",
    "فیلتر اسم...": "Filter by name...",
    "یک پوشه را باز یا انتخاب کن": "Open or select a folder",
    "یک فایل را انتخاب کن": "Select a file",
    "ابتدا وارد یک پوشه شو یا یکی را انتخاب کن": "Open a folder or select one first",
    "هنوز فایلی انتخاب نشده": "No file selected yet",
    "کلیک: انتخاب • دابل‌کلیک: باز": "Click: select • Double-click: open",
    "در حال بارگذاری...": "Loading...",
    "موردی در این پوشه یافت نشد.": "No items found in this folder.",
    "خطا در خواندن پوشه": "Failed to read folder",

    // Scanners
    "اسکن بازی‌ها": "Scan Games",
    "اسکن بازی‌های کرک‌شده و بدون استور": "Scan Cracked / Standalone Games",
    "اسکن و انتخاب نرم‌افزارهای ویندوز": "Scan & Select Windows Software",
    "اسکن ویندوز": "Scan Windows",
    "اسکن مجدد": "Rescan",
    "اسکن کامل شد": "Scan complete",
    "اسکن": "Scan",
    "در حال اسکن بازی‌ها...": "Scanning games...",
    "در حال اسکن...": "Scanning...",
    "در حال بررسی پوشه بازی‌ها...": "Scanning games folder...",
    "افزودن بازی‌های انتخاب‌شده": "Add Selected Games",
    "افزودن موارد انتخاب‌شده": "Add Selected Items",
    "افزودن دستی فایل (.exe / .lnk)": "Add File Manually (.exe / .lnk)",
    "بازی مستقل/کرک‌شده در": "standalone/cracked games in",
    "نرم‌افزار پیدا شد": "apps found",
    "پیدا شد": "found",
    "پیدا نشد": "not found",
    "موردی انتخاب نشده": "No items selected",
    "، Epic، Ubisoft، EA و GOG (لانچرها اسکن نمی‌شوند)": ", Epic, Ubisoft, EA & GOG (launchers are not auto-scanned)",

    // Optimizer (Game Booster)
    "بهینه سازی (Game Booster)": "Optimizer (Game Booster)",
    "بهینه سازی گیمینگ (Game Booster)": "Gaming Optimizer (Game Booster)",
    "آماده بهینه‌سازی سیستم برای اجرای روان‌تر بازی‌ها.": "Ready to optimize your system for smoother gaming.",
    "تنظیمات واقعی رجیستری با Snapshot/Restore + پروسه‌ها + سرویس‌ها + پاکسازی سیستم": "Real registry tweaks with Snapshot/Restore + processes + services + junk cleaner",
    "در حال آنالیز سیستم...": "Analyzing system...",
    "اعمال توییک‌ها، آزادسازی رم و ذخیره Snapshot بازگردانی": "Apply tweaks, free RAM & save restore snapshot",
    "تمام تغییرات با RESTORE برمی‌گردند.": "All changes can be reverted with RESTORE.",
    "تمام تغییرات قابل بازگردانی هستند و قبل از اعمال در boost_snapshot.json ذخیره می‌شوند.": "All changes are reversible and backed up to boost_snapshot.json before applying.",
    "بازگردانی کامل": "Restore All",
    "سیستم به حالت اولیه بازگردانی شد": "System restored to original state",
    "سیستم به حالت عادی بازگشت": "System returned to normal",
    "بهینه‌سازی اعمال شد": "Optimization applied",
    "تنظیم ویندوز بازیابی شد": "Windows settings restored",
    "تنظیم بازیابی شد": "Settings restored",
    "رم آزاد شد": "RAM freed",
    "رم آزاد شده بود": "RAM had been freed",
    "رم آزادشده کل": "Total RAM Freed",
    "برای ویندوز آزاد شد": "freed for Windows",
    "رم مصرف‌شده از": "RAM used of",
    "آزاد از": "free of",
    "آمادگی گیمینگ": "Gaming Readiness",
    "٪ آمادگی": "% ready",
    "٪ پر)": "% used)",
    "گیمینگ فعال": "Gaming Active",
    "بهینه‌سازی‌های ویژه ویندوز": "Special Windows Tweaks",
    "بهینه‌سازی دسکتاپ و شبکه": "Desktop & Network Tweaks",
    "توییک‌های انتخاب‌شده": "Selected Tweaks",
    "برنامه‌های پس‌زمینه": "Background Apps",
    "برنامه اضافی سنگینی در حال اجرا نیست": "No heavy background apps running",
    "برنامه پس‌زمینه سنگینی یافت نشد": "No heavy background apps found",
    "در حال بررسی برنامه‌های باز...": "Checking running apps...",
    "برنامه • کلیک روی BOOST NOW آن‌ها را می‌بندد.": "apps • Click BOOST NOW to close them.",
    "برنامه بسته شد": "apps closed",
    "موقتاً بسته شد": "temporarily closed",
    "بازگردانی explorer.exe": "Restore explorer.exe",
    "خطا در بازگردانی explorer.exe": "Failed to restore explorer.exe",
    "سرویس‌های امن ویندوزی": "Safe Windows Services",
    "سرویس‌های غیرویندوزی": "Non-Windows Services",
    "سرویس‌های ویندوزی و غیرویندوزی": "Windows & Non-Windows Services",
    "اسکن سرویس‌ها": "Scan Services",
    "سرویس امن ویندوزیِ قابل توقفی در حال اجرا نیست.": "No stoppable Windows services running.",
    "سرویس غیرویندوزی در حال اجرا یافت نشد.": "No running non-Windows services found.",
    "سرویس متوقف شد": "service(s) stopped",
    "سرویس شروع شد": "service(s) started",
    "سرویس نیازمند Admin بود": "service(s) required Admin",
    "برای توقف سرویس‌های سیستمی، برنامه را با دسترسی Admin اجرا کنید.": "Run as Administrator to stop system services.",
    "انتخاب‌های شما ذخیره می‌شوند و در Auto-Boost هم اعمال می‌شوند.": "Your selections are saved and applied during Auto-Boost.",
    "مدیریت هسته‌های CPU برای بازی": "CPU Core Affinity for Games",
    "همه هسته‌ها": "All Cores",
    "آزادسازی Core 0": "Skip Core 0",
    "همه هسته‌های CPU فعال شد": "All CPU cores enabled",
    "هسته منطقی)": "logical cores)",
    "مصرف CPU": "CPU Usage",
    "پاکسازی فایل‌های اضافی": "Junk & Cache Cleaner",
    "پاکسازی فوری": "Clean Now",
    "پاکسازی کامل شد": "Cleanup complete",
    "مجموع کش و فایل‌های قابل پاکسازی": "Total cleanable cache & temp files",
    "تاریخچه نشست‌های بهینه‌سازی": "Boost Session History",
    "هنوز بهینه‌سازی ثبت نشده است.": "No boost sessions recorded yet.",
    "آخرین Boost: رم از": "Last Boost: RAM from",
    "در حال اجرای Game Booster...": "Running Game Booster...",
    "فضای خالی درایوها": "Free Drive Space",
    "مانیتور GPU": "GPU Monitor",
    "مانیتور دمای GPU (nvidia-smi) در HUD و بهینه‌سازی": "GPU Temp Monitor (nvidia-smi) in HUD & Optimizer",
    "مانیتور دمای GPU روشن شد": "GPU monitor enabled",
    "مانیتور دمای GPU خاموش شد": "GPU monitor disabled",
    "برنامه‌های استارتاپ ویندوز": "Windows Startup Apps",
    "برنامه‌ی استارتاپی در مسیر کاربر پیدا نشد.": "No user startup apps found.",
    "با خاموش‌کردن برنامه‌های غیرضروری هنگام روشن‌شدن ویندوز، سرعت بوت سیستم بالا می‌رود (بدون حذف برنامه).": "Disable unnecessary startup apps to speed up Windows boot (apps are not uninstalled).",
    "در استارتاپ فعال شد": "Enabled at startup",
    "تست پینگ و پکت‌لاس گیمینگ": "Gaming Ping & Packet Loss Tester",
    "تست واقعی پینگ به DNSهای گیمینگ، عمومی و سرور استیم قبل از شروع بازی آنلاین.": "Test real ping to gaming DNS, public DNS & Steam servers before playing online.",
    "شروع تست پینگ": "Start Ping Test",
    "در حال تست...": "Testing...",
    "سریع‌ترین پاسخ": "Fastest response",
    "برای بررسی پینگ، دکمه‌ی": "Click",
    "را بزنید.": "to test ping.",
    "پاورپلن‌های گیمینگ فوق‌پیشرفته و ویندوز": "Ultra Gaming & Windows Power Plans",
    "تمام پاورپلن‌های نصب‌شده روی ویندوز": "All installed Windows power plans",
    "ساخت و فعال": "Create & Activate",
    "حذف پاورپلن سفارشی": "Delete Custom Power Plan",
    "پاورپلن تغییر کرد": "Power plan changed",
    "پاورپلن برگشت": "Power plan restored",
    "پاورپلن حذف شد": "Power plan deleted",
    "خطا در ساخت/فعال‌سازی پاورپلن": "Failed to create/activate power plan",
    "پارامتر پیشرفته powercfg تنظیم شد": "advanced powercfg parameters applied",
    "اجرا به عنوان Administrator": "Run as Administrator",
    "(همیشگی برای نرم‌افزارها)": "(Always on for software)",
    "پاک کردن متن": "Clear text",
    "اجرا با دسترسی Admin": "Run as Admin",
    "دسترسی Administrator فعال است": "Administrator access active",
    "ادمین": "Admin",
    "خطا در دریافت دسترسی Admin": "Failed to obtain Admin access",
    "پنجره UAC ویندوز را تایید کنید": "Please accept the Windows UAC prompt",
    "در حال راه‌اندازی مجدد با دسترسی Administrator...": "Restarting as Administrator...",
    "روشن کردن": "Turn On",
    "روشن شد": "Turned On",
    "خاموش": "Off",
    "خاموش شد": "Turned Off",
    "فعال": "Active",
    "فعال شد": "Enabled",
    "فعال‌سازی": "Enable",
    "غیرفعال شد": "Disabled",
    "موجود": "Available",
    "فعال در سیستم": "Active on System",
    "حالت عادی": "Normal Mode",
    "حالت فشرده": "Compact Mode",
    "حالت کامل": "Full Mode",

    // FPS Overlay & RTSS
    "روشن کردن FPS": "Turn FPS On",
    "خاموش کردن FPS": "Turn FPS Off",
    "خاموش/روشن • Shift+F9: تغییر گوشه صفحه": "Toggle • Shift+F9: Cycle corner",
    "موقعیت HUD تغییر کرد": "HUD corner changed",
    "شفافیت HUD": "HUD Opacity",
    "نمایش خودکار FPS داخل بازی فعال شد": "Auto in-game FPS enabled",
    "نمایش خودکار FPS خاموش شد": "Auto in-game FPS disabled",
    "نمایش خودکار FPS واقعی هنگام اجرای بازی (PresentMon / RTSS)": "Auto-show real in-game FPS on launch (PresentMon / RTSS)",
    "نمایش خودکار عدد FPS واقعی هنگام اجرای بازی": "Auto-show pure FPS number on game launch",
    "برای Fullscreen/DX12 نصب RTSS پیشنهاد می‌شود": "Installing RTSS is recommended for Fullscreen/DX12",
    "نصب رسمی RTSS": "Install Official RTSS",
    "در حال دانلود RTSS...": "Downloading RTSS...",
    "در حال دانلود رسمی RTSS 7.3.7...": "Downloading official RTSS 7.3.7...",
    "خطا در نصب RTSS": "RTSS install failed",
    "فایل با SHA256 تایید می‌شود": "File verified with SHA256",
    "متصل (فعال در تمام بازی‌ها)": "Connected (active in all games)",
    "متصل": "Connected",

    // Post-Game Summary & Stats
    "گزارش بعد از بازی": "Post-Game Summary",
    "این بازی به‌صورت خودکار (Global Watcher) شناسایی شد.": "This game was automatically detected by Global Watcher.",
    "جلسه از داخل Midnight Launcher اجرا و ثبت شد.": "Session launched & recorded via Midnight Launcher.",
    "میانگین FPS": "Avg FPS",
    "مدت جلسه بازی": "Play Session Duration",
    "میانگین / اوج": "Avg / Peak",
    "اوج مصرف رم": "Peak RAM",
    "آمار و خلاصه گیمینگ Midnight Launcher": "Gaming Stats & Summary",
    "مجموع زمان بازی": "Total Playtime",
    "مجموع اجراها": "Total Launches",
    "تعداد بازی‌ها": "Total Games",
    "پربازدیدترین بازی‌ها": "Most Played Games",
    "وضعیت بازی‌ها": "Game Status Breakdown",
    "هنوز داده‌ای ثبت نشده": "No data recorded yet",

    // Settings, Themes, Controller, Profile
    "میزان Blur پس‌زمینه": "Background Blur",
    "شفافیت پس‌زمینه": "Background Opacity",
    "کلید API رایگان SteamGridDB (اختیاری)": "Free SteamGridDB API Key (Optional)",
    "تشخیص خودکار بازی‌های بیرون لانچر (Global Game Watcher)": "Auto-detect external games (Global Game Watcher)",
    "بهینه‌سازی خودکار رم قبل از شروع بازی": "Auto RAM Boost before launching game",
    "آزادسازی خودکار رم بعد از بستن بازی": "Auto RAM Restore after closing game",
    "تغییر خودکار Power Plan به حالت گیمینگ (TUF Xtreme)": "Auto-switch Power Plan to Gaming",
    "صداهای رابط کاربری (مثل PS5)": "UI Sound Effects (PS5-style)",
    "افکت ذرات / برف لایو پس‌زمینه": "Live background particles / snow effect",
    "افکت ذرات / برف پس‌زمینه": "Background particles / snow effect",
    "شروع خودکار همراه با ویندوز": "Launch automatically with Windows",
    "آپدیت و پشتیبان‌گیری": "Updates & Backup",
    "آدرس update_manifest.json (اختیاری)": "update_manifest.json URL (optional)",
    "آپدیت محلی": "Local Update",
    "انتخاب و ساخت تم Midnight Launcher": "Themes & Custom Theme Builder",
    "تم تغییر کرد": "Theme changed",
    "تم سفارشی": "Custom Theme",
    "تم سفارشی اعمال شد": "Custom theme applied",
    "تم‌ساز اختصاصی": "Custom Theme Builder",
    "اعمال تم سفارشی": "Apply Custom Theme",
    "رنگ اصلی": "Primary Color",
    "رنگ دوم": "Secondary Color",
    "زمستون برفی": "Winter Snow",
    "یخی، آبی قطبی و برف لایو": "Icy arctic blue & live snow",
    "کریسمس گیمینگ": "Christmas Gaming",
    "زمردی، قرمز و برف زنده": "Emerald, crimson & live snow",
    "بنفش نئونی کلاسیک": "Classic neon purple",
    "آبی سایبری و صورتی": "Cyber cyan & magenta",
    "ساخته شده با رنگ‌های دلخواه تو": "Built with your custom colors",
    "مرکز کنترلر (PS4 / Xbox & DS4Windows)": "Controller Center (PS4 / Xbox & DS4Windows)",
    "پروفایل نمایش دکمه‌ها و شبیه‌سازی": "Button Prompts & Emulation Profile",
    "پروفایل کنترلر تغییر کرد": "Controller profile changed",
    "شبیه‌سازی دسته فعال است": "Controller emulation active",
    "درایور مجازی ViGEmBus": "ViGEmBus Virtual Driver",
    "وضعیت DS4Windows": "DS4Windows Status",
    "اجرای DS4Windows (شبیه‌سازی کامل در بازی‌ها)": "Launch DS4Windows (full in-game emulation)",
    "اجرای خودکار DS4Windows قبل از شروع بازی": "Auto-launch DS4Windows before games",
    "تست زنده دسته و ویبره (Haptic Rumble)": "Live Controller Test & Haptic Rumble",
    "یک دکمه روی دسته فشار بده تا شناسایی شود...": "Press any button on your controller to detect...",
    "آنالوگ چپ": "Left Stick",
    "آنالوگ راست": "Right Stick",
    "تست ویبره قوی": "Strong Rumble Test",
    "تست ویبره ملایم": "Soft Rumble Test",
    "ویبره ارسال شد": "Rumble sent",
    "ویبره قوی ارسال شد": "Strong rumble sent",
    "دسته‌ای انتخاب نشده": "No controller detected",
    "کارت پروفایل گیمر": "Gamer Profile Card",
    "نام گیمری": "Gamer Tag",
    "آواتار تصویری": "Image Avatar",
    "آواتار بروز شد": "Avatar updated",
    "یا انتخاب آیکون سریع": "Or pick a quick icon",
    "نشان‌های گیمینگ": "Gaming Badges",
    "پروفایل ذخیره شد": "Profile saved",
    "نصب نیست": "Not installed",
    "نصب‌شده": "Installed",
    "آماده نصب": "Ready to install",
    "پیشنهادی": "Recommended",
    "راهنما": "Help",
    "جستجو...": "Search...",
    "جستجو": "Search",
    "فیلتر...": "Filter...",
    "خطا": "Error",
    "در حال جستجو...": "Searching...",
    "در حال اعمال...": "Applying...",
    "فایل": "file",
    "فایل)": "files)",
    "پروسه": "Process",
    "زمان": "Time",
    "گوشه": "Corner",
    "پس‌زمینه": "Background",
    "تنظیم)": "tweaks)",
    "هیچ‌کدام": "None",
    "بخش": "Section",
  };

  // Pre-sort keys longest-first so compound phrases translate before sub-phrases
  const SORTED_KEYS = Object.keys(DICT).sort((a, b) => b.length - a.length);

  function translateText(raw) {
    if (!raw || !hasPersian(raw)) return raw;
    let s = String(raw);
    const trimmed = s.trim();
    if (!trimmed) return raw;

    // Fast exact match (preserve leading/trailing whitespace)
    if (DICT[trimmed] !== undefined) {
      const idx = s.indexOf(trimmed);
      return s.slice(0, idx) + DICT[trimmed] + s.slice(idx + trimmed.length);
    }

    // Dynamic regex patterns
    let out = s;
    out = out.replace(/تنظیمات Midnight Launcher \(v([۰-۹0-9\.]+)\)/g, (_, v) => `Midnight Launcher Settings (v${faToEnDigits(v)})`);
    out = out.replace(/نسخه نهایی\s*([۰-۹0-9\.]+)/g, (_, v) => `Final Release v${faToEnDigits(v)}`);
    out = out.replace(/([۰-۹0-9]+)\s*ساعت و\s*([۰-۹0-9]+)\s*دقیقه/g, (_, h, m) => `${faToEnDigits(h)}h ${faToEnDigits(m)}m`);
    out = out.replace(/([۰-۹0-9]+)\s*ساعت/g, (_, h) => `${faToEnDigits(h)}h`);
    out = out.replace(/([۰-۹0-9]+)\s*دقیقه/g, (_, m) => `${faToEnDigits(m)} min`);
    out = out.replace(/([۰-۹0-9]+)\s*روز تا کریسمس/g, (_, d) => `${faToEnDigits(d)} days to Christmas`);
    out = out.replace(/([۰-۹0-9]+)\s*سرویس متوقف شد/g, (_, n) => `${faToEnDigits(n)} service(s) stopped`);
    out = out.replace(/([۰-۹0-9]+)\s*سرویس نیازمند Admin بود/g, (_, n) => `${faToEnDigits(n)} service(s) required Admin`);
    out = out.replace(/([۰-۹0-9]+)\s*تنظیم ویندوز بازیابی شد/g, (_, n) => `${faToEnDigits(n)} Windows setting(s) restored`);
    out = out.replace(/([۰-۹0-9]+)\s*تنظیم بازیابی شد/g, (_, n) => `${faToEnDigits(n)} setting(s) restored`);
    out = out.replace(/([۰-۹0-9]+)\s*پارامتر پیشرفته powercfg تنظیم شد/g, (_, n) => `${faToEnDigits(n)} advanced powercfg parameters applied`);
    out = out.replace(/([۰-۹0-9]+)\s*بازی اضافه شدند/g, (_, n) => `${faToEnDigits(n)} games added`);
    out = out.replace(/([۰-۹0-9]+)\s*نرم‌افزار پیدا شد/g, (_, n) => `${faToEnDigits(n)} apps found`);
    out = out.replace(/([۰-۹0-9]+)\s*هسته منطقی/g, (_, n) => `${faToEnDigits(n)} logical cores`);
    out = out.replace(/([۰-۹0-9]+)\s*بار/g, (_, n) => `${faToEnDigits(n)}×`);
    out = out.replace(/رم:\s*([۰-۹0-9\-\.]+)٪/g, (_, n) => `RAM: ${faToEnDigits(n)}%`);

    // Phrase replacement pass (only if Persian characters remain)
    if (hasPersian(out)) {
      for (let i = 0; i < SORTED_KEYS.length; i++) {
        const k = SORTED_KEYS[i];
        if (out.includes(k)) {
          out = out.split(k).join(DICT[k]);
          if (!hasPersian(out)) break;
        }
      }
    }

    // Normalize remaining Persian digits & percent sign in English mode
    if (/[۰-۹٪]/.test(out)) {
      out = faToEnDigits(out).replace(/٪/g, "%");
    }
    return out;
  }

  const origTextMap = new WeakMap();
  const origAttrMap = new WeakMap();
  const ATTRS = ["placeholder", "title", "aria-label"];
  let currentLang = "fa";
  let observer = null;
  let rafScheduled = false;

  function processTextNode(node) {
    if (!node || node.nodeType !== 3) return;
    const parent = node.parentElement;
    if (!parent) return;
    const tag = parent.tagName;
    if (tag === "SCRIPT" || tag === "STYLE" || tag === "TEXTAREA" || tag === "CODE") return;

    const val = node.nodeValue || "";
    if (currentLang === "en") {
      if (hasPersian(val) || /[۰-۹٪]/.test(val)) {
        if (!origTextMap.has(node)) origTextMap.set(node, val);
        const tr = translateText(val);
        if (tr !== val) node.nodeValue = tr;
      }
    } else if (origTextMap.has(node)) {
      const orig = origTextMap.get(node);
      if (node.nodeValue !== orig) node.nodeValue = orig;
    }
  }

  function processElementAttrs(el) {
    if (!el || el.nodeType !== 1) return;
    if (currentLang === "en") {
      for (const attr of ATTRS) {
        const v = el.getAttribute(attr);
        if (!v) continue;
        if (hasPersian(v) || /[۰-۹٪]/.test(v)) {
          let rec = origAttrMap.get(el);
          if (!rec) { rec = {}; origAttrMap.set(el, rec); }
          if (!(attr in rec)) rec[attr] = v;
          const tr = translateText(v);
          if (tr !== v) el.setAttribute(attr, tr);
        }
      }
    } else {
      const rec = origAttrMap.get(el);
      if (rec) {
        for (const attr of Object.keys(rec)) {
          if (el.getAttribute(attr) !== rec[attr]) el.setAttribute(attr, rec[attr]);
        }
      }
    }
  }

  function translateSubtree(root) {
    if (!root) return;
    if (root.nodeType === 3) { processTextNode(root); return; }
    if (root.nodeType !== 1 && root !== document) return;
    if (root.nodeType === 1) processElementAttrs(root);
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, null);
    let n = walker.nextNode();
    while (n) {
      if (n.nodeType === 3) processTextNode(n);
      else processElementAttrs(n);
      n = walker.nextNode();
    }
  }

  function startObserver() {
    if (observer || !document.body) return;
    const pending = new Set();
    observer = new MutationObserver((mutations) => {
      if (currentLang !== "en") return;
      for (const m of mutations) {
        if (m.type === "characterData" && m.target) pending.add(m.target);
        else if (m.type === "attributes" && m.target) processElementAttrs(m.target);
        else if (m.type === "childList") {
          m.addedNodes.forEach((n) => pending.add(n));
        }
      }
      if (pending.size && !rafScheduled) {
        rafScheduled = true;
        requestAnimationFrame(() => {
          rafScheduled = false;
          const list = Array.from(pending);
          pending.clear();
          list.forEach(translateSubtree);
        });
      }
    });
    observer.observe(document.body, {
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
      attributeFilter: ATTRS,
    });
  }

  function updateLangButton() {
    const btn = document.getElementById("btn-lang");
    if (!btn) return;
    btn.textContent = currentLang === "en" ? "FA" : "EN";
    btn.title = currentLang === "en" ? "تغییر زبان به فارسی" : "Switch Language to English";
    btn.classList.toggle("active-toggle", currentLang === "en");
  }

  function applyLanguage(lang) {
    currentLang = lang === "en" ? "en" : "fa";
    window.__ML_LANG = currentLang;
    document.documentElement.lang = currentLang;
    document.documentElement.dir = currentLang === "en" ? "ltr" : "rtl";
    if (document.body) document.body.dataset.lang = currentLang;
    try { localStorage.setItem("ml_lang", currentLang); } catch {}
    startObserver();
    translateSubtree(document.body || document.documentElement);
    updateLangButton();
  }

  // Instant pre-paint language from localStorage (updated again from backend settings on bootstrap)
  try {
    const saved = localStorage.getItem("ml_lang");
    if (saved === "en") {
      currentLang = "en";
      window.__ML_LANG = "en";
      document.documentElement.lang = "en";
      document.documentElement.dir = "ltr";
    } else {
      window.__ML_LANG = "fa";
    }
  } catch {
    window.__ML_LANG = "fa";
  }

  window.ML_I18N = {
    getLanguage: () => currentLang,
    applyLanguage,
    translateText,
    translateSubtree,
    faToEnDigits,
  };
})();
