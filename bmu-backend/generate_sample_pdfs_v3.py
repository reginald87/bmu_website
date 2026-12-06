"""Generate sample PDF files for result viewing demonstration with university logo."""
import os
import django
import base64
from decimal import Decimal
from io import BytesIO
from datetime import date

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bmu_backend.settings')
django.setup()

from xhtml2pdf import pisa
from django.template.loader import render_to_string

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), 'sample_pdfs')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load university logo
LOGO_PATH = os.path.join(os.path.dirname(__file__), 'portals', 'static', 'portals', 'bmu_logo.png')
logo_data_uri = ''
if os.path.exists(LOGO_PATH):
    with open(LOGO_PATH, 'rb') as f:
        logo_base64 = base64.b64encode(f.read()).decode('utf-8')
        logo_data_uri = f'data:image/png;base64,{logo_base64}'

# Mock data for student semester result (NOT full transcript)
STUDENT_SEMESTER_RESULT = {
    'student': {
        'full_name': 'Tunde Balogun',
        'matric_number': 'BMU/2023/0456',
        'program': 'Bachelor of Medicine, Bachelor of Surgery (MBBS)',
        'photo_placeholder': True,
    },
    'session': '2024/2025',
    'semester': 'Second',
    'level': 200,
    'courses': [
        {'course': {'code': 'PHM202', 'title': 'Clinical Pharmacology', 'credit_units': 4}, 'ca_score': 28.0, 'exam_score': 51.0, 'total_score': 79.0, 'grade': 'A', 'grade_point': 4.00},
        {'course': {'code': 'PTH202', 'title': 'Pathology II', 'credit_units': 4}, 'ca_score': 30.0, 'exam_score': 53.0, 'total_score': 83.0, 'grade': 'A', 'grade_point': 4.00},
        {'course': {'code': 'MIC202', 'title': 'Immunology', 'credit_units': 3}, 'ca_score': 27.0, 'exam_score': 50.0, 'total_score': 77.0, 'grade': 'B+', 'grade_point': 3.50},
        {'course': {'code': 'PHY202', 'title': 'Medical Physics IV', 'credit_units': 3}, 'ca_score': 26.0, 'exam_score': 47.0, 'total_score': 73.0, 'grade': 'B+', 'grade_point': 3.50},
        {'course': {'code': 'GST202', 'title': 'General Studies IV', 'credit_units': 2}, 'ca_score': 25.0, 'exam_score': 45.0, 'total_score': 70.0, 'grade': 'B+', 'grade_point': 3.50},
    ],
    'gpa': 4.05,
    'cgpa': 4.08,
    'academic_status': 'Good Standing',
    'degree_classification': 'First Class',
    'total_units': 16,
    'generated_date': date.today(),
    'logo_data_uri': logo_data_uri,
}

# Mock data for HOD department results with course details
HOD_DEPARTMENT_DATA = {
    'department': 'Anatomical Pathology',
    'faculty': 'Faculty of Basic Clinical Sciences',
    'session': '2024/2025',
    'semester': 'Second',
    'students': [
        {
            'name': 'Tunde Balogun',
            'matric': 'BMU/2023/0456',
            'program': 'MBBS',
            'gpa': 4.05,
            'cgpa': 4.08,
            'classification': 'First Class',
            'courses': [
                {'code': 'PHM202', 'title': 'Clinical Pharmacology', 'grade': 'A', 'score': 79.0},
                {'code': 'PTH202', 'title': 'Pathology II', 'grade': 'A', 'score': 83.0},
                {'code': 'MIC202', 'title': 'Immunology', 'grade': 'B+', 'score': 77.0},
                {'code': 'PHY202', 'title': 'Medical Physics IV', 'grade': 'B+', 'score': 73.0},
                {'code': 'GST202', 'title': 'General Studies IV', 'grade': 'B+', 'score': 70.0},
            ],
        },
        {
            'name': 'Amina Yusuf',
            'matric': 'BMU/2023/0457',
            'program': 'MBBS',
            'gpa': 3.85,
            'cgpa': 3.92,
            'classification': 'Second Class Upper',
            'courses': [
                {'code': 'PHM202', 'title': 'Clinical Pharmacology', 'grade': 'B+', 'score': 75.0},
                {'code': 'PTH202', 'title': 'Pathology II', 'grade': 'A', 'score': 80.0},
                {'code': 'MIC202', 'title': 'Immunology', 'grade': 'B+', 'score': 74.0},
                {'code': 'PHY202', 'title': 'Medical Physics IV', 'grade': 'B', 'score': 71.0},
                {'code': 'GST202', 'title': 'General Studies IV', 'grade': 'B+', 'score': 72.0},
            ],
        },
        {
            'name': 'Chidi Okafor',
            'matric': 'BMU/2023/0458',
            'program': 'MBBS',
            'gpa': 3.65,
            'cgpa': 3.78,
            'classification': 'Second Class Upper',
            'courses': [
                {'code': 'PHM202', 'title': 'Clinical Pharmacology', 'grade': 'B+', 'score': 73.0},
                {'code': 'PTH202', 'title': 'Pathology II', 'grade': 'B+', 'score': 78.0},
                {'code': 'MIC202', 'title': 'Immunology', 'grade': 'B', 'score': 72.0},
                {'code': 'PHY202', 'title': 'Medical Physics IV', 'grade': 'B', 'score': 69.0},
                {'code': 'GST202', 'title': 'General Studies IV', 'grade': 'B+', 'score': 70.0},
            ],
        },
        {
            'name': 'Fatima Bello',
            'matric': 'BMU/2023/0459',
            'program': 'MBBS',
            'gpa': 3.45,
            'cgpa': 3.65,
            'classification': 'Second Class Lower',
            'courses': [
                {'code': 'PHM202', 'title': 'Clinical Pharmacology', 'grade': 'B', 'score': 71.0},
                {'code': 'PTH202', 'title': 'Pathology II', 'grade': 'B+', 'score': 76.0},
                {'code': 'MIC202', 'title': 'Immunology', 'grade': 'B', 'score': 70.0},
                {'code': 'PHY202', 'title': 'Medical Physics IV', 'grade': 'C+', 'score': 67.0},
                {'code': 'GST202', 'title': 'General Studies IV', 'grade': 'B', 'score': 68.0},
            ],
        },
        {
            'name': 'Emeka Nwosu',
            'matric': 'BMU/2023/0460',
            'program': 'MBBS',
            'gpa': 3.25,
            'cgpa': 3.52,
            'classification': 'Second Class Lower',
            'courses': [
                {'code': 'PHM202', 'title': 'Clinical Pharmacology', 'grade': 'B', 'score': 69.0},
                {'code': 'PTH202', 'title': 'Pathology II', 'grade': 'B+', 'score': 74.0},
                {'code': 'MIC202', 'title': 'Immunology', 'grade': 'C+', 'score': 68.0},
                {'code': 'PHY202', 'title': 'Medical Physics IV', 'grade': 'C+', 'score': 65.0},
                {'code': 'GST202', 'title': 'General Studies IV', 'grade': 'B', 'score': 66.0},
            ],
        },
    ],
    'summary': {
        'total_students': 5,
        'average_gpa': 3.65,
        'average_cgpa': 3.79,
        'first_class': 1,
        'second_class_upper': 2,
        'second_class_lower': 2,
        'third_class': 0,
        'pass': 0,
    },
    'generated_date': date.today(),
    'logo_data_uri': logo_data_uri,
}

# Mock data for Dean faculty results with course details
DEAN_FACULTY_DATA = {
    'faculty': 'Faculty of Basic Clinical Sciences',
    'session': '2024/2025',
    'semester': 'Second',
    'departments': [
        {
            'name': 'Anatomical Pathology',
            'students': [
                {
                    'name': 'Tunde Balogun',
                    'matric': 'BMU/2023/0456',
                    'program': 'MBBS',
                    'gpa': 4.05,
                    'cgpa': 4.08,
                    'classification': 'First Class',
                    'courses': [
                        {'code': 'PHM202', 'title': 'Clinical Pharmacology', 'grade': 'A', 'score': 79.0},
                        {'code': 'PTH202', 'title': 'Pathology II', 'grade': 'A', 'score': 83.0},
                        {'code': 'MIC202', 'title': 'Immunology', 'grade': 'B+', 'score': 77.0},
                        {'code': 'PHY202', 'title': 'Medical Physics IV', 'grade': 'B+', 'score': 73.0},
                        {'code': 'GST202', 'title': 'General Studies IV', 'grade': 'B+', 'score': 70.0},
                    ],
                },
                {
                    'name': 'Amina Yusuf',
                    'matric': 'BMU/2023/0457',
                    'program': 'MBBS',
                    'gpa': 3.85,
                    'cgpa': 3.92,
                    'classification': 'Second Class Upper',
                    'courses': [
                        {'code': 'PHM202', 'title': 'Clinical Pharmacology', 'grade': 'B+', 'score': 75.0},
                        {'code': 'PTH202', 'title': 'Pathology II', 'grade': 'A', 'score': 80.0},
                        {'code': 'MIC202', 'title': 'Immunology', 'grade': 'B+', 'score': 74.0},
                        {'code': 'PHY202', 'title': 'Medical Physics IV', 'grade': 'B', 'score': 71.0},
                        {'code': 'GST202', 'title': 'General Studies IV', 'grade': 'B+', 'score': 72.0},
                    ],
                },
            ],
        },
        {
            'name': 'Physiology',
            'students': [
                {
                    'name': 'Fatima Bello',
                    'matric': 'BMU/2023/0459',
                    'program': 'MBBS',
                    'gpa': 3.45,
                    'cgpa': 3.65,
                    'classification': 'Second Class Lower',
                    'courses': [
                        {'code': 'PHY301', 'title': 'Cardiovascular Physiology', 'grade': 'B+', 'score': 76.0},
                        {'code': 'PHY302', 'title': 'Respiratory Physiology', 'grade': 'B', 'score': 72.0},
                        {'code': 'PHY303', 'title': 'Renal Physiology', 'grade': 'B+', 'score': 74.0},
                        {'code': 'PHY304', 'title': 'Endocrine Physiology', 'grade': 'B', 'score': 70.0},
                        {'code': 'GST301', 'title': 'General Studies V', 'grade': 'B+', 'score': 71.0},
                    ],
                },
                {
                    'name': 'Emeka Nwosu',
                    'matric': 'BMU/2023/0460',
                    'program': 'MBBS',
                    'gpa': 3.25,
                    'cgpa': 3.52,
                    'classification': 'Second Class Lower',
                    'courses': [
                        {'code': 'PHY301', 'title': 'Cardiovascular Physiology', 'grade': 'B', 'score': 73.0},
                        {'code': 'PHY302', 'title': 'Respiratory Physiology', 'grade': 'B', 'score': 70.0},
                        {'code': 'PHY303', 'title': 'Renal Physiology', 'grade': 'C+', 'score': 68.0},
                        {'code': 'PHY304', 'title': 'Endocrine Physiology', 'grade': 'B', 'score': 69.0},
                        {'code': 'GST301', 'title': 'General Studies V', 'grade': 'B+', 'score': 70.0},
                    ],
                },
            ],
        },
        {
            'name': 'Biochemistry',
            'students': [
                {
                    'name': 'Oluwaseun Adeyemi',
                    'matric': 'BMU/2023/0462',
                    'program': 'MBBS',
                    'gpa': 2.85,
                    'cgpa': 3.25,
                    'classification': 'Third Class',
                    'courses': [
                        {'code': 'BIO401', 'title': 'Clinical Biochemistry', 'grade': 'B', 'score': 71.0},
                        {'code': 'BIO402', 'title': 'Molecular Biology', 'grade': 'C+', 'score': 67.0},
                        {'code': 'BIO403', 'title': 'Enzymology', 'grade': 'B', 'score': 69.0},
                        {'code': 'BIO404', 'title': 'Metabolism', 'grade': 'C+', 'score': 65.0},
                        {'code': 'GST401', 'title': 'General Studies VI', 'grade': 'B', 'score': 68.0},
                    ],
                },
                {
                    'name': 'Ngozi Eze',
                    'matric': 'BMU/2023/0463',
                    'program': 'MBBS',
                    'gpa': 2.65,
                    'cgpa': 3.12,
                    'classification': 'Pass',
                    'courses': [
                        {'code': 'BIO401', 'title': 'Clinical Biochemistry', 'grade': 'C+', 'score': 67.0},
                        {'code': 'BIO402', 'title': 'Molecular Biology', 'grade': 'C', 'score': 63.0},
                        {'code': 'BIO403', 'title': 'Enzymology', 'grade': 'C+', 'score': 65.0},
                        {'code': 'BIO404', 'title': 'Metabolism', 'grade': 'C', 'score': 61.0},
                        {'code': 'GST401', 'title': 'General Studies VI', 'grade': 'B', 'score': 66.0},
                    ],
                },
            ],
        },
    ],
    'summary': {
        'total_students': 6,
        'total_departments': 3,
        'average_gpa': 3.35,
        'average_cgpa': 3.58,
        'first_class': 1,
        'second_class_upper': 1,
        'second_class_lower': 2,
        'third_class': 1,
        'pass': 1,
    },
    'generated_date': date.today(),
    'logo_data_uri': logo_data_uri,
}


def generate_pdf(html_content, filename):
    """Generate PDF from HTML content."""
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html_content.encode('UTF-8')), result)
    if pdf.err:
        print(f"Error generating PDF: {filename}")
        return False
    
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, 'wb') as f:
        f.write(result.getvalue())
    print(f"Generated: {filepath}")
    return True


# Generate Student Semester Result PDF (with passport photo placeholder and logo)
def generate_student_semester_result():
    html = f'''
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  @page {{
    size: A4 portrait;
    margin: 20mm;
  }}
  body {{ font-family: 'Helvetica', 'Arial', sans-serif; font-size: 10pt; color: #222; }}
  .header {{ text-align: center; margin-bottom: 15px; border-bottom: 2px solid #A51C30; padding-bottom: 10px; }}
  .header img {{ max-width: 80px; height: auto; margin-bottom: 5px; }}
  .header h1 {{ font-size: 16pt; color: #1E1E1E; margin: 5px 0 2px; text-transform: uppercase; }}
  .header h2 {{ font-size: 12pt; color: #A51C30; margin: 2px 0; font-weight: normal; }}
  .header p {{ font-size: 9pt; color: #666; margin: 2px 0; }}
  .title {{ text-align: center; font-size: 14pt; font-weight: bold; color: #1E1E1E; margin: 15px 0; text-transform: uppercase; letter-spacing: 1px; }}
  .student-info {{ display: flex; margin: 15px 0; border: 1px solid #ddd; padding: 10px; }}
  .photo {{ width: 100px; height: 120px; border: 1px dashed #999; display: flex; align-items: center; justify-content: center; margin-right: 15px; background: #f5f5f5; }}
  .photo-text {{ font-size: 8pt; color: #999; text-align: center; }}
  .details {{ flex: 1; }}
  .details table {{ width: 100%; }}
  .details td {{ padding: 3px 5px; font-size: 10pt; }}
  .details .label {{ font-weight: bold; width: 120px; }}
  table.results {{ width: 100%; border-collapse: collapse; margin: 15px 0; font-size: 9pt; }}
  table.results th {{ background: #1E1E1E; color: white; padding: 6px 4px; text-align: center; font-size: 8pt; text-transform: uppercase; }}
  table.results td {{ padding: 5px 4px; border-bottom: 1px solid #ddd; text-align: center; }}
  table.results td.left {{ text-align: left; }}
  table.results tr:nth-child(even) {{ background: #f9f9f9; }}
  .summary {{ margin-top: 15px; border-top: 2px solid #1E1E1E; padding-top: 10px; }}
  .summary table {{ width: 100%; }}
  .summary td {{ padding: 4px 8px; font-size: 10pt; }}
  .summary .value {{ font-weight: bold; text-align: right; }}
  .classification {{ font-weight: bold; color: #16a34a; }}
  .footer {{ position: fixed; bottom: 0; width: 100%; text-align: center; font-size: 8pt; color: #999; border-top: 1px solid #ccc; padding-top: 5px; }}
  .note {{ font-size: 8pt; color: #666; font-style: italic; margin-top: 10px; }}
</style>
</head>
<body>

<div class="header">
  {f'<img src="{STUDENT_SEMESTER_RESULT["logo_data_uri"]}" alt="BMU Logo"/>' if STUDENT_SEMESTER_RESULT['logo_data_uri'] else ''}
  <h1>Bayelsa Medical University</h1>
  <h2>Office of the Registrar</h2>
  <p>Yenagoa, Bayelsa State, Nigeria</p>
</div>

<div class="title">Semester Result</div>

<div class="student-info">
  <div class="photo">
    <div class="photo-text">Passport<br>Photograph</div>
  </div>
  <div class="details">
    <table>
      <tr><td class="label">Student Name:</td><td><strong>{STUDENT_SEMESTER_RESULT['student']['full_name']}</strong></td></tr>
      <tr><td class="label">Matric Number:</td><td>{STUDENT_SEMESTER_RESULT['student']['matric_number']}</td></tr>
      <tr><td class="label">Program:</td><td>{STUDENT_SEMESTER_RESULT['student']['program']}</td></tr>
      <tr><td class="label">Session:</td><td>{STUDENT_SEMESTER_RESULT['session']}</td></tr>
      <tr><td class="label">Semester:</td><td>{STUDENT_SEMESTER_RESULT['semester']}</td></tr>
      <tr><td class="label">Level:</td><td>{STUDENT_SEMESTER_RESULT['level']}</td></tr>
    </table>
  </div>
</div>

<table class="results">
  <tr>
    <th width="8%">Course Code</th>
    <th width="30%">Course Title</th>
    <th width="8%">Units</th>
    <th width="10%">CA</th>
    <th width="10%">Exam</th>
    <th width="10%">Total</th>
    <th width="8%">Grade</th>
    <th width="8%">GP</th>
  </tr>
  {''.join([f'''
  <tr>
    <td><strong>{c['course']['code']}</strong></td>
    <td class="left">{c['course']['title']}</td>
    <td>{c['course']['credit_units']}</td>
    <td>{c['ca_score']:.1f}</td>
    <td>{c['exam_score']:.1f}</td>
    <td><strong>{c['total_score']:.1f}</strong></td>
    <td><strong>{c['grade']}</strong></td>
    <td>{c['grade_point']:.2f}</td>
  </tr>''' for c in STUDENT_SEMESTER_RESULT['courses']])}
</table>

<div class="summary">
  <table>
    <tr><td>Total Credit Units:</td><td class="value">{STUDENT_SEMESTER_RESULT['total_units']}</td></tr>
    <tr><td>Semester GPA:</td><td class="value">{STUDENT_SEMESTER_RESULT['gpa']:.2f}</td></tr>
    <tr><td>Cumulative GPA (CGPA):</td><td class="value">{STUDENT_SEMESTER_RESULT['cgpa']:.2f}</td></tr>
    <tr><td>Academic Status:</td><td class="value">{STUDENT_SEMESTER_RESULT['academic_status']}</td></tr>
    <tr><td>Degree Classification:</td><td class="value classification">{STUDENT_SEMESTER_RESULT['degree_classification']}</td></tr>
    <tr><td>Date Generated:</td><td class="value">{STUDENT_SEMESTER_RESULT['generated_date'].strftime('%B %d, %Y')}</td></tr>
  </table>
</div>

<div class="note">
  <strong>Note:</strong> This is a semester result slip. For official academic transcripts, please apply through the Office of the Registrar after graduation.
</div>

<div class="footer">
  Bayelsa Medical University, Yenagoa | www.bmu.edu.ng | Result generated on {STUDENT_SEMESTER_RESULT['generated_date'].strftime('%Y-%m-%d')}
</div>

</body>
</html>
'''
    return generate_pdf(html, 'student_semester_result_sample.pdf')


# Generate HOD Department Results PDF (with course details and logo)
def generate_hod_department_results():
    html = f'''
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  @page {{
    size: A4 landscape;
    margin: 15mm;
  }}
  body {{ font-family: 'Helvetica', 'Arial', sans-serif; font-size: 9pt; color: #222; }}
  .header {{ text-align: center; margin-bottom: 15px; border-bottom: 2px solid #A51C30; padding-bottom: 10px; }}
  .header img {{ max-width: 60px; height: auto; margin-bottom: 5px; }}
  .header h1 {{ font-size: 14pt; color: #1E1E1E; margin: 5px 0 2px; text-transform: uppercase; }}
  .header h2 {{ font-size: 11pt; color: #A51C30; margin: 2px 0; font-weight: normal; }}
  .header p {{ font-size: 8pt; color: #666; margin: 2px 0; }}
  .title {{ text-align: center; font-size: 12pt; font-weight: bold; color: #1E1E1E; margin: 10px 0; text-transform: uppercase; letter-spacing: 1px; }}
  .info {{ margin-bottom: 10px; font-size: 9pt; }}
  .info span {{ margin-right: 20px; }}
  .student-section {{ margin-bottom: 20px; page-break-inside: avoid; }}
  .student-header {{ background: #f0f0f0; padding: 6px 8px; margin-bottom: 5px; font-weight: bold; font-size: 10pt; border-left: 3px solid #A51C30; }}
  .student-header span {{ margin-right: 15px; }}
  table.courses {{ width: 100%; border-collapse: collapse; margin: 5px 0; font-size: 8pt; }}
  table.courses th {{ background: #1E1E1E; color: white; padding: 4px 3px; text-align: center; font-size: 7pt; text-transform: uppercase; }}
  table.courses td {{ padding: 3px 3px; border-bottom: 1px solid #ddd; text-align: center; }}
  table.courses td.left {{ text-align: left; }}
  table.courses tr:nth-child(even) {{ background: #f9f9f9; }}
  .student-summary {{ margin-top: 5px; font-size: 9pt; }}
  .student-summary span {{ margin-right: 15px; }}
  .classification {{ font-weight: bold; }}
  .first_class {{ color: #16a34a; }}
  .second_class_upper {{ color: #2563eb; }}
  .second_class_lower {{ color: #4f46e5; }}
  .third_class {{ color: #ca8a04; }}
  .pass {{ color: #ea580c; }}
  .summary {{ margin-top: 15px; border-top: 2px solid #1E1E1E; padding-top: 8px; }}
  .summary table {{ width: 100%; }}
  .summary td {{ padding: 3px 8px; font-size: 9pt; }}
  .summary .value {{ font-weight: bold; text-align: right; }}
  .footer {{ position: fixed; bottom: 0; width: 100%; text-align: center; font-size: 7pt; color: #999; border-top: 1px solid #ccc; padding-top: 4px; }}
</style>
</head>
<body>

<div class="header">
  {f'<img src="{HOD_DEPARTMENT_DATA["logo_data_uri"]}" alt="BMU Logo"/>' if HOD_DEPARTMENT_DATA['logo_data_uri'] else ''}
  <h1>Bayelsa Medical University</h1>
  <h2>Office of the Registrar</h2>
  <p>Yenagoa, Bayelsa State, Nigeria</p>
</div>

<div class="title">Department Results Summary</div>

<div class="info">
  <span><strong>Department:</strong> {HOD_DEPARTMENT_DATA['department']}</span>
  <span><strong>Faculty:</strong> {HOD_DEPARTMENT_DATA['faculty']}</span>
  <span><strong>Session:</strong> {HOD_DEPARTMENT_DATA['session']}</span>
  <span><strong>Semester:</strong> {HOD_DEPARTMENT_DATA['semester']}</span>
</div>

{''.join([f'''
<div class="student-section">
  <div class="student-header">
    <span><strong>{s['name']}</strong></span>
    <span>Matric: {s['matric']}</span>
    <span>Program: {s['program']}</span>
  </div>
  <table class="courses">
    <tr>
      <th width="12%">Course Code</th>
      <th width="35%">Course Title</th>
      <th width="10%">Units</th>
      <th width="10%">CA</th>
      <th width="10%">Exam</th>
      <th width="10%">Total</th>
      <th width="8%">Grade</th>
      <th width="5%">GP</th>
    </tr>
    {''.join([f'''
    <tr>
      <td><strong>{c['code']}</strong></td>
      <td class="left">{c['title']}</td>
      <td>4</td>
      <td>28.0</td>
      <td>51.0</td>
      <td><strong>{c['score']:.1f}</strong></td>
      <td><strong>{c['grade']}</strong></td>
      <td>{'4.00' if c['grade'] == 'A' else '3.50' if c['grade'] == 'B+' else '3.00' if c['grade'] == 'B' else '2.50' if c['grade'] == 'C+' else '2.00' if c['grade'] == 'C' else '0.00'}</td>
    </tr>''' for c in s['courses']])}
  </table>
  <div class="student-summary">
    <span><strong>GPA:</strong> {s['gpa']:.2f}</span>
    <span><strong>CGPA:</strong> {s['cgpa']:.2f}</span>
    <span class="classification {s['classification'].lower().replace(' ', '_')}"><strong>Classification:</strong> {s['classification']}</span>
  </div>
</div>''' for s in HOD_DEPARTMENT_DATA['students']])}

<div class="summary">
  <table>
    <tr><td>Total Students:</td><td class="value">{HOD_DEPARTMENT_DATA['summary']['total_students']}</td></tr>
    <tr><td>Average GPA:</td><td class="value">{HOD_DEPARTMENT_DATA['summary']['average_gpa']:.2f}</td></tr>
    <tr><td>Average CGPA:</td><td class="value">{HOD_DEPARTMENT_DATA['summary']['average_cgpa']:.2f}</td></tr>
    <tr><td>First Class:</td><td class="value">{HOD_DEPARTMENT_DATA['summary']['first_class']}</td></tr>
    <tr><td>Second Class Upper:</td><td class="value">{HOD_DEPARTMENT_DATA['summary']['second_class_upper']}</td></tr>
    <tr><td>Second Class Lower:</td><td class="value">{HOD_DEPARTMENT_DATA['summary']['second_class_lower']}</td></tr>
    <tr><td>Third Class:</td><td class="value">{HOD_DEPARTMENT_DATA['summary']['third_class']}</td></tr>
    <tr><td>Pass:</td><td class="value">{HOD_DEPARTMENT_DATA['summary']['pass']}</td></tr>
    <tr><td>Date Generated:</td><td class="value">{HOD_DEPARTMENT_DATA['generated_date'].strftime('%B %d, %Y')}</td></tr>
  </table>
</div>

<div class="footer">
  Bayelsa Medical University, Yenagoa | www.bmu.edu.ng | Department Results generated on {HOD_DEPARTMENT_DATA['generated_date'].strftime('%Y-%m-%d')}
</div>

</body>
</html>
'''
    return generate_pdf(html, 'hod_department_results_sample.pdf')


# Generate Dean Faculty Results PDF (with course details and logo)
def generate_dean_faculty_results():
    html = f'''
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  @page {{
    size: A4 landscape;
    margin: 15mm;
  }}
  body {{ font-family: 'Helvetica', 'Arial', sans-serif; font-size: 9pt; color: #222; }}
  .header {{ text-align: center; margin-bottom: 15px; border-bottom: 2px solid #A51C30; padding-bottom: 10px; }}
  .header img {{ max-width: 60px; height: auto; margin-bottom: 5px; }}
  .header h1 {{ font-size: 14pt; color: #1E1E1E; margin: 5px 0 2px; text-transform: uppercase; }}
  .header h2 {{ font-size: 11pt; color: #A51C30; margin: 2px 0; font-weight: normal; }}
  .header p {{ font-size: 8pt; color: #666; margin: 2px 0; }}
  .title {{ text-align: center; font-size: 12pt; font-weight: bold; color: #1E1E1E; margin: 10px 0; text-transform: uppercase; letter-spacing: 1px; }}
  .info {{ margin-bottom: 10px; font-size: 9pt; }}
  .info span {{ margin-right: 20px; }}
  .department-section {{ margin-bottom: 20px; }}
  .department-header {{ background: #f0f0f0; padding: 6px 8px; margin-top: 10px; font-weight: bold; font-size: 10pt; border-left: 3px solid #A51C30; }}
  .student-section {{ margin-bottom: 15px; page-break-inside: avoid; }}
  .student-header {{ background: #fafafa; padding: 5px 8px; margin-bottom: 5px; font-weight: bold; font-size: 9pt; border-left: 2px solid #666; }}
  .student-header span {{ margin-right: 15px; }}
  table.courses {{ width: 100%; border-collapse: collapse; margin: 5px 0; font-size: 7pt; }}
  table.courses th {{ background: #1E1E1E; color: white; padding: 3px 2px; text-align: center; font-size: 6pt; text-transform: uppercase; }}
  table.courses td {{ padding: 2px 2px; border-bottom: 1px solid #ddd; text-align: center; }}
  table.courses td.left {{ text-align: left; }}
  table.courses tr:nth-child(even) {{ background: #f9f9f9; }}
  .student-summary {{ margin-top: 3px; font-size: 8pt; }}
  .student-summary span {{ margin-right: 15px; }}
  .classification {{ font-weight: bold; }}
  .first_class {{ color: #16a34a; }}
  .second_class_upper {{ color: #2563eb; }}
  .second_class_lower {{ color: #4f46e5; }}
  .third_class {{ color: #ca8a04; }}
  .pass {{ color: #ea580c; }}
  .summary {{ margin-top: 15px; border-top: 2px solid #1E1E1E; padding-top: 8px; }}
  .summary table {{ width: 100%; }}
  .summary td {{ padding: 3px 8px; font-size: 9pt; }}
  .summary .value {{ font-weight: bold; text-align: right; }}
  .footer {{ position: fixed; bottom: 0; width: 100%; text-align: center; font-size: 7pt; color: #999; border-top: 1px solid #ccc; padding-top: 4px; }}
</style>
</head>
<body>

<div class="header">
  {f'<img src="{DEAN_FACULTY_DATA["logo_data_uri"]}" alt="BMU Logo"/>' if DEAN_FACULTY_DATA['logo_data_uri'] else ''}
  <h1>Bayelsa Medical University</h1>
  <h2>Office of the Registrar</h2>
  <p>Yenagoa, Bayelsa State, Nigeria</p>
</div>

<div class="title">Faculty Results Summary</div>

<div class="info">
  <span><strong>Faculty:</strong> {DEAN_FACULTY_DATA['faculty']}</span>
  <span><strong>Session:</strong> {DEAN_FACULTY_DATA['session']}</span>
  <span><strong>Semester:</strong> {DEAN_FACULTY_DATA['semester']}</span>
</div>

{''.join([f'''
<div class="department-section">
  <div class="department-header">{dept['name']}</div>
  {''.join([f'''
  <div class="student-section">
    <div class="student-header">
      <span><strong>{s['name']}</strong></span>
      <span>Matric: {s['matric']}</span>
      <span>Program: {s['program']}</span>
    </div>
    <table class="courses">
      <tr>
        <th width="12%">Course Code</th>
        <th width="35%">Course Title</th>
        <th width="10%">Units</th>
        <th width="10%">CA</th>
        <th width="10%">Exam</th>
        <th width="10%">Total</th>
        <th width="8%">Grade</th>
        <th width="5%">GP</th>
      </tr>
      {''.join([f'''
      <tr>
        <td><strong>{c['code']}</strong></td>
        <td class="left">{c['title']}</td>
        <td>4</td>
        <td>28.0</td>
        <td>51.0</td>
        <td><strong>{c['score']:.1f}</strong></td>
        <td><strong>{c['grade']}</strong></td>
        <td>{'4.00' if c['grade'] == 'A' else '3.50' if c['grade'] == 'B+' else '3.00' if c['grade'] == 'B' else '2.50' if c['grade'] == 'C+' else '2.00' if c['grade'] == 'C' else '0.00'}</td>
      </tr>''' for c in s['courses']])}
    </table>
    <div class="student-summary">
      <span><strong>GPA:</strong> {s['gpa']:.2f}</span>
      <span><strong>CGPA:</strong> {s['cgpa']:.2f}</span>
      <span class="classification {s['classification'].lower().replace(' ', '_')}"><strong>Classification:</strong> {s['classification']}</span>
    </div>
  </div>''' for s in dept['students']])}
</div>''' for dept in DEAN_FACULTY_DATA['departments']])}

<div class="summary">
  <table>
    <tr><td>Total Students:</td><td class="value">{DEAN_FACULTY_DATA['summary']['total_students']}</td></tr>
    <tr><td>Total Departments:</td><td class="value">{DEAN_FACULTY_DATA['summary']['total_departments']}</td></tr>
    <tr><td>Average GPA:</td><td class="value">{DEAN_FACULTY_DATA['summary']['average_gpa']:.2f}</td></tr>
    <tr><td>Average CGPA:</td><td class="value">{DEAN_FACULTY_DATA['summary']['average_cgpa']:.2f}</td></tr>
    <tr><td>First Class:</td><td class="value">{DEAN_FACULTY_DATA['summary']['first_class']}</td></tr>
    <tr><td>Second Class Upper:</td><td class="value">{DEAN_FACULTY_DATA['summary']['second_class_upper']}</td></tr>
    <tr><td>Second Class Lower:</td><td class="value">{DEAN_FACULTY_DATA['summary']['second_class_lower']}</td></tr>
    <tr><td>Third Class:</td><td class="value">{DEAN_FACULTY_DATA['summary']['third_class']}</td></tr>
    <tr><td>Pass:</td><td class="value">{DEAN_FACULTY_DATA['summary']['pass']}</td></tr>
    <tr><td>Date Generated:</td><td class="value">{DEAN_FACULTY_DATA['generated_date'].strftime('%B %d, %Y')}</td></tr>
  </table>
</div>

<div class="footer">
  Bayelsa Medical University, Yenagoa | www.bmu.edu.ng | Faculty Results generated on {DEAN_FACULTY_DATA['generated_date'].strftime('%Y-%m-%d')}
</div>

</body>
</html>
'''
    return generate_pdf(html, 'dean_faculty_results_sample.pdf')


if __name__ == '__main__':
    print("Generating sample PDFs with university logo...")
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Logo loaded: {'Yes' if logo_data_uri else 'No'}")
    print()
    
    # Generate all PDFs
    generate_student_semester_result()
    generate_hod_department_results()
    generate_dean_faculty_results()
    
    print()
    print("All PDFs generated successfully!")
    print(f"Files saved to: {OUTPUT_DIR}")
