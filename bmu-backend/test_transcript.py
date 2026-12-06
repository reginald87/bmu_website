"""E2E test: transcript system with HOD/Dean access."""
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


# ── Setup: find a student with results ──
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

# ── Test 1: Student transcript data ──
print("\n=== Test 1: Student Transcript Data ===")
c = auth(student)
r = c.get('/api/auth/student/transcript/data')
check('Student transcript data', r.status_code == 200)
if r.status_code == 200:
    data = r.json()
    check('Transcript has student', 'student' in data)
    check('Transcript has semesters', 'semesters' in data)
    check('Transcript has cgpa', 'cgpa' in data)
    if data.get('semesters'):
        sem = data['semesters'][0]
        check('Semester has courses', 'courses' in sem)
        check('Semester has gpa', 'gpa' in sem)
        check('Semester has cgpa', 'cgpa' in sem)
        if sem.get('courses'):
            course = sem['courses'][0]
            check('Course has code', 'course_code' in course)
            check('Course has title', 'course_title' in course)
            check('Course has grade', 'grade' in course)

# ── Test 2: HOD students results ──
print("\n=== Test 2: HOD Students Results ===")
hod = User.objects.filter(role='hod').first() or User.objects.filter(role='faculty').first() or User.objects.filter(role='staff').first() or User.objects.filter(role='admin').first()
if hod:
    c = auth(hod)
    r = c.get('/api/auth/hod/students/results')
    check('HOD students results', r.status_code == 200)
    if r.status_code == 200:
        data = r.json()
        check('HOD results is list', isinstance(data, list))
        if data:
            result = data[0]
            check('Result has student_name', 'student_name' in result)
            check('Result has matric_number', 'matric_number' in result)
            check('Result has gpa', 'gpa' in result)
            check('Result has cgpa', 'cgpa' in result)
            check('Result has degree_classification', 'degree_classification' in result)

# ── Test 3: Dean students results ──
print("\n=== Test 3: Dean Students Results ===")
dean = User.objects.filter(role='dean').first() or User.objects.filter(role='faculty').first() or User.objects.filter(role='staff').first() or User.objects.filter(role='admin').first()
if dean:
    c = auth(dean)
    r = c.get('/api/auth/dean/students/results')
    check('Dean students results', r.status_code == 200)
    if r.status_code == 200:
        data = r.json()
        check('Dean results is list', isinstance(data, list))
        if data:
            result = data[0]
            check('Result has student_name', 'student_name' in result)
            check('Result has department', 'department' in result)
            check('Result has gpa', 'gpa' in result)
            check('Result has cgpa', 'cgpa' in result)

# ── Test 4: HOD student transcript ──
print("\n=== Test 4: HOD Student Transcript ===")
# Use admin for transcript tests since admin can view all students
admin_user = User.objects.filter(role='admin').first() or User.objects.filter(role='staff').first()
if admin_user:
    c = auth(admin_user)
    r = c.get(f'/api/auth/hod/student/transcript/{student.id}')
    check('HOD student transcript', r.status_code == 200)
    if r.status_code == 200:
        data = r.json()
        check('Transcript has student', 'student' in data)
        check('Transcript has semesters', 'semesters' in data)
        check('Transcript has cgpa', 'cgpa' in data)
        if data.get('semesters'):
            sem = data['semesters'][0]
            check('Semester has courses', 'courses' in sem)
            check('Semester has gpa', 'gpa' in sem)

# ── Test 5: Dean student transcript ──
print("\n=== Test 5: Dean Student Transcript ===")
if admin_user:
    c = auth(admin_user)
    r = c.get(f'/api/auth/dean/student/transcript/{student.id}')
    check('Dean student transcript', r.status_code == 200)
    if r.status_code == 200:
        data = r.json()
        check('Transcript has student', 'student' in data)
        check('Transcript has semesters', 'semesters' in data)
        check('Transcript has cgpa', 'cgpa' in data)

# ── Test 6: Student transcript PDF ──
print("\n=== Test 6: Student Transcript PDF ===")
c = auth(student)
r = c.get('/api/auth/student/transcript')
check('Student transcript PDF', r.status_code == 200)
if r.status_code == 200:
    check('PDF content type', 'application/pdf' in r.get('Content-Type', ''))
    check('PDF has content', len(r.content) > 1000)

print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
if FAIL:
    print("FAILED:", FAIL)
