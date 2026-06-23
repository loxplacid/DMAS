# 🚀 Enhanced Features Setup Guide

## 📦 Installation

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Database Setup
```bash
# Run schema updates
mysql -u root -p project_db < schema_updates.sql
```

### 3. Environment Configuration
Create a `.env` file in the project root:

```env
# Cloud Database (AWS RDS)
AWS_RDS_HOST=your-rds-endpoint.amazonaws.com
AWS_RDS_USER=admin
AWS_RDS_PASSWORD=your-password
AWS_RDS_DATABASE=project_db
AWS_RDS_PORT=3306

# Cloud Database (Azure SQL)
AZURE_SQL_HOST=your-server.database.windows.net
AZURE_SQL_USER=admin
AZURE_SQL_PASSWORD=your-password
AZURE_SQL_DATABASE=project_db
AZURE_SQL_PORT=3306

# Email Notifications (SMTP)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-app-password

# SMS Notifications (Twilio)
TWILIO_SID=your-twilio-sid
TWILIO_TOKEN=your-twilio-token
TWILIO_PHONE=+1234567890

# Firebase (Push Notifications)
FIREBASE_CREDENTIALS_PATH=firebase-key.json

# JWT Secret
JWT_SECRET_KEY=your-secret-key-change-in-production
```

## 🔧 Feature Integration

### 1. Cloud Database Integration
```python
from cloud_database import cloud_db

# Use cloud database connection
result = cloud_db.execute_query("SELECT * FROM students", fetch=True)
```

### 2. Mobile API
```bash
# Start API server
python mobile_api.py

# API will run on http://localhost:5000
```

**API Endpoints:**
- POST `/api/login` - User authentication
- GET `/api/student/<id>` - Get student details
- GET `/api/student/<id>/scores` - Get student scores
- POST `/api/attendance` - Mark attendance
- POST `/api/notifications` - Send notification

### 3. Parent Portal
```python
from parent_portal import ParentPortalUI

# In your main dashboard
parent_tab = tab_view.add("👨👩👧👦 Parent Portal")
portal = ParentPortalUI(parent_tab, parent_user_id)
portal.create_ui()
```

### 4. Attendance System
```python
from attendance_system import AttendanceUI, mark_attendance

# Add to teacher dashboard
attendance_tab = tab_view.add("📅 Attendance")
attendance_ui = AttendanceUI(attendance_tab, class_id)
attendance_ui.create_ui()

# Mark attendance programmatically
mark_attendance(student_id, "2024-01-15", "present")
```

### 5. Fee Management
```python
from fee_management import FeeManagementUI, record_payment

# Add to admin dashboard
fee_tab = tab_view.add("💰 Fee Management")
fee_ui = FeeManagementUI(fee_tab)
fee_ui.create_ui()

# Record payment
success, payment_id = record_payment(student_id, 5000, "online", "TXN123")
```

### 6. Library System
```python
from library_system import LibraryUI, issue_book, return_book

# Add to dashboard
library_tab = tab_view.add("📚 Library")
library_ui = LibraryUI(library_tab)
library_ui.create_ui()

# Issue book
success, issue_id = issue_book(student_id, book_id, "2024-02-15")

# Return book
success, message, fine = return_book(issue_id)
```

### 7. Exam Scheduler
```python
from exam_scheduler import ExamSchedulerUI, generate_exam_timetable

# Add to admin dashboard
exam_tab = tab_view.add("📅 Exam Scheduler")
exam_ui = ExamSchedulerUI(exam_tab)
exam_ui.create_ui()

# Auto-generate timetable
schedule = generate_exam_timetable(class_id, "2024-03-01", "midterm")
```

### 8. Push Notifications
```python
from notification_service import send_notification, notify_absence

# Send notification
send_notification(
    user_id=123,
    title="Exam Alert",
    message="Your exam is tomorrow",
    channels=['email', 'push', 'sms']
)

# Auto-notify absence
notify_absence(student_id, "2024-01-15")
```

### 9. Multi-language Support
```python
from i18n_manager import i18n, translate, create_language_selector

# Set language
i18n.set_language('hi')  # Hindi
i18n.set_language('es')  # Spanish

# Use translations
title = translate('dashboard')  # Returns translated text

# Add language selector to UI
lang_selector = create_language_selector(parent_frame, on_change=refresh_ui)
lang_selector.pack(side="right", padx=10)
```

### 10. AI Recommendations
```python
from ai_recommendations import get_student_recommendations, get_class_insights

# Get student recommendations
recommendations = get_student_recommendations(student_id)
print(recommendations['career_suggestions'])
print(recommendations['study_recommendations'])

# Get class insights
insights = get_class_insights(class_id)
print(f"At-risk students: {len(insights['at_risk_students'])}")
```

## 📱 Mobile App Integration

### Authentication
```javascript
// Login
const response = await fetch('http://localhost:5000/api/login', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({username: 'student', password: 'pass'})
});
const {token} = await response.json();
```

### Fetch Data
```javascript
// Get student data
const response = await fetch('http://localhost:5000/api/student/1', {
    headers: {'Authorization': `Bearer ${token}`}
});
const student = await response.json();
```

## 🔐 Security Best Practices

1. **Never commit `.env` file** - Add to `.gitignore`
2. **Use strong JWT secrets** - Generate with `openssl rand -hex 32`
3. **Enable HTTPS** in production
4. **Rotate credentials** regularly
5. **Use environment-specific configs**

## 📊 Database Maintenance

### Backup
```bash
mysqldump -u root -p project_db > backup_$(date +%Y%m%d).sql
```

### Restore
```bash
mysql -u root -p project_db < backup_20240115.sql
```

## 🐛 Troubleshooting

### Cloud Database Connection Issues
- Check firewall rules
- Verify credentials
- Test network connectivity
- Check SSL/TLS settings

### Notification Failures
- Verify SMTP settings
- Check Twilio balance
- Validate Firebase credentials
- Test with simple message first

### API Errors
- Check Flask logs
- Verify JWT token
- Test endpoints with Postman
- Enable debug mode for development

## 📈 Performance Optimization

1. **Enable connection pooling** (already configured)
2. **Add database indexes** (included in schema_updates.sql)
3. **Cache frequently accessed data**
4. **Use async operations** for notifications
5. **Implement pagination** for large datasets

## 🎯 Next Steps

1. Configure cloud database credentials
2. Set up email/SMS services
3. Initialize Firebase for push notifications
4. Train AI models with historical data
5. Test all features in development
6. Deploy to production environment

## 📞 Support

For issues or questions:
- Check logs in `app_YYYYMMDD.log`
- Review error messages
- Test individual modules
- Verify database connections
