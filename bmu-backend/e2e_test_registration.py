"""End-to-end smoke test: registration init → add course → submit → grades."""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bmu_backend.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import AccessToken

User = get_user_model()
client = Client(HTTP_HOST='127.0.0.1')

PASS, FAIL = [], []


def check(name, cond, extra=''):
    (PASS if cond else FAIL).append(name)
    print(f"{'PASS' if cond else 'FAIL'}  {name} {extra}")


def auth(user):
    return Client(HTTP_HOST='127.0.0.1',
                  HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(user)}')


student = User.objects.get(username='student1')
print(f"Student: {student.get_full_name()} | program={student.program} | level profile={student.student_profile.current_level}")

# ── 1. Registration init ──────────────────────────────────────
c = auth(student)
r = c.post('/api/auth/student/registration/init')
print(f"init status: {r.status_code}")
if r.status_code != 200:
    print(r.content[:500])
    raise SystemExit(1)
reg = r.json()
print(f"  registration id={reg.get('id')} status={reg.get('status')} level={reg.get('level')} sem={reg.get('semester')} year={reg.get('academic_year')}")
print(f"  framework={reg.get('curriculum_framework')} min={reg.get('min_credit_units')} max={reg.get('max_credit_units')}")
courses = reg.get('courses', [])
print(f"  auto-loaded courses: {len(courses)}")
gst = [x for x in courses if x.get('is_gst')]
print(f"  GST courses loaded: {len(gst)} ({sum(x.get('credit_units',0) for x in gst)} CU)")
total_cu = sum(x.get('credit_units', 0) for x in courses)
print(f"  total credit units: {total_cu}")
for x in courses[:12]:
    print(f"    - {x.get('course_code','?')} {x.get('course_title','?')[:40]} | {x.get('credit_units')}CU | gst={x.get('is_gst')} | compulsory={x.get('is_compulsory')}")

check('registration created', reg.get('id') is not None)
check('compulsory courses auto-loaded', len([x for x in courses if x.get('is_compulsory')]) > 0)
check('GST courses auto-loaded (CCMAS)', len(gst) > 0)
check('credit units > 0', total_cu > 0)

# ── 2. Available courses ──────────────────────────────────────
r = c.get('/api/auth/student/registration/available-courses')
avail = r.json() if r.status_code == 200 else []
print(f"\navailable courses: {len(avail)}")
for a in avail[:8]:
    print(f"    - {a.get('code')} {a.get('title','')[:40]} | {a.get('credit_units')}CU | gst={a.get('is_gst')} | prereq_ok={a.get('prerequisites_met', a.get('can_register'))}")
check('available courses endpoint', r.status_code == 200)

# ── 3. Try adding an available course ─────────────────────────
addable = [a for a in avail if a.get('id') and a.get('can_add', True)]
if addable:
    target = addable[0]
    r = c.post('/api/auth/student/registration/add-course', {'course_id': target['id']}, content_type='application/json')
    print(f"\nadd-course {target.get('code')}: {r.status_code} {r.content[:200]}")
    check('add course', r.status_code == 200)
else:
    print("\n(no addable courses — all blocked or none available)")

# ── 4. Submit registration ────────────────────────────────────
r = c.post('/api/auth/student/registration/submit')
print(f"\nsubmit: {r.status_code} {r.content[:300]}")
check('submit registration', r.status_code == 200, r.content[:200].decode() if r.status_code != 200 else '')

# ── 5. List registrations ─────────────────────────────────────
r = c.get('/api/auth/student/registrations')
regs = r.json() if r.status_code == 200 else []
print(f"\nregistrations: {len(regs)}")
for rg in regs:
    print(f"    - id={rg.get('id')} status={rg.get('status')} courses={len(rg.get('courses',[]))}")

# ── 6. HOD sees scoped courses ────────────────────────────────
hod = User.objects.filter(role='hod').first()
if hod:
    hc = auth(hod)
    r = hc.get('/api/auth/admin/courses')
    courses_list = r.json() if r.status_code == 200 else []
    depts = set(c.get('department_id') for c in courses_list)
    print(f"\nHOD courses visible: {len(courses_list)} across depts {depts}")
    check('HOD scoped courses', r.status_code == 200 and len(courses_list) > 0)

# ── 7. Dean sees scoped programs ──────────────────────────────
dean = User.objects.filter(role='dean').first()
if dean:
    dc = auth(dean)
    r = dc.get('/api/auth/admin/programs')
    progs = r.json() if r.status_code == 200 else []
    print(f"Dean programs visible: {len(progs)}")
    check('Dean scoped programs', r.status_code == 200 and len(progs) > 0)

print(f"\n{'='*50}\n{len(PASS)} passed, {len(FAIL)} failed")
if FAIL:
    print("FAILED:", FAIL)
