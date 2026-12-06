"""
Registration Engine Service
Handles prerequisites, capacity, credit limits, timetable conflict checking,
auto-loading compulsory courses, and approval workflow.

Grade & GPA Engine Service
Handles score-to-grade mapping, GPA/CGPA computation, carryover/probation.
"""

from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.db.models import Sum, Avg, Q
from django.db.models.functions import Coalesce

from .models import (
    Registration, RegistrationCourse, StudentCourse, StudentResult,
    GradingScale, FeeStructure, FeeStructureItem, StudentFeePayment,
)
from academics.models import (
    Course, CourseSchedule, ProgramCurriculumYear, ProgramCurriculumCourse,
    Department, Program, DepartmentTransfer, TransferCourseMapping, CreditAward,
)


MAX_CREDIT_UNITS = 24

# CCMAS General Studies requirements: 12 credit units across 6 courses
GST_MAX_CREDIT_UNITS = 12
GST_MAX_COURSES = 6
# CCMAS mandates 70% NUC core curriculum / 30% institutional elective
CCMAS_CORE_RATIO = 0.70


class RegistrationError(Exception):
    pass


def check_curriculum_split(program) -> dict:
    """Validate a program's curriculum against its NUC framework.

    CCMAS requires ~70% NUC-mandated core curriculum and ~30% institutional
    elective content (by credit units). BMAS has no fixed ratio.
    Returns a dict with core/elective unit totals, percentages, and warnings.
    """
    from academics.models import ProgramCurriculumCourse

    qs = ProgramCurriculumCourse.objects.filter(
        curriculum_year__program=program,
        course__isnull=False,
    ).values('is_core', 'course__credit_units')

    core_units = sum(r['course__credit_units'] or 0 for r in qs if r['is_core'])
    elective_units = sum(r['course__credit_units'] or 0 for r in qs if not r['is_core'])
    total = core_units + elective_units

    result = {
        'framework': program.curriculum_framework,
        'core_units': core_units,
        'elective_units': elective_units,
        'total_units': total,
        'core_pct': round(core_units / total * 100, 1) if total else 0,
        'elective_pct': round(elective_units / total * 100, 1) if total else 0,
        'warnings': [],
    }

    if program.curriculum_framework == 'ccmas' and total:
        if result['core_pct'] < CCMAS_CORE_RATIO * 100 - 5:  # allow 5% tolerance
            result['warnings'].append(
                f"Core curriculum is {result['core_pct']}% — CCMAS requires ~70% NUC core"
            )
        if result['elective_pct'] > 35:
            result['warnings'].append(
                f"Elective content is {result['elective_pct']}% — CCMAS allows ~30% institutional flexibility"
            )
    return result


class RegistrationService:

    def __init__(self, registration: Registration):
        self.registration = registration
        self.student = registration.student
        self.errors: list[str] = []

    # ── Validation ──────────────────────────────────────────────

    def check_prerequisites(self, course: Course) -> list[str]:
        errors = []
        for prereq in course.prerequisites.all():
            passed = StudentCourse.objects.filter(
                student=self.student,
                course=prereq,
                grade__in=['A', 'B+', 'B', 'C+', 'C', 'D'],
            ).exists()
            if not passed:
                errors.append(f"Prerequisite {prereq.code} ({prereq.title}) not fulfilled")
        return errors

    def check_capacity(self, course: Course) -> list[str]:
        if course.capacity == 0:
            return []
        current_count = StudentCourse.objects.filter(course=course).count()
        if current_count >= course.capacity:
            return [f"{course.code} is full ({current_count}/{course.capacity})"]
        return []

    def max_credit_units(self) -> int:
        program = self.student.program
        if program and program.max_credit_units:
            return program.max_credit_units
        return MAX_CREDIT_UNITS

    def check_credit_limit(self, additional_units: int) -> list[str]:
        current_units = RegistrationCourse.objects.filter(
            registration=self.registration,
            approval_status='approved',
        ).aggregate(total=Sum('course__credit_units'))['total'] or 0

        max_units = self.max_credit_units()
        if current_units + additional_units > max_units:
            return [f"Adding {additional_units} units exceeds max of {max_units} (currently {current_units})"]
        return []

    def check_min_credit_load(self) -> list[str]:
        """Verify the registration meets the program's minimum credit load"""
        program = self.student.program
        if not program or not program.min_credit_units:
            return []
        current_units = self.registration.total_credit_units
        if current_units < program.min_credit_units:
            return [f"Minimum credit load is {program.min_credit_units} units (currently {current_units})"]
        return []

    def check_timetable_conflict(self, course: Course) -> list[str]:
        """Check if course schedules overlap with already-selected courses"""
        from datetime import time, timedelta

        # Get schedules for courses already selected in this registration
        selected_schedules = CourseSchedule.objects.filter(
            course__in=self.registration.courses.values('course')
        ).values('day', 'start_time', 'end_time')

        new_schedules = CourseSchedule.objects.filter(course=course)

        errors = []
        for new_slot in new_schedules:
            for selected in selected_schedules:
                if new_slot.day != selected['day']:
                    continue
                # Check time overlap
                if new_slot.start_time < selected['end_time'] and new_slot.end_time > selected['start_time']:
                    errors.append(
                        f"Timetable conflict: {course.code} {new_slot.get_day_display()} "
                        f"{new_slot.start_time:%H:%M}-{new_slot.end_time:%H:%M} clashes "
                        f"with an already-selected course"
                    )
                    break
        return errors

    def check_program_membership(self, course: Course) -> list[str]:
        """Students may only register courses offered in their program.

        GST courses are university-wide. Courses with no program links are
        treated as open/legacy and remain registerable.
        """
        program = self.student.program
        if not program:
            return []
        if course.is_gst:
            return []
        if course.programs.filter(id=program.id).exists():
            return []
        if not course.programs.exists():
            return []
        return [f"{course.code} is not offered in your program ({program.title})"]

    def check_gst_limits(self, course: Course) -> list[str]:
        """CCMAS: a student may take at most 12 GST credit units across 6 courses"""
        if not course.is_gst:
            return []

        enrolled_gst = StudentCourse.objects.filter(
            student=self.student, course__is_gst=True,
        )
        reg_gst = RegistrationCourse.objects.filter(
            registration=self.registration,
            course__is_gst=True,
        ).exclude(course=course)

        enrolled_units = enrolled_gst.aggregate(total=Sum('course__credit_units'))['total'] or 0
        enrolled_count = enrolled_gst.count()
        reg_units = reg_gst.aggregate(total=Sum('course__credit_units'))['total'] or 0
        reg_count = reg_gst.count()

        if enrolled_count + reg_count + 1 > GST_MAX_COURSES:
            return [f"GST limit exceeded: maximum {GST_MAX_COURSES} General Studies courses allowed"]
        if enrolled_units + reg_units + course.credit_units > GST_MAX_CREDIT_UNITS:
            return [f"GST limit exceeded: maximum {GST_MAX_CREDIT_UNITS} credit units of General Studies allowed"]
        return []

    def validate_course(self, course: Course, additional_units: int | None = None) -> list[str]:
        errors = []
        errors.extend(self.check_program_membership(course))
        errors.extend(self.check_prerequisites(course))
        errors.extend(self.check_capacity(course))
        errors.extend(self.check_timetable_conflict(course))
        errors.extend(self.check_credit_limit(additional_units or course.credit_units))
        errors.extend(self.check_gst_limits(course))
        # Phase 5: fee check — block registration if fees outstanding
        if not FeeService.is_fee_clear(
            self.student,
            self.registration.academic_year,
            self.registration.semester,
        ):
            total = FeeService.total_outstanding(
                self.student,
                self.registration.academic_year,
                self.registration.semester,
            )
            errors.append(f"Fee hold: outstanding balance of ₦{total:,.2f}. Please clear all fees before registering.")
        return errors

    # ── Course Selection ────────────────────────────────────────

    @transaction.atomic
    def add_course(self, course: Course, is_compulsory: bool = False) -> RegistrationCourse:
        if RegistrationCourse.objects.filter(registration=self.registration, course=course).exists():
            raise RegistrationError(f"{course.code} already selected")

        errors = self.validate_course(course)
        if errors:
            raise RegistrationError("; ".join(errors))

        rc = RegistrationCourse.objects.create(
            registration=self.registration,
            course=course,
            is_compulsory=is_compulsory,
            approval_status='approved' if is_compulsory else 'pending',
        )

        self.registration.total_credit_units += course.credit_units
        self.registration.save(update_fields=['total_credit_units'])

        return rc

    @transaction.atomic
    def remove_course(self, course: Course):
        rc = RegistrationCourse.objects.filter(
            registration=self.registration, course=course
        ).first()
        if not rc:
            raise RegistrationError(f"{course.code} not in registration")

        if rc.is_compulsory:
            raise RegistrationError(f"{course.code} is compulsory and cannot be removed")

        rc.delete()
        self.registration.total_credit_units = max(
            0, self.registration.total_credit_units - course.credit_units
        )
        self.registration.save(update_fields=['total_credit_units'])

    # ── Auto-load Compulsory Courses ────────────────────────────

    @transaction.atomic
    def load_compulsory_courses(self):
        """Auto-load compulsory courses from the program curriculum"""
        program = self.student.program
        if not program:
            raise RegistrationError("Student has no assigned program")

        curriculum_courses = ProgramCurriculumCourse.objects.filter(
            curriculum_year__program=program,
            curriculum_year__year_number=self.registration.level // 100,
            course__isnull=False,
            course__is_active=True,
            course__semester__in=[self.registration.semester, 'both'],
        ).select_related('course')

        # Skip requirements already satisfied via transfer credit awards
        satisfied_cc_ids = TransferService.satisfied_curriculum_course_ids(
            self.student, program
        )
        if satisfied_cc_ids:
            curriculum_courses = curriculum_courses.exclude(id__in=satisfied_cc_ids)

        loaded = 0
        for cc in curriculum_courses:
            if RegistrationCourse.objects.filter(
                registration=self.registration, course=cc.course
            ).exists():
                continue
            try:
                RegistrationCourse.objects.create(
                    registration=self.registration,
                    course=cc.course,
                    is_compulsory=True,
                    approval_status='approved',
                )
                self.registration.total_credit_units += cc.course.credit_units
                loaded += 1
            except Exception:
                pass

        if loaded:
            self.registration.save(update_fields=['total_credit_units'])

        return loaded

    @transaction.atomic
    def load_gst_courses(self):
        """Auto-load General Studies courses for CCMAS programs.

        GST courses are Course records flagged is_gst=True and linked to the
        student's program, offered at the student's current level and semester.
        Capped at GST_MAX_CREDIT_UNITS / GST_MAX_COURSES in total.
        """
        program = self.student.program
        if not program or program.curriculum_framework != 'ccmas':
            return 0

        gst_courses = Course.objects.filter(
            is_gst=True,
            is_active=True,
            programs=program,
            level=self.registration.level,
            semester__in=[self.registration.semester, 'both'],
        ).order_by('code')

        loaded = 0
        for course in gst_courses:
            if RegistrationCourse.objects.filter(
                registration=self.registration, course=course
            ).exists():
                continue
            # Respect the student's lifetime GST allowance
            gst_check = RegistrationService(self.registration)
            if gst_check.check_gst_limits(course):
                continue
            RegistrationCourse.objects.create(
                registration=self.registration,
                course=course,
                is_compulsory=True,
                approval_status='approved',
            )
            self.registration.total_credit_units += course.credit_units
            loaded += 1

        if loaded:
            self.registration.save(update_fields=['total_credit_units'])

        return loaded

    # ── Approval Workflow ───────────────────────────────────────

    @transaction.atomic
    def submit(self):
        if self.registration.status != 'draft':
            raise RegistrationError("Registration is not in draft status")
        min_errors = self.check_min_credit_load()
        if min_errors:
            raise RegistrationError("; ".join(min_errors))
        self.registration.status = 'submitted'
        self.registration.submitted_at = timezone.now()
        self.registration.save(update_fields=['status', 'submitted_at'])

    @transaction.atomic
    def approve_by_advisor(self, user):
        if self.registration.status not in ('submitted',):
            raise RegistrationError("Registration must be submitted first")
        self.registration.status = 'advisor_approved'
        self.registration.advisor = user
        self.registration.advisor_approved_at = timezone.now()
        self.registration.save(update_fields=['status', 'advisor', 'advisor_approved_at'])

    @transaction.atomic
    def approve_by_hod(self, user):
        if self.registration.status not in ('advisor_approved',):
            raise RegistrationError("Registration must be advisor-approved first")
        self.registration.status = 'hod_approved'
        self.registration.hod = user
        self.registration.hod_approved_at = timezone.now()
        self.registration.save(update_fields=['status', 'hod', 'hod_approved_at'])

    @transaction.atomic
    def approve_by_dean(self, user):
        if self.registration.status not in ('hod_approved',):
            raise RegistrationError("Registration must be HOD-approved first")
        self.registration.status = 'dean_approved'
        self.registration.dean = user
        self.registration.dean_approved_at = timezone.now()
        self.registration.save(update_fields=['status', 'dean', 'dean_approved_at'])

    @transaction.atomic
    def finalize(self):
        """Create StudentCourse records from approved registration courses"""
        if self.registration.status != 'dean_approved':
            raise RegistrationError("Registration must be dean-approved first")

        reg_courses = RegistrationCourse.objects.filter(
            registration=self.registration,
            approval_status='approved',
        )

        created = 0
        for rc in reg_courses:
            _, was_created = StudentCourse.objects.get_or_create(
                student=self.student,
                course=rc.course,
                session=self.registration.academic_year,
                semester=self.registration.semester,
                defaults={
                    'registration': self.registration,
                    'is_compulsory': rc.is_compulsory,
                    'approval_status': 'approved',
                },
            )
            if was_created:
                created += 1

        self.registration.status = 'registered'
        self.registration.registered_at = timezone.now()
        self.registration.save(update_fields=['status', 'registered_at'])

        return created


# ═══════════════════════════════════════════════════════════════
# GRADE & GPA ENGINE
# ═══════════════════════════════════════════════════════════════

DEFAULT_GRADING_SCALE = [
    {'grade': 'A', 'min': 70, 'max': 100, 'point': Decimal('4.00'), 'remark': 'Excellent'},
    {'grade': 'B+', 'min': 65, 'max': 69.99, 'point': Decimal('3.50'), 'remark': 'Very Good'},
    {'grade': 'B', 'min': 60, 'max': 64.99, 'point': Decimal('3.25'), 'remark': 'Good'},
    {'grade': 'C+', 'min': 55, 'max': 59.99, 'point': Decimal('3.00'), 'remark': 'Credit'},
    {'grade': 'C', 'min': 50, 'max': 54.99, 'point': Decimal('2.50'), 'remark': 'Credit'},
    {'grade': 'D', 'min': 45, 'max': 49.99, 'point': Decimal('2.00'), 'remark': 'Pass'},
    {'grade': 'E', 'min': 40, 'max': 44.99, 'point': Decimal('1.50'), 'remark': 'Concession'},
    {'grade': 'F', 'min': 0, 'max': 39.99, 'point': Decimal('0.00'), 'remark': 'Fail'},
]


class GradeService:

    @staticmethod
    def compute_grade(total_score: Decimal) -> dict:
        """Map a total score to grade letter and grade point using GradingScale or defaults."""
        scales = GradingScale.objects.filter(is_active=True).order_by('-sort_order', '-grade_point')
        if not scales.exists():
            scales = DEFAULT_GRADING_SCALE

        total = float(total_score)
        for entry in scales:
            if isinstance(entry, dict):
                if entry['min'] <= total <= entry['max']:
                    return {'grade': entry['grade'], 'grade_point': entry['point'], 'remark': entry['remark']}
            else:
                if float(entry.min_score) <= total <= float(entry.max_score):
                    return {'grade': entry.grade, 'grade_point': entry.grade_point, 'remark': entry.remark}

        return {'grade': 'F', 'grade_point': Decimal('0.00'), 'remark': 'Fail'}

    @staticmethod
    def compute_total(assignment_score: Decimal | None, exam_score: Decimal | None) -> Decimal | None:
        """Sum assignment and exam scores (40% + 60% or raw)."""
        if assignment_score is None or exam_score is None:
            return None
        return assignment_score + exam_score

    @staticmethod
    def compute_average_ca(student_course) -> Decimal | None:
        """Compute weighted average of individual CA scores for a StudentCourse.

        Returns the average as a percentage (0-100), or None if no CA scores exist.
        Each CA score is normalized by its max_score, then weighted.
        """
        assessments = student_course.assessments.filter(score__isnull=False)
        if not assessments.exists():
            return None

        total_weighted = Decimal('0')
        total_weight = Decimal('0')

        for a in assessments:
            if a.score is not None and a.max_score and a.max_score > 0:
                percentage = (Decimal(str(a.score)) / Decimal(str(a.max_score))) * 100
                weight = Decimal(str(a.weight)) if a.weight else Decimal('1')
                total_weighted += percentage * weight
                total_weight += weight

        if total_weight == 0:
            return None

        return (total_weighted / total_weight).quantize(Decimal('0.01'))

    CA_MAX_MARKS = Decimal('30')
    EXAM_MAX_MARKS = Decimal('70')

    @staticmethod
    def sync_assignment_score(student_course) -> StudentCourse:
        """Sync assignment_score from individual CA assessments if they exist.

        assignment_score stores CA marks out of 30. The average CA percentage
        (0-100) is scaled to the 30-mark CA component.
        """
        avg_ca_pct = GradeService.compute_average_ca(student_course)
        if avg_ca_pct is not None:
            ca_marks = (avg_ca_pct * GradeService.CA_MAX_MARKS / 100).quantize(Decimal('0.01'))
            student_course.assignment_score = ca_marks
        return student_course

    @staticmethod
    def update_course_result(student_course: StudentCourse) -> StudentCourse:
        """Re-compute total, grade, and grade_point for a StudentCourse."""
        GradeService.sync_assignment_score(student_course)
        total = GradeService.compute_total(student_course.assignment_score, student_course.exam_score)
        if total is not None:
            student_course.total_score = total
            result = GradeService.compute_grade(total)
            student_course.grade = result['grade']
            student_course.grade_point = result['grade_point']
        return student_course


class GpaService:

    DEFAULT_PASS_MARK = Decimal('40.00')

    @staticmethod
    def pass_mark_for(course) -> Decimal:
        """Resolve the pass mark for a course.

        Priority: course-level override → department pass mark → 40.
        """
        course_pm = getattr(course, 'pass_mark', None)
        if course_pm is not None:
            return Decimal(str(course_pm))
        dept = getattr(course, 'department', None)
        if dept is not None and dept.pass_mark is not None:
            return Decimal(str(dept.pass_mark))
        return GpaService.DEFAULT_PASS_MARK

    @staticmethod
    def is_course_pass(student_course) -> bool:
        """Effective pass/fail for a graded course.

        Grade 'F' always fails. Otherwise the total score must meet the
        pass mark set by the course's department — departments may require
        e.g. 50+ so that D/E grades become carryover for them.
        """
        sc = student_course
        if sc.grade == 'F':
            return False
        if sc.total_score is None:
            return bool(sc.grade) and sc.grade != 'F'
        return Decimal(str(sc.total_score)) >= GpaService.pass_mark_for(sc.course)

    @staticmethod
    def compute_gpa(student, session: str, semester: str) -> Decimal:
        """Compute GPA for a student in a given session/semester from published/draft results."""
        courses = StudentCourse.objects.filter(
            student=student, session=session, semester=semester,
            result_status__in=['senate_approved', 'published'],
        ).select_related('course__department')

        total_quality_points = Decimal('0')
        total_credit_units = Decimal('0')

        for sc in courses:
            if sc.grade_point is not None and GpaService.is_course_pass(sc):
                cu = Decimal(str(sc.course.credit_units))
                total_quality_points += sc.grade_point * cu
                total_credit_units += cu

        if total_credit_units == 0:
            return Decimal('0.00')

        return (total_quality_points / total_credit_units).quantize(Decimal('0.01'))

    @staticmethod
    def compute_cgpa(student) -> Decimal:
        """Compute cumulative GPA across all semesters."""
        results = StudentResult.objects.filter(student=student)
        total_quality_points = Decimal('0')
        total_units = Decimal('0')

        for r in results:
            cu = Decimal(str(r.total_units))
            total_quality_points += Decimal(str(r.gpa)) * cu
            total_units += cu

        if total_units == 0:
            return Decimal('0.00')

        return (total_quality_points / total_units).quantize(Decimal('0.01'))

    @staticmethod
    def detect_carryover(student, session: str, semester: str) -> list[dict]:
        """Detect courses the student failed — grade F or below the course
        department's pass mark — in a given session."""
        candidates = StudentCourse.objects.filter(
            student=student, session=session, semester=semester,
        ).exclude(grade='').select_related('course__department')

        failed = [sc for sc in candidates if not GpaService.is_course_pass(sc)]

        return [{
            'course_id': sc.course_id,
            'course_code': sc.course.code,
            'course_title': sc.course.title,
            'credit_units': sc.course.credit_units,
            'grade': sc.grade,
            'session': sc.session,
            'semester': sc.semester,
        } for sc in failed]

    @staticmethod
    def detect_probation(gpa: Decimal) -> bool:
        """GPA < 1.0 triggers probation."""
        return gpa < Decimal('1.00')

    @staticmethod
    def get_academic_status(gpa: Decimal) -> str:
        """Classify academic status based on GPA."""
        if gpa >= Decimal('3.50'):
            return 'excellent'
        elif gpa >= Decimal('3.00'):
            return 'very_good'
        elif gpa >= Decimal('2.00'):
            return 'good'
        elif gpa >= Decimal('1.00'):
            return 'pass'
        else:
            return 'probation'

    @staticmethod
    def get_degree_classification(cgpa: Decimal, has_carryover: bool = False) -> str:
        """Classify degree based on CGPA (Nigerian university standard).

        First Class: CGPA >= 4.50
        Second Class Upper: 3.50 <= CGPA < 4.50
        Second Class Lower: 2.40 <= CGPA < 3.50
        Third Class: 1.50 <= CGPA < 2.40
        Pass: CGPA >= 1.00 (but below Third Class)
        Clear Stand: Passed all courses but CGPA < 1.00
        Probation: CGPA < 1.00 with carryover
        """
        if cgpa >= Decimal('4.50'):
            return 'first_class'
        elif cgpa >= Decimal('3.50'):
            return 'second_class_upper'
        elif cgpa >= Decimal('2.40'):
            return 'second_class_lower'
        elif cgpa >= Decimal('1.50'):
            return 'third_class'
        elif cgpa >= Decimal('1.00'):
            return 'pass'
        elif has_carryover:
            return 'probation'
        else:
            return 'clear_stand'

    @staticmethod
    @transaction.atomic
    def publish_semester_results(student, session: str, semester: str, approved_by=None) -> StudentResult:
        """Compute GPA, detect carryover/probation, create/update StudentResult."""
        gpa = GpaService.compute_gpa(student, session, semester)
        cgpa = GpaService.compute_cgpa(student)
        status = GpaService.get_academic_status(gpa)

        courses = StudentCourse.objects.filter(
            student=student, session=session, semester=semester,
            result_status__in=['senate_approved', 'published'],
        )
        total_units = sum(sc.course.credit_units for sc in courses.select_related('course'))
        courses_taken = courses.count()

        # Check for carryover
        carryover = GpaService.detect_carryover(student, session, semester)
        has_carryover = len(carryover) > 0

        # Compute degree classification
        degree_class = GpaService.get_degree_classification(cgpa, has_carryover)

        result, _ = StudentResult.objects.update_or_create(
            student=student,
            session=session,
            semester=semester,
            defaults={
                'level': courses.first().course.level if courses.exists() else 100,
                'courses_taken': courses_taken,
                'total_units': total_units,
                'gpa': gpa,
                'cgpa': cgpa,
                'academic_status': status,
                'degree_classification': degree_class,
                'is_published': True,
            },
        )

        StudentCourse.objects.filter(
            student=student, session=session, semester=semester,
            result_status__in=['senate_approved', 'published'],
        ).update(is_published=True, result_status='published')

        try:
            from .emails import notify_results_published
            notify_results_published(student, session, semester, gpa)
        except Exception:
            pass

        return result


# ═══════════════════════════════════════════════════════════════
# PROGRESSION ENGINE
# ═══════════════════════════════════════════════════════════════

class ProgressionService:

    MAX_CARRYOVER_UNITS = 9
    MIN_CGPA_PROMOTE = Decimal('1.50')
    MIN_CGPA_PROBATION = Decimal('1.00')
    LEVEL_STEP = 100

    @staticmethod
    def evaluate_student(student, session: str, *, processed_by=None) -> 'ProgressionRecord':
        """Evaluate a single student's progression after a completed session."""
        from .models import ProgressionRecord

        results = StudentResult.objects.filter(student=student, session=session).order_by('semester')
        if not results.exists():
            raise ValueError(f"No published results for {student.full_name} in {session}")

        last = results.last()
        gpa = last.gpa
        cgpa = GpaService.compute_cgpa(student)
        current_level = last.level

        carryover = GpaService.detect_carryover(student, session, 'First')
        carryover += GpaService.detect_carryover(student, session, 'Second')
        carryover_units = sum(c['credit_units'] for c in carryover)

        probations_this_session = ProgressionRecord.objects.filter(
            student=student, decision='probation',
        ).count()
        prev_withdrawn = ProgressionRecord.objects.filter(
            student=student, decision='withdrawn',
        ).exists()

        if prev_withdrawn:
            decision = 'withdrawn'
            reason = "Previously withdrawn; no automatic progression."
            to_level = current_level
        elif cgpa < ProgressionService.MIN_CGPA_PROBATION and probations_this_session >= 1:
            decision = 'withdrawn'
            reason = f"CGPA ({cgpa}) below {ProgressionService.MIN_CGPA_PROBATION} after previous probation."
            to_level = current_level
        elif cgpa < ProgressionService.MIN_CGPA_PROBATION:
            decision = 'probation'
            reason = f"CGPA ({cgpa}) below {ProgressionService.MIN_CGPA_PROBATION} minimum."
            to_level = current_level
        elif carryover_units > ProgressionService.MAX_CARRYOVER_UNITS:
            decision = 'referred'
            reason = f"Carryover units ({carryover_units}) exceed max of {ProgressionService.MAX_CARRYOVER_UNITS}."
            to_level = current_level
        elif cgpa < ProgressionService.MIN_CGPA_PROMOTE:
            decision = 'referred'
            reason = f"CGPA ({cgpa}) below promotion threshold of {ProgressionService.MIN_CGPA_PROMOTE}."
            to_level = current_level
        else:
            decision = 'promoted'
            to_level = current_level + ProgressionService.LEVEL_STEP
            reason = f"CGPA {cgpa} meets requirement. Promoted to {to_level} level."

        record, _ = ProgressionRecord.objects.update_or_create(
            student=student,
            session=session,
            defaults={
                'from_level': current_level,
                'to_level': to_level,
                'decision': decision,
                'reason': reason,
                'gpa': gpa,
                'cgpa': cgpa,
                'carryover_units': carryover_units,
                'total_units': last.total_units,
                'processed_by': processed_by,
            },
        )
        return record

    @staticmethod
    def evaluate_session(session: str, *, processed_by=None, student_ids: list[int] | None = None) -> list['ProgressionRecord']:
        """Evaluate all students in a session."""
        from django.contrib.auth import get_user_model
        from .models import ProgressionRecord

        User = get_user_model()
        students = User.objects.filter(role='student')
        if student_ids:
            students = students.filter(id__in=student_ids)

        records = []
        for student in students:
            try:
                rec = ProgressionService.evaluate_student(student, session, processed_by=processed_by)
                records.append(rec)
            except ValueError:
                continue

        return records


# ═══════════════════════════════════════════════════════════════
# FEE SERVICE (Phase 5)
# ═══════════════════════════════════════════════════════════════


class FeeService:

    @staticmethod
    def _get_student_level(student, session: str) -> int:
        """Detect student's current level from progression → profile → result."""
        level = None
        try:
            from .models import ProgressionRecord
            last_prog = ProgressionRecord.objects.filter(
                student=student, session=session,
            ).order_by('-session').first()
            if last_prog:
                level = last_prog.to_level
        except Exception:
            pass
        if not level:
            p = getattr(student, 'student_profile', None)
            if p:
                level = getattr(p, 'current_level', None)
        if not level:
            try:
                from .models import StudentResult
                last = StudentResult.objects.filter(student=student).order_by('-session', '-semester').first()
                if last:
                    level = int(last.level) if last.level else 100
            except Exception:
                level = 100
        return level or 100

    @staticmethod
    def _is_indigene(student) -> bool:
        """Check if student is a Bayelsa indigene."""
        p = getattr(student, 'student_profile', None)
        if p and p.state_of_origin:
            return p.state_of_origin.strip().lower() == 'bayelsa'
        return False

    @staticmethod
    def get_student_fee_structure(student, session: str, semester: str = '') -> dict | None:
        """Get the applicable fee structure for a student."""
        from .models import FeeStructure, FeeStructureItem

        level = FeeService._get_student_level(student, session)
        is_indigene = FeeService._is_indigene(student)
        prog = getattr(student, 'program', None)

        qs = FeeStructure.objects.filter(
            session=session, level=level, is_indigene=is_indigene, is_active=True,
        )
        if semester:
            qs = qs.filter(Q(semester=semester) | Q(semester=''))
        if prog:
            qs = qs.filter(program=prog)
        else:
            qs = qs.filter(program__isnull=True)

        structure = qs.first()
        if not structure:
            return None

        items = FeeStructureItem.objects.filter(fee_structure=structure).select_related('fee_type').order_by('sort_order')

        return {
            'id': structure.id,
            'session': structure.session,
            'level': structure.level,
            'semester': structure.semester,
            'is_indigene': structure.is_indigene,
            'total_amount': float(structure.total_amount),
            'max_installments': structure.max_installments,
            'items': [
                {
                    'fee_type': item.fee_type.name,
                    'category': item.fee_type.get_category_display(),
                    'amount': float(item.amount),
                }
                for item in items
            ],
        }

    @staticmethod
    def is_fee_clear(student, session: str, semester: str = '') -> bool:
        """Check if student has paid the full amount for the session."""
        from .models import StudentFeePayment

        structure = FeeService.get_student_fee_structure(student, session, semester)
        if not structure:
            return True  # No fee structure = free

        total_due = structure['total_amount']
        total_paid = StudentFeePayment.objects.filter(
            student=student, session=session, status='completed',
        ).aggregate(total=Sum('amount_paid'))['total'] or 0

        return float(total_paid) >= total_due

    @staticmethod
    def total_outstanding(student, session: str, semester: str = '') -> float:
        """Remaining balance for the session."""
        from .models import StudentFeePayment

        structure = FeeService.get_student_fee_structure(student, session, semester)
        if not structure:
            return 0

        total_due = structure['total_amount']
        total_paid = StudentFeePayment.objects.filter(
            student=student, session=session, status='completed',
        ).aggregate(total=Sum('amount_paid'))['total'] or 0

        return max(0, total_due - float(total_paid))

    @staticmethod
    def get_installment_due(student, session: str, semester: str = '') -> float:
        """Amount due for the next installment."""
        from .models import StudentFeePayment

        structure = FeeService.get_student_fee_structure(student, session, semester)
        if not structure:
            return 0

        total_due = structure['total_amount']
        installments = structure['max_installments']

        paid_count = StudentFeePayment.objects.filter(
            student=student, session=session, status='completed',
        ).count()

        per_installment = total_due / max(installments, 1)
        next_installment = 1 + paid_count if paid_count < installments else installments
        return per_installment if paid_count < installments else 0

    @staticmethod
    def _latest_active_fee_session() -> str:
        """Return the session of the most recent active FeeStructure, or a default."""
        latest = FeeStructure.objects.filter(is_active=True).order_by('-session').first()
        return latest.session if latest else '2025/2026'

    @staticmethod
    def get_defaulter_report(session: str, semester: str = '', level: int | None = None) -> list[dict]:
        """Generate fee defaulter report for a session."""
        from django.contrib.auth import get_user_model

        User = get_user_model()
        students = User.objects.filter(role='student')
        if level:
            students = students.filter(student_profile__current_level=level)

        report = []
        for student in students:
            outstanding = FeeService.total_outstanding(student, session, semester)
            if outstanding > 0:
                p = getattr(student, 'student_profile', None)
                report.append({
                    'student_id': student.id,
                    'student_name': student.full_name,
                    'matric_number': p.matric_number if p else '',
                    'level': FeeService._get_student_level(student, session),
                    'outstanding_amount': outstanding,
                })

        report.sort(key=lambda x: -x['outstanding_amount'])
        return report


# ═══════════════════════════════════════════════════════════════
# REMITA PAYMENT GATEWAY (Phase 5)
# ═══════════════════════════════════════════════════════════════

import hashlib
import json
import requests
from django.conf import settings


class RemitaService:
    """Remita payment gateway integration alongside Paystack."""

    BASE_URL = getattr(settings, 'REMITA_BASE_URL', 'https://login.remita.net/remita/exapp/api/v1/send/api/loansvc/echannel/api/v1/fi')
    MERCHANT_ID = getattr(settings, 'REMITA_MERCHANT_ID', '')
    API_KEY = getattr(settings, 'REMITA_API_KEY', '')
    SERVICE_TYPE_ID = getattr(settings, 'REMITA_SERVICE_TYPE_ID', '4430731')

    @classmethod
    def _hash(cls, order_id: str, amount: str) -> str:
        """Generate Remita API hash: SHA512(merchantId + apiKey + orderId + amount)."""
        raw = f"{cls.MERCHANT_ID}{cls.API_KEY}{order_id}{amount}"
        return hashlib.sha512(raw.encode()).hexdigest()

    @classmethod
    def initialize_payment(cls, student_name: str, email: str, amount: Decimal,
                           order_id: str) -> dict:
        """Initialize a Remita payment and return the RRR."""
        amount_kobo = str(int(amount * 100))
        api_hash = cls._hash(order_id, amount_kobo)

        payload = {
            'merchantId': cls.MERCHANT_ID,
            'serviceTypeId': cls.SERVICE_TYPE_ID,
            'amount': amount_kobo,
            'orderId': order_id,
            'payerName': student_name,
            'payerEmail': email,
            'payerPhone': '',
            'hash': api_hash,
        }

        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {cls.API_KEY}',
        }

        # For local development only: generate a mock RRR when not configured
        if not cls.MERCHANT_ID:
            if settings.DEBUG:
                rrr = f"RRR-TEST-{order_id[:20]}"
                return {'status': 'success', 'rrr': rrr, 'order_id': order_id, 'mock': True}
            return {'status': 'failed', 'message': 'Remita is not configured', 'order_id': order_id}

        try:
            resp = requests.post(
                f'{cls.BASE_URL}/remita/exapp/api/v1/send/api/loansvc/echannel/api/v1/fi',
                json=payload,
                headers=headers,
                timeout=30,
            )
            data = resp.json()
            return {
                'status': 'success' if data.get('status') == 'success' else 'failed',
                'rrr': data.get('RRR', ''),
                'order_id': order_id,
                'raw': data,
            }
        except requests.RequestException as e:
            return {'status': 'failed', 'message': str(e), 'order_id': order_id}

    @classmethod
    def verify_payment(cls, rrr: str) -> dict:
        """Verify a Remita payment by RRR."""
        if settings.DEBUG or not cls.MERCHANT_ID:
            return {
                'status': 'success',
                'rrr': rrr,
                'amount': 0,
                'message': 'Test mode - payment verified',
            }

        try:
            resp = requests.get(
                f'{cls.BASE_URL}/remita/exapp/api/v1/send/api/loansvc/echannel/api/v1/fi/{rrr}',
                headers={'Content-Type': 'application/json'},
                timeout=30,
            )
            data = resp.json()
            return {
                'status': 'success' if data.get('status') == 'success' else 'failed',
                'rrr': rrr,
                'amount': data.get('amount', 0),
                'message': data.get('message', ''),
                'raw': data,
            }
        except requests.RequestException as e:
            return {'status': 'failed', 'message': str(e), 'rrr': rrr}


class TransferError(Exception):
    pass


def _notify_transfer(transfer, heading, body, recipient=None, next_steps=None):
    """Fire-and-forget transfer notification email."""
    try:
        from .emails import notify_transfer_update
        notify_transfer_update(transfer, heading, body, recipient=recipient,
                               next_steps=next_steps)
    except Exception:
        pass  # never block the workflow on email failure


class TransferService:
    """Inter-departmental transfer workflow.

    Flow: student initiates → HOD(source) approves → Dean(source) approves →
    HOD(target) reviews + sets course equivalences → Dean(target) approves →
    student profile updated + CreditAwards created.
    """

    @staticmethod
    def dean_for_department(dept: Department):
        """Resolve the approving dean for a department.

        Faculty departments → faculty dean. College-direct departments →
        college provost (or director as fallback).
        """
        if dept.faculty_id and dept.faculty:
            return dept.faculty.dean
        college = getattr(dept, 'college_direct', None)
        if college:
            return college.provost or college.director
        return None

    @staticmethod
    def student_department(student):
        """Resolve a student's department — direct FK or via their program."""
        dept = getattr(student, 'department', None)
        if dept:
            return dept
        program = getattr(student, 'program', None)
        return getattr(program, 'department', None) if program else None

    @staticmethod
    def hod_for_department(dept: Department):
        return dept.hod

    @staticmethod
    def _student_passed_courses(student, department: Department):
        """Courses the student has passed (non-F, meets pass mark) in a dept."""
        from .models import StudentCourse
        qs = StudentCourse.objects.filter(
            student=student,
            course__department=department,
        ).exclude(grade='').exclude(grade='F').select_related('course__department')
        return [sc for sc in qs if GpaService.is_course_pass(sc)]

    @staticmethod
    def target_curriculum_courses(program: Program):
        """All curriculum requirements across the target program's years."""
        return ProgramCurriculumCourse.objects.filter(
            curriculum_year__program=program,
        ).select_related('course', 'curriculum_year').order_by(
            'curriculum_year__year_number', 'display_order'
        )

    @staticmethod
    def suggest_programs(student):
        """Programs in other departments a student could transfer into.

        Returns a list of dicts with program/dept info and an `eligible`
        flag based on the student's CGPA vs the department's transfer_min_cgpa.
        """
        current_dept = TransferService.student_department(student)
        current_program = getattr(student, 'program', None)
        cgpa = GpaService.compute_cgpa(student)

        qs = Program.objects.filter(
            is_active=True, department__isnull=False,
        ).exclude(department=current_dept).select_related('department').order_by(
            'department__name', 'display_order', 'title'
        )
        out = []
        for p in qs:
            min_cgpa = p.department.transfer_min_cgpa
            eligible = min_cgpa is None or cgpa >= min_cgpa
            out.append({
                'program_id': p.id,
                'program_title': p.title,
                'program_level': p.level,
                'department_id': p.department_id,
                'department_name': p.department.name,
                'min_cgpa': float(min_cgpa) if min_cgpa is not None else None,
                'eligible': eligible,
            })
        return {'cgpa': float(cgpa), 'current_department_id': current_dept.id if current_dept else None,
                'current_program_id': current_program.id if current_program else None,
                'suggestions': out}

    @staticmethod
    def _check_transfer_window(student):
        """Ensure transfers can only happen after results are published.

        Returns (is_open, reason) tuple.
        """
        from .models import StudentResult, Registration
        from django.utils import timezone

        # Check if student has any published results
        latest_result = StudentResult.objects.filter(
            student=student, is_published=True
        ).order_by('-session', '-semester').first()

        if not latest_result:
            return False, 'Transfer window is closed. Results must be published (senate-approved) before transfers can be initiated.'

        # Check if there's an active registration for current semester
        # Get the latest session/semester from the published result
        active_reg = Registration.objects.filter(
            student=student,
            academic_year=latest_result.session,
            semester=latest_result.semester,
            status__in=['draft', 'submitted', 'advisor_approved', 'hod_approved', 'dean_approved']
        ).exists()

        if active_reg:
            return False, 'Transfer window is closed. There is an active registration for the current semester.'

        return True, None

    @staticmethod
    @transaction.atomic
    def initiate(student, to_department: Department, to_program: Program,
                 reason: str, level_entered: int, effective_session: str,
                 effective_semester: str, user) -> DepartmentTransfer:
        """Student initiates their own transfer (staff may initiate on their behalf)."""
        # Check transfer window
        window_open, window_reason = TransferService._check_transfer_window(student)
        if not window_open:
            raise TransferError(window_reason)

        current_dept = TransferService.student_department(student)
        current_program = getattr(student, 'program', None)
        if current_dept is None or current_program is None:
            raise TransferError('Student has no current department/program on record')
        if to_department.id == current_dept.id:
            raise TransferError('Student is already in that department')
        if to_program.department_id != to_department.id:
            raise TransferError('Target program does not belong to the target department')
        if DepartmentTransfer.objects.filter(
            student=student, status__in=[
                'pending_source_hod', 'pending_source_dean',
                'pending_target_hod', 'pending_target_dean'
            ]
        ).exists():
            raise TransferError('Student already has a transfer in progress')

        t = DepartmentTransfer.objects.create(
            student=student,
            from_department=current_dept,
            to_department=to_department,
            from_program=current_program,
            to_program=to_program,
            reason=reason,
            level_entered=level_entered,
            effective_session=effective_session,
            effective_semester=effective_semester,
            initiated_by=user,
        )
        # Notify the source department HOD
        hod = TransferService.hod_for_department(current_dept)
        if hod and hod.email:
            _notify_transfer(
                t,
                'Transfer Request Submitted',
                f'{student.full_name} has requested a transfer from {current_dept.name} '
                f'to {to_department.name} ({to_program.title}). Your approval is required.',
                recipient=hod.email,
                next_steps='Log in to the portal to review and approve or reject this transfer request.',
            )
        return t

    @staticmethod
    @transaction.atomic
    def source_hod_decision(transfer: DepartmentTransfer, user, approve: bool,
                            reason: str = '') -> DepartmentTransfer:
        """HOD of the source department approves or rejects the student's request."""
        if transfer.status != 'pending_source_hod':
            raise TransferError(f'Cannot act — transfer is {transfer.get_status_display()}')
        if approve:
            transfer.status = 'pending_source_dean'
            transfer.source_hod = user
            transfer.source_hod_at = timezone.now()
            dean = TransferService.dean_for_department(transfer.from_department)
            if dean and dean.email:
                _notify_transfer(
                    transfer, 'Transfer Awaiting Dean Approval',
                    f'{transfer.student.full_name} has requested a transfer from '
                    f'{transfer.from_department.name} to {transfer.to_department.name}. '
                    f'The HOD has approved. Your approval is required.',
                    recipient=dean.email,
                    next_steps='Log in to the portal to review and approve or reject this transfer.',
                )
        else:
            transfer.status = 'rejected'
            transfer.rejection_reason = reason
            _notify_transfer(
                transfer, 'Transfer Request Rejected',
                f'Your transfer request from {transfer.from_department.name} to '
                f'{transfer.to_department.name} was rejected by the source department HOD.'
                + (f' Reason: {reason}' if reason else '')
                + ' You may submit a new request for a different department.',
            )
        transfer.save()
        return transfer

    @staticmethod
    @transaction.atomic
    def source_dean_decision(transfer: DepartmentTransfer, user, approve: bool,
                             reason: str = '') -> DepartmentTransfer:
        """Dean of the source department approves or rejects."""
        if transfer.status != 'pending_source_dean':
            raise TransferError(f'Cannot act — transfer is {transfer.get_status_display()}')
        if approve:
            transfer.status = 'pending_target_hod'
            transfer.source_dean = user
            transfer.source_dean_at = timezone.now()
            hod = TransferService.hod_for_department(transfer.to_department)
            if hod and hod.email:
                _notify_transfer(
                    transfer, 'Transfer Awaiting Your Review',
                    f'{transfer.student.full_name} is transferring into {transfer.to_department.name}. '
                    f'The source dean has approved. Please review and set course equivalences.',
                    recipient=hod.email,
                    next_steps='Log in to the portal to review the student\'s courses and map equivalences.',
                )
        else:
            transfer.status = 'rejected'
            transfer.rejection_reason = reason
            _notify_transfer(
                transfer, 'Transfer Rejected',
                f'Your transfer from {transfer.from_department.name} to {transfer.to_department.name} '
                f'was rejected by the source dean.' + (f' Reason: {reason}' if reason else ''),
            )
        transfer.save()
        return transfer

    @staticmethod
    @transaction.atomic
    def target_hod_review(transfer: DepartmentTransfer, user,
                          mappings: list[dict], notes: str = '') -> DepartmentTransfer:
        """HOD of target department reviews and sets course equivalences.

        mappings: [{source_course_id, target_curriculum_course_id, credit_units_awarded?}]
        """
        if transfer.status != 'pending_target_hod':
            raise TransferError(f'Cannot act — transfer is {transfer.get_status_display()}')

        # Validate mappings: source course must be one the student passed in
        # the source dept; target must be a curriculum course of the target program.
        passed = {sc.course_id for sc in
                  TransferService._student_passed_courses(transfer.student, transfer.from_department)}
        valid_targets = {cc.id for cc in TransferService.target_curriculum_courses(transfer.to_program)}

        transfer.mappings.all().delete()
        for m in mappings:
            src_id = m.get('source_course_id')
            tgt_id = m.get('target_curriculum_course_id')
            if src_id not in passed:
                raise TransferError(f'Source course {src_id} is not a passed course in the source department')
            if tgt_id not in valid_targets:
                raise TransferError(f'Target curriculum course {tgt_id} is not in the target program')
            TransferCourseMapping.objects.create(
                transfer=transfer,
                source_course_id=src_id,
                target_curriculum_course_id=tgt_id,
                credit_units_awarded=m.get('credit_units_awarded', 0),
                created_by=user,
            )

        transfer.target_hod = user
        transfer.target_hod_at = timezone.now()
        transfer.notes = notes
        transfer.status = 'pending_target_dean'
        transfer.save()
        dean = TransferService.dean_for_department(transfer.to_department)
        if dean and dean.email:
            _notify_transfer(
                transfer, 'Transfer Awaiting Final Approval',
                f'{transfer.student.full_name}\'s transfer into {transfer.to_department.name} '
                f'has been reviewed by the HOD with {transfer.mappings.count()} course equivalence(s). '
                f'Your final approval is required.',
                recipient=dean.email,
                next_steps='Log in to the portal to review the equivalences and give final approval.',
            )
        return transfer

    @staticmethod
    @transaction.atomic
    def target_dean_decision(transfer: DepartmentTransfer, user, approve: bool,
                             reason: str = '') -> DepartmentTransfer:
        """Dean of the target department gives final approval."""
        if transfer.status != 'pending_target_dean':
            raise TransferError(f'Cannot act — transfer is {transfer.get_status_display()}')
        if approve:
            transfer.status = 'approved'
            transfer.target_dean = user
            transfer.target_dean_at = timezone.now()
            TransferService._apply_approval(transfer)
            _notify_transfer(
                transfer, 'Transfer Approved',
                f'Congratulations! Your transfer from {transfer.from_department.name} to '
                f'{transfer.to_department.name} ({transfer.to_program.title}) has been approved. '
                f'You will now continue your studies at {transfer.level_entered} level.',
                next_steps='Log in to the portal to view your new department and register for courses.',
            )
        else:
            transfer.status = 'rejected'
            transfer.rejection_reason = reason
            _notify_transfer(
                transfer, 'Transfer Rejected',
                f'Your transfer from {transfer.from_department.name} to {transfer.to_department.name} '
                f'was rejected by the target dean.' + (f' Reason: {reason}' if reason else ''),
            )
        transfer.save()
        return transfer

    @staticmethod
    @transaction.atomic
    def _apply_approval(transfer: DepartmentTransfer):
        """Move the student to the new dept/program and create credit awards."""
        student = transfer.student
        student.department = transfer.to_department
        student.program = transfer.to_program
        student.save(update_fields=['department', 'program'])

        profile = getattr(student, 'student_profile', None)
        if profile:
            profile.current_level = transfer.level_entered
            profile.save(update_fields=['current_level'])

        # Create a CreditAward for each approved mapping.
        for mapping in transfer.mappings.select_related(
            'source_course', 'target_curriculum_course__course'
        ):
            # Find the student's grade in the source course for reference.
            grade = ''
            sc = StudentCourse.objects.filter(
                student=student, course=mapping.source_course
            ).exclude(grade='').order_by('-id').first()
            if sc:
                grade = sc.grade or ''
            cu = mapping.credit_units_awarded or (
                mapping.target_curriculum_course.course.credit_units
                if mapping.target_curriculum_course.course else 0
            )
            CreditAward.objects.update_or_create(
                student=student,
                target_curriculum_course=mapping.target_curriculum_course,
                defaults={
                    'transfer': transfer,
                    'source_course': mapping.source_course,
                    'credit_units': cu,
                    'grade': grade,
                },
            )

    @staticmethod
    def satisfied_curriculum_course_ids(student, program: Program) -> set:
        """Curriculum course IDs already satisfied via credit awards."""
        return set(
            CreditAward.objects.filter(student=student)
            .values_list('target_curriculum_course_id', flat=True)
        )


# ═══════════════════════════════════════════════════════════════
# HOSTEL SERVICE
# ═══════════════════════════════════════════════════════════════

HOSTEL_FEE_AMOUNT = Decimal('100000')
HOSTEL_PAYMENT_DAYS = 4


class HostelService:
    """Hostel accommodation: browsing, allocation, payment, reservations."""

    @staticmethod
    def get_student_gender(student):
        """Resolve student gender from their accepted application."""
        try:
            from admissions.models import Application
            app = Application.objects.filter(
                applicant=student, status='accepted'
            ).order_by('-submitted_at').first()
            if app:
                return app.gender
            # Fallback: any application
            app = Application.objects.filter(applicant=student).order_by('-submitted_at').first()
            if app:
                return app.gender
        except Exception:
            pass
        return None

    @staticmethod
    def _reserved_room_ids(session: str):
        """Room IDs that are reserved for stakeholders this session."""
        from .models import HostelReservation
        return set(
            HostelReservation.objects.filter(
                session=session, is_active=True
            ).values_list('room_id', flat=True)
        )

    @staticmethod
    def get_available_hostels(session: str, gender: str = None):
        """List hostels with available bed space counts for a gender.

        Reserved rooms are excluded from availability counts.
        """
        from .models import Hostel, HostelRoom, BedSpace
        from django.db.models import Count, Q

        reserved_rooms = HostelService._reserved_room_ids(session)

        qs = Hostel.objects.filter(is_active=True).prefetch_related('rooms__bed_spaces')
        if gender in ('male', 'female'):
            qs = qs.filter(Q(gender=gender) | Q(gender='mixed'))

        result = []
        for hostel in qs:
            total_available = 0
            total_capacity = 0
            rooms_data = []
            for room in hostel.rooms.filter(is_active=True):
                if room.id in reserved_rooms:
                    continue
                spaces = room.bed_spaces.all()
                avail = sum(1 for s in spaces if s.status == 'available')
                total_available += avail
                total_capacity += room.capacity
                rooms_data.append({
                    'id': room.id,
                    'room_number': room.room_number,
                    'capacity': room.capacity,
                    'available': avail,
                })
            if total_capacity > 0:
                result.append({
                    'id': hostel.id,
                    'name': hostel.name,
                    'campus': hostel.campus,
                    'gender': hostel.gender,
                    'condition_notes': hostel.condition_notes,
                    'total_capacity': total_capacity,
                    'total_available': total_available,
                    'is_full': total_available == 0,
                    'rooms': rooms_data,
                })
        return result

    @staticmethod
    def get_room_bed_spaces(room_id: int, session: str = ''):
        """List bed spaces in a room with availability status."""
        from .models import HostelRoom, BedSpace
        room = HostelRoom.objects.select_related('hostel').get(id=room_id)
        reserved = HostelService._reserved_room_ids(session) if session else set()
        is_reserved = room.id in reserved

        spaces = []
        for bs in room.bed_spaces.all():
            spaces.append({
                'id': bs.id,
                'bed_number': bs.bed_number,
                'position': bs.position,
                'position_display': bs.get_position_display(),
                'status': bs.status,
                'is_available': bs.status == 'available' and not is_reserved,
                'full_address': bs.full_address,
            })
        return {
            'room_id': room.id,
            'room_number': room.room_number,
            'hostel_name': room.hostel.name,
            'campus': room.hostel.campus,
            'is_reserved': is_reserved,
            'bed_spaces': spaces,
        }

    @staticmethod
    def check_eligibility(student, session: str):
        """Check if student can apply for hostel."""
        from .models import HostelAllocation
        gender = HostelService.get_student_gender(student)
        level = FeeService._get_student_level(student, session)
        fee_clear = FeeService.is_fee_clear(student, session)

        existing = HostelAllocation.objects.filter(
            student=student, session=session,
            status__in=['pending', 'offered', 'accepted', 'allocated']
        ).first()

        return {
            'eligible': fee_clear and gender in ('male', 'female') and not existing,
            'gender': gender,
            'level': level,
            'fee_clear': fee_clear,
            'has_existing': bool(existing),
            'existing_status': existing.get_status_display() if existing else None,
            'reason': (
                'School fees not cleared for this session' if not fee_clear
                else 'Gender not specified on application' if gender not in ('male', 'female')
                else 'You already have an active hostel allocation' if existing
                else None
            ),
        }

    @staticmethod
    @transaction.atomic
    def apply_for_hostel(student, session: str):
        """Student applies for hostel — system auto-assigns and offers immediately.

        Students cannot choose hostel, room, or bed space. The system finds
        the first available bed space matching the student's gender, marks
        it allocated, and creates an 'offered' allocation with a payment
        deadline. No admin approval required.
        """
        from .models import BedSpace, HostelAllocation, HostelRoom, Hostel
        from django.utils import timezone

        eligibility = HostelService.check_eligibility(student, session)
        if not eligibility['eligible']:
            return {'error': eligibility['reason'] or 'Not eligible'}

        gender = eligibility['gender']
        reserved_rooms = HostelService._reserved_room_ids(session)

        # Find first available bed space matching gender
        hostels = Hostel.objects.filter(
            is_active=True, gender__in=[gender, 'mixed']
        ).prefetch_related('rooms__bed_spaces')

        for hostel in hostels:
            for room in hostel.rooms.filter(is_active=True):
                if room.id in reserved_rooms:
                    continue
                for bs in room.bed_spaces.filter(status='available'):
                    # Mark bed space as allocated
                    bs.status = 'allocated'
                    bs.save(update_fields=['status'])

                    allocation = HostelAllocation.objects.create(
                        student=student,
                        session=session,
                        hostel_name=hostel.name,
                        room_number=room.room_number,
                        bed_space=f"Bed {bs.bed_number} {bs.get_position_display()}",
                        bed_space_obj=bs,
                        allocation_type='general',
                        status='offered',
                        allocated_at=timezone.now(),
                        payment_deadline=timezone.now() + timezone.timedelta(days=HOSTEL_PAYMENT_DAYS),
                    )
                    bs.allocation = allocation
                    bs.save(update_fields=['allocation'])

                    return {
                        'success': True,
                        'allocation_id': allocation.id,
                        'message': 'Hostel space assigned — please accept and pay within the deadline',
                    }

        return {'error': 'No bed spaces available for your gender at this time'}

    @staticmethod
    @transaction.atomic
    def apply_for_space(student, bed_space_id: int, session: str):
        """Student applies for a specific bed space (general pool)."""
        from .models import BedSpace, HostelAllocation, HostelRoom

        eligibility = HostelService.check_eligibility(student, session)
        if not eligibility['eligible']:
            return {'error': eligibility['reason'] or 'Not eligible'}

        try:
            bs = BedSpace.objects.select_related('room__hostel').get(id=bed_space_id)
        except BedSpace.DoesNotExist:
            return {'error': 'Bed space not found'}

        if bs.status != 'available':
            return {'error': 'This bed space is no longer available'}

        # Check gender match
        hostel_gender = bs.room.hostel.gender
        student_gender = eligibility['gender']
        if hostel_gender != 'mixed' and hostel_gender != student_gender:
            return {'error': f'This hostel is for {hostel_gender} students only'}

        # Check room not reserved
        if bs.room.id in HostelService._reserved_room_ids(session):
            return {'error': 'This room is reserved and not available for general allocation'}

        # Create allocation as pending (awaiting approval) or directly offered?
        # For general pool, student applies → pending → admin approves → offered
        allocation = HostelAllocation.objects.create(
            student=student,
            session=session,
            hostel_name=bs.room.hostel.name,
            room_number=bs.room.room_number,
            bed_space=f"Bed {bs.bed_number} {bs.get_position_display()}",
            bed_space_obj=bs,
            allocation_type='general',
            status='pending',
        )
        return {'success': True, 'allocation_id': allocation.id, 'message': 'Application submitted'}

    @staticmethod
    @transaction.atomic
    def approve_application(allocation_id: int, approved_by):
        """Admin/supervisor approves a pending application → offers the space."""
        from .models import HostelAllocation, BedSpace
        from django.utils import timezone

        allocation = HostelAllocation.objects.select_related('bed_space_obj__room__hostel').get(id=allocation_id)
        if allocation.status != 'pending':
            return {'error': 'Only pending applications can be approved'}

        bs = allocation.bed_space_obj
        if not bs or bs.status != 'available':
            return {'error': 'Bed space is no longer available'}

        # Mark bed space as allocated (reserved for this student pending payment)
        bs.status = 'allocated'
        bs.allocation = allocation
        bs.save(update_fields=['status', 'allocation'])

        allocation.status = 'offered'
        allocation.allocated_at = timezone.now()
        allocation.payment_deadline = timezone.now() + timezone.timedelta(days=HOSTEL_PAYMENT_DAYS)
        allocation.save(update_fields=['status', 'allocated_at', 'payment_deadline'])

        return {'success': True, 'message': 'Application approved - space offered to student'}

    @staticmethod
    @transaction.atomic
    def reject_application(allocation_id: int, rejected_by, reason=''):
        """Admin rejects a pending application."""
        from .models import HostelAllocation
        allocation = HostelAllocation.objects.get(id=allocation_id)
        if allocation.status != 'pending':
            return {'error': 'Only pending applications can be rejected'}
        allocation.status = 'rejected'
        allocation.save(update_fields=['status'])
        return {'success': True, 'message': 'Application rejected'}

    @staticmethod
    @transaction.atomic
    def student_accept(allocation_id: int, student):
        """Student accepts an offered allocation."""
        from .models import HostelAllocation
        from django.utils import timezone

        allocation = HostelAllocation.objects.get(id=allocation_id, student=student)
        if allocation.status != 'offered':
            return {'error': 'This allocation is not awaiting your response'}

        allocation.status = 'accepted'
        allocation.responded_at = timezone.now()
        allocation.payment_deadline = timezone.now() + timezone.timedelta(days=HOSTEL_PAYMENT_DAYS)
        allocation.save(update_fields=['status', 'responded_at', 'payment_deadline'])
        return {'success': True, 'message': 'Allocation accepted - please pay within 4 days'}

    @staticmethod
    @transaction.atomic
    def student_reject(allocation_id: int, student):
        """Student rejects an offered allocation → space returns to pool."""
        from .models import HostelAllocation, BedSpace
        from django.utils import timezone

        allocation = HostelAllocation.objects.select_related('bed_space_obj').get(id=allocation_id, student=student)
        if allocation.status != 'offered':
            return {'error': 'This allocation is not awaiting your response'}

        # Release the bed space
        bs = allocation.bed_space_obj
        if bs:
            bs.status = 'available'
            bs.allocation = None
            bs.save(update_fields=['status', 'allocation'])

        allocation.status = 'rejected'
        allocation.responded_at = timezone.now()
        allocation.bed_space_obj = None
        allocation.save(update_fields=['status', 'responded_at', 'bed_space_obj'])
        return {'success': True, 'message': 'Allocation rejected - space returned to pool'}

    @staticmethod
    @transaction.atomic
    def confirm_payment(allocation_id: int, reference: str = ''):
        """Confirm hostel fee payment → allocation becomes active."""
        from .models import HostelAllocation
        from django.utils import timezone

        allocation = HostelAllocation.objects.select_related('bed_space_obj').get(id=allocation_id)
        if allocation.status not in ('accepted', 'offered'):
            return {'error': 'Allocation is not in a payable state'}

        if allocation.payment_deadline and timezone.now() > allocation.payment_deadline:
            # Expired - release space
            HostelService._release_space(allocation)
            allocation.status = 'expired'
            allocation.save(update_fields=['status'])
            return {'error': 'Payment deadline has passed - space released'}

        allocation.payment_status = 'paid'
        allocation.paid_at = timezone.now()
        allocation.payment_reference = reference
        allocation.status = 'allocated'
        allocation.save(update_fields=['payment_status', 'paid_at', 'payment_reference', 'status'])
        return {'success': True, 'message': 'Payment confirmed - allocation active'}

    @staticmethod
    def _release_space(allocation):
        """Release bed space back to available pool."""
        from .models import BedSpace
        bs = allocation.bed_space_obj
        if bs:
            bs.status = 'available'
            bs.allocation = None
            bs.save(update_fields=['status', 'allocation'])
        allocation.bed_space_obj = None

    @staticmethod
    def expire_unpaid_allocations(session: str = ''):
        """Expire allocations where payment deadline passed. Call periodically."""
        from .models import HostelAllocation
        from django.utils import timezone

        qs = HostelAllocation.objects.filter(
            status__in=['accepted', 'offered'],
            payment_deadline__lt=timezone.now(),
        )
        if session:
            qs = qs.filter(session=session)

        count = 0
        for allocation in qs:
            HostelService._release_space(allocation)
            allocation.status = 'expired'
            allocation.save(update_fields=['status', 'bed_space_obj'])
            count += 1
        return count

    @staticmethod
    @transaction.atomic
    def auto_allocate_100level(session: str):
        """Auto-allocate bed spaces to 100-level students who paid fees.

        Runs for students with no existing allocation. Assigns first available
        space matching their gender. Creates 'offered' allocations.
        """
        from django.contrib.auth import get_user_model
        from .models import HostelAllocation, BedSpace, HostelRoom, Hostel
        from academics.models import Program

        User = get_user_model()
        students = User.objects.filter(role='student', is_active=True)

        allocated_count = 0
        for student in students:
            # Skip if already has allocation this session
            if HostelAllocation.objects.filter(
                student=student, session=session,
                status__in=['pending', 'offered', 'accepted', 'allocated']
            ).exists():
                continue

            # Check level = 100
            level = FeeService._get_student_level(student, session)
            if level != 100:
                continue

            # Check fee clearance
            if not FeeService.is_fee_clear(student, session):
                continue

            # Get gender
            gender = HostelService.get_student_gender(student)
            if gender not in ('male', 'female'):
                continue

            # Find first available bed space matching gender
            hostels = Hostel.objects.filter(
                is_active=True, gender__in=[gender, 'mixed']
            ).prefetch_related('rooms__bed_spaces')

            reserved_rooms = HostelService._reserved_room_ids(session)

            for hostel in hostels:
                found = False
                for room in hostel.rooms.filter(is_active=True):
                    if room.id in reserved_rooms:
                        continue
                    for bs in room.bed_spaces.filter(status='available'):
                        # Allocate
                        bs.status = 'allocated'
                        bs.save(update_fields=['status'])

                        allocation = HostelAllocation.objects.create(
                            student=student,
                            session=session,
                            hostel_name=hostel.name,
                            room_number=room.room_number,
                            bed_space=f"Bed {bs.bed_number} {bs.get_position_display()}",
                            bed_space_obj=bs,
                            allocation_type='auto_100level',
                            status='offered',
                            allocated_at=timezone.now(),
                            payment_deadline=timezone.now() + timezone.timedelta(days=HOSTEL_PAYMENT_DAYS),
                        )
                        bs.allocation = allocation
                        bs.save(update_fields=['allocation'])
                        allocated_count += 1
                        found = True
                        break
                    if found:
                        break
                if found:
                    break

        return allocated_count

    @staticmethod
    @transaction.atomic
    def manual_allocate(student_id: int, bed_space_id: int, session: str, allocated_by,
                        allocation_type='reserved_manual'):
        """Admin manually allocates a student to a bed space (e.g., reserved room)."""
        from django.contrib.auth import get_user_model
        from .models import BedSpace, HostelAllocation
        from django.utils import timezone

        User = get_user_model()
        try:
            student = User.objects.get(id=student_id, role='student')
            bs = BedSpace.objects.select_related('room__hostel').get(id=bed_space_id)
        except (User.DoesNotExist, BedSpace.DoesNotExist):
            return {'error': 'Student or bed space not found'}

        if bs.status != 'available':
            return {'error': 'Bed space is not available'}

        # Check student has no active allocation
        if HostelAllocation.objects.filter(
            student=student, session=session,
            status__in=['pending', 'offered', 'accepted', 'allocated']
        ).exists():
            return {'error': 'Student already has an active allocation'}

        bs.status = 'allocated'
        bs.save(update_fields=['status'])

        allocation = HostelAllocation.objects.create(
            student=student,
            session=session,
            hostel_name=bs.room.hostel.name,
            room_number=bs.room.room_number,
            bed_space=f"Bed {bs.bed_number} {bs.get_position_display()}",
            bed_space_obj=bs,
            allocation_type=allocation_type,
            status='allocated',
            payment_status='paid',  # Manual allocation assumed paid or bypassed
            paid_at=timezone.now(),
            allocated_at=timezone.now(),
        )
        bs.allocation = allocation
        bs.save(update_fields=['allocation'])

        return {'success': True, 'allocation_id': allocation.id}

    @staticmethod
    def get_allocation_card_data(allocation: 'HostelAllocation'):
        """Get data for the allocation card PDF/display."""
        student = allocation.student
        profile = getattr(student, 'student_profile', None)
        dept = getattr(student, 'department', None)
        if not dept and getattr(student, 'program', None):
            dept = getattr(student.program, 'department', None)
        faculty = getattr(dept, 'faculty', None) if dept else None
        college = getattr(dept, 'college_direct', None) if dept else None

        # Photo: profile_image or application passport
        photo_url = ''
        if getattr(student, 'profile_image', None):
            photo_url = student.profile_image.url
        else:
            try:
                from admissions.models import Application
                app = Application.objects.filter(
                    applicant=student, status='accepted'
                ).order_by('-submitted_at').first()
                if app and app.passport:
                    photo_url = app.passport.url
            except Exception:
                pass

        return {
            'student_name': student.full_name,
            'matric_number': profile.matric_number if profile else '',
            'photo_url': photo_url,
            'department': dept.name if dept else '',
            'faculty': faculty.name if faculty else (college.name if college else ''),
            'session': allocation.session,
            'hostel_name': allocation.hostel_name,
            'campus': allocation.bed_space_obj.room.hostel.campus if allocation.bed_space_obj else '',
            'room_number': allocation.room_number,
            'bed_space': allocation.bed_space,  # Handwritten by warden on physical card
            'allocation_id': allocation.id,
            'allocated_at': allocation.allocated_at.isoformat() if allocation.allocated_at else '',
        }

    @staticmethod
    def get_rules():
        """Get active hostel rules."""
        from .models import HostelRule
        return list(HostelRule.objects.filter(is_active=True).values(
            'id', 'title', 'description', 'penalty', 'category', 'display_order'
        ))
