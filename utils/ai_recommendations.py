"""AI Recommendations - Performance Prediction & Personalized Suggestions"""
import core.data_manager as dm
import numpy as np
from datetime import datetime

try:
    from sklearn.linear_model import LinearRegression
    from sklearn.preprocessing import StandardScaler
    ML_ENABLED = True
except:
    ML_ENABLED = False

def predict_performance(student_id):
    """Predict future performance using linear regression"""
    if not ML_ENABLED:
        return None
    
    scores = dm.fetch_scores_by_student(student_id)
    if len(scores) < 3:
        return None
    
    # Prepare data
    X = np.array([[i] for i in range(len(scores))])
    y = np.array([s['score'] for s in scores])
    
    # Train model
    model = LinearRegression()
    model.fit(X, y)
    
    # Predict next 3 scores
    future_X = np.array([[len(scores) + i] for i in range(1, 4)])
    predictions = model.predict(future_X)
    
    return {
        'current_trend': 'improving' if model.coef_[0] > 0 else 'declining',
        'predicted_scores': predictions.tolist(),
        'confidence': model.score(X, y)
    }

def analyze_learning_style(student_id):
    """Analyze student's learning style based on performance patterns"""
    scores = dm.fetch_scores_by_student(student_id)
    
    if not scores:
        return {'style': 'unknown', 'recommendations': []}
    
    # Analyze subject performance
    subject_scores = {}
    for score in scores:
        subject = score['subject_name']
        if subject not in subject_scores:
            subject_scores[subject] = []
        subject_scores[subject].append(score['score'])
    
    # Calculate averages
    subject_avgs = {s: np.mean(scores) for s, scores in subject_scores.items()}
    
    # Determine learning style
    math_science = ['Math', 'Physics', 'Chemistry', 'Computer Science']
    arts_humanities = ['English', 'History', 'Geography']
    
    math_avg = np.mean([subject_avgs.get(s, 0) for s in math_science if s in subject_avgs])
    arts_avg = np.mean([subject_avgs.get(s, 0) for s in arts_humanities if s in subject_avgs])
    
    if math_avg > arts_avg + 10:
        style = 'analytical'
        recommendations = [
            'Focus on STEM subjects',
            'Consider engineering or science careers',
            'Practice problem-solving regularly'
        ]
    elif arts_avg > math_avg + 10:
        style = 'creative'
        recommendations = [
            'Explore humanities and arts',
            'Consider creative writing or design',
            'Develop communication skills'
        ]
    else:
        style = 'balanced'
        recommendations = [
            'Maintain balanced approach',
            'Explore interdisciplinary fields',
            'Develop both analytical and creative skills'
        ]
    
    return {'style': style, 'recommendations': recommendations}

def suggest_career_paths(student_id):
    """Suggest career paths based on performance"""
    scores = dm.fetch_scores_by_student(student_id)
    
    if not scores:
        return []
    
    # Analyze subject strengths
    subject_scores = {}
    for score in scores:
        subject = score['subject_name']
        if subject not in subject_scores:
            subject_scores[subject] = []
        subject_scores[subject].append(score['score'])
    
    subject_avgs = {s: np.mean(scores) for s, scores in subject_scores.items()}
    top_subjects = sorted(subject_avgs.items(), key=lambda x: x[1], reverse=True)[:3]
    
    # Career mapping
    career_map = {
        'Math': ['Data Scientist', 'Actuary', 'Financial Analyst'],
        'Physics': ['Engineer', 'Physicist', 'Aerospace Engineer'],
        'Chemistry': ['Chemist', 'Pharmacist', 'Chemical Engineer'],
        'Computer Science': ['Software Developer', 'AI Engineer', 'Cybersecurity Analyst'],
        'English': ['Writer', 'Journalist', 'Content Creator'],
        'Biology': ['Doctor', 'Biotechnologist', 'Research Scientist']
    }
    
    careers = set()
    for subject, _ in top_subjects:
        careers.update(career_map.get(subject, []))
    
    return list(careers)[:5]

def identify_at_risk_students(class_id, threshold=50):
    """Identify students at risk of failing"""
    students = dm.fetch_students_by_class(class_id)
    at_risk = []
    
    for student in students:
        scores = dm.fetch_scores_by_student(student['id'])
        if scores:
            avg = np.mean([s['score'] for s in scores])
            if avg < threshold:
                at_risk.append({
                    'student_id': student['id'],
                    'name': student['name'],
                    'average': avg,
                    'risk_level': 'high' if avg < 40 else 'medium'
                })
    
    return at_risk

def generate_study_recommendations(student_id):
    """Generate personalized study recommendations"""
    scores = dm.fetch_scores_by_student(student_id)
    
    if not scores:
        return []
    
    # Find weak subjects
    subject_scores = {}
    for score in scores:
        subject = score['subject_name']
        if subject not in subject_scores:
            subject_scores[subject] = []
        subject_scores[subject].append(score['score'])
    
    subject_avgs = {s: np.mean(scores) for s, scores in subject_scores.items()}
    weak_subjects = [s for s, avg in subject_avgs.items() if avg < 60]
    
    recommendations = []
    
    for subject in weak_subjects:
        recommendations.append({
            'subject': subject,
            'current_avg': subject_avgs[subject],
            'suggestions': [
                f'Dedicate 1 hour daily to {subject}',
                f'Practice {subject} problems regularly',
                f'Seek help from teacher for {subject}',
                f'Join study group for {subject}'
            ]
        })
    
    return recommendations

def get_student_recommendations(student_id):
    """Get comprehensive recommendations for student"""
    return {
        'performance_prediction': predict_performance(student_id),
        'learning_style': analyze_learning_style(student_id),
        'career_suggestions': suggest_career_paths(student_id),
        'study_recommendations': generate_study_recommendations(student_id)
    }

def get_class_insights(class_id):
    """Get AI insights for entire class"""
    at_risk = identify_at_risk_students(class_id)
    students = dm.fetch_students_by_class(class_id)
    
    # Calculate class statistics
    all_scores = []
    for student in students:
        scores = dm.fetch_scores_by_student(student['id'])
        all_scores.extend([s['score'] for s in scores])
    
    if all_scores:
        class_avg = np.mean(all_scores)
        class_std = np.std(all_scores)
    else:
        class_avg = 0
        class_std = 0
    
    return {
        'at_risk_students': at_risk,
        'class_average': class_avg,
        'class_std_dev': class_std,
        'total_students': len(students),
        'performance_distribution': {
            'excellent': len([s for s in all_scores if s >= 80]),
            'good': len([s for s in all_scores if 60 <= s < 80]),
            'average': len([s for s in all_scores if 40 <= s < 60]),
            'poor': len([s for s in all_scores if s < 40])
        }
    }
