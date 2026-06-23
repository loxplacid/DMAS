# SDMAS — REST API Reference

**Mobile API · Flask · Port 5000**  
Version 1.0

---

## Overview

The SDMAS Mobile API is a separate Flask process that exposes the school database over HTTP. It uses **JWT Bearer token** authentication. All endpoints except `/api/login` require a valid token in the `Authorization` header.

### Starting the API
```bash
python services/mobile_api.py
# Listening on: http://0.0.0.0:5000
```

### Base URL
```
http://localhost:5000/api
```

For remote access, replace `localhost` with the server IP or domain.

---

## Authentication

### POST `/api/login`

Exchanges credentials for a 24-hour JWT access token.

**Request**
```bash
curl -X POST http://localhost:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"username": "Super Admin", "password": "password"}'
```

**Response `200 OK`**
```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "role": "admin",
  "user_id": 1
}
```

**Response `401 Unauthorized`**
```json
{ "error": "Invalid credentials" }
```

**Using the token**  
All subsequent requests must include:
```
Authorization: Bearer <token>
```

---

## Students

### GET `/api/student/<student_id>`

Fetch full details for a single student.

**Request**
```bash
curl http://localhost:5000/api/student/1 \
  -H "Authorization: Bearer <token>"
```

**Response `200 OK`**
```json
{
  "id": 1,
  "user_id": 3,
  "name": "Alice Smith",
  "roll_no": "C10-001",
  "class_id": 1,
  "class_name": "Class 10"
}
```

**Response `404 Not Found`**  
Empty body with status 404.

---

### GET `/api/student/<student_id>/scores`

Fetch all exam scores for a student, newest first.

**Request**
```bash
curl http://localhost:5000/api/student/1/scores \
  -H "Authorization: Bearer <token>"
```

**Response `200 OK`**
```json
[
  {
    "id": 12,
    "score": 87.5,
    "max_score": 100,
    "exam_name": "Midterm 1",
    "exam_date": "2025-09-15",
    "subject_name": "Mathematics"
  },
  {
    "id": 11,
    "score": 74.0,
    "max_score": 100,
    "exam_name": "Unit Test 2",
    "exam_date": "2025-08-20",
    "subject_name": "Physics"
  }
]
```

---

## Classes

### GET `/api/classes`

List all classes in the system.

**Request**
```bash
curl http://localhost:5000/api/classes \
  -H "Authorization: Bearer <token>"
```

**Response `200 OK`**
```json
[
  { "id": 1, "name": "Class 10" },
  { "id": 2, "name": "Class 11" },
  { "id": 3, "name": "Class 12" }
]
```

---

## Attendance

### POST `/api/attendance`

Mark a student's attendance for a given date.

**Request**
```bash
curl -X POST http://localhost:5000/api/attendance \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": 1,
    "date": "2025-11-04",
    "status": "present"
  }'
```

**Body Parameters**

| Field | Type | Required | Values |
|-------|------|----------|--------|
| `student_id` | integer | ✓ | ID from `/api/student/<id>` |
| `date` | string | ✓ | ISO format `YYYY-MM-DD` |
| `status` | string | ✓ | `"present"` or `"absent"` |

**Response `200 OK`**
```json
{ "success": true }
```

**Response `200` (failure)**
```json
{ "success": false }
```

---

## Notifications

### POST `/api/notifications`

Send an in-app, email, or SMS notification to a user.

**Request**
```bash
curl -X POST http://localhost:5000/api/notifications \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "title": "Score Posted",
    "message": "Your Mathematics midterm score has been posted."
  }'
```

**Body Parameters**

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `user_id` | integer | ✓ | Recipient user ID |
| `title` | string | ✓ | Short subject line |
| `message` | string | ✓ | Full notification body |

**Response `200 OK`**
```json
{ "success": true }
```

---

## Error Reference

| Status | Meaning |
|--------|---------|
| `200` | OK — check `success` field in body for operation result |
| `401` | Unauthorized — missing or expired JWT token |
| `404` | Not Found — resource does not exist |
| `422` | Unprocessable — malformed JSON or missing required field |
| `500` | Server Error — check `logs/app_YYYYMMDD.log` |

---

## Configuration

The JWT secret key is read from `.env`:
```env
JWT_SECRET_KEY=your_random_secret_here
```

Generate a secure key:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Token expiry defaults to **24 hours**. Change in `services/mobile_api.py`:
```python
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
```

---

## CORS

Cross-Origin Resource Sharing is enabled for all origins by default (development mode). For production, restrict to specific origins in `services/mobile_api.py`:

```python
CORS(app, origins=["https://yourdomain.com"])
```

---

## Production Deployment Notes

- Run behind a reverse proxy (nginx / Caddy) with HTTPS
- Set `DEBUG_MODE=False` in `.env`
- Use a production WSGI server instead of the Flask dev server:
  ```bash
  pip install gunicorn
  gunicorn -w 4 -b 0.0.0.0:5000 "services.mobile_api:app"
  ```
- Rotate `JWT_SECRET_KEY` periodically — this invalidates all existing tokens

---

*API Reference · SDMAS v1.0 · Mobile API · Flask · Port 5000*
