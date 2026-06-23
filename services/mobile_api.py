"""Mobile API - RESTful API with JWT Authentication"""
import os
import socket
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required
import core.data_manager as dm
from datetime import timedelta

_BASE_PORT = 5000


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

app = Flask(__name__)
_jwt_secret = os.getenv('JWT_SECRET_KEY')
if not _jwt_secret:
    raise RuntimeError(
        "JWT_SECRET_KEY must be set in .env. "
        "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
    )
app.config['JWT_SECRET_KEY'] = _jwt_secret
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
CORS(app)
jwt = JWTManager(app)

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    user_id, role, assignment, success = dm.authenticate_user(data['username'], data['password'])
    if success:
        token = create_access_token(identity={'user_id': user_id, 'role': role})
        return jsonify({'token': token, 'role': role, 'user_id': user_id}), 200
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/student/<int:student_id>', methods=['GET'])
@jwt_required()
def get_student(student_id):
    student = dm.fetch_student_by_id(student_id)
    return jsonify(student) if student else ('', 404)

@app.route('/api/student/<int:student_id>/scores', methods=['GET'])
@jwt_required()
def get_scores(student_id):
    scores = dm.fetch_scores_by_student(student_id)
    return jsonify(scores)

@app.route('/api/classes', methods=['GET'])
@jwt_required()
def get_classes():
    classes = dm.fetch_classes()
    return jsonify(classes)

@app.route('/api/attendance', methods=['POST'])
@jwt_required()
def mark_attendance():
    from attendance_system import mark_attendance
    data = request.json
    success = mark_attendance(data['student_id'], data['date'], data['status'])
    return jsonify({'success': success})

@app.route('/api/notifications', methods=['POST'])
@jwt_required()
def send_notification():
    from notification_service import send_notification
    data = request.json
    send_notification(data['user_id'], data['title'], data['message'])
    return jsonify({'success': True})

if __name__ == '__main__':
    port = find_free_port(_BASE_PORT)
    # Discover the active intranet IP using the same UDP trick as web_server
    _s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        _s.connect(("8.8.8.8", 80))
        lan_ip = _s.getsockname()[0]
    except Exception:
        lan_ip = "127.0.0.1"
    finally:
        _s.close()
    if port != _BASE_PORT:
        print(f"[SDMAS] Port {_BASE_PORT} in use — binding to {port} instead")
    print(f"[SDMAS] Mobile API • LAN: http://{lan_ip}:{port}  • Local: http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=os.getenv('DEBUG_MODE', 'False').lower() == 'true')
