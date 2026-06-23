# SDMAS.spec  — PyInstaller build script
# Run with:  pyinstaller SDMAS.spec  (from the project root)

import os
import sys
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

block_cipher = None
ROOT = os.path.abspath(".")

# ── Hidden imports that PyInstaller misses ───────────────────────────────────
hidden = (
    collect_submodules("customtkinter")
    + collect_submodules("mysql.connector")
    + collect_submodules("sklearn")
    + collect_submodules("bcrypt")
    + collect_submodules("PIL")
    + collect_submodules("flask")
    + collect_submodules("flask_cors")
    + collect_submodules("flask_jwt_extended")
    + collect_submodules("matplotlib")
    + collect_submodules("cryptography")
    + collect_submodules("boto3")
    + collect_submodules("botocore")
    + [
        # Application packages
        "core", "core.config", "core.data_manager", "core.sqlite_schema",
        "core.session_manager", "core.state_manager", "core.initialize_features",
        "core.db_state", "core.sync_engine",
        "ui", "services", "security", "utils",
        # stdlib / third-party that are commonly missed
        "tkinter", "tkinter.ttk", "tkinter.messagebox", "tkinter.filedialog",
        "sqlite3", "_sqlite3",
        "bcrypt",
        "jwt", "dotenv", "python_dotenv",
        "cryptography", "cryptography.fernet",
        "cryptography.hazmat.primitives.ciphers.aead",
        # mysql-connector C-extension
        "mysql.connector.locales.eng.client_error",
        "_mysql_connector",
        # reportlab / PDF
        "reportlab", "reportlab.pdfgen", "reportlab.lib",
        # firebase / twilio (import-guarded in services)
        "firebase_admin", "twilio",
        # fitz / PyMuPDF
        "fitz",
    ]
)

# ── Data files to bundle ─────────────────────────────────────────────────────
datas = (
    collect_data_files("customtkinter")
    + collect_data_files("matplotlib")
    + collect_data_files("sklearn")
    + [
        # Application source packages (needed for runtime imports)
        (os.path.join(ROOT, "ui"),       "ui"),
        (os.path.join(ROOT, "core"),     "core"),
        (os.path.join(ROOT, "services"), "services"),
        (os.path.join(ROOT, "security"), "security"),
        (os.path.join(ROOT, "utils"),    "utils"),
        # Static assets — root folder then sub-folders explicitly
        (os.path.join(ROOT, "assets"),          "assets"),
        (os.path.join(ROOT, "assets", "papers"), "assets/papers"),
        # Database schema shipped so first-run init works without network
        (os.path.join(ROOT, "database.sql"),    "."),
        # Config / docs
        (os.path.join(ROOT, ".env.example"),    "."),
        (os.path.join(ROOT, "README.md"),        "."),
        (os.path.join(ROOT, "SETUP_GUIDE.md"),   "."),
    ]
)

# Add Documentation/ folder if present
_docs = os.path.join(ROOT, "Documentation")
if os.path.isdir(_docs):
    datas.append((_docs, "Documentation"))

a = Analysis(
    ["bootstrap.py"],
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "_tkinter_test", "test", "tests",
        "PyInstaller", "setuptools", "pip",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,          # onedir mode — faster startup, easier updates
    name="SDMAS",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=["vcruntime140.dll", "msvcp140.dll", "_ssl.pyd"],
    console=False,                  # no terminal window for end-users
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(ROOT, "assets", "icon.ico") if os.path.exists(
        os.path.join(ROOT, "assets", "icon.ico")) else None,
    version_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=["vcruntime140.dll", "msvcp140.dll", "_ssl.pyd"],
    name="SDMAS",
)
