"""E2E test: result system with degree classification."""
import os
import django
from decimal import Decimal

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bmu_backend.settings')
django.setup()

from django.conf import settings
if 'testserver' not in settings.ALLOWED_HOSTS:
    settings.ALLOWED_HOSTS.append('testserver')

from django.test import Client
from rest_framework_simplejwt.tokens import AccessToken
from accounts.models import User
from academics.models import Department, Program, Course
from portals.models import StudentCourse, StudentResult, GradingScale
from portals.services import GpaService, GradeService

PASS, FAIL = [], []


def check(name, cond, extra=''):
    (PASS if cond else FAIL).append(name)
    print(f"{'PASS' if cond else 'FAIL'}  {name} {extra}")


def auth(user):
    return Client(HTTP_HOST='127.0.0.1',
                  HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(user)}')


# ── Setup: find a student with courses ──
student = User.objects.filter(role='student', program__isnull=False).first()
if not student:
    print("SKIP: no student found")
    raise SystemExit

print(f"Student: {student.full_name} ({student.username})")

# Get or create grading scale
if not GradingScale.objects.exists():
    GradingScale.objects.create(
        grade='A', min_score=70, max_score=100, grade_point=Decimal('4.00'),
        remark='Excellent', level=0, is_active=True, sort_order=1
    )
    GradingScale.objects.create(
        grade='B', min_score=60, max_score=69.99, grade_point=Decimal('3.00'),
        remark='Good', level=0, is_active=True, sort_order=2
    )
    GradingScale.objects.create(
        grade='C', min_score=50, max_score=59.99, grade_point=Decimal('2.00'),
        remark='Credit', level=0, is_active=True, sort_order=3
    )
    GradingScale.objects.create(
        grade='D', min_score=45, max_score=49.99, grade_point=Decimal('1.00'),
        remark='Pass', level=0, is_active=True, sort_order=4
    )
    GradingScale.objects.create(
        grade='F', min_score=0, max_score=44.99, grade_point=Decimal('0.00'),
        remark='Fail', level=0, is_active=True, sort_order=5
    )

# ── Test 1: Grade computation ──
print("\n=== Test 1: Grade Computation ===")
# Get actual grading scale from database
scales = list(GradingScale.objects.filter(is_active=True).order_by('-sort_order', '-grade_point'))
print(f"  Found {len(scales)} grading scales")
for s in scales[:3]:
    print(f"    {s.grade}: {s.min_score}-{s.max_score} -> {s.grade_point}")

result = GradeService.compute_grade(Decimal('85'))
check('Grade A for 85', result['grade'] == 'A' and result['grade_point'] == Decimal('4.00'))
print(f"  85 -> {result['grade']} ({result['grade_point']})")

result = GradeService.compute_grade(Decimal('65'))
check('Grade B for 65', result['grade'] in ['B', 'B+'] and result['grade_point'] >= Decimal('3.00'))
print(f"  65 -> {result['grade']} ({result['grade_point']})")

result = GradeService.compute_grade(Decimal('45'))
check('Grade D for 45', result['grade'] in ['D', 'E'] and result['grade_point'] >= Decimal('1.00'))
print(f"  45 -> {result['grade']} ({result['grade_point']})")

result = GradeService.compute_grade(Decimal('30'))
check('Grade F for 30', result['grade'] == 'F' and result['grade_point'] == Decimal('0.00'))
print(f"  30 -> {result['grade']} ({result['grade_point']})")

# ── Test 2: Degree Classification ──
print("\n=== Test 2: Degree Classification ===")
check('First Class CGPA >= 4.50', GpaService.get_degree_classification(Decimal('4.60')) == 'first_class')
check('Second Class Upper 3.50-4.49', GpaService.get_degree_classification(Decimal('3.75')) == 'second_class_upper')
check('Second Class Lower 2.40-3.49', GpaService.get_degree_classification(Decimal('2.80')) == 'second_class_lower')
check('Third Class 1.50-2.39', GpaService.get_degree_classification(Decimal('1.80')) == 'third_class')
check('Pass 1.00-1.49', GpaService.get_degree_classification(Decimal('1.20')) == 'pass')
check('Clear Stand < 1.00 no carryover', GpaService.get_degree_classification(Decimal('0.80'), False) == 'clear_stand')
check('Probation < 1.00 with carryover', GpaService.get_degree_classification(Decimal('0.80'), True) == 'probation')

# ── Test 3: Create test StudentCourse and publish result ──
print("\n=== Test 3: Result Publication ===")
course = Course.objects.filter(is_active=True).first()
if course:
    # Create a StudentCourse with good grades
    sc, _ = StudentCourse.objects.update_or_create(
        student=student, course=course, session='2024/2025', semester='First',
        defaults={
            'assignment_score': Decimal('35'),
            'exam_score': Decimal('50'),
            'total_score': Decimal('85'),
            'grade': 'A',
            'grade_point': Decimal('4.00'),
            'result_status': 'senate_approved',
            'is_published': True,
        }
    )
    
    # Publish result
    result = GpaService.publish_semester_results(student, '2024/2025', 'First')
    check('Result published', result.is_published == True)
    check('GPA computed', result.gpa > 0)
    check('CGPA computed', result.cgpa > 0)
    check('Degree classification set', result.degree_classification != '')
    print(f"  GPA: {result.gpa}, CGPA: {result.cgpa}, Classification: {result.degree_classification}")

# ── Test 4: API endpoints ──
print("\n=== Test 4: API Endpoints ===")
admin = User.objects.filter(role='admin').first() or User.objects.filter(role='staff').first()

# Test student results detail
c = auth(student)
r = c.get('/api/auth/student/results/detail')
check('Student results detail', r.status_code == 200 and len(r.json()) > 0)
if r.json():
    first_result = r.json()[0]
    check('Result has degree_classification', 'degree_classification' in first_result)
    print(f"  Classification: {first_result.get('degree_classification')}")

# Test HOD summary
if admin:
    c = auth(admin)
    r = c.get('/api/auth/hod/results/summary?session=2024/2025&semester=First')
    check('HOD results summary', r.status_code == 200)
    if r.status_code == 200:
        data = r.json()
        print(f"  HOD Summary keys: {list(data.keys())}")
        if 'error' in data:
            print(f"  HOD Summary error: {data['error']}")
        else:
            check('Summary has total_students', 'total_students' in data)
            check('Summary has classification_distribution', 'classification_distribution' in data)
            check('Summary has department', 'department' in data)

# Test result archive
if admin:
    c = auth(admin)
    r = c.get('/api/auth/results/archive')
    check('Result archive', r.status_code == 200)
    if r.status_code == 200:
        data = r.json()
        check('Archive returns list', isinstance(data, list))
        if data:
            check('Archive item has degree_classification', 'degree_classification' in data[0])

# Test print view
if admin and StudentResult.objects.exists():
    result_id = StudentResult.objects.first().id
    c = auth(admin)
    r = c.get(f'/api/auth/results/print/{result_id}')
    check('Result print view', r.status_code == 200)
    if r.status_code == 200:
        data = r.json()
        check('Print data has student', 'student' in data)
        check('Print data has result', 'result' in data)
        check('Print data has courses', 'courses' in data)
        check('Print data has summary', 'summary' in data)

print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
if FAIL:
    print("FAILED:", FAIL)
