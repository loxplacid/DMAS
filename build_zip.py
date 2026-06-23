"""
build_zip.py — Assemble the SDMAS buyer deployment ZIP.

Run from the project root AFTER building with PyInstaller:

    pyinstaller SDMAS.spec
    python build_zip.py

What it does
------------
1. Verifies dist/SDMAS/SDMAS.exe exists (PyInstaller onedir output).
2. Zips the entire dist/SDMAS/ tree as SDMAS_Deployment/app/.
3. Appends companion files: .env.example, database.sql, README.md,
   SETUP_GUIDE.md, and the Documentation/ folder.
4. Writes SDMAS_Deployment.zip next to this script.
5. Prints a manifest of every file in the archive.
"""

import os
import sys
import shutil
import zipfile
from pathlib import Path
from datetime import datetime

ROOT      = Path(__file__).parent.resolve()
DIST_DIR  = ROOT / "dist" / "SDMAS"          # onedir build output
DIST_EXE  = DIST_DIR / "SDMAS.exe"
ZIP_OUT   = ROOT / "SDMAS_Deployment.zip"

# Companion files copied alongside the app tree (src, arc-name inside zip)
COMPANIONS = [
    (ROOT / ".env.example",  "SDMAS_Deployment/.env.example"),
    (ROOT / "database.sql",  "SDMAS_Deployment/database.sql"),
    (ROOT / "README.md",     "SDMAS_Deployment/README.md"),
    (ROOT / "SETUP_GUIDE.md","SDMAS_Deployment/SETUP_GUIDE.md"),
]
COMPANION_DIRS = [
    (ROOT / "Documentation", "SDMAS_Deployment/Documentation"),
]


def check_build() -> bool:
    if not DIST_EXE.exists():
        print(
            f"\n[ERROR] {DIST_EXE} not found.\n"
            "Build first:  pyinstaller SDMAS.spec\n"
        )
        return False
    return True


def build_zip() -> None:
    print(f"\n{'-'*60}")
    print(f"  SDMAS Deployment ZIP Builder")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'-'*60}\n")

    if not check_build():
        sys.exit(1)

    if ZIP_OUT.exists():
        ZIP_OUT.unlink()

    manifest = []
    with zipfile.ZipFile(ZIP_OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:

        # ── 1. Entire onedir app tree ─────────────────────────────────────────
        file_count = 0
        for src_file in sorted(DIST_DIR.rglob("*")):
            if src_file.is_file():
                arc = "SDMAS_Deployment/app/" + src_file.relative_to(DIST_DIR).as_posix()
                zf.write(src_file, arc)
                manifest.append((arc, src_file.stat().st_size))
                file_count += 1
        print(f"  Bundled dist/SDMAS/  ({file_count} files)")

        # ── 2. Companion files ────────────────────────────────────────────────
        for src, arc in COMPANIONS:
            if Path(src).is_file():
                zf.write(src, arc)
                manifest.append((arc, Path(src).stat().st_size))
                print(f"  Added {Path(src).name}")
            else:
                print(f"  [WARN] {src} not found — skipping.")

        # ── 3. Companion directories ──────────────────────────────────────────
        for src_dir, arc_prefix in COMPANION_DIRS:
            src_dir = Path(src_dir)
            if src_dir.is_dir():
                count = 0
                for f in sorted(src_dir.rglob("*")):
                    if f.is_file():
                        arc = arc_prefix + "/" + f.relative_to(src_dir).as_posix()
                        zf.write(f, arc)
                        manifest.append((arc, f.stat().st_size))
                        count += 1
                print(f"  Added {src_dir.name}/  ({count} files)")
            else:
                print(f"  [WARN] {src_dir} not found — skipping.")

    # ── Print manifest ────────────────────────────────────────────────────────
    print(f"\n  {'-'*58}")
    print(f"  {'File':<48} {'Size':>8}")
    print(f"  {'-'*58}")
    total = 0
    # Only print non-app-tree items in detail to keep output readable
    summary_files = [m for m in manifest if "/app/" not in m[0]]
    app_files     = [m for m in manifest if "/app/" in m[0]]
    app_total     = sum(s for _, s in app_files)
    print(f"  {'SDMAS_Deployment/app/  (' + str(len(app_files)) + ' files)':<48} "
          f"{app_total / 1_048_576:.1f} MB")
    total += app_total
    for name, size in summary_files:
        label = f"{size / 1_048_576:.1f} MB" if size > 512_000 else f"{size / 1024:.1f} KB"
        print(f"  {name:<48} {label:>8}")
        total += size
    print(f"  {'-'*58}")
    print(f"  {'TOTAL (uncompressed)':<48} {total / 1_048_576:.1f} MB")

    zip_size = ZIP_OUT.stat().st_size / 1_048_576
    print(f"\n  [OK] {ZIP_OUT.name}  ({zip_size:.1f} MB compressed, "
          f"{len(manifest)} files)\n")
    print(f"  Delivery-ready archive:\n  {ZIP_OUT}\n")


if __name__ == "__main__":
    build_zip()
