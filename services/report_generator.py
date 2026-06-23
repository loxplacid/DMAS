from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import core.data_manager as dm
import time
import textwrap
import os
import io

# ── Base directory (works for both .py and frozen .exe) ───────────────────────
import sys as _sys
_BASE_DIR = os.path.dirname(_sys.executable) if getattr(_sys, 'frozen', False) \
    else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
del _sys

_REPORTS_DIR = os.path.join(_BASE_DIR, 'reports')
_PLOTS_DIR   = os.path.join(_BASE_DIR, 'plots')
os.makedirs(_REPORTS_DIR, exist_ok=True)
os.makedirs(_PLOTS_DIR,   exist_ok=True)

# ── Fallback mock data (generic placeholder names only — no real PII) ─────────
STUDENT_DATA = {
    1: {
        'name': '<Student A>',
        'roll_no': 'DEMO-001',
        'class_name': '10A',
        'term_scores': {
            'Term 1': {'Math': 88, 'Physics': 75, 'Chemistry': 92, 'CS': 95, 'English': 80},
            'Term 2': {'Math': 90, 'Physics': 85, 'Chemistry': 88, 'CS': 98, 'English': 75},
        },
        'weights': {'Math': 60, 'Physics': 60, 'Chemistry': 60, 'CS': 60, 'English': 60},
    },
    2: {
        'name': '<Student B>',
        'roll_no': 'DEMO-002',
        'class_name': '09B',
        'term_scores': {
            'Term 1': {'Math': 55, 'Physics': 40, 'Chemistry': 62, 'CS': 70, 'English': 75},
            'Term 2': {'Math': 65, 'Physics': 60, 'Chemistry': 70, 'CS': 80, 'English': 78},
        },
        'weights': {'Math': 60, 'Physics': 60, 'Chemistry': 60, 'CS': 60, 'English': 60},
    },
}


def calculate_weighted_average(term1_score, term2_score, term2_weight_percent):
    """
    Calculates the final score assuming Term 1 and Term 2 contribute to the final grade.
    E.g., if term2_weight_percent is 60, then Term 1 is 40.
    """
    term1_weight = 100 - term2_weight_percent
    
    # Calculate weighted average: (T1 * T1_Weight) + (T2 * T2_Weight) / 100
    final_score = (term1_score * term1_weight + term2_score * term2_weight_percent) / 100
    
    return round(final_score, 2)


def get_progress_card_data_as_dict(student_id):
    """
    Fetches real student score data from the database and returns a structured dict.
    student_id must be the students.id (primary key), not users.id.
    Falls back to mock data only if no DB scores exist.
    """
    # ── Try live DB data first ────────────────────────────────────────────────
    try:
        student = dm.fetch_student_by_id(student_id)
        if student:
            scores = dm.fetch_scores_by_student(student_id)
            if scores:
                report_data = {
                    'name': student['name'],
                    'roll_no': student['roll_no'],
                    'class_name': student.get('class_name', 'N/A'),
                    'subject_analytics': {},
                    'final_average': 0.0,
                    'weakest_subject': None,
                    'improvement_area': None,
                    'remarks': None,
                }
                # Group scores by subject (use latest two as Term1/Term2)
                subject_map = {}
                for row in scores:
                    sname = row['subject_name']
                    subject_map.setdefault(sname, []).append(float(row['score']))

                total, count, min_score = 0.0, 0, 101.0
                for sname, vals in subject_map.items():
                    term1 = vals[-2] if len(vals) >= 2 else vals[0]
                    term2 = vals[-1]
                    final = calculate_weighted_average(term1, term2, 60)
                    trend = 'Up' if term2 > term1 else ('Down' if term2 < term1 else 'Stable')
                    report_data['subject_analytics'][sname] = {
                        'Term 1': term1, 'Term 2': term2,
                        'Final Score': final, 'Trend': trend,
                    }
                    total += final
                    count += 1
                    if final < min_score:
                        min_score = final
                        report_data['weakest_subject'] = sname
                    if trend == 'Down' and not report_data['improvement_area']:
                        report_data['improvement_area'] = sname

                if count:
                    report_data['final_average'] = round(total / count, 2)
                if not report_data['improvement_area']:
                    report_data['improvement_area'] = report_data['weakest_subject']
                return report_data
    except Exception:
        pass

    # ── Fallback: mock data (student_id 1 or 2 only) ─────────────────────────
    data = STUDENT_DATA.get(student_id)
    if not data:
        return None

    report_data = {
        'name': data['name'], 'roll_no': data['roll_no'],
        'class_name': data['class_name'], 'subject_analytics': {},
        'final_average': 0.0, 'weakest_subject': None,
        'improvement_area': None, 'remarks': None,
    }
    total_final_score, num_subjects, min_score = 0, 0, 101
    for subject in data['term_scores']['Term 1']:
        term1 = data['term_scores']['Term 1'].get(subject, 0)
        term2 = data['term_scores']['Term 2'].get(subject, 0)
        final_score = calculate_weighted_average(term1, term2, data['weights'].get(subject, 60))
        trend = 'Up' if term2 > term1 else ('Down' if term2 < term1 else 'Stable')
        report_data['subject_analytics'][subject] = {
            'Term 1': term1, 'Term 2': term2,
            'Final Score': final_score, 'Trend': trend,
        }
        total_final_score += final_score
        num_subjects += 1
        if final_score < min_score:
            min_score = final_score
            report_data['weakest_subject'] = subject
        if trend == 'Down' and not report_data['improvement_area']:
            report_data['improvement_area'] = subject
    if num_subjects:
        report_data['final_average'] = round(total_final_score / num_subjects, 2)
    if not report_data['improvement_area']:
        report_data['improvement_area'] = report_data['weakest_subject']
    return report_data


def generate_report_card_text(report_data, ai_remarks):
    """Generates a text-based, formatted report card."""
    
    student_name = report_data['name']
    roll_no = report_data['roll_no']
    class_name = report_data['class_name']
    
    # Header
    report_text = f"==================================================================\n"
    report_text += f"       ACADEMIC PROGRESS CARD - {student_name.upper()}\n"
    report_text += f"==================================================================\n"
    report_text += f"Roll No: {roll_no:<15} Class: {class_name}\n"
    report_text += f"Overall Final Average: {report_data['final_average']:.2f}%\n"
    report_text += f"Weakest Subject: {report_data['weakest_subject']}\n"
    report_text += f"------------------------------------------------------------------\n\n"
    
    # Subject Analysis Header
    report_text += f"{'SUBJECT':<15} | {'TERM 1':>8} | {'TERM 2':>8} | {'FINAL AVG':>10} | {'TREND':>8}\n"
    report_text += f"{'-'*15}-+-{'-'*8}-+-{'-'*8}-+-{'-'*10}-+-{'-'*8}\n"

    # Subject Details
    for subject, analysis in report_data['subject_analytics'].items():
        report_text += (
            f"{subject:<15} | {analysis['Term 1']:>8.1f} | {analysis['Term 2']:>8.1f} | {analysis['Final Score']:>10.2f} | {analysis['Trend']:>8}\n"
        )

    # AI Remarks Section
    report_text += f"\n------------------------------------------------------------------\n"
    report_text += f"AI Performance Analysis & Remarks:\n"
    report_text += f"------------------------------------------------------------------\n"
    report_text += textwrap.fill(ai_remarks, width=80)
    report_text += f"\n\n=================================================================="

    return report_text


def export_report_to_pdf(report_text, report_data):
    """Generates and saves the report as a PDF file under BASE_DIR/reports/."""
    try:
        roll_no = report_data.get('roll_no', 'unknown')
        filename = os.path.join(_REPORTS_DIR, f"ProgressReport_{roll_no}_{int(time.time())}.pdf")
        os.makedirs(_REPORTS_DIR, exist_ok=True)

        doc = SimpleDocTemplate(filename, pagesize=letter)
        styles = getSampleStyleSheet()
        
        # Use Monospace style for the main report content to keep the ASCII graph aligned
        styles.add(getSampleStyleSheet()['Normal'].clone('MonospaceStyle'))
        styles['MonospaceStyle'].fontName = 'Courier'
        styles['MonospaceStyle'].fontSize = 10
        styles['MonospaceStyle'].spaceAfter = 3
        
        story = []

        # 3. Add content to PDF 
        # Add the entire text report, line by line, using the monospace style
        for line in report_text.split('\n'):
            style = 'MonospaceStyle'
            if 'PROGRESS CARD' in line:
                style = 'Heading1'
                story.append(Paragraph(line, styles[style]))
            elif 'OVERALL' in line or line.startswith('='):
                style = 'Heading3'
                story.append(Paragraph(line.replace(' ', '&nbsp;'), styles[style]))
            else:
                # Use monospace style for everything else to keep alignment intact
                story.append(Paragraph(line.replace(' ', '&nbsp;'), styles[style]))
            story.append(Spacer(1, 2))

        # 4. Build and save PDF
        doc.build(story)
        print(f"PDF successfully saved to: {filename}")
        return True
    
    except Exception as e:
        print(f"Error generating PDF: {e}")
        return False


def generate_syllabus_pdf_for_class(class_name, syllabus_structure):
    """
    Generates a simple syllabus PDF for a given class_name and a syllabus_structure
    returned by data_manager.fetch_syllabus_for_class.
    """
    try:
        os.makedirs(_REPORTS_DIR, exist_ok=True)
        filename = os.path.join(_REPORTS_DIR, f"Syllabus_{class_name.replace(' ', '_')}_{int(time.time())}.pdf")
        doc = SimpleDocTemplate(filename, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []

        title = Paragraph(f"Syllabus Outline - {class_name}", styles['Title'])
        story.append(title)
        story.append(Spacer(1, 12))

        for subject, topics in syllabus_structure.items():
            story.append(Paragraph(f"Subject: {subject}", styles['Heading2']))
            story.append(Spacer(1, 6))
            if not topics:
                story.append(Paragraph("No topics available.", styles['Normal']))
                story.append(Spacer(1, 6))
                continue

            for t in topics:
                chap = t.get('chapter_name', 'Untitled Chapter')
                unit = t.get('unit_name') or ''
                story.append(Paragraph(f"• {chap} {('- ' + unit) if unit else ''}", styles['Normal']))
                # list content under topic (file name + type)
                contents = t.get('contents', [])
                for c in contents:
                    entry = f"    - {c.get('file_name')} ({c.get('file_type')})"
                    story.append(Paragraph(entry, styles['Bullet']))
                story.append(Spacer(1, 4))
            story.append(Spacer(1, 8))

        doc.build(story)
        return True, filename
    except Exception as e:
        return False, str(e)