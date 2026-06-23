"""
package_delivery.py
===================
Assembles the final buyer delivery archive:

    SDMAS_Source_Buyout_YYYYMMDD.zip
    └── SDMAS_Source_Buyout_YYYYMMDD/
        ├── SHA256SUMS.txt
        ├── LICENSE_TRANSFER.txt
        └── SDMAS_Buyout_Package/
            └── <full project tree — no dev debris>

Run from the project root:
    python package_delivery.py

Prerequisites
-------------
    • LICENSE_TRANSFER.txt must exist in the project root (fill in the
      bracketed fields before running this script).
    • No PyInstaller build is required — this packages the SOURCE only.

What is EXCLUDED from the package
----------------------------------
    • .env                  (contains live credentials)
    • backups/*.bak         (developer backup snapshots)
    • backups/sdmas_local.db (local SQLite DB with dev data)
    • logs/                 (developer log files)
    • plots/                (generated chart images)
    • __pycache__/ / *.pyc  (bytecode)
    • dist/ build/          (PyInstaller build artefacts)
    • SDMAS_Deployment.zip  (previous delivery ZIP)
    • debug_db.py, demo_data.py, patch_*.py, fix_*.py,
      extract_*.py, q.py, output.txt, *.txt scratch files
      (developer scaffolding not needed by buyer)
    • .fernet.key           (developer encryption key)
    • .sdmas_install_id     (developer install fingerprint)
"""

import hashlib
import os
import re
import shutil
import zipfile
from datetime import date
from pathlib import Path

ROOT     = Path(__file__).parent.resolve()
TODAY    = date.today().strftime("%Y%m%d")
PKG_NAME = f"SDMAS_Source_Buyout_{TODAY}"
ZIP_OUT  = ROOT / f"{PKG_NAME}.zip"

# ── Exclusion rules ───────────────────────────────────────────────────────────

# Exact filenames to always skip (case-insensitive on Windows)
_EXCLUDE_FILES = {
    ".env",
    ".fernet.key",
    ".sdmas_install_id",
    "sdmas_local.db",
    # Developer scratch files
    "debug_db.py",
    "demo_data.py",
    "q.py",
    "output.txt",
    "dm_tail.txt",
    "main_tail.txt",
    "main_top.txt",
    "tail.txt",
    "startup_test.txt",
    "patch_result.txt",
    "sec.txt",
    # Old delivery artefact
    "sdmas_deployment.zip",
    # Previous outer archive if it exists
    f"{PKG_NAME.lower()}.zip",
}

# Glob-style suffix patterns to skip
_EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".log", ".hmac_seed", ".bak"}

# Directory names to skip entirely
_EXCLUDE_DIRS = {
    "__pycache__",
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    "dist",
    "build",
    "logs",
    "plots",
    ".venv",
    "venv",
    "env",
    "node_modules",
}

# Files matching these regex patterns are excluded
_EXCLUDE_PATTERNS = [
    re.compile(r"^patch_"),
    re.compile(r"^fix_"),
    re.compile(r"^extract_"),
    re.compile(r"^backup_"),
]

# Developer-only scripts to drop regardless of name
_EXCLUDE_EXACT_SCRIPTS = {
    "patch_points.py", "patch_ui.py",
    "fix_icons.py", "fix_lint.py",
    "extract_doubt.py", "extract_info.py",
    "extract_info2.py", "extract_info3.py",
}


def _should_exclude(path: Path, root: Path) -> bool:
    """Return True if this path should be omitted from the package."""
    name_lower = path.name.lower()

    if path.suffix.lower() in _EXCLUDE_SUFFIXES:
        return True
    if name_lower in _EXCLUDE_FILES:
        return True
    if path.name in _EXCLUDE_EXACT_SCRIPTS:
        return True

    # Check parent dirs
    try:
        rel = path.relative_to(root)
    except ValueError:
        return False
    for part in rel.parts[:-1]:          # all directory components
        if part.lower() in _EXCLUDE_DIRS:
            return True

    # Pattern match on filename only
    for pat in _EXCLUDE_PATTERNS:
        if pat.search(path.name.lower()):
            return True

    # Skip .bak files anywhere
    if path.suffix.lower() == ".bak":
        return True

    # Skip the previous delivery ZIP
    if path.suffix.lower() == ".zip" and "deployment" in path.name.lower():
        return True

    return False


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _collect_files(root: Path) -> list[Path]:
    """Return all files under root that pass the exclusion filter."""
    result = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and not _should_exclude(p, root):
            result.append(p)
    return result


def build_package() -> None:
    print(f"\n{'='*64}")
    print(f"  SDMAS Delivery Packager")
    print(f"  Output: {PKG_NAME}.zip")
    print(f"{'='*64}\n")

    # ── Pre-flight checks ─────────────────────────────────────────────────────
    license_file = ROOT / "LICENSE_TRANSFER.txt"
    if not license_file.exists():
        print("[ERROR] LICENSE_TRANSFER.txt not found in project root.")
        raise SystemExit(1)

    unfilled = re.findall(r"\[(?!DATE OF TRANSACTION)[A-Z /]+\]", license_file.read_text())
    if unfilled:
        print(f"[WARN]  LICENSE_TRANSFER.txt still contains {len(unfilled)} "
              f"unfilled placeholder(s):")
        for p in sorted(set(unfilled)):
            print(f"         {p}")
        print("         Fill these in before sending the package to the buyer.\n")

    # ── Collect source files ──────────────────────────────────────────────────
    source_files = _collect_files(ROOT)
    print(f"  Source files collected : {len(source_files)}")

    # ── Compute SHA-256 hashes ────────────────────────────────────────────────
    print("  Computing SHA-256 hashes...")
    sums: list[tuple[str, str]] = []

    for src in source_files:
        rel = src.relative_to(ROOT).as_posix()
        arc = f"SDMAS_Buyout_Package/{rel}"
        digest = _sha256(src)
        sums.append((digest, arc))

    # Also hash LICENSE_TRANSFER.txt (it sits at archive root, not in package)
    lt_digest = _sha256(license_file)
    sums.append((lt_digest, "LICENSE_TRANSFER.txt"))

    # ── Build SHA256SUMS.txt content ──────────────────────────────────────────
    sha_lines = "\n".join(f"{d}  {p}" for d, p in sorted(sums, key=lambda x: x[1]))
    sha_header = (
        f"# SDMAS Source Buyout — SHA-256 Integrity Manifest\n"
        f"# Package  : {PKG_NAME}\n"
        f"# Generated: {date.today().isoformat()}\n"
        f"# Files    : {len(sums)}\n"
        f"#\n"
        f"# Verify on Linux/macOS : sha256sum -c SHA256SUMS.txt\n"
        f"# Verify on Windows PS  :\n"
        f"#   Get-Content SHA256SUMS.txt | ForEach-Object {{\n"
        f"#     $hash,$file = $_ -split '  ',2\n"
        f"#     $actual = (Get-FileHash $file -Algorithm SHA256).Hash.ToLower()\n"
        f"#     if ($actual -eq $hash) {{ 'OK: '+$file }} else {{ 'FAIL: '+$file }}\n"
        f"#   }}\n"
        f"#\n"
    )
    sha_content = sha_header + sha_lines + "\n"

    # Hash SHA256SUMS.txt itself so we can detect post-generation tampering
    sha_self_digest = hashlib.sha256(sha_content.encode()).hexdigest()
    sha_content += f"\n# Self-hash of this file: {sha_self_digest}\n"

    # ── Write the ZIP ─────────────────────────────────────────────────────────
    if ZIP_OUT.exists():
        ZIP_OUT.unlink()

    manifest: list[tuple[str, int]] = []

    with zipfile.ZipFile(ZIP_OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        outer = PKG_NAME  # e.g. SDMAS_Source_Buyout_20260622

        # 1. SHA256SUMS.txt at archive root
        sha_arc = f"{outer}/SHA256SUMS.txt"
        zf.writestr(sha_arc, sha_content)
        manifest.append((sha_arc, len(sha_content.encode())))

        # 2. LICENSE_TRANSFER.txt at archive root
        lt_arc = f"{outer}/LICENSE_TRANSFER.txt"
        zf.write(license_file, lt_arc)
        manifest.append((lt_arc, license_file.stat().st_size))

        # 3. Full source tree under SDMAS_Buyout_Package/
        for src in source_files:
            rel = src.relative_to(ROOT).as_posix()
            arc = f"{outer}/SDMAS_Buyout_Package/{rel}"
            zf.write(src, arc)
            manifest.append((arc, src.stat().st_size))

    # ── Print manifest summary ────────────────────────────────────────────────
    total_bytes = sum(s for _, s in manifest)
    zip_bytes   = ZIP_OUT.stat().st_size

    print(f"\n  {'-'*60}")
    print(f"  Archive structure:")
    print(f"  {PKG_NAME}/")
    print(f"  +-- SHA256SUMS.txt          ({len(sha_content.encode())/1024:.1f} KB)")
    print(f"  +-- LICENSE_TRANSFER.txt    ({license_file.stat().st_size/1024:.1f} KB)")
    print(f"  +-- SDMAS_Buyout_Package/   ({len(source_files)} source files)")
    print(f"  {'-'*60}")
    print(f"  Total uncompressed : {total_bytes / 1_048_576:.2f} MB")
    print(f"  Compressed ZIP     : {zip_bytes  / 1_048_576:.2f} MB")
    print(f"  Compression ratio  : {(1 - zip_bytes/total_bytes)*100:.1f}%")
    print(f"\n  [OK] Delivery archive ready:")
    print(f"       {ZIP_OUT}\n")

    # ── Remind about placeholders ─────────────────────────────────────────────
    if unfilled:
        print("  [!] ACTION REQUIRED: Fill in the placeholder fields in")
        print("     LICENSE_TRANSFER.txt and re-run this script before delivery.\n")


if __name__ == "__main__":
    build_package()
