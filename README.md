# 🎓 School Data Management and Analytics System (SDMAS)

## Enhanced Enterprise Edition with Cloud, Mobile & AI Features

A comprehensive, production-ready school management system with advanced features including cloud database integration, mobile API, parent portal, AI-powered recommendations, and multi-language support.

---

## ✨ Features Overview

### 🏢 Core Features
- **Multi-Role System**: Admin, Teacher, Student, Parent portals
- **Student Management**: Enrollment, profiles, class assignments
- **Academic Tracking**: Scores, grades, performance analytics
- **Report Generation**: PDF reports with visualizations
- **Timetable Generation**: AI-powered personalized schedules

### 🚀 Enhanced Features (NEW!)
1. ☁️ **Cloud Database Integration** - AWS RDS & Azure SQL support
2. 📱 **Mobile API** - RESTful API with JWT authentication
3. 👨👩👧👦 **Parent Portal** - Multi-child monitoring dashboard
4. 📅 **Attendance System** - Daily tracking with analytics
5. 💰 **Fee Management** - Payment tracking & receipts
6. 📚 **Library Management** - Book catalog & fine calculation
7. 📅 **Exam Scheduler** - Automated timetable with conflict detection
8. 🔔 **Push Notifications** - Firebase, Email & SMS alerts
9. 🌐 **Multi-Language** - English, Hindi, Spanish support
10. 🤖 **AI Recommendations** - Performance prediction & career guidance

---

## 🛠️ Technology Stack

### Frontend
- **CustomTkinter** - Modern dark-themed GUI
- **Matplotlib** - Data visualization
- **PIL/Pillow** - Image processing

### Backend
- **Python 3.x** - Core application
- **MySQL** - Database management
- **Flask** - REST API server
- **scikit-learn** - Machine learning

### Cloud & Services
- **AWS RDS / Azure SQL** - Cloud databases
- **Firebase** - Push notifications
- **Twilio** - SMS notifications
- **SMTP** - Email notifications

---

## 📦 Installation

### Prerequisites
- Python 3.8 or higher
- MySQL 5.7 or higher
- pip package manager

### Step 1: Clone Repository
```bash
git clone <repository-url>
cd "PROJECT CLASS 12"
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Database Setup
```bash
# Create database
mysql -u root -p -e "CREATE DATABASE project_db"

# Initialize schema
mysql -u root -p project_db < database.sql

# Apply new features
python initialize_features.py
```

### Step 4: Configure Environment
```bash
# Copy example configuration
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use any text editor
```

### Step 5: Run Application
```bash
python main.py
```

### Step 6: Start Mobile API (Optional)
```bash
python mobile_api.py
```

---

## 🔐 Default Credentials

### Admin
- **Username**: `Super Admin`
- **Password**: `password`

### Teacher
- **Username**: `Mr. David Lee`
- **Password**: `pass_t001`

### Student
- **Username**: `Alice Smith`
- **Password**: `C10-001`

### Parent (Demo)
- **Username**: `parent_demo`
- **Password**: `password`

---

## 📚 Documentation

- **[Setup Guide](SETUP_GUIDE.md)** - Detailed installation and configuration
- **[Features Summary](FEATURES_SUMMARY.md)** - Complete feature list
- **[Integration Examples](integration_example.py)** - Code examples
- **[API Documentation](#api-endpoints)** - REST API reference

---

## 🎯 Quick Start Guide

### For Administrators
1. Login with admin credentials
2. Navigate to **Student Management** to add students
3. Use **Subject Management** to configure subjects
4. Access **Attendance** tab to mark daily attendance
5. Check **AI Insights** for class analytics

### For Teachers
1. Login with teacher credentials
2. View assigned classes in **My Classes**
3. Mark attendance in **Attendance** tab
4. Enter scores in **Score Entry**
5. Generate reports in **Reports & Analytics**

### For Students
1. Login with student credentials
2. View performance in **Reports & Analytics**
3. Generate personalized timetable
4. Check **AI Recommendations** for study tips

### For Parents
1. Login with parent credentials
2. Monitor children's performance
3. Check attendance and fee status
4. Communicate with teachers

---

## 📱 Mobile API

### Base URL
```
http://localhost:5000/api
```

### Authentication
```bash
# Login
curl -X POST http://localhost:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"student","password":"pass"}'

# Response
{"token":"eyJ0eXAiOiJKV1QiLCJhbGc...","role":"student","user_id":1}
```

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/login` | User authentication |
| GET | `/api/student/<id>` | Get student details |
| GET | `/api/student/<id>/scores` | Get student scores |
| GET | `/api/classes` | List all classes |
| POST | `/api/attendance` | Mark attendance |
| POST | `/api/notifications` | Send notification |

### Example Request
```bash
curl -X GET http://localhost:5000/api/student/1 \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

---

## 🌐 Multi-Language Support

### Available Languages
- 🇬🇧 English (en)
- 🇮🇳 Hindi (hi) - हिंदी
- 🇪🇸 Spanish (es) - Español

### Usage
```python
from i18n_manager import i18n

# Set language
i18n.set_language('hi')  # Switch to Hindi

# Get translation
title = i18n.get('dashboard')  # Returns: "डैशबोर्ड"
```

---

## 🤖 AI Features

### Performance Prediction
```python
from ai_recommendations import predict_performance

prediction = predict_performance(student_id)
# Returns: {'current_trend': 'improving', 'predicted_scores': [85, 87, 89]}
```

### Career Suggestions
```python
from ai_recommendations import suggest_career_paths

careers = suggest_career_paths(student_id)
# Returns: ['Data Scientist', 'Software Developer', 'AI Engineer']
```

### At-Risk Detection
```python
from ai_recommendations import identify_at_risk_students

at_risk = identify_at_risk_students(class_id)
# Returns list of students needing attention
```

---

## 📊 Database Schema

### Core Tables
- `users` - User authentication
- `students` - Student records
- `teachers` - Teacher records
- `classes` - Class definitions
- `subjects` - Subject catalog
- `scores` - Academic scores

### New Tables
- `parent_student_link` - Parent-child relationships
- `attendance` - Attendance records
- `fee_structure` - Fee configuration
- `fee_payments` - Payment transactions
- `library_books` - Book catalog
- `library_issues` - Book tracking
- `exam_schedule` - Exam timetable
- `notification_log` - Notification history

---

## 🔧 Configuration

### Cloud Database (AWS RDS)
```env
AWS_RDS_HOST=your-instance.region.rds.amazonaws.com
AWS_RDS_USER=admin
AWS_RDS_PASSWORD=your_password
AWS_RDS_DATABASE=project_db
```

### Email Notifications
```env
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your_app_password
```

### SMS Notifications
```env
TWILIO_SID=your_account_sid
TWILIO_TOKEN=your_auth_token
TWILIO_PHONE=+1234567890
```

---

## 🧪 Testing

### Run Tests
```bash
# Test database connection
python -c "import data_manager as dm; print(dm.get_db_connection())"

# Test API
curl http://localhost:5000/api/classes

# Test notifications
python -c "from notification_service import send_email; send_email('test@example.com', 'Test', 'Hello')"
```

---

## 📈 Performance

- **Connection Pooling**: 5 concurrent connections
- **Query Optimization**: Indexed tables
- **Caching**: Frequently accessed data
- **Async Operations**: Non-blocking notifications
- **Retry Logic**: Automatic failover

---

## 🔒 Security

- ✅ Bcrypt password hashing
- ✅ JWT token authentication
- ✅ SQL injection prevention
- ✅ CORS configuration
- ✅ Environment-based credentials
- ✅ Role-based access control

---

## 🐛 Troubleshooting

### Database Connection Issues
```bash
# Check MySQL service
mysql -u root -p -e "SELECT 1"

# Verify credentials in .env
cat .env | grep DB_
```

### API Not Starting
```bash
# Check port availability
netstat -an | grep 5000

# Run in debug mode
python mobile_api.py --debug
```

### Import Errors
```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

---

## 📞 Support

- **Documentation**: See `SETUP_GUIDE.md`
- **Examples**: Check `integration_example.py`
- **Logs**: Review `app_YYYYMMDD.log`
- **Issues**: Check error messages in console

---

## 🎓 Educational Value

This project demonstrates:
- Enterprise software architecture
- RESTful API design
- Database design and optimization
- Machine learning integration
- Cloud computing
- Security best practices
- Multi-language applications
- Real-time notifications

---

## 📄 License

This project is for educational purposes.

---

## 🙏 Acknowledgments

- CustomTkinter for modern UI
- Flask for API framework
- scikit-learn for ML capabilities
- Firebase for push notifications
- Twilio for SMS service

---

## 🚀 Future Enhancements

- [ ] Video conferencing integration
- [ ] Assignment submission system
- [ ] Online examination platform
- [ ] Biometric attendance
- [ ] Transport management
- [ ] Hostel management
- [ ] Alumni portal
- [ ] Mobile apps (iOS/Android)

---

**Made with ❤️ for Education**
