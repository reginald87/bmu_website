"""Smoke test for academic management endpoints."""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bmu_backend.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import AccessToken
from academics.models import Department, FacultyUnit, Program, Course

User = get_user_model()
client = Client(HTTP_HOST='127.0.0.1')

PASS = []
FAIL = []


def check(name, cond, extra=''):
    (PASS if cond else FAIL).append(name)
    print(f"{'PASS' if cond else 'FAIL'}  {name} {extra}")


def auth_client(user):
    token = str(AccessToken.for_user(user))
    return Client(HTTP_HOST='127.0.0.1', HTTP_AUTHORIZATION=f'Bearer {token}')


def auth_client_jwt(user):
    token = str(AccessToken.for_user(user))
    return Client(HTTP_HOST='127.0.0.1', HTTP_AUTHORIZATION=f'JWT {token}')


# ── Setup test users ──────────────────────────────────────────
suffix = 'smoketest'
admin, _ = User.objects.get_or_create(
    username=f'admin_{suffix}', defaults={'email': f'admin_{suffix}@test.com', 'role': 'admin', 'is_staff': True}
)
admin.role = 'admin'
admin.is_staff = True
admin.set_password('testpass123')
admin.save()

hod, _ = User.objects.get_or_create(
    username=f'hod_{suffix}', defaults={'email': f'hod_{suffix}@test.com', 'role': 'hod'}
)
hod.role = 'hod'
hod.set_password('testpass123')
hod.save()

dean, _ = User.objects.get_or_create(
    username=f'dean_{suffix}', defaults={'email': f'dean_{suffix}@test.com', 'role': 'dean'}
)
dean.role = 'dean'
dean.set_password('testpass123')
dean.save()

student, _ = User.objects.get_or_create(
    username=f'student_{suffix}', defaults={'email': f'student_{suffix}@test.com', 'role': 'student'}
)
student.role = 'student'
student.set_password('testpass123')
student.save()

# Pick a department + program for scoping tests
dept = Department.objects.first()
program = Program.objects.first()
print(f"Using dept={dept} program={program}")

# Link hod to dept, dean to faculty
if dept:
    dept.hod = hod
    dept.save()
    hod.department = dept
    hod.save()
if program and program.department:
    fac = program.department.faculty
    if fac:
        fac.dean = dean
        fac.save()

# ── Try both auth header styles ───────────────────────────────
c = auth_client(admin)
r = c.get('/api/auth/admin/courses')
if r.status_code == 401:
    c = auth_client_jwt(admin)
    r = c.get('/api/auth/admin/courses')
print(f"Auth probe status: {r.status_code}")
check('admin auth works', r.status_code == 200, f'got {r.status_code}: {r.content[:200]}')

# ── Courses CRUD ──────────────────────────────────────────────
r = c.get('/api/auth/admin/courses')
check('GET /admin/courses', r.status_code == 200)
existing = r.json() if r.status_code == 200 else []
print(f"  courses returned: {len(existing)}")

# Create a GST test course
payload = {
    'code': 'GST990', 'title': 'Smoke Test GST Course', 'credit_units': 2,
    'level': 100, 'semester': 'first', 'course_type': 'general',
    'is_gst': True, 'department_id': dept.id if dept else 1,
}
r = c.post('/api/auth/admin/courses', payload, content_type='application/json')
check('POST /admin/courses', r.status_code == 200, f'got {r.status_code}: {r.content[:300]}')
new_course = r.json() if r.status_code == 200 else {}
course_id = new_course.get('id')
check('course is_gst flag', new_course.get('is_gst') is True)

# Duplicate code should fail gracefully
r = c.post('/api/auth/admin/courses', payload, content_type='application/json')
check('duplicate code rejected', r.status_code == 200 and 'error' in r.json(), f'got {r.content[:200]}')

# Update course
if course_id:
    r = c.put(f'/api/auth/admin/courses/{course_id}', {'title': 'Smoke Test GST Course v2', 'is_gst': True}, content_type='application/json')
    check('PUT /admin/courses/{id}', r.status_code == 200 and r.json().get('title') == 'Smoke Test GST Course v2', f'got {r.status_code}')

# ── Programs ──────────────────────────────────────────────────
r = c.get('/api/auth/admin/programs')
check('GET /admin/programs', r.status_code == 200)
programs = r.json() if r.status_code == 200 else []
print(f"  programs returned: {len(programs)}")

if program:
    r = c.put(f'/api/auth/admin/programs/{program.id}', {'curriculum_framework': 'ccmas', 'min_credit_units': 15, 'max_credit_units': 24}, content_type='application/json')
    check('PUT /admin/programs/{id}', r.status_code == 200, f'got {r.status_code}: {r.content[:200]}')
    pdata = r.json() if r.status_code == 200 else {}
    check('framework saved', pdata.get('curriculum_framework') == 'ccmas')
    check('credit limits saved', pdata.get('min_credit_units') == 15 and pdata.get('max_credit_units') == 24)

# ── Curriculum ────────────────────────────────────────────────
if program:
    r = c.get(f'/api/auth/admin/programs/{program.id}/curriculum')
    check('GET curriculum', r.status_code == 200)

    r = c.post(f'/api/auth/admin/programs/{program.id}/curriculum/years',
               {'year_label': 'Year 1 (Smoke)', 'year_number': 1, 'description': 'test'},
               content_type='application/json')
    check('POST curriculum year', r.status_code == 200, f'got {r.status_code}: {r.content[:200]}')
    year = r.json() if r.status_code == 200 else {}
    year_id = year.get('id')

    if year_id and course_id:
        r = c.post(f'/api/auth/admin/curriculum-years/{year_id}/courses',
                   {'name': 'Smoke Test Course', 'course_id': course_id, 'is_core': True},
                   content_type='application/json')
        check('POST curriculum course', r.status_code == 200, f'got {r.status_code}: {r.content[:200]}')
        cc = r.json() if r.status_code == 200 else {}
        cc_id = cc.get('id')

        if cc_id:
            r = c.put(f'/api/auth/admin/curriculum-courses/{cc_id}', {'is_core': False}, content_type='application/json')
            check('PUT curriculum course (is_core toggle)', r.status_code == 200 and r.json().get('is_core') is False)

        r = c.get(f'/api/auth/admin/curriculum-check/{program.id}')
        check('GET curriculum-check', r.status_code == 200)
        if r.status_code == 200:
            chk = r.json()
            print(f"  split: core={chk.get('core_pct')}% elective={chk.get('elective_pct')}% warnings={chk.get('warnings')}")

    # Cleanup curriculum year
    if year_id:
        r = c.delete(f'/api/auth/admin/curriculum-years/{year_id}')
        check('DELETE curriculum year', r.status_code == 200)

# ── Role scoping ──────────────────────────────────────────────
hc = auth_client(hod) if r.status_code != 401 else auth_client_jwt(hod)
r = hc.get('/api/auth/admin/courses')
check('HOD can list courses', r.status_code == 200)
if r.status_code == 200:
    hod_courses = r.json()
    if dept:
        out_of_scope = [x for x in hod_courses if x.get('department_id') not in (dept.id, None)]
        check('HOD scoped to own dept', len(out_of_scope) == 0, f'{len(hod_courses)} courses, {len(out_of_scope)} out of scope')

# Student should be denied
sc = auth_client(student)
r = sc.get('/api/auth/admin/courses')
check('student denied admin courses', r.status_code == 200 and r.json() == [], f'got {r.status_code}: {r.content[:200]}')

# ── Cleanup test course ───────────────────────────────────────
if course_id:
    r = c.delete(f'/api/auth/admin/courses/{course_id}')
    check('DELETE /admin/courses/{id}', r.status_code == 200)

print(f"\n{'='*50}\n{len(PASS)} passed, {len(FAIL)} failed")
if FAIL:
    print("FAILED:", FAIL)
