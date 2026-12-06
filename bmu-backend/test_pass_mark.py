"""Verify department pass marks drive pass/fail, GPA, and carryover."""
import os
import django
from decimal import Decimal

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bmu_backend.settings')
django.setup()

from academics.models import Department, Course
from portals.models import StudentCourse
from portals.services import GpaService
from accounts.models import User

PASS, FAIL = [], []


def check(name, cond, extra=''):
    (PASS if cond else FAIL).append(name)
    print(f"{'PASS' if cond else 'FAIL'}  {name} {extra}")


# Pick a department and a course in it
dept = Department.objects.exclude(pass_mark__isnull=True).first()
course = Course.objects.filter(department=dept).first()
student = User.objects.filter(role='student').first()
print(f"dept={dept.name} pass_mark={dept.pass_mark} | course={course.code} dept={course.department.name if course.department else None} | student={student.username}")

# Set dept pass mark to 50 for the test
dept.pass_mark = Decimal('50.00')
dept.save(update_fields=['pass_mark'])
course.refresh_from_db()  # clear cached department

# Fake a StudentCourse: score 48 -> grade D (point 2.0 in default scale) but below 50 pass mark
sc = StudentCourse(
    student=student, course=course, session='2025/2026', semester='First',
    total_score=Decimal('48.00'), grade='D', grade_point=Decimal('2.00'),
    result_status='published', is_published=True,
)
check('score 48 < pass_mark 50 -> fail', GpaService.is_course_pass(sc) is False)

# Same score in a dept with pass_mark 40 -> pass
other_dept = Department.objects.exclude(id=dept.id).first()
other_course = Course.objects.filter(department=other_dept).first()
if other_course:
    other_dept.pass_mark = Decimal('40.00')
    other_dept.save(update_fields=['pass_mark'])
    sc2 = StudentCourse(
        student=student, course=other_course, session='2025/2026', semester='First',
        total_score=Decimal('48.00'), grade='D', grade_point=Decimal('2.00'),
        result_status='published', is_published=True,
    )
    check('score 48 >= pass_mark 40 -> pass', GpaService.is_course_pass(sc2) is True)

# Grade F always fails even above pass mark
sc3 = StudentCourse(
    student=student, course=course, session='2025/2026', semester='First',
    total_score=Decimal('55.00'), grade='F', grade_point=Decimal('0.00'),
    result_status='published', is_published=True,
)
check('grade F always fails', GpaService.is_course_pass(sc3) is False)

# Course-level override beats department default:
# dept pass_mark=40, course pass_mark=60, score 55 -> fail
course.pass_mark = Decimal('60.00')
sc4 = StudentCourse(
    student=student, course=course, session='2025/2026', semester='First',
    total_score=Decimal('55.00'), grade='C', grade_point=Decimal('3.00'),
    result_status='published', is_published=True,
)
check('course pass_mark 60 > dept 40, score 55 -> fail', GpaService.is_course_pass(sc4) is False)
check('pass_mark_for returns course override', GpaService.pass_mark_for(course) == Decimal('60.00'))

# Course override lower than dept: course pass_mark=30, score 35 -> pass even if dept=50
course.pass_mark = Decimal('30.00')
course.save(update_fields=['pass_mark'])
dept.pass_mark = Decimal('50.00')
dept.save(update_fields=['pass_mark'])
course.refresh_from_db()
sc5 = StudentCourse(
    student=student, course=course, session='2025/2026', semester='First',
    total_score=Decimal('35.00'), grade='D', grade_point=Decimal('2.00'),
    result_status='published', is_published=True,
)
check('course pass_mark 30 < dept 50, score 35 -> pass', GpaService.is_course_pass(sc5) is True)

# Null course pass_mark falls back to dept
course.pass_mark = None
course.save(update_fields=['pass_mark'])
course.refresh_from_db()
check('null course pass_mark falls back to dept 50', GpaService.pass_mark_for(course) == Decimal('50.00'))
sc6 = StudentCourse(
    student=student, course=course, session='2025/2026', semester='First',
    total_score=Decimal('45.00'), grade='D', grade_point=Decimal('2.00'),
    result_status='published', is_published=True,
)
check('score 45 < dept pass_mark 50 -> fail', GpaService.is_course_pass(sc6) is False)

# Restore
dept.pass_mark = Decimal('40.00')
dept.save(update_fields=['pass_mark'])

print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
if FAIL:
    print("FAILED:", FAIL)
