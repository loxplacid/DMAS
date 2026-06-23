"""
updater.py
Check for updates against a GitHub raw version file.
Compares local VERSION against remote, offers download link.
"""
import threading
import urllib.request
import urllib.error
import json

LOCAL_VERSION = "2.0.0"

# Point this at your actual repo's raw version file
VERSION_URL = (
    "https://raw.githubusercontent.com/your-username/sdmas/main/version.json"
)
RELEASES_URL = "https://github.com/your-username/sdmas/releases/latest"


def _parse_version(v: str) -> tuple:
    try:
        return tuple(int(x) for x in v.strip().lstrip("v").split("."))
    except Exception:
        return (0, 0, 0)


def check_for_updates(callback):
    """
    Runs in a background thread. Calls callback(result_dict) on the main thread.
    result_dict keys: {"has_update": bool, "local": str, "remote": str,
                       "notes": str, "download_url": str, "error": str|None}
    """
    def _check():
        try:
            req = urllib.request.Request(
                VERSION_URL,
                headers={"User-Agent": "SDMAS-Updater/2.0"}
            )
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode())
            remote = data.get("version", "0.0.0")
            notes  = data.get("notes", "")
            dl_url = data.get("download_url", RELEASES_URL)
            has_update = _parse_version(remote) > _parse_version(LOCAL_VERSION)
            callback({
                "has_update": has_update,
                "local": LOCAL_VERSION,
                "remote": remote,
                "notes": notes,
                "download_url": dl_url,
                "error": None,
            })
        except urllib.error.URLError:
            callback({
                "has_update": False,
                "local": LOCAL_VERSION,
                "remote": "?",
                "notes": "",
                "download_url": RELEASES_URL,
                "error": "Could not reach update server (offline?)",
            })
        except Exception as e:
            callback({
                "has_update": False,
                "local": LOCAL_VERSION,
                "remote": "?",
                "notes": "",
                "download_url": RELEASES_URL,
                "error": str(e),
            })

    threading.Thread(target=_check, daemon=True).start()


def open_download_page(url: str = RELEASES_URL):
    import webbrowser
    webbrowser.open(url)
