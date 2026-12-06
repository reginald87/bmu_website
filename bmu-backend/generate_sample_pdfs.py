"""Generate sample PDF files for result viewing demonstration."""
import os
import django
from decimal import Decimal
from io import BytesIO
from datetime import date

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bmu_backend.settings')
django.setup()

from xhtml2pdf import pisa
from django.template.loader import render_to_string

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), 'sample_pdfs')
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Mock data for student transcript
STUDENT_TRANSCRIPT_DATA = {
    'student': {
        'full_name': 'Tunde Balogun',
        'matric_number': 'BMU/2023/0456',
        'program': 'Bachelor of Medicine, Bachelor of Surgery (MBBS)',
        'entry_year': '2023',
    },
    'semesters': [
        {
            'session': '2023/2024',
            'semester': 'First',
            'level': 100,
            'gpa': 4.25,
            'cgpa': 4.25,
            'courses': [
                {'course': {'code': 'ANP101', 'title': 'Human Anatomy I', 'credit_units': 4}, 'total_score': 78.5, 'grade': 'A', 'grade_point': 4.00},
                {'course': {'code': 'PHY101', 'title': 'Medical Physics', 'credit_units': 3}, 'total_score': 72.0, 'grade': 'B+', 'grade_point': 3.50},
                {'course': {'code': 'CHE101', 'title': 'General Chemistry', 'credit_units': 3}, 'total_score': 85.0, 'grade': 'A', 'grade_point': 4.00},
                {'course': {'code': 'BIO101', 'title': 'General Biology', 'credit_units': 3}, 'total_score': 68.0, 'grade': 'B', 'grade_point': 3.00},
                {'course': {'code': 'GST101', 'title': 'General Studies I', 'credit_units': 2}, 'total_score': 75.0, 'grade': 'B+', 'grade_point': 3.50},
            ],
            'total_units': 15,
        },
        {
            'session': '2023/2024',
            'semester': 'Second',
            'level': 100,
            'gpa': 4.10,
            'cgpa': 4.18,
            'courses': [
                {'course': {'code': 'ANP102', 'title': 'Human Anatomy II', 'credit_units': 4}, 'total_score': 82.0, 'grade': 'A', 'grade_point': 4.00},
                {'course': {'code': 'PHY102', 'title': 'Medical Physics II', 'credit_units': 3}, 'total_score': 70.0, 'grade': 'B+', 'grade_point': 3.50},
                {'course': {'code': 'CHE102', 'title': 'Organic Chemistry', 'credit_units': 3}, 'total_score': 88.0, 'grade': 'A', 'grade_point': 4.00},
                {'course': {'code': 'BIO102', 'title': 'Cell Biology', 'credit_units': 3}, 'total_score': 65.0, 'grade': 'B', 'grade_point': 3.00},
                {'course': {'code': 'GST102', 'title': 'General Studies II', 'credit_units': 2}, 'total_score': 72.0, 'grade': 'B+', 'grade_point': 3.50},
            ],
            'total_units': 15,
        },
        {
            'session': '2024/2025',
            'semester': 'First',
            'level': 200,
            'gpa': 3.95,
            'cgpa': 4.10,
            'courses': [
                {'course': {'code': 'PHM201', 'title': 'Medical Pharmacology', 'credit_units': 4}, 'total_score': 76.0, 'grade': 'B+', 'grade_point': 3.50},
                {'course': {'code': 'PTH201', 'title': 'Pathology I', 'credit_units': 4}, 'total_score': 80.0, 'grade': 'A', 'grade_point': 4.00},
                {'course': {'code': 'MIC201', 'title': 'Medical Microbiology', 'credit_units': 3}, 'total_score': 74.0, 'grade': 'B+', 'grade_point': 3.50},
                {'course': {'code': 'PHY201', 'title': 'Medical Physics III', 'credit_units': 3}, 'total_score': 69.0, 'grade': 'B', 'grade_point': 3.00},
                {'course': {'code': 'GST201', 'title': 'General Studies III', 'credit_units': 2}, 'total_score': 71.0, 'grade': 'B+', 'grade_point': 3.50},
            ],
            'total_units': 16,
        },
        {
            'session': '2024/2025',
            'semester': 'Second',
            'level': 200,
            'gpa': 4.05,
            'cgpa': 4.08,
            'courses': [
                {'course': {'code': 'PHM202', 'title': 'Clinical Pharmacology', 'credit_units': 4}, 'total_score': 79.0, 'grade': 'A', 'grade_point': 4.00},
                {'course': {'code': 'PTH202', 'title': 'Pathology II', 'credit_units': 4}, 'total_score': 83.0, 'grade': 'A', 'grade_point': 4.00},
                {'course': {'code': 'MIC202', 'title': 'Immunology', 'credit_units': 3}, 'total_score': 77.0, 'grade': 'B+', 'grade_point': 3.50},
                {'course': {'code': 'PHY202', 'title': 'Medical Physics IV', 'credit_units': 3}, 'total_score': 73.0, 'grade': 'B+', 'grade_point': 3.50},
                {'course': {'code': 'GST202', 'title': 'General Studies IV', 'credit_units': 2}, 'total_score': 70.0, 'grade': 'B+', 'grade_point': 3.50},
            ],
            'total_units': 16,
        },
    ],
    'cgpa': 4.08,
    'total_units': 62,
    'generated_date': date.today(),
    'logo_data_uri': '',
}

# Mock data for HOD department results
HOD_DEPARTMENT_DATA = {
    'department': 'Anatomical Pathology',
    'faculty': 'Faculty of Basic Clinical Sciences',
    'session': '2024/2025',
    'semester': 'Second',
    'students': [
        {'name': 'Tunde Balogun', 'matric': 'BMU/2023/0456', 'program': 'MBBS', 'gpa': 4.05, 'cgpa': 4.08, 'classification': 'First Class'},
        {'name': 'Amina Yusuf', 'matric': 'BMU/2023/0457', 'program': 'MBBS', 'gpa': 3.85, 'cgpa': 3.92, 'classification': 'Second Class Upper'},
        {'name': 'Chidi Okafor', 'matric': 'BMU/2023/0458', 'program': 'MBBS', 'gpa': 3.65, 'cgpa': 3.78, 'classification': 'Second Class Upper'},
        {'name': 'Fatima Bello', 'matric': 'BMU/2023/0459', 'program': 'MBBS', 'gpa': 3.45, 'cgpa': 3.65, 'classification': 'Second Class Lower'},
        {'name': 'Emeka Nwosu', 'matric': 'BMU/2023/0460', 'program': 'MBBS', 'gpa': 3.25, 'cgpa': 3.52, 'classification': 'Second Class Lower'},
        {'name': 'Zainab Ibrahim', 'matric': 'BMU/2023/0461', 'program': 'MBBS', 'gpa': 3.05, 'cgpa': 3.38, 'classification': 'Third Class'},
        {'name': 'Oluwaseun Adeyemi', 'matric': 'BMU/2023/0462', 'program': 'MBBS', 'gpa': 2.85, 'cgpa': 3.25, 'classification': 'Third Class'},
        {'name': 'Ngozi Eze', 'matric': 'BMU/2023/0463', 'program': 'MBBS', 'gpa': 2.65, 'cgpa': 3.12, 'classification': 'Pass'},
        {'name': 'Ibrahim Musa', 'matric': 'BMU/2023/0464', 'program': 'MBBS', 'gpa': 2.45, 'cgpa': 2.98, 'classification': 'Pass'},
        {'name': 'Blessing Okonkwo', 'matric': 'BMU/2023/0465', 'program': 'MBBS', 'gpa': 2.25, 'cgpa': 2.85, 'classification': 'Pass'},
    ],
    'summary': {
        'total_students': 10,
        'average_gpa': 3.15,
        'average_cgpa': 3.45,
        'first_class': 1,
        'second_class_upper': 2,
        'second_class_lower': 2,
        'third_class': 2,
        'pass': 3,
    },
    'generated_date': date.today(),
    'logo_data_uri': '',
}

# Mock data for Dean faculty results
DEAN_FACULTY_DATA = {
    'faculty': 'Faculty of Basic Clinical Sciences',
    'session': '2024/2025',
    'semester': 'Second',
    'departments': [
        {
            'name': 'Anatomical Pathology',
            'students': [
                {'name': 'Tunde Balogun', 'matric': 'BMU/2023/0456', 'program': 'MBBS', 'gpa': 4.05, 'cgpa': 4.08, 'classification': 'First Class'},
                {'name': 'Amina Yusuf', 'matric': 'BMU/2023/0457', 'program': 'MBBS', 'gpa': 3.85, 'cgpa': 3.92, 'classification': 'Second Class Upper'},
                {'name': 'Chidi Okafor', 'matric': 'BMU/2023/0458', 'program': 'MBBS', 'gpa': 3.65, 'cgpa': 3.78, 'classification': 'Second Class Upper'},
            ],
        },
        {
            'name': 'Physiology',
            'students': [
                {'name': 'Fatima Bello', 'matric': 'BMU/2023/0459', 'program': 'MBBS', 'gpa': 3.45, 'cgpa': 3.65, 'classification': 'Second Class Lower'},
                {'name': 'Emeka Nwosu', 'matric': 'BMU/2023/0460', 'program': 'MBBS', 'gpa': 3.25, 'cgpa': 3.52, 'classification': 'Second Class Lower'},
                {'name': 'Zainab Ibrahim', 'matric': 'BMU/2023/0461', 'program': 'MBBS', 'gpa': 3.05, 'cgpa': 3.38, 'classification': 'Third Class'},
            ],
        },
        {
            'name': 'Biochemistry',
            'students': [
                {'name': 'Oluwaseun Adeyemi', 'matric': 'BMU/2023/0462', 'program': 'MBBS', 'gpa': 2.85, 'cgpa': 3.25, 'classification': 'Third Class'},
                {'name': 'Ngozi Eze', 'matric': 'BMU/2023/0463', 'program': 'MBBS', 'gpa': 2.65, 'cgpa': 3.12, 'classification': 'Pass'},
                {'name': 'Ibrahim Musa', 'matric': 'BMU/2023/0464', 'program': 'MBBS', 'gpa': 2.45, 'cgpa': 2.98, 'classification': 'Pass'},
            ],
        },
        {
            'name': 'Pharmacology',
            'students': [
                {'name': 'Blessing Okonkwo', 'matric': 'BMU/2023/0465', 'program': 'MBBS', 'gpa': 2.25, 'cgpa': 2.85, 'classification': 'Pass'},
                {'name': 'Adebayo Johnson', 'matric': 'BMU/2023/0466', 'program': 'MBBS', 'gpa': 3.95, 'cgpa': 4.02, 'classification': 'First Class'},
                {'name': 'Chioma Nwankwo', 'matric': 'BMU/2023/0467', 'program': 'MBBS', 'gpa': 3.75, 'cgpa': 3.88, 'classification': 'Second Class Upper'},
            ],
        },
    ],
    'summary': {
        'total_students': 12,
        'total_departments': 4,
        'average_gpa': 3.25,
        'average_cgpa': 3.55,
        'first_class': 2,
        'second_class_upper': 3,
        'second_class_lower': 2,
        'third_class': 2,
        'pass': 3,
    },
    'generated_date': date.today(),
    'logo_data_uri': '',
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


# Generate Student Transcript PDF
def generate_student_transcript():
    html = render_to_string('portals/transcript.html', STUDENT_TRANSCRIPT_DATA)
    return generate_pdf(html, 'student_transcript_sample.pdf')


# Generate HOD Department Results PDF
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
  .header h1 {{ font-size: 14pt; color: #1E1E1E; margin: 5px 0 2px; text-transform: uppercase; }}
  .header h2 {{ font-size: 11pt; color: #A51C30; margin: 2px 0; font-weight: normal; }}
  .header p {{ font-size: 8pt; color: #666; margin: 2px 0; }}
  .title {{ text-align: center; font-size: 12pt; font-weight: bold; color: #1E1E1E; margin: 10px 0; text-transform: uppercase; letter-spacing: 1px; }}
  .info {{ margin-bottom: 10px; font-size: 9pt; }}
  .info span {{ margin-right: 20px; }}
  table.results {{ width: 100%; border-collapse: collapse; margin: 8px 0; font-size: 8pt; }}
  table.results th {{ background: #1E1E1E; color: white; padding: 5px 3px; text-align: center; font-size: 7pt; text-transform: uppercase; }}
  table.results td {{ padding: 4px 3px; border-bottom: 1px solid #ddd; text-align: center; }}
  table.results td.left {{ text-align: left; }}
  table.results tr:nth-child(even) {{ background: #f9f9f9; }}
  .summary {{ margin-top: 15px; border-top: 2px solid #1E1E1E; padding-top: 8px; }}
  .summary table {{ width: 100%; }}
  .summary td {{ padding: 3px 8px; font-size: 9pt; }}
  .summary .value {{ font-weight: bold; text-align: right; }}
  .classification {{ font-weight: bold; }}
  .first_class {{ color: #16a34a; }}
  .second_class_upper {{ color: #2563eb; }}
  .second_class_lower {{ color: #4f46e5; }}
  .third_class {{ color: #ca8a04; }}
  .pass {{ color: #ea580c; }}
  .footer {{ position: fixed; bottom: 0; width: 100%; text-align: center; font-size: 7pt; color: #999; border-top: 1px solid #ccc; padding-top: 4px; }}
</style>
</head>
<body>

<div class="header">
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
    <th width="5%">S/N</th>
    <th width="20%">Student Name</th>
    <th width="15%">Matric Number</th>
    <th width="15%">Program</th>
    <th width="10%">GPA</th>
    <th width="10%">CGPA</th>
    <th width="25%">Classification</th>
  </tr>
  {''.join([f'''
  <tr>
    <td>{i+1}</td>
    <td class="left">{s['name']}</td>
    <td>{s['matric']}</td>
    <td>{s['program']}</td>
    <td>{s['gpa']:.2f}</td>
    <td>{s['cgpa']:.2f}</td>
    <td class="classification {s['classification'].lower().replace(' ', '_')}">{s['classification']}</td>
  </tr>''' for i, s in enumerate(HOD_DEPARTMENT_DATA['students'])])}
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

<div class="footer">
  Bayelsa Medical University, Yenagoa | www.bmu.edu.ng | Department Results generated on {HOD_DEPARTMENT_DATA['generated_date'].strftime('%Y-%m-%d')}
</div>

</body>
</html>
'''
    return generate_pdf(html, 'hod_department_results_sample.pdf')


# Generate Dean Faculty Results PDF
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
  .header h1 {{ font-size: 14pt; color: #1E1E1E; margin: 5px 0 2px; text-transform: uppercase; }}
  .header h2 {{ font-size: 11pt; color: #A51C30; margin: 2px 0; font-weight: normal; }}
  .header p {{ font-size: 8pt; color: #666; margin: 2px 0; }}
  .title {{ text-align: center; font-size: 12pt; font-weight: bold; color: #1E1E1E; margin: 10px 0; text-transform: uppercase; letter-spacing: 1px; }}
  .info {{ margin-bottom: 10px; font-size: 9pt; }}
  .info span {{ margin-right: 20px; }}
  .department-section {{ margin-bottom: 15px; }}
  .department-header {{ background: #f0f0f0; padding: 6px 8px; margin-top: 10px; font-weight: bold; font-size: 10pt; border-left: 3px solid #A51C30; }}
  table.results {{ width: 100%; border-collapse: collapse; margin: 5px 0; font-size: 8pt; }}
  table.results th {{ background: #1E1E1E; color: white; padding: 5px 3px; text-align: center; font-size: 7pt; text-transform: uppercase; }}
  table.results td {{ padding: 4px 3px; border-bottom: 1px solid #ddd; text-align: center; }}
  table.results td.left {{ text-align: left; }}
  table.results tr:nth-child(even) {{ background: #f9f9f9; }}
  .summary {{ margin-top: 15px; border-top: 2px solid #1E1E1E; padding-top: 8px; }}
  .summary table {{ width: 100%; }}
  .summary td {{ padding: 3px 8px; font-size: 9pt; }}
  .summary .value {{ font-weight: bold; text-align: right; }}
  .classification {{ font-weight: bold; }}
  .first_class {{ color: #16a34a; }}
  .second_class_upper {{ color: #2563eb; }}
  .second_class_lower {{ color: #4f46e5; }}
  .third_class {{ color: #ca8a04; }}
  .pass {{ color: #ea580c; }}
  .footer {{ position: fixed; bottom: 0; width: 100%; text-align: center; font-size: 7pt; color: #999; border-top: 1px solid #ccc; padding-top: 4px; }}
</style>
</head>
<body>

<div class="header">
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
  <table class="results">
    <tr>
      <th width="5%">S/N</th>
      <th width="20%">Student Name</th>
      <th width="15%">Matric Number</th>
      <th width="15%">Program</th>
      <th width="10%">GPA</th>
      <th width="10%">CGPA</th>
      <th width="25%">Classification</th>
    </tr>
    {''.join([f'''
    <tr>
      <td>{i+1}</td>
      <td class="left">{s['name']}</td>
      <td>{s['matric']}</td>
      <td>{s['program']}</td>
      <td>{s['gpa']:.2f}</td>
      <td>{s['cgpa']:.2f}</td>
      <td class="classification {s['classification'].lower().replace(' ', '_')}">{s['classification']}</td>
    </tr>''' for i, s in enumerate(dept['students'])])}
  </table>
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
    print("Generating sample PDFs...")
    print(f"Output directory: {OUTPUT_DIR}")
    print()
    
    # Generate all PDFs
    generate_student_transcript()
    generate_hod_department_results()
    generate_dean_faculty_results()
    
    print()
    print("All PDFs generated successfully!")
    print(f"Files saved to: {OUTPUT_DIR}")
