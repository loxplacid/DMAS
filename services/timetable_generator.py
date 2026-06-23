# timetable_generator.py

import core.data_manager as dm
import services.report_generator as rg

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def _format_time_range(slot_index, base_hour=17, slot_minutes=25):
    """
    Given a 0-based slot index within a day, return a human-readable time range
    like "5:00 PM - 5:30 PM" assuming each slot is `slot_minutes` long and the
    day starts at `base_hour` (24h format).
    """
    total_minutes = base_hour * 60 + slot_index * slot_minutes
    end_minutes = total_minutes + slot_minutes

    def fmt(m):
        hour = (m // 60) % 24
        minute = m % 60
        suffix = "AM" if hour < 12 else "PM"
        hour12 = hour % 12
        if hour12 == 0:
            hour12 = 12
        return f"{hour12}:{minute:02d} {suffix}"

    return f"{fmt(total_minutes)} - {fmt(end_minutes)}"


essential_notes = (
    "Timetable is auto-balanced using performance analytics. Lower-scoring "
    "subjects receive more slots. Uses Pomodoro technique: 25 min work + 5 min break. "
    "Subjects are switched to maintain focus. Adjust as needed."
)


def generate_personalized_timetable(student_id, total_hours):
    """
    Generate a personalized timetable for a student based on subject analytics.

    - Pulls subject performance from report_generator.get_progress_card_data_as_dict.
    - Allocates more slots to weaker subjects (inverse weighting of final scores).
    - Splits the plan across Mon-Fri in 30-minute slots starting 5:00 PM.
    - Returns a formatted string for direct display/saving.
    """
    # Validate total_hours
    try:
        total_hours = int(total_hours)
    except Exception:
        return "Invalid total hours value."

    if total_hours <= 0:
        return "Total study hours must be greater than zero."

    # Fetch analytics
    report = rg.get_progress_card_data_as_dict(student_id)
    if not report or ('subject_analytics' not in report) or not report['subject_analytics']:
        return "Timetable could not be generated: no subject analytics found for this student."

    # Build subjects and scores list
    subjects_scores = [
        (subject, report['subject_analytics'][subject].get('Final Score', 0))
        for subject in report['subject_analytics']
    ]

    # Sort weakest -> strongest
    subjects_scores.sort(key=lambda x: x[1])
    subjects = [s for s, _ in subjects_scores]
    n = len(subjects)

    # Total 30-minute slots
    total_slots = max(1, total_hours * 2)

    # Allocate slots per subject
    slots_per_subject = {s: 0 for s in subjects}

    if total_slots <= n:
        # If not enough slots for all subjects, give slots to weakest first
        for i in range(total_slots):
            slots_per_subject[subjects[i]] += 1
    else:
        # At least one slot per subject
        for s in subjects:
            slots_per_subject[s] = 1
        remaining = total_slots - n

        # Inverse weight: lower score => higher weight
        weights = {s: max(1, int(101 - score)) for s, score in subjects_scores}
        order = sorted(subjects, key=lambda s: weights[s], reverse=True)

        # Greedy distribution by descending weight
        i = 0
        while remaining > 0:
            slots_per_subject[order[i % n]] += 1
            remaining -= 1
            i += 1

    # Build schedule by day
    day_slots_used = {d: 0 for d in DAYS}
    day_schedule = {d: [] for d in DAYS}  # day -> list[(slot_in_day, time_range, subject)]

    # Interleave subjects by their total slots (to avoid clustering and ensure subject switch)
    ordered_subjects = sorted(subjects, key=lambda s: (slots_per_subject[s], s), reverse=True)
    subject_queue = []
    max_slots = max(slots_per_subject.values())
    for i in range(max_slots):
        for s in ordered_subjects:
            if slots_per_subject[s] > i:
                subject_queue.append(s)

    # Assign across days round-robin
    for idx, subject in enumerate(subject_queue):
        day = DAYS[idx % len(DAYS)]
        slot_in_day = day_slots_used[day]
        time_range = _format_time_range(slot_in_day)
        day_schedule[day].append((slot_in_day, time_range, subject))
        day_slots_used[day] += 1

    # Return the schedule as a dict for display
    return day_schedule


# Legacy alias — main.py calls generate_timetable(student_id, start_hour=X, end_hour=Y)
def generate_timetable(student_id, start_hour=17, end_hour=21, study_hours=None):
    hours = study_hours if study_hours is not None else max(1, end_hour - start_hour)
    return generate_personalized_timetable(student_id, hours)


def export_timetable_pdf(student_name: str, day_schedule: dict,
                         prefs: dict, save_path: str) -> bool:
    """
    Render day_schedule as a modern styled PDF timetable using reportlab.
    Returns True on success, False on failure.
    """
    try:
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib import colors
        from reportlab.lib.units import cm
        from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                        Paragraph, Spacer)
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        import datetime

        doc = SimpleDocTemplate(
            save_path,
            pagesize=landscape(A4),
            leftMargin=1.5*cm, rightMargin=1.5*cm,
            topMargin=1.5*cm,  bottomMargin=1.5*cm,
        )

        # ── Palette ───────────────────────────────────────────────────────────
        INDIGO   = colors.HexColor("#4F46E5")
        INDIGO_L = colors.HexColor("#EEF2FF")
        ZINC_900 = colors.HexColor("#18181B")
        ZINC_700 = colors.HexColor("#3F3F46")
        ZINC_200 = colors.HexColor("#E4E4E7")
        ZINC_50  = colors.HexColor("#FAFAFA")
        WHITE    = colors.white
        EMERALD  = colors.HexColor("#10B981")
        AMBER    = colors.HexColor("#F59E0B")

        # Subject color cycling
        SUBJECT_COLORS = [
            colors.HexColor("#EEF2FF"), colors.HexColor("#F0FDF4"),
            colors.HexColor("#FFF7ED"), colors.HexColor("#FDF4FF"),
            colors.HexColor("#F0F9FF"), colors.HexColor("#FFFBEB"),
        ]

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("title", fontSize=22, textColor=INDIGO,
                                     alignment=TA_CENTER, fontName="Helvetica-Bold",
                                     spaceAfter=4)
        sub_style   = ParagraphStyle("sub",   fontSize=10, textColor=ZINC_700,
                                     alignment=TA_CENTER, fontName="Helvetica",
                                     spaceAfter=12)
        cell_style  = ParagraphStyle("cell",  fontSize=9,  textColor=ZINC_900,
                                     alignment=TA_CENTER, fontName="Helvetica",
                                     leading=13)
        hdr_style   = ParagraphStyle("hdr",   fontSize=10, textColor=WHITE,
                                     alignment=TA_CENTER, fontName="Helvetica-Bold")
        time_style  = ParagraphStyle("time",  fontSize=8,  textColor=ZINC_700,
                                     alignment=TA_CENTER, fontName="Helvetica-Oblique")

        # ── Build slot time labels ────────────────────────────────────────────
        sh, sm = prefs.get("start_hour", 17), prefs.get("start_minute", 0)
        pm     = prefs.get("period_mins", 45)
        bm     = prefs.get("break_mins", 10)

        # Find max slots across all days
        max_slots = max((len(v) for v in day_schedule.values()), default=0)

        def slot_time(idx):
            total = sh * 60 + sm + idx * (pm + bm)
            def fmt(m):
                h, mn = (m // 60) % 24, m % 60
                sfx = "AM" if h < 12 else "PM"
                return f"{h%12 or 12}:{mn:02d}{sfx}"
            return f"{fmt(total)}\n{fmt(total+pm)}"

        # ── Table data ────────────────────────────────────────────────────────
        # Header row: Time | Mon | Tue | Wed | Thu | Fri
        header = [Paragraph(d, hdr_style) for d in
                  ["Time", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]]
        rows = [header]

        # Build subject -> color map
        all_subjects = sorted({s for slots in day_schedule.values()
                                for _, _, s in slots})
        subj_color = {s: SUBJECT_COLORS[i % len(SUBJECT_COLORS)]
                      for i, s in enumerate(all_subjects)}

        # Per-slot rows
        slot_colors = {}   # (row_idx, col_idx) -> color
        for slot_idx in range(max_slots):
            time_lbl = Paragraph(slot_time(slot_idx), time_style)
            row = [time_lbl]
            for day in DAYS:
                day_slots = {si: s for si, _, s in day_schedule.get(day, [])}
                subj = day_slots.get(slot_idx, "")
                row.append(Paragraph(subj, cell_style))
                col = 1 + DAYS.index(day)
                if subj:
                    slot_colors[(len(rows), col)] = subj_color.get(subj, ZINC_50)
                else:
                    slot_colors[(len(rows), col)] = ZINC_50
            rows.append(row)

        # ── Table style ───────────────────────────────────────────────────────
        col_widths = [2.8*cm] + [4.2*cm]*5
        tbl = Table(rows, colWidths=col_widths, repeatRows=1)

        base_style = [
            ("BACKGROUND",  (0, 0), (-1, 0),  INDIGO),
            ("TEXTCOLOR",   (0, 0), (-1, 0),  WHITE),
            ("FONTNAME",    (0, 0), (-1, 0),  "Helvetica-Bold"),
            ("FONTSIZE",    (0, 0), (-1, 0),  10),
            ("ALIGN",       (0, 0), (-1, -1), "CENTER"),
            ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, ZINC_50]),
            ("GRID",        (0, 0), (-1, -1), 0.5, ZINC_200),
            ("ROUNDEDCORNERS", [4]),
            ("TOPPADDING",  (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 8),
            ("BACKGROUND",  (0, 1), (0, -1),  INDIGO_L),
        ]
        for (r, c), bg in slot_colors.items():
            base_style.append(("BACKGROUND", (c, r), (c, r), bg))

        tbl.setStyle(TableStyle(base_style))

        # ── Legend ────────────────────────────────────────────────────────────
        legend_data = [[
            Paragraph(f"<font color='#{subj_color[s].hexval()[2:]}'>■</font> {s}",
                      ParagraphStyle("leg", fontSize=8, fontName="Helvetica",
                                     textColor=ZINC_700))
            for s in all_subjects
        ]]
        legend_tbl = Table([legend_data[0]], colWidths=[4*cm]*len(all_subjects))
        legend_tbl.setStyle(TableStyle([
            ("ALIGN",  (0,0), (-1,-1), "LEFT"),
            ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ]))

        # ── Assemble ──────────────────────────────────────────────────────────
        now = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")
        story = [
            Paragraph(f"Personalized Study Timetable", title_style),
            Paragraph(f"{student_name}  ·  Generated {now}  ·  "
                      f"{pm}min periods · {bm}min breaks", sub_style),
            tbl,
            Spacer(1, 0.4*cm),
            legend_tbl,
        ]
        doc.build(story)
        return True
    except Exception:
        return False
