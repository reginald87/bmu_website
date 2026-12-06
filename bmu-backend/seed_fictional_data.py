"""
Seed fictional academic data for end-to-end testing.

Creates:
  - General Studies (GST) department + 24 GST courses (6 per level 100-400, 2 CU each)
  - Departmental courses + 2 curriculum years for every program (~8 courses/program)
  - Course schedules (timetable slots) with lecturer instructors
  - Grading scale (5-point)
  - Student users linked to programs (with StudentProfile + matric numbers)
  - Lecturer users
  - HOD links on selected departments + dean links on their faculties

Idempotent: safe to re-run (uses get_or_create / update_or_create).
"""
import os
import django
from datetime import time

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bmu_backend.settings')
django.setup()

from django.contrib.auth import get_user_model
from academics.models import (
    Department, FacultyUnit, Program, Course, CourseSchedule,
    ProgramCurriculumYear, ProgramCurriculumCourse,
)
from accounts.models import StudentProfile
from portals.models import GradingScale

User = get_user_model()

stats = {'courses': 0, 'curriculum_years': 0, 'curriculum_courses': 0,
         'schedules': 0, 'students': 0, 'lecturers': 0, 'gst': 0}


def log(msg):
    print(msg)


# ══════════════════════════════════════════════════════════════
# 1. USERS — lecturers, students, hod/dean links
# ══════════════════════════════════════════════════════════════
log("\n=== USERS ===")

lecturers = []
for i in range(1, 4):
    u, created = User.objects.get_or_create(
        username=f'lecturer{i}',
        defaults={
            'email': f'lecturer{i}@bmu.edu.ng',
            'first_name': f'Lecturer{i}',
            'last_name': 'Test',
            'role': 'faculty',
            'is_active': True,
        },
    )
    u.set_password('lecturer123')
    u.role = 'faculty'
    u.save()
    lecturers.append(u)
    if created:
        stats['lecturers'] += 1
log(f"  lecturers: {len(lecturers)}")

# Students — spread across flagship programs
STUDENT_DEFS = [
    ('student1', 'Amara', 'Okafor', 'Medicine and Surgery', 2024, 'Bayelsa'),
    ('student2', 'Chidi', 'Eze', 'Nursing Science', 2024, 'Rivers'),
    ('student3', 'Funke', 'Adeyemi', 'Biochemistry', 2023, 'Lagos'),
    ('student4', 'Ibrahim', 'Bello', 'Computer Science', 2024, 'Kano'),
    ('student5', 'Ngozi', 'Okonkwo', 'Pharmacy', 2023, 'Anambra'),
    ('student6', 'Tunde', 'Balogun', 'Public Health', 2024, 'Ogun'),
]
programs_by_title = {p.title: p for p in Program.objects.all()}
students = []
for idx, (uname, fname, lname, prog_title, year, state) in enumerate(STUDENT_DEFS, 1):
    prog = programs_by_title.get(prog_title)
    u, created = User.objects.get_or_create(
        username=uname,
        defaults={
            'email': f'{uname}@student.bmu.edu.ng',
            'first_name': fname,
            'last_name': lname,
            'role': 'student',
            'is_active': True,
            'program': prog,
            'student_id': f'BMU/{year}/{idx:05d}',
            'enrollment_year': year,
        },
    )
    u.set_password('student123')
    u.role = 'student'
    if prog:
        u.program = prog
    u.save()
    matric = f'BMU/{year}/{idx:05d}'
    profile, pcreated = StudentProfile.objects.get_or_create(
        user=u,
        defaults={
            'matric_number': matric,
            'current_level': 100,
            'current_semester': 'first',
            'admission_date': f'{year}-09-01',
            'admission_type': 'utme',
            'state_of_origin': state,
            'nationality': 'Nigerian',
            'jamb_registration_number': f'JAMB{year}{idx:07d}',
        },
    )
    if not pcreated:
        profile.current_level = 100
        profile.current_semester = 'first'
        profile.state_of_origin = state
        profile.save()
    students.append(u)
    if created:
        stats['students'] += 1
log(f"  students: {len(students)}")

# HOD links — give the existing hod user a few departments
hod_user = User.objects.filter(role='hod').first()
if hod_user:
    for dept_name in ['Medicine & Surgery', 'Nursing Science', 'Biochemistry', 'Computer Science']:
        d = Department.objects.filter(name=dept_name).first()
        if d and d.hod_id != hod_user.id:
            d.hod = hod_user
            d.save()
            log(f"  HOD linked to {dept_name}")

# Dean links — dean user heads the faculties containing those departments
dean_user = User.objects.filter(role='dean').first()
if dean_user:
    fac_ids = Department.objects.filter(
        name__in=['Medicine & Surgery', 'Nursing Science', 'Biochemistry', 'Computer Science']
    ).values_list('faculty_id', flat=True)
    for fac in FacultyUnit.objects.filter(id__in=fac_ids):
        if fac.dean_id != dean_user.id:
            fac.dean = dean_user
            fac.save()
            log(f"  Dean linked to {fac.name}")

# ══════════════════════════════════════════════════════════════
# 2. GENERAL STUDIES DEPARTMENT + GST COURSES
# ══════════════════════════════════════════════════════════════
log("\n=== GST COURSES ===")

gst_faculty = FacultyUnit.objects.first()
gst_dept, _ = Department.objects.get_or_create(
    slug='general-studies',
    defaults={
        'name': 'General Studies Unit',
        'faculty': gst_faculty,
        'code': 'GST',
        'description': 'University-wide General Studies courses (CCMAS GST component)',
    },
)
if not gst_dept.faculty:
    gst_dept.faculty = gst_faculty
    gst_dept.save()
log(f"  GST department: {gst_dept.name} (id={gst_dept.id})")

GST_TITLES = {
    100: [
        ('GST101', 'Use of English I'), ('GST102', 'Nigerian Peoples & Culture'),
        ('GST103', 'Introduction to Philosophy'), ('GST104', 'Communication Skills'),
        ('GST105', 'Critical Thinking & Logic'), ('GST106', 'ICT Fundamentals'),
    ],
    200: [
        ('GST201', 'Use of English II'), ('GST202', 'Peace & Conflict Studies'),
        ('GST203', 'Nigerian Constitutional Development'), ('GST204', 'Research Methodology'),
        ('GST205', 'Entrepreneurship Skills'), ('GST206', 'Gender & Development Studies'),
    ],
    300: [
        ('GST301', 'Use of English III'), ('GST302', 'Nigerian Economic History'),
        ('GST303', 'Ethics & Professional Practice'), ('GST304', 'Project Management'),
        ('GST305', 'Public Speaking'), ('GST306', 'Data Literacy'),
    ],
    400: [
        ('GST401', 'Use of English IV'), ('GST402', 'Nigerian Foreign Policy'),
        ('GST403', 'Leadership & Governance'), ('GST404', 'Dissertation Writing'),
        ('GST405', 'Community Development'), ('GST406', 'Capstone Seminar'),
    ],
}

all_programs = list(Program.objects.all())
for level, courses_def in GST_TITLES.items():
    for code, title in courses_def:
        c, created = Course.objects.get_or_create(
            code=code,
            defaults={
                'title': title,
                'description': f'General Studies course — {title}',
                'credit_units': 2,
                'lecture_hours': 2,
                'level': level,
                'semester': 'both',
                'course_type': 'general',
                'is_gst': True,
                'department': gst_dept,
                'capacity': 0,
            },
        )
        c.is_gst = True
        c.department = gst_dept
        c.save()
        c.programs.set(all_programs)
        if created:
            stats['gst'] += 1
            stats['courses'] += 1
log(f"  GST courses created: {stats['gst']} (linked to {len(all_programs)} programs)")

# ══════════════════════════════════════════════════════════════
# 3. DEPARTMENTAL COURSES + CURRICULA PER PROGRAM
# ══════════════════════════════════════════════════════════════
log("\n=== PROGRAM COURSES & CURRICULA ===")

# Per-program course templates: (suffix, title, cu, semester, is_core)
# Year 1 = level 100, Year 2 = level 200
YEAR_TEMPLATES = {
    1: [
        ('101', 'Foundations I', 3, 'first', True),
        ('102', 'Foundations II', 3, 'first', True),
        ('103', 'Core Principles', 4, 'first', True),
        ('104', 'Applied Methods', 3, 'second', True),
        ('105', 'Special Topics Elective', 2, 'second', False),
    ],
    2: [
        ('201', 'Intermediate Theory', 3, 'first', True),
        ('202', 'Intermediate Practice', 3, 'first', True),
        ('203', 'Advanced Core', 4, 'second', True),
        ('204', 'Research Methods', 3, 'second', True),
        ('205', 'Elective Module', 2, 'second', False),
    ],
}

DAY_CYCLE = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday']
TIME_SLOTS = [(time(8, 0), time(9, 0)), (time(9, 0), time(10, 0)),
              (time(10, 0), time(11, 0)), (time(11, 0), time(12, 0)),
              (time(13, 0), time(14, 0)), (time(14, 0), time(15, 0))]

slot_idx = 0
for prog in Program.objects.select_related('department').all():
    dept = prog.department
    if not dept:
        continue
    prefix = prog.slug.replace('-', '')[:6].upper() or f'P{prog.id}'

    for year_num, template in YEAR_TEMPLATES.items():
        level = year_num * 100
        year_label = f'Year {year_num} ({level} Level)'
        cy, _ = ProgramCurriculumYear.objects.get_or_create(
            program=prog, year_number=year_num,
            defaults={'year_label': year_label, 'description': f'{prog.title} Year {year_num}'},
        )
        stats['curriculum_years'] += 1 if _ else 0

        for order, (suffix, tname, cu, sem, is_core) in enumerate(template, 1):
            code = f'{prefix}{suffix}'
            title = f'{tname} ({prog.degree or prog.title})'
            c, created = Course.objects.get_or_create(
                code=code,
                defaults={
                    'title': title,
                    'description': f'{prog.title} — {tname}',
                    'credit_units': cu,
                    'lecture_hours': cu * 2,
                    'lab_hours': 1 if 'Practice' in tname or 'Lab' in tname else 0,
                    'tutorial_hours': cu,
                    'level': level,
                    'semester': sem,
                    'course_type': 'core' if is_core else 'elective',
                    'department': dept,
                    'capacity': 60 if order % 2 == 0 else 0,
                },
            )
            c.programs.add(prog)
            if created:
                stats['courses'] += 1

            pcc, pcreated = ProgramCurriculumCourse.objects.get_or_create(
                curriculum_year=cy, course=c,
                defaults={'name': title, 'display_order': order, 'is_core': is_core},
            )
            if not pcreated:
                pcc.is_core = is_core
                pcc.display_order = order
                pcc.save()
            if pcreated:
                stats['curriculum_courses'] += 1

            # Schedule: one slot per course, rotating days/times/instructors
            if not c.schedules.exists():
                day = DAY_CYCLE[slot_idx % len(DAY_CYCLE)]
                st, et = TIME_SLOTS[slot_idx % len(TIME_SLOTS)]
                CourseSchedule.objects.create(
                    course=c, day=day, start_time=st, end_time=et,
                    venue=f'Lecture Hall {slot_idx % 5 + 1}',
                    is_lab=bool(c.lab_hours),
                    instructor=lecturers[slot_idx % len(lecturers)],
                )
                stats['schedules'] += 1
                slot_idx += 1

# Prerequisite links: Year-2 'Advanced Core' requires Year-1 'Core Principles'
for prog in Program.objects.select_related('department').all():
    prefix = prog.slug.replace('-', '')[:6].upper() or f'P{prog.id}'
    y1 = Course.objects.filter(code=f'{prefix}103').first()
    y2 = Course.objects.filter(code=f'{prefix}203').first()
    if y1 and y2:
        y2.prerequisites.add(y1)

log(f"  programs processed: {Program.objects.count()}")
log(f"  total courses now: {Course.objects.count()}")

# ══════════════════════════════════════════════════════════════
# 4. GRADING SCALE
# ══════════════════════════════════════════════════════════════
log("\n=== GRADING SCALE ===")
SCALE = [
    ('A', 70, 100, 5.00, 'Excellent', 10),
    ('B', 60, 69.99, 4.00, 'Very Good', 9),
    ('C', 50, 59.99, 3.00, 'Good', 8),
    ('D', 45, 49.99, 2.00, 'Fair', 7),
    ('E', 40, 44.99, 1.00, 'Pass', 6),
    ('F', 0, 39.99, 0.00, 'Fail', 5),
]
for grade, mn, mx, gp, remark, order in SCALE:
    GradingScale.objects.get_or_create(
        grade=grade, level=0,
        defaults={'min_score': mn, 'max_score': mx, 'grade_point': gp,
                  'remark': remark, 'sort_order': order, 'is_active': True},
    )
log(f"  grading scale entries: {GradingScale.objects.count()}")

# ══════════════════════════════════════════════════════════════
# SUMMARY
# ══════════════════════════════════════════════════════════════
log("\n" + "=" * 55)
log("SEED COMPLETE")
log(f"  GST courses:        {stats['gst']}")
log(f"  Total courses:      {Course.objects.count()}")
log(f"  Curriculum years:   {ProgramCurriculumYear.objects.count()}")
log(f"  Curriculum courses: {ProgramCurriculumCourse.objects.count()}")
log(f"  Schedules:          {CourseSchedule.objects.count()}")
log(f"  Students:           {User.objects.filter(role='student').count()}")
log(f"  Lecturers:          {User.objects.filter(role='faculty').count()}")
log(f"  Grading scales:     {GradingScale.objects.count()}")
log("=" * 55)
log("\nTest logins (password shown):")
log("  admin     / admin123   (or your existing admin)")
log("  hod       / hod123     (existing HOD user)")
log("  dean      / dean123    (existing dean user)")
log("  lecturer1 / lecturer123")
log("  student1  / student123  (Medicine & Surgery, 100L)")
log("  student2  / student123  (Nursing Science, 100L)")
