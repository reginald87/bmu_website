"""Generate sample PDF files - compact logo, tight spacing, course legend at bottom."""
import os
import django
import base64
from decimal import Decimal
from io import BytesIO
from datetime import date

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bmu_backend.settings')
django.setup()

from xhtml2pdf import pisa

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), 'sample_pdfs')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load university logo
LOGO_PATH = os.path.join(os.path.dirname(__file__), 'portals', 'static', 'portals', 'bmu_logo.png')
logo_data_uri = ''
if os.path.exists(LOGO_PATH):
    with open(LOGO_PATH, 'rb') as f:
        logo_base64 = base64.b64encode(f.read()).decode('utf-8')
        logo_data_uri = f'data:image/png;base64,{logo_base64}'

# Mock data for student semester result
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

# Mock data for HOD department results - transposed format
HOD_DEPARTMENT_DATA = {
    'department': 'Anatomical Pathology',
    'faculty': 'Faculty of Basic Clinical Sciences',
    'session': '2024/2025',
    'semester': 'Second',
    'course_codes': ['PHM202', 'PTH202', 'MIC202', 'PHY202', 'GST202'],
    'course_titles': {
        'PHM202': 'Clinical Pharmacology',
        'PTH202': 'Pathology II',
        'MIC202': 'Immunology',
        'PHY202': 'Medical Physics IV',
        'GST202': 'General Studies IV',
    },
    'students': [
        {
            'name': 'Tunde Balogun',
            'matric': 'BMU/2023/0456',
            'program': 'MBBS',
            'gpa': 4.05,
            'cgpa': 4.08,
            'classification': 'First Class',
            'grades': {'PHM202': 'A', 'PTH202': 'A', 'MIC202': 'B+', 'PHY202': 'B+', 'GST202': 'B+'},
            'scores': {'PHM202': 79.0, 'PTH202': 83.0, 'MIC202': 77.0, 'PHY202': 73.0, 'GST202': 70.0},
        },
        {
            'name': 'Amina Yusuf',
            'matric': 'BMU/2023/0457',
            'program': 'MBBS',
            'gpa': 3.85,
            'cgpa': 3.92,
            'classification': 'Second Class Upper',
            'grades': {'PHM202': 'B+', 'PTH202': 'A', 'MIC202': 'B+', 'PHY202': 'B', 'GST202': 'B+'},
            'scores': {'PHM202': 75.0, 'PTH202': 80.0, 'MIC202': 74.0, 'PHY202': 71.0, 'GST202': 72.0},
        },
        {
            'name': 'Chidi Okafor',
            'matric': 'BMU/2023/0458',
            'program': 'MBBS',
            'gpa': 3.65,
            'cgpa': 3.78,
            'classification': 'Second Class Upper',
            'grades': {'PHM202': 'B+', 'PTH202': 'B+', 'MIC202': 'B', 'PHY202': 'B', 'GST202': 'B+'},
            'scores': {'PHM202': 73.0, 'PTH202': 78.0, 'MIC202': 72.0, 'PHY202': 69.0, 'GST202': 70.0},
        },
        {
            'name': 'Fatima Bello',
            'matric': 'BMU/2023/0459',
            'program': 'MBBS',
            'gpa': 3.45,
            'cgpa': 3.65,
            'classification': 'Second Class Lower',
            'grades': {'PHM202': 'B', 'PTH202': 'B+', 'MIC202': 'B', 'PHY202': 'C+', 'GST202': 'B'},
            'scores': {'PHM202': 71.0, 'PTH202': 76.0, 'MIC202': 70.0, 'PHY202': 67.0, 'GST202': 68.0},
        },
        {
            'name': 'Emeka Nwosu',
            'matric': 'BMU/2023/0460',
            'program': 'MBBS',
            'gpa': 3.25,
            'cgpa': 3.52,
            'classification': 'Second Class Lower',
            'grades': {'PHM202': 'B', 'PTH202': 'B+', 'MIC202': 'C+', 'PHY202': 'C+', 'GST202': 'B'},
            'scores': {'PHM202': 69.0, 'PTH202': 74.0, 'MIC202': 68.0, 'PHY202': 65.0, 'GST202': 66.0},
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

# Mock data for Dean faculty results - transposed format by department
DEAN_FACULTY_DATA = {
    'faculty': 'Faculty of Basic Clinical Sciences',
    'session': '2024/2025',
    'semester': 'Second',
    'departments': [
        {
            'name': 'Anatomical Pathology',
            'course_codes': ['PHM202', 'PTH202', 'MIC202', 'PHY202', 'GST202'],
            'course_titles': {
                'PHM202': 'Clinical Pharmacology',
                'PTH202': 'Pathology II',
                'MIC202': 'Immunology',
                'PHY202': 'Medical Physics IV',
                'GST202': 'General Studies IV',
            },
            'students': [
                {
                    'name': 'Tunde Balogun',
                    'matric': 'BMU/2023/0456',
                    'program': 'MBBS',
                    'gpa': 4.05,
                    'cgpa': 4.08,
                    'classification': 'First Class',
                    'grades': {'PHM202': 'A', 'PTH202': 'A', 'MIC202': 'B+', 'PHY202': 'B+', 'GST202': 'B+'},
                    'scores': {'PHM202': 79.0, 'PTH202': 83.0, 'MIC202': 77.0, 'PHY202': 73.0, 'GST202': 70.0},
                },
                {
                    'name': 'Amina Yusuf',
                    'matric': 'BMU/2023/0457',
                    'program': 'MBBS',
                    'gpa': 3.85,
                    'cgpa': 3.92,
                    'classification': 'Second Class Upper',
                    'grades': {'PHM202': 'B+', 'PTH202': 'A', 'MIC202': 'B+', 'PHY202': 'B', 'GST202': 'B+'},
                    'scores': {'PHM202': 75.0, 'PTH202': 80.0, 'MIC202': 74.0, 'PHY202': 71.0, 'GST202': 72.0},
                },
            ],
        },
        {
            'name': 'Physiology',
            'course_codes': ['PHY301', 'PHY302', 'PHY303', 'PHY304', 'GST301'],
            'course_titles': {
                'PHY301': 'Cardiovascular Physiology',
                'PHY302': 'Respiratory Physiology',
                'PHY303': 'Renal Physiology',
                'PHY304': 'Endocrine Physiology',
                'GST301': 'General Studies V',
            },
            'students': [
                {
                    'name': 'Fatima Bello',
                    'matric': 'BMU/2023/0459',
                    'program': 'MBBS',
                    'gpa': 3.45,
                    'cgpa': 3.65,
                    'classification': 'Second Class Lower',
                    'grades': {'PHY301': 'B+', 'PHY302': 'B', 'PHY303': 'B+', 'PHY304': 'B', 'GST301': 'B+'},
                    'scores': {'PHY301': 76.0, 'PHY302': 72.0, 'PHY303': 74.0, 'PHY304': 70.0, 'GST301': 71.0},
                },
                {
                    'name': 'Emeka Nwosu',
                    'matric': 'BMU/2023/0460',
                    'program': 'MBBS',
                    'gpa': 3.25,
                    'cgpa': 3.52,
                    'classification': 'Second Class Lower',
                    'grades': {'PHY301': 'B', 'PHY302': 'B', 'PHY303': 'C+', 'PHY304': 'B', 'GST301': 'B+'},
                    'scores': {'PHY301': 73.0, 'PHY302': 70.0, 'PHY303': 68.0, 'PHY304': 69.0, 'GST301': 70.0},
                },
            ],
        },
        {
            'name': 'Biochemistry',
            'course_codes': ['BIO401', 'BIO402', 'BIO403', 'BIO404', 'GST401'],
            'course_titles': {
                'BIO401': 'Clinical Biochemistry',
                'BIO402': 'Molecular Biology',
                'BIO403': 'Enzymology',
                'BIO404': 'Metabolism',
                'GST401': 'General Studies VI',
            },
            'students': [
                {
                    'name': 'Oluwaseun Adeyemi',
                    'matric': 'BMU/2023/0462',
                    'program': 'MBBS',
                    'gpa': 2.85,
                    'cgpa': 3.25,
                    'classification': 'Third Class',
                    'grades': {'BIO401': 'B', 'BIO402': 'C+', 'BIO403': 'B', 'BIO404': 'C+', 'GST401': 'B'},
                    'scores': {'BIO401': 71.0, 'BIO402': 67.0, 'BIO403': 69.0, 'BIO404': 65.0, 'GST401': 68.0},
                },
                {
                    'name': 'Ngozi Eze',
                    'matric': 'BMU/2023/0463',
                    'program': 'MBBS',
                    'gpa': 2.65,
                    'cgpa': 3.12,
                    'classification': 'Pass',
                    'grades': {'BIO401': 'C+', 'BIO402': 'C', 'BIO403': 'C+', 'BIO404': 'C', 'GST401': 'B'},
                    'scores': {'BIO401': 67.0, 'BIO402': 63.0, 'BIO403': 65.0, 'BIO404': 61.0, 'GST401': 66.0},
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


# Generate Student Semester Result PDF - LANDSCAPE, COMPACT
def generate_student_semester_result():
    html = f'''
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  @page {{
    size: A4 landscape;
    margin: 12mm;
  }}
  body {{ font-family: 'Helvetica', 'Arial', sans-serif; font-size: 9pt; color: #222; }}
  .header {{ text-align: center; margin-bottom: 10px; border-bottom: 2px solid #A51C30; padding-bottom: 6px; }}
  .header img {{ max-width: 120px; max-height: 120px; height: auto; margin-bottom: 3px; }}
  .header h1 {{ font-size: 13pt; color: #1E1E1E; margin: 3px 0 2px; text-transform: uppercase; }}
  .header h2 {{ font-size: 10pt; color: #A51C30; margin: 2px 0; font-weight: normal; }}
  .header p {{ font-size: 8pt; color: #666; margin: 2px 0; }}
  .title {{ text-align: center; font-size: 11pt; font-weight: bold; color: #1E1E1E; margin: 8px 0; text-transform: uppercase; letter-spacing: 1px; }}
  .student-info {{ display: flex; margin: 8px 0; border: 1px solid #ddd; padding: 6px; }}
  .photo {{ width: 70px; height: 90px; border: 1px dashed #999; display: flex; align-items: center; justify-content: center; margin-right: 10px; background: #f5f5f5; }}
  .photo-text {{ font-size: 6pt; color: #999; text-align: center; }}
  .details {{ flex: 1; }}
  .details table {{ width: 100%; }}
  .details td {{ padding: 2px 4px; font-size: 8pt; }}
  .details .label {{ font-weight: bold; width: 90px; }}
  table.results {{ width: 100%; border-collapse: collapse; margin: 8px 0; font-size: 8pt; }}
  table.results th {{ background: #1E1E1E; color: white; padding: 4px 3px; text-align: center; font-size: 7pt; text-transform: uppercase; }}
  table.results td {{ padding: 3px 3px; border-bottom: 1px solid #ddd; text-align: center; }}
  table.results td.left {{ text-align: left; }}
  table.results tr:nth-child(even) {{ background: #f9f9f9; }}
  .summary {{ margin-top: 10px; border-top: 2px solid #1E1E1E; padding-top: 6px; }}
  .summary table {{ width: 100%; }}
  .summary td {{ padding: 2px 6px; font-size: 8pt; }}
  .summary .value {{ font-weight: bold; text-align: right; }}
  .classification {{ font-weight: bold; color: #16a34a; }}
  .footer {{ position: fixed; bottom: 0; width: 100%; text-align: center; font-size: 6pt; color: #999; border-top: 1px solid #ccc; padding-top: 3px; }}
  .note {{ font-size: 7pt; color: #666; font-style: italic; margin-top: 6px; }}
  .course-legend {{ margin-top: 8px; font-size: 7pt; color: #666; }}
  .course-legend span {{ margin-right: 12px; }}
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
    <th width="10%">Course Code</th>
    <th width="35%">Course Title</th>
    <th width="8%">Units</th>
    <th width="10%">CA</th>
    <th width="10%">Exam</th>
    <th width="10%">Total</th>
    <th width="8%">Grade</th>
    <th width="9%">GP</th>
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

<div class="course-legend">
  <strong>Course Legend:</strong><br/>
  {''.join([f'<span><strong>{c["course"]["code"]}</strong> - {c["course"]["title"]}</span>' for c in STUDENT_SEMESTER_RESULT['courses']])}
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


# Generate HOD Department Results PDF - LANDSCAPE, COMPACT, TRANSPOSED
def generate_hod_department_results():
    # Build course header row - just codes, no titles
    course_headers = ''.join([f'<th>{code}</th>' for code in HOD_DEPARTMENT_DATA['course_codes']])
    
    # Build student rows
    student_rows = ''
    for s in HOD_DEPARTMENT_DATA['students']:
        grade_cells = ''.join([f'<td><strong>{s["grades"].get(code, "-")}</strong><br/><span style="font-size:6pt;">{s["scores"].get(code, 0):.0f}</span></td>' for code in HOD_DEPARTMENT_DATA['course_codes']])
        classification_class = s['classification'].lower().replace(' ', '_')
        student_rows += f'''
    <tr>
      <td class="left"><strong>{s['name']}</strong><br/><span style="font-size:6pt;">{s['matric']}</span></td>
      <td>{s['program']}</td>
      {grade_cells}
      <td><strong>{s['gpa']:.2f}</strong></td>
      <td><strong>{s['cgpa']:.2f}</strong></td>
      <td class="classification {classification_class}">{s['classification']}</td>
    </tr>'''
    
    # Build course legend
    course_legend = ''.join([f'<span><strong>{code}</strong> - {HOD_DEPARTMENT_DATA["course_titles"][code]}</span>' for code in HOD_DEPARTMENT_DATA['course_codes']])
    
    html = f'''
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  @page {{
    size: A4 landscape;
    margin: 10mm;
  }}
  body {{ font-family: 'Helvetica', 'Arial', sans-serif; font-size: 8pt; color: #222; }}
  .header {{ text-align: center; margin-bottom: 8px; border-bottom: 2px solid #A51C30; padding-bottom: 5px; }}
  .header img {{ max-width: 120px; max-height: 120px; height: auto; margin-bottom: 2px; }}
  .header h1 {{ font-size: 11pt; color: #1E1E1E; margin: 2px 0 1px; text-transform: uppercase; }}
  .header h2 {{ font-size: 8pt; color: #A51C30; margin: 1px 0; font-weight: normal; }}
  .header p {{ font-size: 6pt; color: #666; margin: 1px 0; }}
  .title {{ text-align: center; font-size: 10pt; font-weight: bold; color: #1E1E1E; margin: 6px 0; text-transform: uppercase; letter-spacing: 1px; }}
  .info {{ margin-bottom: 6px; font-size: 7pt; }}
  .info span {{ margin-right: 12px; }}
  table.results {{ width: 100%; border-collapse: collapse; margin: 6px 0; font-size: 6pt; }}
  table.results th {{ background: #1E1E1E; color: white; padding: 3px 1px; text-align: center; font-size: 6pt; text-transform: uppercase; }}
  table.results td {{ padding: 2px 1px; border-bottom: 1px solid #ddd; text-align: center; }}
  table.results td.left {{ text-align: left; }}
  table.results tr:nth-child(even) {{ background: #f9f9f9; }}
  .summary {{ margin-top: 10px; border-top: 2px solid #1E1E1E; padding-top: 5px; }}
  .summary table {{ width: 100%; }}
  .summary td {{ padding: 2px 6px; font-size: 7pt; }}
  .summary .value {{ font-weight: bold; text-align: right; }}
  .classification {{ font-weight: bold; }}
  .first_class {{ color: #16a34a; }}
  .second_class_upper {{ color: #2563eb; }}
  .second_class_lower {{ color: #4f46e5; }}
  .third_class {{ color: #ca8a04; }}
  .pass {{ color: #ea580c; }}
  .footer {{ position: fixed; bottom: 0; width: 100%; text-align: center; font-size: 5pt; color: #999; border-top: 1px solid #ccc; padding-top: 2px; }}
  .course-legend {{ margin-top: 6px; font-size: 6pt; color: #666; }}
  .course-legend span {{ margin-right: 10px; }}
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

<table class="results">
  <tr>
    <th width="18%">Student</th>
    <th width="8%">Program</th>
    {course_headers}
    <th width="6%">GPA</th>
    <th width="6%">CGPA</th>
    <th width="10%">Classification</th>
  </tr>
  {student_rows}
</table>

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

<div class="course-legend">
  <strong>Course Legend:</strong><br/>
  {course_legend}
</div>

<div class="footer">
  Bayelsa Medical University, Yenagoa | www.bmu.edu.ng | Department Results generated on {HOD_DEPARTMENT_DATA['generated_date'].strftime('%Y-%m-%d')}
</div>

</body>
</html>
'''
    return generate_pdf(html, 'hod_department_results_sample.pdf')


# Generate Dean Faculty Results PDF - LANDSCAPE, COMPACT, TRANSPOSED by department
def generate_dean_faculty_results():
    departments_html = ''
    for dept in DEAN_FACULTY_DATA['departments']:
        # Build course header row - just codes, no titles
        course_headers = ''.join([f'<th>{code}</th>' for code in dept['course_codes']])
        
        # Build student rows for this department
        student_rows = ''
        for s in dept['students']:
            grade_cells = ''.join([f'<td><strong>{s["grades"].get(code, "-")}</strong><br/><span style="font-size:6pt;">{s["scores"].get(code, 0):.0f}</span></td>' for code in dept['course_codes']])
            classification_class = s['classification'].lower().replace(' ', '_')
            student_rows += f'''
    <tr>
      <td class="left"><strong>{s['name']}</strong><br/><span style="font-size:6pt;">{s['matric']}</span></td>
      <td>{s['program']}</td>
      {grade_cells}
      <td><strong>{s['gpa']:.2f}</strong></td>
      <td><strong>{s['cgpa']:.2f}</strong></td>
      <td class="classification {classification_class}">{s['classification']}</td>
    </tr>'''
        
        # Build course legend for this department
        course_legend = ''.join([f'<span><strong>{code}</strong> - {dept["course_titles"][code]}</span>' for code in dept['course_codes']])
        
        departments_html += f'''
<div class="department-section">
  <div class="department-header">{dept['name']}</div>
  <table class="results">
    <tr>
      <th width="18%">Student</th>
      <th width="8%">Program</th>
      {course_headers}
      <th width="6%">GPA</th>
      <th width="6%">CGPA</th>
      <th width="10%">Classification</th>
    </tr>
    {student_rows}
  </table>
  <div class="course-legend">
    <strong>Course Legend:</strong><br/>
    {course_legend}
  </div>
</div>'''
    
    html = f'''
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  @page {{
    size: A4 landscape;
    margin: 10mm;
  }}
  body {{ font-family: 'Helvetica', 'Arial', sans-serif; font-size: 8pt; color: #222; }}
  .header {{ text-align: center; margin-bottom: 8px; border-bottom: 2px solid #A51C30; padding-bottom: 5px; }}
  .header img {{ max-width: 120px; max-height: 120px; height: auto; margin-bottom: 2px; }}
  .header h1 {{ font-size: 11pt; color: #1E1E1E; margin: 2px 0 1px; text-transform: uppercase; }}
  .header h2 {{ font-size: 8pt; color: #A51C30; margin: 1px 0; font-weight: normal; }}
  .header p {{ font-size: 6pt; color: #666; margin: 1px 0; }}
  .title {{ text-align: center; font-size: 10pt; font-weight: bold; color: #1E1E1E; margin: 6px 0; text-transform: uppercase; letter-spacing: 1px; }}
  .info {{ margin-bottom: 6px; font-size: 7pt; }}
  .info span {{ margin-right: 12px; }}
  .department-section {{ margin-bottom: 12px; }}
  .department-header {{ background: #f0f0f0; padding: 4px 6px; margin-top: 6px; font-weight: bold; font-size: 8pt; border-left: 3px solid #A51C30; }}
  table.results {{ width: 100%; border-collapse: collapse; margin: 4px 0; font-size: 6pt; }}
  table.results th {{ background: #1E1E1E; color: white; padding: 3px 1px; text-align: center; font-size: 6pt; text-transform: uppercase; }}
  table.results td {{ padding: 2px 1px; border-bottom: 1px solid #ddd; text-align: center; }}
  table.results td.left {{ text-align: left; }}
  table.results tr:nth-child(even) {{ background: #f9f9f9; }}
  .summary {{ margin-top: 10px; border-top: 2px solid #1E1E1E; padding-top: 5px; }}
  .summary table {{ width: 100%; }}
  .summary td {{ padding: 2px 6px; font-size: 7pt; }}
  .summary .value {{ font-weight: bold; text-align: right; }}
  .classification {{ font-weight: bold; }}
  .first_class {{ color: #16a34a; }}
  .second_class_upper {{ color: #2563eb; }}
  .second_class_lower {{ color: #4f46e5; }}
  .third_class {{ color: #ca8a04; }}
  .pass {{ color: #ea580c; }}
  .footer {{ position: fixed; bottom: 0; width: 100%; text-align: center; font-size: 5pt; color: #999; border-top: 1px solid #ccc; padding-top: 2px; }}
  .course-legend {{ margin-top: 4px; font-size: 6pt; color: #666; }}
  .course-legend span {{ margin-right: 10px; }}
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

{departments_html}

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
    print("Generating sample PDFs - Compact logo, tight spacing, course legend...")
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
