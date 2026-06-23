"""
web_server.py
Embedded FastAPI server — runs inside the desktop app on a background thread.
Teachers open http://<local-ip>:8765 on their phone to mark attendance.
"""
import threading
import socket

try:
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.responses import HTMLResponse, JSONResponse
    import uvicorn
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False

import core.data_manager as dm
import datetime

_server_thread = None
_server_running = False
_local_ip = "127.0.0.1"
_BASE_PORT = 8765
PORT = _BASE_PORT  # resolved at runtime


def find_free_port(start: int = _BASE_PORT, max_tries: int = 20) -> int:
    """Return the first TCP port >= *start* that is not already bound."""
    for port in range(start, start + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("", port))
                return port
            except OSError:
                continue
    raise OSError(f"No free port found in range {start}–{start + max_tries - 1}")


def get_network_info() -> dict:
    """
    Resolve the active intranet IP and a free port in one call.

    Returns a dict with keys:
        ip        – LAN IP (e.g. "192.168.1.42"); "127.0.0.1" when offline
        port      – verified free port (int)
        url       – ready-to-display string  "http://192.168.1.42:8765"
        is_local  – True when IP fell back to loopback (no LAN available)

    The UI label can consume *url* directly; *is_local* lets the label
    show a warning when the machine has no active network adapter.
    """
    ip   = _get_local_ip()
    port = find_free_port(_BASE_PORT)
    return {
        "ip":       ip,
        "port":     port,
        "url":      f"http://{ip}:{port}",
        "is_local": ip == "127.0.0.1",
    }

# ── SSE event queue (doubt replies, new doubts) ───────────────────────────────
import queue as _queue
import json as _json
_sse_queue: _queue.Queue = _queue.Queue(maxsize=200)


def broadcast_event(event_type: str, payload: dict) -> None:
    """Push an event into the SSE queue (called from UI threads)."""
    try:
        _sse_queue.put_nowait({"type": event_type, **payload})
    except _queue.Full:
        pass

# ── HTML UI served to mobile browser ─────────────────────────────────────────
_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SDMAS Attendance</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         background: #0f172a; color: #f1f5f9; min-height: 100vh; padding: 20px; }
  h1 { font-size: 1.4rem; color: #818cf8; margin-bottom: 4px; }
  p.sub { font-size: 0.85rem; color: #64748b; margin-bottom: 20px; }
  select, button { width: 100%; padding: 12px; border-radius: 10px;
                   border: 1px solid #334155; font-size: 1rem; margin-bottom: 12px; }
  select { background: #1e293b; color: #f1f5f9; }
  button { background: #4f46e5; color: white; border: none; cursor: pointer;
           font-weight: 600; transition: background 0.2s; }
  button:hover { background: #4338ca; }
  .card { background: #1e293b; border-radius: 12px; padding: 14px 16px;
          margin-bottom: 10px; display: flex; align-items: center;
          justify-content: space-between; border: 1px solid #334155; }
  .name { font-size: 1rem; font-weight: 500; }
  .toggle { display: flex; gap: 8px; }
  .toggle label { padding: 6px 14px; border-radius: 20px; cursor: pointer;
                  font-size: 0.85rem; font-weight: 600; border: 1px solid #334155; }
  input[type=radio] { display: none; }
  input[value=present]:checked + label { background: #052e16; color: #34d399; border-color: #34d399; }
  input[value=absent]:checked  + label { background: #2d0a0a; color: #f87171; border-color: #f87171; }
  #msg { padding: 12px; border-radius: 10px; text-align: center;
         font-weight: 600; display: none; margin-top: 8px; }
  .ok  { background: #052e16; color: #34d399; }
  .err { background: #2d0a0a; color: #f87171; }
</style>
</head>
<body>
<h1>📅 SDMAS Attendance</h1>
<p class="sub">Mark attendance from your phone</p>

<select id="classSelect" onchange="loadStudents()">
  <option value="">— Select Class —</option>
</select>

<div id="studentList"></div>
<button onclick="submitAttendance()" id="submitBtn" style="display:none">
  ✅ Save Attendance
</button>
<div id="msg"></div>

<script>
const API = '';
let students = [];

async function init() {
  const r = await fetch(API + '/api/classes');
  const data = await r.json();
  const sel = document.getElementById('classSelect');
  data.forEach(c => {
    const o = document.createElement('option');
    o.value = c.id; o.textContent = c.name;
    sel.appendChild(o);
  });
}

async function loadStudents() {
  const cid = document.getElementById('classSelect').value;
  if (!cid) return;
  const r = await fetch(API + '/api/students?class_id=' + cid);
  students = await r.json();
  const list = document.getElementById('studentList');
  list.innerHTML = '';
  students.forEach(s => {
    list.innerHTML += `
      <div class="card">
        <span class="name">${s.name}</span>
        <div class="toggle">
          <input type="radio" name="att_${s.id}" id="p_${s.id}" value="present" checked>
          <label for="p_${s.id}">Present</label>
          <input type="radio" name="att_${s.id}" id="a_${s.id}" value="absent">
          <label for="a_${s.id}">Absent</label>
        </div>
      </div>`;
  });
  document.getElementById('submitBtn').style.display = 'block';
}

async function submitAttendance() {
  const records = students.map(s => ({
    student_id: s.id,
    status: document.querySelector(`input[name=att_${s.id}]:checked`).value
  }));
  const r = await fetch(API + '/api/attendance', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({records, date: new Date().toISOString().slice(0,10)})
  });
  const msg = document.getElementById('msg');
  if (r.ok) {
    msg.className = 'ok'; msg.textContent = '✅ Attendance saved!';
  } else {
    msg.className = 'err'; msg.textContent = '❌ Failed to save.';
  }
  msg.style.display = 'block';
  setTimeout(() => msg.style.display = 'none', 3000);
}

init();
</script>
</body>
</html>"""


def _get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def create_app():
    app = FastAPI(title="SDMAS Mobile API", version="1.0")

    @app.get("/", response_class=HTMLResponse)
    async def index():
        return _HTML

    @app.get("/api/classes")
    async def get_classes():
        classes = dm.fetch_classes()
        return JSONResponse(classes or [])

    @app.get("/api/students")
    async def get_students(class_id: int = 0):
        if not class_id:
            raise HTTPException(400, "class_id required")
        students = dm.fetch_students_by_class(class_id)
        return JSONResponse(students or [])

    @app.post("/api/attendance")
    async def post_attendance(request: Request):
        body = await request.json()
        records = body.get("records", [])
        date_str = body.get("date", str(datetime.date.today()))
        try:
            conn = dm.get_db_connection()
            if not conn:
                raise HTTPException(500, "DB error")
            cur = conn.cursor()
            for rec in records:
                cur.execute("""
                    INSERT INTO attendance (student_id, date, status)
                    VALUES (%s, %s, %s)
                    ON DUPLICATE KEY UPDATE status=%s
                """, (rec["student_id"], date_str, rec["status"], rec["status"]))
            conn.commit()
            cur.close(); conn.close()
            return {"ok": True, "saved": len(records)}
        except Exception as e:
            raise HTTPException(500, str(e))

    @app.get("/api/doubts/stream")
    async def doubt_stream(request: Request):
        """
        SSE endpoint — clients connect once and receive push events.
        Event format:  data: {"type": "doubt_answered", ...}\n\n
        The desktop app calls broadcast_event() which drops items into
        _sse_queue; this generator drains it.
        """
        from fastapi.responses import StreamingResponse
        import asyncio

        async def _generator():
            yield "retry: 3000\n\n"          # tell client to reconnect after 3 s
            while True:
                if await request.is_disconnected():
                    break
                try:
                    item = _sse_queue.get_nowait()
                    yield f"data: {_json.dumps(item)}\n\n"
                except _queue.Empty:
                    await asyncio.sleep(0.5)

        return StreamingResponse(_generator(),
                                 media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache",
                                          "X-Accel-Buffering": "no"})

    @app.get("/api/stats")
    async def get_stats():
        try:
            conn = dm.get_db_connection()
            if not conn:
                return {}
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM students")
            students = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM teachers")
            teachers = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM classes")
            classes = cur.fetchone()[0]
            cur.close(); conn.close()
            return {"students": students, "teachers": teachers, "classes": classes}
        except Exception:
            return {}

    return app


def start_server() -> dict | None:
    """
    Start the FastAPI server on a free LAN port.

    Returns the same dict as get_network_info() so callers can pass
    *result['url']* straight to a UI label, or None if unavailable.
    """
    global _server_thread, _server_running, _local_ip, PORT
    if _server_running or not FASTAPI_AVAILABLE:
        return None
    info     = get_network_info()
    _local_ip = info["ip"]
    PORT      = info["port"]
    app = create_app()

    def _run():
        global _server_running
        _server_running = True
        try:
            uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="error")
        except Exception:
            pass
        _server_running = False

    _server_thread = threading.Thread(target=_run, daemon=True)
    _server_thread.start()
    return info


def get_server_url() -> dict | None:
    """Return the active network info dict, or None if not running."""
    if not _server_running:
        return None
    return {
        "ip":       _local_ip,
        "port":     PORT,
        "url":      f"http://{_local_ip}:{PORT}",
        "is_local": _local_ip == "127.0.0.1",
    }


def is_running():
    return _server_running
