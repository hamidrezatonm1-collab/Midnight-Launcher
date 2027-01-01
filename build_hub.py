"""Builds standalone Midnight Launcher v1.0.0 installers:
1) Lightweight / GitHub-ready: dist/Midnight Launcher Setup.exe
2) Full Offline All-in-One:    dist/Midnight Launcher Full Offline Setup.exe
"""
import argparse
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
PREREQS = ROOT / "prereqs"
CSC = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
NET_DIR = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319")

sys.path.insert(0, str(ROOT))
from app.updater import APP_BUILD, APP_VERSION


def add_dir(zf: zipfile.ZipFile, src: Path, prefix: str):
    for p in src.rglob("*"):
        if not p.is_file() or "__pycache__" in p.parts or p.suffix.lower() in (".pyc", ".pyo"):
            continue
        zf.write(p, f"{prefix}/{p.relative_to(src).as_posix()}")


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)
    if r.returncode != 0:
        print("STDOUT:", r.stdout[-2000:])
        print("STDERR:", r.stderr[-2000:])
        raise SystemExit(r.returncode)


def build_frozen_server(work_dir: Path, ico: Path) -> Path:
    print("0) Freezing app/server.py -> myhub_server.exe (PyInstaller) ...")
    dist_dir = work_dir / "pyi_dist"
    build_dir = work_dir / "pyi_build"
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--console",
        "--name", "myhub_server",
        f"--icon={ico}",
        f"--distpath={dist_dir}",
        f"--workpath={build_dir}",
        f"--specpath={work_dir}",
        f"--paths={ROOT}",
        "--hidden-import=app.artwork",
        "--hidden-import=app.booster",
        "--hidden-import=app.cortex_booster",
        "--hidden-import=app.db",
        "--hidden-import=app.scanners",
        "--hidden-import=app.system_tools",
        "--hidden-import=app.updater",
        "--hidden-import=app.win_utils",
        "--hidden-import=PIL._tkinter_finder",
        "--exclude-module=numpy",
        "--exclude-module=matplotlib",
        "--exclude-module=cv2",
        "--exclude-module=mediapipe",
        "--exclude-module=scipy",
        "--exclude-module=tkinter",
        "--exclude-module=sounddevice",
        "--exclude-module=fonttools",
        "--exclude-module=pytest",
        str(ROOT / "app" / "server.py"),
    ]
    run(cmd, cwd=ROOT)
    out = dist_dir / "myhub_server.exe"
    if not out.is_file():
        raise FileNotFoundError(f"Expected {out}")
    print(f"   OK -> {out.stat().st_size / (1024*1024):.2f} MB")
    return out


def compile_setup(out_exe: Path, ico: Path, manifest: Path, payload: Path, uninst: Path, png: Path, full_offline: bool):
    args = [
        str(CSC), "/nologo", "/target:winexe", "/optimize+",
        f"/win32icon:{ico}",
        f"/win32manifest:{manifest}",
        f"/out:{out_exe}",
        f"/resource:{payload},payload.zip",
        f"/resource:{uninst},uninstaller.exe",
        f"/resource:{png},app_icon.png",
    ]
    if full_offline:
        args.append("/define:FULL_OFFLINE")
        bundled = []
        mapping = [
            ("RTSSSetup737.exe", "prereq_rtss.exe"),
            ("vc_redist.x64.exe", "prereq_vcredist.exe"),
            ("ViGEmBus_1.22.0_x64_x86_arm64.exe", "prereq_vigembus.exe"),
            ("DS4Windows_3.9.9_x64.zip", "prereq_ds4windows.zip"),
            ("windowsdesktop-runtime-8-win-x64.exe", "prereq_dotnet8.exe"),
        ]
        for fname, res_name in mapping:
            fpath = PREREQS / fname
            if fpath.is_file():
                args.append(f"/resource:{fpath},{res_name}")
                bundled.append(f"{fname} ({fpath.stat().st_size / (1024*1024):.2f} MB)")
        if not bundled:
            raise FileNotFoundError(f"No offline prerequisite installers found in {PREREQS}")
        print(f"   Embedding offline prerequisites: {', '.join(bundled)}")

    args += [
        "/r:System.dll", "/r:System.Core.dll", "/r:System.Drawing.dll", "/r:System.Windows.Forms.dll",
        f"/r:{NET_DIR / 'System.IO.Compression.dll'}",
        f"/r:{NET_DIR / 'System.IO.Compression.FileSystem.dll'}",
        "/r:Microsoft.CSharp.dll",
        str(ROOT / "native" / "HubSetupWizard.cs"),
    ]
    run(args)
    print(f"   OK -> {out_exe.name} ({out_exe.stat().st_size / (1024*1024):.2f} MB)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("both", "standard", "offline"), default="both")
    opts = parser.parse_args()

    DIST.mkdir(parents=True, exist_ok=True)
    for old in DIST.iterdir():
        if old.is_file():
            old.unlink()

    ico = ROOT / "ui" / "my_games.ico"
    png = ROOT / "ui" / "my_games.png"
    pm_exe = ROOT / "native" / "bin" / "PresentMon.exe"
    manifest = ROOT / "native" / "app.manifest"

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        server_exe = build_frozen_server(tmp, ico)
        host_exe = tmp / "Midnight Launcher.exe"
        ov_exe = tmp / "FpsOverlay.exe"
        picker_exe = tmp / "FilePicker.exe"
        uninst = tmp / "Uninstall Midnight Launcher.exe"

        print("1) Compiling Midnight Launcher.exe (requireAdministrator) ...")
        run([
            str(CSC), "/nologo", "/target:winexe", "/optimize+",
            f"/win32icon:{ico}",
            f"/win32manifest:{manifest}",
            f"/out:{host_exe}",
            "/r:System.dll", "/r:System.Drawing.dll", "/r:System.Windows.Forms.dll",
            str(ROOT / "native" / "HubHost.cs"),
        ])
        print(f"   OK -> {host_exe.stat().st_size / 1024:.1f} KB")

        print("1b) Compiling FpsOverlay.exe ...")
        run([
            str(CSC), "/nologo", "/target:winexe", "/optimize+",
            f"/win32icon:{ico}", f"/out:{ov_exe}",
            "/r:System.dll", "/r:System.Drawing.dll", "/r:System.Windows.Forms.dll",
            str(ROOT / "native" / "FpsOverlay.cs"),
        ])
        print(f"   OK -> {ov_exe.stat().st_size / 1024:.1f} KB")

        print("1c) Compiling FilePicker.exe ...")
        run([
            str(CSC), "/nologo", "/target:winexe", "/optimize+",
            f"/win32icon:{ico}", f"/out:{picker_exe}",
            "/r:System.dll", "/r:System.Drawing.dll", "/r:System.Windows.Forms.dll",
            str(ROOT / "native" / "FilePicker.cs"),
        ])
        print(f"   OK -> {picker_exe.stat().st_size / 1024:.1f} KB")

        print("2) Compiling Uninstall Midnight Launcher.exe ...")
        run([
            str(CSC), "/nologo", "/target:winexe", "/optimize+",
            f"/win32icon:{ico}", f"/out:{uninst}",
            "/r:System.dll", "/r:System.Windows.Forms.dll",
            str(ROOT / "native" / "HubUninstaller.cs"),
        ])

        payload = tmp / "payload.zip"
        print("3) Packing standalone payload.zip ...")
        with zipfile.ZipFile(payload, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            add_dir(zf, ROOT / "ui", "ui")
            zf.write(host_exe, "Midnight Launcher.exe")
            zf.write(ov_exe, "FpsOverlay.exe")
            zf.write(picker_exe, "FilePicker.exe")
            zf.write(server_exe, "myhub_server.exe")
            if pm_exe.is_file():
                zf.write(pm_exe, "PresentMon.exe")
                print(f"   Bundled PresentMon.exe ({pm_exe.stat().st_size / 1024:.1f} KB)")
        print(f"   payload.zip -> {payload.stat().st_size / (1024*1024):.2f} MB")

        if opts.mode in ("both", "standard"):
            print("4a) Compiling Standard / GitHub-Ready Setup ...")
            compile_setup(DIST / "Midnight Launcher Setup.exe", ico, manifest, payload, uninst, png, full_offline=False)

        if opts.mode in ("both", "offline"):
            print("4b) Compiling Full Offline All-in-One Setup ...")
            compile_setup(DIST / "Midnight Launcher Full Offline Setup.exe", ico, manifest, payload, uninst, png, full_offline=True)

    print(f"Midnight Launcher v{APP_VERSION} (build {APP_BUILD}) build finished!")


if __name__ == "__main__":
    main()
