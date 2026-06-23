"""Notification Service - Firebase, Email & SMS"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import core.data_manager as dm

# Firebase setup (optional)
try:
    import firebase_admin
    from firebase_admin import credentials, messaging
    cred = credentials.Certificate(os.getenv('FIREBASE_CREDENTIALS_PATH', 'firebase-key.json'))
    firebase_admin.initialize_app(cred)
    FIREBASE_ENABLED = True
except Exception:
    FIREBASE_ENABLED = False

# Twilio setup (optional)
try:
    from twilio.rest import Client
    TWILIO_SID = os.getenv('TWILIO_SID', '')
    TWILIO_TOKEN = os.getenv('TWILIO_TOKEN', '')
    TWILIO_PHONE = os.getenv('TWILIO_PHONE', '')
    twilio_client = Client(TWILIO_SID, TWILIO_TOKEN) if TWILIO_SID else None
    SMS_ENABLED = bool(twilio_client)
except Exception:
    SMS_ENABLED = False

def send_email(to_email, subject, body):
    """Send email notification"""
    smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    smtp_port = int(os.getenv('SMTP_PORT', 587))
    smtp_user = os.getenv('SMTP_USER', '')
    smtp_pass = os.getenv('SMTP_PASS', '')
    
    if not smtp_user:
        return False, "Email not configured"
    
    try:
        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html'))
        
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
        server.quit()
        return True, "Email sent"
    except Exception as e:
        return False, str(e)

def send_sms(phone, message):
    """Send SMS notification"""
    if not SMS_ENABLED:
        return False, "SMS not configured"
    
    try:
        twilio_client.messages.create(
            body=message,
            from_=TWILIO_PHONE,
            to=phone
        )
        return True, "SMS sent"
    except Exception as e:
        return False, str(e)

def send_push_notification(user_id, title, body):
    """Send push notification via Firebase"""
    if not FIREBASE_ENABLED:
        return False, "Firebase not configured"
    
    # Get user's FCM token
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT fcm_token FROM users WHERE id = %s", (user_id,))
    user = cursor.fetchone()
    conn.close()
    
    if not user or not user.get('fcm_token'):
        return False, "No FCM token"
    
    try:
        message = messaging.Message(
            notification=messaging.Notification(title=title, body=body),
            token=user['fcm_token']
        )
        messaging.send(message)
        return True, "Push notification sent"
    except Exception as e:
        return False, str(e)

def send_notification(user_id, title, message, channels=['email', 'push']):
    """Send notification via multiple channels"""
    results = {}
    
    # Get user details
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT email, phone FROM users WHERE id = %s", (user_id,))
    user = cursor.fetchone()
    conn.close()
    
    if not user:
        return {'error': 'User not found'}
    
    # Send via requested channels
    if 'email' in channels and user.get('email'):
        success, msg = send_email(user['email'], title, message)
        results['email'] = {'success': success, 'message': msg}
    
    if 'sms' in channels and user.get('phone'):
        success, msg = send_sms(user['phone'], f"{title}: {message}")
        results['sms'] = {'success': success, 'message': msg}
    
    if 'push' in channels:
        success, msg = send_push_notification(user_id, title, message)
        results['push'] = {'success': success, 'message': msg}
    
    # Log notification
    log_notification(user_id, title, message, results)
    
    return results

def log_notification(user_id, title, message, results):
    """Log notification to database"""
    conn = dm.get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO notification_log (user_id, title, message, channels, sent_at)
            VALUES (%s, %s, %s, %s, NOW())
        """, (user_id, title, message, str(results)))
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()

def notify_absence(student_id, date):
    """Send absence notification to parents"""
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT p.user_id, s.name
        FROM parent_student_link psl
        JOIN users p ON psl.parent_id = p.id
        JOIN students s ON psl.student_id = s.id
        WHERE psl.student_id = %s
    """, (student_id,))
    parents = cursor.fetchall()
    conn.close()
    
    for parent in parents:
        send_notification(
            parent['user_id'],
            "Absence Alert",
            f"{parent['name']} was absent on {date}",
            channels=['email', 'sms', 'push']
        )

def notify_fee_due(student_id, amount):
    """Send fee due notification"""
    conn = dm.get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT p.user_id, s.name
        FROM parent_student_link psl
        JOIN users p ON psl.parent_id = p.id
        JOIN students s ON psl.student_id = s.id
        WHERE psl.student_id = %s
    """, (student_id,))
    parents = cursor.fetchall()
    conn.close()
    
    for parent in parents:
        send_notification(
            parent['user_id'],
            "Fee Payment Due",
            f"Fee payment of ₹{amount} is due for {parent['name']}",
            channels=['email', 'sms']
        )
