"""E2E test: full department transfer workflow."""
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
from academics.models import Department, Program, Course, DepartmentTransfer, CreditAward, ProgramCurriculumYear, ProgramCurriculumCourse
from portals.models import StudentCourse, StudentResult
from portals.services import TransferService

PASS, FAIL = [], []


def check(name, cond, extra=''):
    (PASS if cond else FAIL).append(name)
    print(f"{'PASS' if cond else 'FAIL'}  {name} {extra}")


def auth(user):
    return Client(HTTP_HOST='127.0.0.1',
                  HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(user)}')


# ── Setup: pick two departments with programs, a student, HODs, deans ──
dept_a = Department.objects.filter(programs__isnull=False).distinct().first()
dept_b = Department.objects.filter(programs__isnull=False).exclude(id=dept_a.id).distinct().first()
prog_a = dept_a.programs.first()
prog_b = dept_b.programs.first()
student = User.objects.filter(role='student', program__isnull=False).first()
print(f"A={dept_a.name} B={dept_b.name} student={student.username if student else None}")

if not student:
    print("SKIP: no student in dept A program")
    raise SystemExit

# Ensure the student is in dept A with prog A
student.department = dept_a
student.program = prog_a
student.save(update_fields=['department', 'program'])

# Ensure target program has curriculum
if not prog_b.curriculum_years.exists():
    yr = ProgramCurriculumYear.objects.create(program=prog_b, year_label='Year 1', year_number=1)
    course_b = Course.objects.filter(department=dept_b).first()
    if course_b:
        ProgramCurriculumCourse.objects.create(curriculum_year=yr, course=course_b, name=course_b.title)

# Clean up any stale transfers for this student from prior runs
DepartmentTransfer.objects.filter(student=student).delete()
CreditAward.objects.filter(student=student).delete()

# Restore student to dept A (in case a prior run approved a transfer)
student.department = dept_a
student.program = prog_a
student.save(update_fields=['department', 'program'])

# Give the student a passed course in dept A
course_a = Course.objects.filter(department=dept_a).first()
sc, _ = StudentCourse.objects.update_or_create(
    student=student, course=course_a, session='2025/2026', semester='First',
    defaults={'total_score': Decimal('70'), 'grade': 'B', 'grade_point': Decimal('3.0'),
              'result_status': 'published', 'is_published': True},
)

# Create a published StudentResult so the transfer window is open
StudentResult.objects.update_or_create(
    student=student, session='2025/2026', semester='First',
    defaults={'level': 100, 'courses_taken': 1, 'total_units': 3,
              'gpa': Decimal('3.00'), 'cgpa': Decimal('3.00'),
              'academic_status': 'good', 'is_published': True},
)

# Set department-level transfer CGPA for testing
dept_b.transfer_min_cgpa = Decimal('2.50')
dept_b.save(update_fields=['transfer_min_cgpa'])

# Target curriculum course for mapping
target_cc = prog_b.curriculum_years.first().courses.first()

# ── 1. Student initiates their own transfer ──
admin = User.objects.filter(role='admin').first() or User.objects.filter(role='staff').first()
c = auth(student)
r = c.post('/api/auth/transfers', data={
    'to_department_id': dept_b.id, 'to_program_id': prog_b.id,
    'reason': 'Academic transfer test', 'level_entered': 200,
    'effective_session': '2025/2026', 'effective_semester': 'first',
}, content_type='application/json')
check('student initiates transfer', r.status_code == 200, f"status={r.status_code} {r.content[:200]}")
tid = r.json().get('id') if r.status_code == 200 else None
check('status pending_source_hod', r.json().get('status') == 'pending_source_hod')

# ── 1b. Suggestions endpoint ──
r = c.get('/api/auth/transfers/suggestions')
check('suggestions endpoint', r.status_code == 200 and 'suggestions' in r.json(),
      f"status={r.status_code}")
check('suggestions include window status', 'transfer_window_open' in r.json(),
      f"window_open={r.json().get('transfer_window_open')}")

# ── 1c. Window status endpoint ──
r = c.get('/api/auth/transfers/window-status')
check('window status endpoint', r.status_code == 200 and 'transfer_window_open' in r.json(),
      f"status={r.status_code} open={r.json().get('transfer_window_open')}")

# ── 2. Source HOD approves ──
hod_a = TransferService.hod_for_department(dept_a) or admin
c = auth(hod_a)
r = c.post(f'/api/auth/transfers/{tid}/source-hod-decision',
           data={'approve': True}, content_type='application/json')
check('source hod approve', r.status_code == 200 and r.json().get('status') == 'pending_source_dean',
      f"status={r.status_code} {r.content[:200]}")

# ── 3. Source dean approves ──
dean_a = TransferService.dean_for_department(dept_a) or admin
c = auth(dean_a)
r = c.post(f'/api/auth/transfers/{tid}/source-dean-decision',
           data={'approve': True}, content_type='application/json')
check('source dean approve', r.status_code == 200 and r.json().get('status') == 'pending_target_hod',
      f"status={r.status_code} {r.content[:200]}")

# ── 4. Target HOD reviews with mapping ──
hod_b = TransferService.hod_for_department(dept_b) or admin
c = auth(hod_b)
r = c.post(f'/api/auth/transfers/{tid}/target-review', data={
    'mappings': [{'source_course_id': course_a.id, 'target_curriculum_course_id': target_cc.id}],
    'notes': 'Equivalent course',
}, content_type='application/json')
check('target hod review', r.status_code == 200 and r.json().get('status') == 'pending_target_dean',
      f"status={r.status_code} {r.content[:200]}")

# ── 5. Target dean approves ──
dean_b = TransferService.dean_for_department(dept_b) or admin
c = auth(dean_b)
r = c.post(f'/api/auth/transfers/{tid}/target-dean-decision',
           data={'approve': True}, content_type='application/json')
check('target dean approve', r.status_code == 200 and r.json().get('status') == 'approved',
      f"status={r.status_code} {r.content[:200]}")

# ── 6. Verify side effects ──
student.refresh_from_db()
check('student moved to dept B', student.department_id == dept_b.id)
check('student moved to prog B', student.program_id == prog_b.id)
check('credit award created', CreditAward.objects.filter(student=student, transfer_id=tid).exists())

# ── 7. Student sees own transfer ──
c = auth(student)
r = c.get('/api/auth/transfers')
check('student lists own transfers', r.status_code == 200 and any(t['id'] == tid for t in r.json()))

# ── 8. Credit award blocks re-registration of satisfied course ──
if target_cc and target_cc.course_id:
    r = c.post('/api/auth/student/registration/add-course',
               data={'course_id': target_cc.course_id}, content_type='application/json')
    check('credit-awarded course blocked', r.status_code == 200 and 'error' in r.json(),
          f"resp={r.content[:150]}")

# ── 9. Second transfer while approved doesn't 500 ──
c = auth(admin)
r = c.post('/api/auth/transfers', data={
    'student_id': student.id, 'to_department_id': dept_a.id, 'to_program_id': prog_a.id,
    'level_entered': 200,
}, content_type='application/json')
check('second transfer no 500', r.status_code in (200, 400), f"status={r.status_code}")

print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
if FAIL:
    print("FAILED:", FAIL)
