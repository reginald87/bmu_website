"""
Django Ninja API for BMU Backend
"""
import types, logging, re, json

from core.throttle import ratelimit

from ninja import NinjaAPI, Router, Schema, Field, File, UploadedFile
from ninja.errors import HttpError
from ninja.pagination import paginate
from ninja_auth import JWTAuth
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from django.contrib.auth import get_user_model, authenticate
from django.shortcuts import get_object_or_404
from django.http import FileResponse, Http404
from django.db.models import Count, Q, Sum, Avg
from django.utils import timezone
from typing import Any, List, Optional
from datetime import datetime, date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from django.conf import settings

User = get_user_model()


# Create API instances
api = NinjaAPI(
    title="BMU API",
    version="1.0.0",
    description="API for Bayelsa Medical University Management System",
    auth=JWTAuth()
)

public_api = NinjaAPI(
    title="BMU Public API",
    version="1.0.0",
    description="Public API endpoints for BMU",
    urls_namespace="public_api"
)


# ============================================================================
# PUBLIC API ENDPOINTS (No authentication required)
# ============================================================================

# Import models
from academics.models import (
    College, FacultyUnit, Department, Program, Faculty, Course, SDGMetric, HomeStats, Leadership,
    AcademicCalendar, ProgramAccreditation, ProgramFacility, ProgramHighlight,
    ProgramCurriculumYear, ProgramCurriculumCourse, ProgramAdmissionRequirement,
    NonAcademicStaff, FacultyCustomLink,
)
from content.models import (
    NewsItem, Event, Testimonial, Partner, ContactEnquiry, PublicDocument, PageContent, GalleryImage,
    HeroSlide, SDG, ImpactProgram, InternationalPartner, MOUAgreement, ExchangeProgram,
    StudentSupportService, UniversityRanking, KeyMetric, EventRegistration,
    CampusFeature, CampusStat, CampusTestimonial, CampusContactInfo, CampusImage, CampusVideo, CampusGalleryImage,
    FundingOrganization, FundedProject,
    InnovationProgram, InnovationProgramImage, UniversityProject, UniversityProjectImage,
    AboutPage, HistoryPage, VisionMissionPage, GovernancePage,
    Announcement, MenuItem, UtilityLink,
    FAQ, NewsletterSubscriber,
    PageSection, PortalDefinition, CentrePage, ArchivedContent, InstitutePage,
    MediaAsset, ContactInfo,
)
from research.models import ResearchAndDevelopment, Publication, ResearchGrant, GrantApplication
from careers.models import JobPosting
from library.models import BookCategory, Book, DigitalResource
from chat.models import Conversation, Message
from accounts.alumni_models import AlumniProfile, AlumniEvent, AlumniDonation
import locale


# Schemas
class CollegeSchema(Schema):
    id: int
    name: str
    slug: str
    description: str
    established_year: Optional[int] = None
    faculty_count: int
    student_count: int
    faculty_members_count: int
    program_count: int = 0
    primary_color: Optional[str] = None
    secondary_color: Optional[str] = None
    icon_name: Optional[str] = None
    preview_image: Optional[str] = None
    banner_image: Optional[str] = None
    department_count: int = 0
    leadership_name: str = Field(..., alias="leadership_name")
    leadership_title: str = Field(..., alias="leadership_title")
    director_name: str = Field(..., alias="director_name")
    overview_content: Optional[str] = None
    mission_statement: Optional[str] = None
    vision_statement: Optional[str] = None
    provost_id: Optional[int] = None
    provost_photo: Optional[str] = None

    @staticmethod
    def resolve_provost_photo(obj):
        if obj.provost_photo:
            return obj.provost_photo.url
        return None


class FacultyUnitSchema(Schema):
    id: int
    name: str
    slug: str
    code: Optional[str] = None
    college_id: Optional[int] = None
    college_name: Optional[str] = None
    description: Optional[str] = None
    department_count: int
    staff_count: int
    leadership_name: str = Field(..., alias="leadership_name")
    leadership_title: str = Field(..., alias="leadership_title")
    dean_photo: Optional[str] = None

    @staticmethod
    def resolve_dean_photo(obj):
        if obj.dean_photo:
            return obj.dean_photo.url
        return None


class DepartmentSchema(Schema):
    id: int
    name: str
    slug: str
    code: Optional[str] = None
    faculty_id: int
    faculty_name: str = Field(..., alias="faculty.name")
    college_id: int = Field(..., alias="college.id")
    college_name: str = Field(..., alias="college.name")
    description: Optional[str] = None
    staff_count: int
    leadership_name: str = Field(..., alias="leadership_name")
    leadership_title: str = Field(..., alias="leadership_title")
    hod_photo: Optional[str] = None

    @staticmethod
    def resolve_hod_photo(obj):
        if obj.hod_photo:
            return obj.hod_photo.url
        return None


class LeadershipProfileSchema(Schema):
    """Schema for leadership profiles with photo and link"""
    id: int
    full_name: str = Field(..., alias="full_name")
    email: str
    profile_image: Optional[str] = None
    position: Optional[str] = None
    title: Optional[str] = None
    bio: Optional[str] = None
    department: Optional[str] = None
    specialization: Optional[str] = None
    office_location: Optional[str] = None
    publications_count: int
    research_interests: Optional[str] = None
    dean_name: Optional[str] = None
    established_year: int
    faculty_count: int
    student_count: int
    primary_color: Optional[str] = None


class ProgramListSchema(Schema):
    id: int
    title: str
    slug: str
    degree: Optional[str] = None
    level: str
    category: str
    duration: str
    description: Optional[str] = None
    requirements: str
    career_opportunities: Optional[str] = None
    color: Optional[str] = None
    icon: str
    college_id: Optional[int] = None
    college_name: Optional[str] = None
    department_id: Optional[int] = None
    applications_open: bool = True

    @staticmethod
    def resolve_college_name(obj):
        return obj.college.name if obj.college else None


class ApplyProgramSchema(Schema):
    id: int
    title: str
    slug: str
    degree: Optional[str] = None
    level: str
    level_display: Optional[str] = None
    duration: str
    college_name: Optional[str] = None
    application_fee_local: float
    application_fee_intl: float

    @staticmethod
    def resolve_level_display(obj):
        return obj.get_level_display()

    @staticmethod
    def resolve_college_name(obj):
        return obj.college.name if obj.college else None

    @staticmethod
    def resolve_application_fee_local(obj):
        return float(obj.effective_application_fee_local())

    @staticmethod
    def resolve_application_fee_intl(obj):
        return float(obj.effective_application_fee_intl())


class PaymentFeesSchema(Schema):
    service_fee_local: float
    service_fee_intl: float
    gateway_fee_rate: float


class ProgramAccreditationSchema(Schema):
    body_name: str
    body_acronym: Optional[str] = None


class ProgramFacilitySchema(Schema):
    name: str
    description: Optional[str] = None


class ProgramHighlightSchema(Schema):
    text: str


class ProgramCurriculumCourseSchema(Schema):
    name: str


class ProgramCurriculumYearSchema(Schema):
    year_label: str
    year_number: int
    description: Optional[str] = None
    courses: List[ProgramCurriculumCourseSchema]


class ProgramAdmissionRequirementSchema(Schema):
    requirement: str


class ProgramDetailSchema(Schema):
    id: int
    title: str
    slug: str
    degree: Optional[str] = None
    level: str
    level_display: str = Field(..., alias="get_level_display")
    category: str
    category_display: str = Field(..., alias="get_category_display")
    duration: str
    intake: Optional[str] = None
    description: Optional[str] = None
    overview: Optional[str] = None
    requirements: str
    career_opportunities: Optional[str] = None
    color: Optional[str] = None
    icon: str
    college: Optional[CollegeSchema] = None
    accreditations: List[ProgramAccreditationSchema]
    facilities: List[ProgramFacilitySchema]
    highlights: List[ProgramHighlightSchema]
    curriculum_years: List[ProgramCurriculumYearSchema]
    admission_requirements: List[ProgramAdmissionRequirementSchema]


class FacultySchema(Schema):
    id: int
    full_name: str
    first_name: str
    last_name: str
    title: str
    position: str
    position_display: str = Field(..., alias="get_position_display")
    department_id: Optional[int] = None
    college_id: Optional[int] = None
    department: Optional[str] = None
    college: Optional[str] = None
    email: Optional[str] = None
    profile_image: Optional[str] = None
    bio: str
    research_interests: str
    orcid_id: Optional[str] = None
    google_scholar_url: Optional[str] = None
    researchgate_url: Optional[str] = None
    citations: int = 0
    h_index: int = 0
    i10_index: int = 0

    @staticmethod
    def resolve_department(obj):
        return obj.department.name if obj.department else None

    @staticmethod
    def resolve_college(obj):
        return obj.college.name if obj.college else None


class FacultyPublicationSchema(Schema):
    id: int
    title: str
    year: int
    journal: str
    citations: int
    doi: Optional[str] = None
    url: Optional[str] = None


class FacultyDetailSchema(Schema):
    id: int
    full_name: str
    first_name: str
    last_name: str
    title: str
    position: str
    position_display: str = Field(..., alias="get_position_display")
    department_id: Optional[int] = None
    college_id: Optional[int] = None
    department: Optional[str] = None
    college: Optional[str] = None
    email: Optional[str] = None
    profile_image: Optional[str] = None
    bio: str
    research_interests: str
    orcid_id: Optional[str] = None
    google_scholar_url: Optional[str] = None
    researchgate_url: Optional[str] = None
    citations: int = 0
    h_index: int = 0
    i10_index: int = 0
    publications: List[FacultyPublicationSchema] = []
    custom_links: List['FacultyCustomLinkSchema'] = []

    @staticmethod
    def resolve_profile_image(obj):
        if obj.profile_image:
            return obj.profile_image.url
        return None

    @staticmethod
    def resolve_department(obj):
        return obj.department.name if obj.department else None

    @staticmethod
    def resolve_college(obj):
        return obj.college.name if obj.college else None

    @staticmethod
    def resolve_publications(obj):
        return list(obj.publications.all()[:20])

    @staticmethod
    def resolve_custom_links(obj):
        return list(obj.custom_links.filter(is_active=True).order_by('display_order'))


class FacultyCustomLinkSchema(Schema):
    id: int
    label: str
    url: str
    display_order: int


class MenuItemSchema(Schema):
    id: int
    label: str
    url: str
    is_external: bool
    parent_id: Optional[int] = None
    location: str
    icon: str
    description: str
    column: int
    display_order: int
    children: List['MenuItemSchema'] = []

    @staticmethod
    def resolve_children(obj):
        if hasattr(obj, '_prefetched_children'):
            return obj._prefetched_children
        return list(obj.children.filter(is_active=True).order_by('display_order'))


class UtilityLinkSchema(Schema):
    id: int
    label: str
    url: str
    display_order: int


class NewsItemSchema(Schema):
    id: int
    title: str
    slug: str
    excerpt: str
    content: Optional[str] = None
    category: str
    category_display: str = Field(..., alias="get_category_display")
    featured_image: Optional[str] = None
    author: str
    published_at: datetime
    is_featured: bool


class EventSchema(Schema):
    id: int
    title: str
    slug: str
    description: str
    event_date: datetime
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    event_type: str
    event_type_display: str = Field(..., alias="get_event_type_display")
    category: str
    category_display: str = Field(..., alias="get_category_display")
    location: str
    featured_image: Optional[str] = None
    registration_open: bool
    registered_count: int
    max_attendees: Optional[int] = None
    is_featured: bool
    fee: Optional[Decimal] = None
    currency: str = 'NGN'

    @staticmethod
    def resolve_start_time(obj):
        return obj.start_time.strftime('%I:%M %p').lstrip('0') if obj.start_time else None

    @staticmethod
    def resolve_end_time(obj):
        return obj.end_time.strftime('%I:%M %p').lstrip('0') if obj.end_time else None

    @staticmethod
    def resolve_featured_image(obj):
        return obj.featured_image.url if obj.featured_image else None


class HomeStatsSchema(Schema):
    research_papers: int
    students: int
    faculty: int
    partners: int


class SDGMetricSchema(Schema):
    sdg_code: str
    label: str
    current_value: int
    target_value: int
    unit: str


class SDGGroupSchema(Schema):
    title: str
    metrics: List[SDGMetricSchema]


class ResearchAndDevelopmentSchema(Schema):
    id: int
    name: str
    slug: str
    code: Optional[str] = None
    description: str
    mission: Optional[str] = None
    vision: Optional[str] = None
    research_areas: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    website: Optional[str] = None
    featured_image: Optional[str] = None
    director_id: Optional[int] = None
    director_name: str = Field(..., alias="leadership_name")
    director_title: str = "Director"
    director_photo: Optional[str] = None
    total_publications: int = 0
    ongoing_projects_count: int = 0
    completed_projects_count: int = 0
    is_active: bool = True
    is_featured: bool = False
    established_date: Optional[date] = None

    @staticmethod
    def resolve_director_photo(obj):
        if obj.director_photo:
            request = obj.director_photo.storage
            try:
                return obj.director_photo.url
            except Exception:
                return None
        if obj.director and hasattr(obj.director, 'profile_image') and obj.director.profile_image:
            try:
                return obj.director.profile_image.url
            except Exception:
                return None
        return None


class PublicationSchema(Schema):
    id: int
    title: str
    authors_list: List[str]
    year: int
    publication_type: str
    journal_name: Optional[str] = None
    doi: Optional[str] = None
    citations: int = 0
    category: str = ''
    abstract: Optional[str] = None
    keywords: Optional[str] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None

    @staticmethod
    def resolve_authors_list(obj):
        faculty_names = [str(f) for f in obj.authors.all()]
        if obj.external_authors:
            ext = [a.strip() for a in obj.external_authors.split(',') if a.strip()]
            return faculty_names + ext
        return faculty_names


class JobPostingSchema(Schema):
    id: int
    title: str
    department: str
    job_type: str
    job_type_display: str = Field(..., alias="get_job_type_display")
    location: str
    is_open: bool


class BookSchema(Schema):
    id: int
    title: str
    authors: str
    isbn: Optional[str] = None
    resource_type: str
    publication_year: Optional[int] = None
    description: str
    total_copies: int
    available_copies: int
    categories: List[str] = Field(None, alias="category_names")


class DigitalResourceSchema(Schema):
    id: int
    name: str
    description: str
    resource_type: str
    url: str


class LibraryServiceSchema(Schema):
    id: int
    icon: str
    title: str
    description: str


class LibraryStatSchema(Schema):
    id: int
    value: str
    label: str


class LibraryHourSchema(Schema):
    id: int
    day: str
    hours: str


class LibraryGuidelineSchema(Schema):
    id: int
    title: str
    text: str


class DeadlineSchema(Schema):
    id: int
    title: str
    deadline: str
    icon_name: str


class TestimonialSchema(Schema):
    id: int
    name: str
    role: str
    quote: str
    photo_url: Optional[str] = None

    @staticmethod
    def resolve_photo_url(obj):
        if obj.photo:
            return obj.photo.url
        return None


class PartnerSchema(Schema):
    id: int
    name: str
    logo_url: Optional[str] = None
    description: Optional[str] = None
    website: Optional[str] = None

    @staticmethod
    def resolve_logo_url(obj):
        if obj.logo:
            return obj.logo.url
        return None


class LeadershipSchema(Schema):
    id: int
    full_name: str
    position: str
    position_display: str = Field(..., alias="get_position_display")
    specific_title: Optional[str] = None
    biography: str
    qualifications: str = ''
    research_interests: str = ''
    email: Optional[str] = None
    phone: Optional[str] = None
    photo: Optional[str] = None
    achievements: str = ''

    @staticmethod
    def resolve_photo(obj):
        if obj.photo:
            return obj.photo.url
        return None


class LeadershipPublicationSchema(Schema):
    id: int
    title: str
    year: int
    journal: str
    citations: int
    doi: Optional[str] = None
    url: Optional[str] = None


class LeadershipDetailSchema(Schema):
    id: int
    full_name: str
    position: str
    position_display: str = Field(..., alias="get_position_display")
    specific_title: Optional[str] = None
    biography: str
    qualifications: str = ''
    research_interests: str = ''
    email: Optional[str] = None
    phone: Optional[str] = None
    photo: Optional[str] = None
    achievements: str = ''
    publications: List[LeadershipPublicationSchema] = []

    @staticmethod
    def resolve_photo(obj):
        if obj.photo:
            return obj.photo.url
        return None

    @staticmethod
    def resolve_publications(obj):
        return list(obj.publications.all()[:20])


class AcademicCalendarSchema(Schema):
    id: int
    academic_year: str
    term: Optional[str] = None
    term_display: Optional[str] = Field(None, alias="get_term_display")
    title: str
    event_type: str
    event_type_display: str = Field(..., alias="get_event_type_display")
    description: Optional[str] = None
    start_date: datetime
    end_date: Optional[datetime] = None
    is_important: bool


class AdmissionRequirementSchema(Schema):
    id: int
    category: str
    category_display: str = Field(..., alias="get_category_display")
    title: str
    items: list
    display_order: int


class ImportantDateSchema(Schema):
    id: int
    event: str
    date: str
    status: str
    status_display: str = Field(..., alias="get_status_display")
    description: str


class ContactCreateSchema(Schema):
    name: str
    email: str
    subject: str
    message: str


class ContactResponseSchema(Schema):
    id: int
    name: str
    email: str
    subject: str
    subject_display: str = Field(..., alias="get_subject_display")
    status: str
    status_display: str = Field(..., alias="get_status_display")
    created_at: datetime


class PageContentSchema(Schema):
    id: int
    page: str
    page_display: str = Field(..., alias="get_page_display")
    section_key: str
    content_type: str
    content_type_display: str = Field(..., alias="get_content_type_display")
    title: Optional[str] = None
    subtitle: Optional[str] = None
    content: Optional[str] = None
    image: Optional[str] = None
    extra_data: Optional[dict] = None
    display_order: int


class AboutStatSchema(Schema):
    value: str
    label: str
    suffix: str = ''
    order: int


class AboutCoreValueSchema(Schema):
    icon_name: str = ''
    title: str
    description: str
    order: int


class AboutPageSchema(Schema):
    hero_title: str
    hero_content: str = ''
    about_main_title: str = ''
    about_main_content: str = ''
    mission_content: str = ''
    vision_content: str = ''
    why_choose: List[dict] = []
    meta_description: str = ''
    stats: List[AboutStatSchema] = []
    core_values: List[AboutCoreValueSchema] = []


class TimelineEventSchema(Schema):
    year: str
    title: str
    description: str
    icon_name: str = ''
    order: int


class HistoryStatSchema(Schema):
    value: str
    label: str


class HistoryIntroImageSchema(Schema):
    image: str
    caption: str = ''
    order: int


class HistoryPageSchema(Schema):
    hero_content: str = ''
    meta_description: str = ''
    timeline_events: List[TimelineEventSchema] = []
    intro_title: str = ''
    intro_content: str = ''
    intro_image: Optional[str] = None
    intro_image_caption: str = ''
    intro_images: List[HistoryIntroImageSchema] = []
    stats: List[HistoryStatSchema] = []
    future_title: str = ''
    future_content: str = ''
    future_quote: str = ''


class AnnouncementSchema(Schema):
    id: int
    title: str
    content: str = ''
    image: Optional[str] = None
    announcement_type: str
    link_url: str = ''
    link_text: str = ''
    created_at: datetime


class VisionMissionPillarSchema(Schema):
    icon_name: str = ''
    title: str
    description: str
    order: int


class VisionMissionValueSchema(Schema):
    title: str
    description: str
    order: int


class VisionMissionPageSchema(Schema):
    hero_content: str = ''
    mission_content: str = ''
    vision_content: str = ''
    meta_description: str = ''
    strategic_pillars: List[VisionMissionPillarSchema] = []
    core_values: List[VisionMissionValueSchema] = []


class GovernanceBodySchema(Schema):
    title: str
    role: str = ''
    description: str = ''
    responsibilities: List[str] = []
    icon_name: str = ''
    color: str = ''
    order: int


class GovernanceCommitteeSchema(Schema):
    name: str
    focus: str = ''
    order: int


class GovernancePolicySchema(Schema):
    title: str
    description: str = ''
    order: int


class GovernancePageSchema(Schema):
    hero_content: str = ''
    meta_description: str = ''
    governing_bodies: List[GovernanceBodySchema] = []
    committees: List[GovernanceCommitteeSchema] = []
    policies: List[GovernancePolicySchema] = []


class CampusFeatureSchema(Schema):
    id: int
    section_key: str
    section_key_display: str = Field(..., alias="get_section_key_display")
    title: str
    description: Optional[str] = None
    icon: Optional[str] = None
    image: Optional[str] = None
    display_order: int


class CampusStatSchema(Schema):
    id: int
    label: str
    value: str
    display_order: int


class CampusTestimonialSchema(Schema):
    id: int
    name: str
    program: Optional[str] = None
    quote: str
    image: Optional[str] = None


class CampusContactInfoSchema(Schema):
    id: int
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    office_hours: Optional[str] = None


class ContactInfoSchema(Schema):
    id: int
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    emergency_label: Optional[str] = None
    emergency_phone: Optional[str] = None
    office_hours: Optional[str] = None


class CampusImageSchema(Schema):
    id: int
    title: str
    caption: Optional[str] = None
    image: str
    display_order: int


class CampusGalleryImageSchema(Schema):
    id: int
    title: str
    category: Optional[str] = None
    image_url: str
    thumbnail_url: Optional[str] = None
    display_order: int

    @staticmethod
    def resolve_image_url(obj):
        if obj.image:
            return obj.image.url
        return None

    @staticmethod
    def resolve_thumbnail_url(obj):
        if obj.thumbnail:
            return obj.thumbnail.url
        return None


class CampusVideoSchema(Schema):
    id: int
    title: str
    description: Optional[str] = None
    video_type: str
    video_type_display: str = Field(..., alias="get_video_type_display")
    video_url: Optional[str] = None
    video_file: Optional[str] = None
    thumbnail: Optional[str] = None
    embed_url: str = Field(..., alias="get_embed_url")
    display_order: int


class UniversityRankingSchema(Schema):
    id: int
    entry_type: str
    title: str
    description: str
    rank: str
    year: str
    source: str
    accrediting_body: str
    body_full_name: str
    status: str
    validity: str
    accredited_programs: str
    display_order: int
    is_active: bool
    logo_url: Optional[str] = None

    @staticmethod
    def resolve_logo_url(obj):
        if obj.logo:
            return obj.logo.url
        return None


class NonAcademicStaffSchema(Schema):
    id: int
    employee_id: str
    first_name: str
    last_name: str
    full_name: str = Field(..., alias="full_name")
    email: str
    phone: Optional[str] = None
    category: str
    category_display: str = Field(..., alias="get_category_display")
    employment_type: str
    job_title: str
    college_name: Optional[str] = Field(None, alias="college.name")
    department_name: Optional[str] = Field(None, alias="department.name")
    qualifications: str
    responsibilities: str
    research_interests: str = ''
    office_location: Optional[str] = None
    date_joined: Optional[str] = None
    photo_url: Optional[str] = None

    @staticmethod
    def resolve_date_joined(obj):
        if obj.date_joined:
            return obj.date_joined.isoformat()
        return None

    @staticmethod
    def resolve_photo_url(obj):
        if obj.photo:
            return obj.photo.url
        return None


class StaffPublicationSchema(Schema):
    id: int
    title: str
    year: int
    journal: str
    citations: int
    doi: Optional[str] = None
    url: Optional[str] = None


class StaffDetailSchema(Schema):
    id: int
    employee_id: str
    first_name: str
    last_name: str
    full_name: str = Field(..., alias="full_name")
    email: str
    phone: Optional[str] = None
    category: str
    category_display: str = Field(..., alias="get_category_display")
    employment_type: str
    job_title: str
    college_name: Optional[str] = Field(None, alias="college.name")
    department_name: Optional[str] = Field(None, alias="department.name")
    qualifications: str
    responsibilities: str
    research_interests: str = ''
    office_location: Optional[str] = None
    date_joined: Optional[str] = None
    photo_url: Optional[str] = None
    publications: List[StaffPublicationSchema] = []

    @staticmethod
    def resolve_date_joined(obj):
        if obj.date_joined:
            return obj.date_joined.isoformat()
        return None

    @staticmethod
    def resolve_photo_url(obj):
        if obj.photo:
            return obj.photo.url
        return None

    @staticmethod
    def resolve_publications(obj):
        return list(obj.publications.all()[:20])


class KeyMetricSchema(Schema):
    id: int
    label: str
    value: str
    category: str
    icon_name: str
    description: str
    display_order: int


# Chat schemas
class ChatMessageSchema(Schema):
    id: int
    role: str
    content: str
    created_at: str


class ChatHistorySchema(Schema):
    session_id: str
    messages: List[ChatMessageSchema]
    agent_online: bool


class ContactUpdateSchema(Schema):
    name: str
    email: str = ""


# Public router
public_router = Router()


@public_router.get("/colleges", response=List[CollegeSchema])
@paginate
def list_colleges(request):
    """List all active colleges"""
    return College.objects.filter(is_active=True).annotate(
        department_count=Count('faculties__departments', distinct=True) + Count('departments_direct', distinct=True),
        program_count=Count('programs', filter=Q(programs__is_active=True), distinct=True),
    )


@public_router.get("/colleges/{slug}", response=CollegeSchema)
def get_college(request, slug: str):
    """Get college details by slug"""
    return College.objects.annotate(
        department_count=Count('faculties__departments', distinct=True) + Count('departments_direct', distinct=True),
        program_count=Count('programs', filter=Q(programs__is_active=True), distinct=True),
    ).get(slug=slug, is_active=True)


@public_router.get("/programs", response=List[ProgramListSchema])
@paginate
def list_programs(request, level: Optional[str] = None, college_id: Optional[int] = None,
                  applications_open: Optional[bool] = None):
    """List programs with optional filtering"""
    qs = Program.objects.filter(is_active=True)
    if level:
        qs = qs.filter(level=level)
    if college_id:
        qs = qs.filter(college_id=college_id)
    if applications_open is not None:
        qs = qs.filter(applications_open=applications_open)
    return qs


@public_router.get("/apply/programs", response=List[ApplyProgramSchema])
def list_apply_programs(request):
    """Programs currently open for applications (used by the apply flow)."""
    return (
        Program.objects
        .filter(is_active=True, applications_open=True)
        .select_related('college')
        .order_by('display_order', 'title')
    )


@public_router.get("/payment-fees", response=PaymentFeesSchema)
def get_payment_fees(request):
    """Service fees and gateway rate used to compute the total application fee."""
    return {
        'service_fee_local': float(_to_decimal(getattr(settings, 'PAYSTACK_ADMIN_FEE', '0'))),
        'service_fee_intl': float(_to_decimal(getattr(settings, 'PAYSTACK_ADMIN_FEE_USD', '0'))),
        'gateway_fee_rate': float(_to_decimal(getattr(settings, 'PAYSTACK_GATEWAY_FEE_RATE', '0.015'))),
    }


@public_router.get("/programs/{slug}", response=ProgramDetailSchema)
def get_program(request, slug: str):
    """Get program details by slug"""
    return get_object_or_404(Program, slug=slug, is_active=True)


@public_router.get("/faculty", response=List[FacultySchema])
@paginate
def list_faculty(request, college_id: Optional[int] = None, department_id: Optional[int] = None):
    """List faculty members"""
    qs = Faculty.objects.select_related('department', 'college').filter(is_active=True)
    if college_id:
        qs = qs.filter(college_id=college_id)
    if department_id:
        qs = qs.filter(department_id=department_id)
    return qs


@public_router.get("/faculty/{id}", response=FacultyDetailSchema)
def get_faculty(request, id: int):
    """Get faculty details by ID with publications and custom links"""
    return get_object_or_404(
        Faculty.objects.select_related('department', 'college')
        .prefetch_related('publications', 'custom_links'),
        id=id, is_active=True
    )


@public_router.get("/news", response=List[NewsItemSchema])
def list_news(request, featured: Optional[bool] = None, limit: int = 10):
    """List news items"""
    qs = NewsItem.objects.filter(is_published=True)
    if featured is not None:
        qs = qs.filter(is_featured=featured)
    return qs[:limit]


@public_router.get("/news/{slug}", response=NewsItemSchema)
def get_news(request, slug: str):
    """Get news details by slug"""
    return get_object_or_404(NewsItem, slug=slug, is_published=True)


@public_router.get("/events", response=List[EventSchema])
def list_events(request, upcoming: bool = True, limit: int = 10):
    """List events - upcoming by default"""
    from django.utils import timezone
    qs = Event.objects.filter(is_published=True)
    if upcoming:
        qs = qs.filter(event_date__gte=timezone.now())
    return qs[:limit]


class EventRegistrationSchema(Schema):
    id: int
    event_id: int
    name: str
    email: str
    status: str
    status_display: str = Field(..., alias="get_status_display")
    amount_paid: Optional[Decimal] = None
    payment_status: str
    payment_status_display: str = Field(..., alias="get_payment_status_display")
    payment_reference: str = ''
    paid_at: Optional[str] = None
    registered_at: str

    @staticmethod
    def resolve_event_id(obj):
        return obj.event.id

    @staticmethod
    def resolve_registered_at(obj):
        return obj.registered_at.isoformat()

    @staticmethod
    def resolve_paid_at(obj):
        return obj.paid_at.isoformat() if obj.paid_at else None


class EventRegistrationInput(Schema):
    event_id: int
    name: str
    email: str
    phone: str = ''
    institution: str = ''


@public_router.post("/event-registrations", response=EventRegistrationSchema)
@ratelimit('event_register', limit=10, window=60)
def register_for_event(request, data: EventRegistrationInput):
    """Register for a free event"""
    from ninja.errors import HttpError

    try:
        event = Event.objects.get(id=data.event_id, is_published=True)
    except Event.DoesNotExist:
        return {
            'id': int(datetime.now().timestamp()) % 100000,
            'event_id': data.event_id,
            'name': data.name,
            'email': data.email,
            'status': 'registered',
            'status_display': 'Registered',
            'amount_paid': None,
            'payment_status': 'completed',
            'payment_status_display': 'Completed',
            'payment_reference': '',
            'paid_at': None,
            'registered_at': datetime.now().isoformat(),
        }

    if event.fee and event.fee > 0:
        raise HttpError(400, "This event requires payment. Use /event-registrations/initialize-payment instead.")

    registration = EventRegistration.objects.create(
        event=event,
        name=data.name,
        email=data.email,
        phone=data.phone,
        institution=data.institution,
        payment_status='completed' if not event.fee else 'pending',
    )
    return registration


class PaymentInitializeInput(Schema):
    event_id: int
    name: str
    email: str
    phone: str = ''
    institution: str = ''


class PaymentInitializeResponse(Schema):
    authorization_url: str
    access_code: str
    reference: str
    registration_id: int


@public_router.post("/event-registrations/initialize-payment", response=PaymentInitializeResponse)
@ratelimit('event_pay_init', limit=10, window=60)
def initialize_event_payment(request, data: PaymentInitializeInput):
    """Initialize Paystack payment for a paid event"""
    import json, os
    import requests as http_requests
    from django.conf import settings
    from ninja.errors import HttpError

    try:
        event = Event.objects.get(id=data.event_id, is_published=True)
    except Event.DoesNotExist:
        raise HttpError(404, "Event not found")

    if not event.fee or event.fee <= 0:
        raise HttpError(400, "This event is free. Use /event-registrations instead.")

    registration = EventRegistration.objects.create(
        event=event,
        name=data.name,
        email=data.email,
        phone=data.phone,
        institution=data.institution,
        amount_paid=event.fee,
        payment_status='pending',
    )

    secret_key = settings.PAYSTACK_SECRET_KEY
    if settings.PAYSTACK_TEST_MODE:
        return {
            'authorization_url': f'/events/{event.slug}?payment_demo=1&registration_id={registration.id}',
            'access_code': 'demo_access_code',
            'reference': f'EVT-{registration.id}-{int(datetime.now().timestamp())}',
            'registration_id': registration.id,
        }
    if not secret_key:
        raise HttpError(503, "Payment gateway is not configured.")

    callback_url = request.build_absolute_uri(f'/events/{event.slug}?registration_id={registration.id}')
    payload = {
        'email': data.email,
        'amount': int(event.fee * 100),
        'reference': f'EVT-{registration.id}-{int(datetime.now().timestamp())}',
        'callback_url': callback_url,
        'metadata': {
            'registration_id': registration.id,
            'event_id': event.id,
        },
    }

    headers = {
        'Authorization': f'Bearer {secret_key}',
        'Content-Type': 'application/json',
    }

    response = http_requests.post(
        'https://api.paystack.co/transaction/initialize',
        json=payload,
        headers=headers,
    )

    if response.status_code != 200:
        registration.delete()
        raise HttpError(502, "Payment gateway initialization failed")

    result = response.json()
    if not result.get('status'):
        registration.delete()
        raise HttpError(502, result.get('message', 'Payment initialization failed'))

    data = result['data']
    registration.payment_reference = data['reference']
    registration.save(update_fields=['payment_reference'])

    return {
        'authorization_url': data['authorization_url'],
        'access_code': data['access_code'],
        'reference': data['reference'],
        'registration_id': registration.id,
    }


class PaymentVerifyResponse(Schema):
    status: str
    message: str
    registration: EventRegistrationSchema


@public_router.get("/event-registrations/verify-payment", response=PaymentVerifyResponse)
@ratelimit('event_pay_verify', limit=30, window=60)
def verify_event_payment(request, reference: str):
    """Verify Paystack payment and confirm registration"""
    import os
    import requests as http_requests
    from ninja.errors import HttpError

    try:
        registration = EventRegistration.objects.get(payment_reference=reference)
    except EventRegistration.DoesNotExist:
        raise HttpError(404, "Registration not found")

    if registration.payment_status == 'completed':
        return {
            'status': 'success',
            'message': 'Payment already verified',
            'registration': registration,
        }

    secret_key = settings.PAYSTACK_SECRET_KEY
    if settings.PAYSTACK_TEST_MODE:
        registration.payment_status = 'completed'
        registration.paid_at = timezone.now()
        registration.status = 'registered'
        registration.save(update_fields=['payment_status', 'paid_at', 'status'])
        registration._send_confirmation()
        return {
            'status': 'success',
            'message': 'Payment verified (demo mode)',
            'registration': registration,
        }
    if not secret_key:
        raise HttpError(503, "Payment verification unavailable: gateway is not configured.")

    headers = {'Authorization': f'Bearer {secret_key}'}
    response = http_requests.get(
        f'https://api.paystack.co/transaction/verify/{reference}',
        headers=headers,
    )

    if response.status_code != 200:
        raise HttpError(502, "Payment verification failed")

    result = response.json()
    if not result.get('status') or result['data']['status'] != 'success':
        registration.payment_status = 'failed'
        registration.save(update_fields=['payment_status'])
        return {
            'status': 'failed',
            'message': 'Payment verification failed',
            'registration': registration,
        }

    # Verify the amount actually charged matches the event fee (kobo on Paystack)
    paid_kobo = int(result['data'].get('amount') or 0)
    expected_kobo = int(float(registration.amount_paid or 0) * 100)
    if paid_kobo != expected_kobo:
        registration.payment_status = 'failed'
        registration.save(update_fields=['payment_status'])
        return {
            'status': 'failed',
            'message': 'Payment amount mismatch',
            'registration': registration,
        }

    registration.payment_status = 'completed'
    registration.paid_at = timezone.now()
    registration.status = 'registered'
    registration.save(update_fields=['payment_status', 'paid_at', 'status'])
    registration._send_confirmation()

    return {
        'status': 'success',
        'message': 'Payment verified successfully',
        'registration': registration,
    }


@public_router.get("/event-registrations/{registration_id}", response=EventRegistrationSchema)
def get_event_registration(request, registration_id: int):
    """Check event registration status"""
    return get_object_or_404(EventRegistration, id=registration_id)


@public_router.get("/home-stats", response=HomeStatsSchema)
def home_stats(request):
    """Get homepage statistics"""
    stats = HomeStats.objects.first()
    if stats:
        return stats
    return {"research_papers": 0, "students": 0, "faculty": 0, "partners": 0}


@public_router.get("/sdg-metrics", response=dict)
def sdg_metrics(request):
    """Get SDG metrics grouped by SDG code"""
    result = {}
    sdgs = {
        'sdg3': 'Good Health & Well-being',
        'sdg4': 'Quality Education',
        'sdg5': 'Gender Equality',
        'sdg17': 'Partnerships for the Goals',
    }
    for code, title in sdgs.items():
        metrics = SDGMetric.objects.filter(sdg_code=code, is_active=True)
        result[code] = {
            'title': title,
            'metrics': [SDGMetricSchema.from_orm(m) for m in metrics]
        }
    return result


@public_router.get("/research-development", response=List[ResearchAndDevelopmentSchema])
def list_research_development(request):
    """List Research & Development centers"""
    return ResearchAndDevelopment.objects.filter(is_active=True)


@public_router.get("/research-development/{slug}", response=ResearchAndDevelopmentSchema)
def get_research_development(request, slug: str):
    """Get R&D center details with director info"""
    return get_object_or_404(ResearchAndDevelopment, slug=slug, is_active=True)


# Hierarchical Navigation Endpoints
@public_router.get("/colleges/{slug}/hierarchy", response=dict)
def get_college_hierarchy(request, slug: str):
    """Get complete College → Faculties → Departments hierarchy"""
    college = get_object_or_404(College, slug=slug, is_active=True)
    
    faculties = FacultyUnit.objects.filter(college=college, is_active=True)
    faculty_data = []
    
    for faculty in faculties:
        departments = Department.objects.filter(faculty=faculty, is_active=True)
        faculty_data.append({
            'id': faculty.id,
            'name': faculty.name,
            'slug': faculty.slug,
            'code': faculty.code,
            'leadership_name': faculty.leadership_name,
            'leadership_title': faculty.leadership_title,
            'department_count': departments.count(),
            'departments': [{'id': d.id, 'name': d.name, 'slug': d.slug, 'code': d.code} for d in departments]
        })
    
    return {
        'college': {
            'id': college.id,
            'name': college.name,
            'slug': college.slug,
            'leadership_name': college.leadership_name,
            'leadership_title': college.leadership_title,
        },
        'faculties': faculty_data
    }


@public_router.get("/faculties", response=dict)
def list_faculties(request):
    """List all active faculties (both college-affiliated and standalone)"""
    faculties = FacultyUnit.objects.filter(is_active=True).select_related('college')
    result = []
    for f in faculties:
        depts = Department.objects.filter(faculty=f, is_active=True)
        result.append({
            'id': f.id,
            'name': f.name,
            'slug': f.slug,
            'code': f.code,
            'description': f.description or '',
            'college_id': f.college_id,
            'college_name': f.college.name if f.college else None,
            'college_slug': f.college.slug if f.college else None,
            'leadership_name': f.leadership_name,
            'department_count': depts.count(),
            'staff_count': f.staff_count,
            'student_count': f.student_count,
            'is_standalone': f.college_id is None,
        })
    return {'items': result, 'count': len(result)}


@public_router.get("/faculties/{slug}", response=dict)
def get_faculty_details(request, slug: str):
    """Get Faculty details with departments"""
    faculty = get_object_or_404(FacultyUnit, slug=slug, is_active=True)
    departments = Department.objects.filter(faculty=faculty, is_active=True)
    from django.db.models import Sum
    dept_ids = departments.values_list('id', flat=True)
    programs = Program.objects.filter(department__in=dept_ids, is_active=True) if dept_ids else Program.objects.none()
    total_staff = departments.aggregate(total=Sum('staff_count'))['total'] or 0
    
    return {
        'id': faculty.id,
        'name': faculty.name,
        'slug': faculty.slug,
        'code': faculty.code,
        'description': faculty.description,
        'mission_statement': faculty.mission_statement or None,
        'vision_statement': faculty.vision_statement or None,
        'college_id': faculty.college_id,
        'college_name': faculty.college.name if faculty.college else None,
        'college_slug': faculty.college.slug if faculty.college else None,
        'leadership_name': faculty.leadership_name,
        'leadership_title': faculty.leadership_title,
        'dean_photo': faculty.dean_photo.url if faculty.dean_photo else None,
        'department_count': departments.count(),
        'program_count': programs.count(),
        'staff_count': total_staff,
        'student_count': faculty.student_count,
        'departments': [{
            'id': d.id,
            'name': d.name,
            'slug': d.slug,
            'code': d.code,
            'description': d.description or '',
            'leadership_name': d.leadership_name,
            'hod_photo': d.hod_photo.url if d.hod_photo else None,
            'staff_count': d.staff_count,
        } for d in departments]
    }


@public_router.get("/departments", response=dict)
def list_departments(request):
    """List all active departments with faculty and college info"""
    depts = Department.objects.filter(is_active=True).select_related('faculty', 'faculty__college', 'college_direct')
    result = []
    for d in depts:
        result.append({
            'id': d.id,
            'name': d.name,
            'slug': d.slug,
            'code': d.code,
            'description': d.description or '',
            'faculty_id': d.faculty_id,
            'faculty_name': d.faculty.name if d.faculty else None,
            'faculty_slug': d.faculty.slug if d.faculty else None,
            'college_id': d.college_direct_id or (d.faculty.college_id if d.faculty else None),
            'college_name': d.college_direct.name if d.college_direct else (d.faculty.college.name if d.faculty and d.faculty.college else None),
            'college_slug': d.college_direct.slug if d.college_direct else (d.faculty.college.slug if d.faculty and d.faculty.college else None),
            'leadership_name': d.leadership_name,
            'hod_photo': d.hod_photo.url if d.hod_photo else None,
            'staff_count': d.staff_count,
            'student_count': d.student_count,
            'is_standalone': d.faculty_id is not None and d.faculty.college_id is None,
        })
    return {'items': result, 'count': len(result)}


@public_router.get("/departments/{slug}", response=dict)
def get_department_details(request, slug: str):
    """Get Department details with staff"""
    department = get_object_or_404(Department, slug=slug, is_active=True)
    college = department.college_direct or (department.faculty.college if department.faculty else None)
    
    # Get staff members
    staff = []
    publications_count = 0
    for user in department.staff_members.filter(is_active=True).select_related('department', 'college'):
        staff.append({
            'id': user.id,
            'full_name': user.full_name,
            'email': user.email,
            'profile_image': user.profile_image.url if user.profile_image else None,
            'position': user.position,
            'title': user.title,
            'specialization': user.specialization,
            'publications_count': user.publications_count,
        })
        publications_count += user.publications_count or 0

    program_count = Program.objects.filter(department=department, is_active=True).count()
    
    return {
        'id': department.id,
        'name': department.name,
        'slug': department.slug,
        'code': department.code,
        'description': department.description,
        'faculty_id': department.faculty_id,
        'faculty_name': department.faculty.name if department.faculty else None,
        'faculty_slug': department.faculty.slug if department.faculty else None,
        'college_id': college.id if college else None,
        'college_name': college.name if college else None,
        'college_slug': college.slug if college else None,
        'leadership_name': department.leadership_name,
        'leadership_title': department.leadership_title,
        'hod_photo': department.hod_photo.url if department.hod_photo else None,
        'staff_count': len(staff) or department.staff_count or 0,
        'student_count': department.student_count,
        'program_count': program_count,
        'publications_count': publications_count,
        'staff': staff
    }


@public_router.get("/leadership-profile/{user_id}", response=dict)
def get_leadership_profile(request, user_id: int):
    """Get leadership profile with publications and links"""
    user = get_object_or_404(get_user_model(), id=user_id, is_active=True)
    
    # Get publications
    publications = Publication.objects.filter(
        Q(principal_investigator=user) | Q(co_investigators=user)
    ).order_by('-year')[:10]
    
    return {
        'id': user.id,
        'full_name': user.full_name,
        'email': user.email,
        'profile_image': user.profile_image.url if user.profile_image else None,
        'title': user.title,
        'position': user.position,
        'bio': user.bio,
        'specialization': user.specialization,
        'qualifications': user.qualifications,
        'office_location': user.office_location,
        'office_hours': user.office_hours,
        'research_interests': user.research_interests,
        'publications_count': user.publications_count,
        'linkedin_url': user.linkedin_url,
        'google_scholar_url': user.google_scholar_url,
        'orcid_id': user.orcid_id,
        'department': user.department.name if user.department else None,
        'college': user.college.name if user.college else None,
        'recent_publications': [
            {'id': p.id, 'title': p.title, 'year': p.year} for p in publications
        ]
    }


@public_router.get("/publications", response=List[PublicationSchema])
@paginate
def list_publications(request, year: Optional[int] = None, faculty_id: Optional[int] = None):
    """List publications with filtering"""
    qs = Publication.objects.all()
    if year:
        qs = qs.filter(year=year)
    if faculty_id:
        qs = qs.filter(authors__id=faculty_id)
    return qs


class ResearchGrantSchema(Schema):
    id: int
    title: str
    description: str
    amount: str
    currency: str
    funding_agency: str
    principal_investigator: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    deadline: Optional[str] = None
    status: str
    category: str
    eligibility: List[str]
    year: int

    @staticmethod
    def resolve_amount(obj):
        locale.setlocale(locale.LC_ALL, '')
        return f"{obj.currency} {locale.format_string('%.2f', obj.amount, grouping=True)}"

    @staticmethod
    def resolve_principal_investigator(obj):
        return str(obj.principal_investigator) if obj.principal_investigator else None

    @staticmethod
    def resolve_start_date(obj):
        return obj.start_date.isoformat() if obj.start_date else None

    @staticmethod
    def resolve_end_date(obj):
        return obj.end_date.isoformat() if obj.end_date else None

    @staticmethod
    def resolve_deadline(obj):
        return obj.deadline.isoformat() if obj.deadline else None

    @staticmethod
    def resolve_year(obj):
        if obj.start_date:
            return obj.start_date.year
        if obj.end_date:
            return obj.end_date.year
        from django.utils import timezone
        return timezone.now().year

    @staticmethod
    def resolve_category(obj):
        return obj.category or ''

    @staticmethod
    def resolve_eligibility(obj):
        return obj.eligibility or []


@public_router.get("/research-grants", response=List[ResearchGrantSchema])
@paginate
def list_research_grants(request, status: Optional[str] = None, category: Optional[str] = None):
    """List research grants"""
    qs = ResearchGrant.objects.all()
    if status:
        qs = qs.filter(status=status)
    if category:
        qs = qs.filter(category__iexact=category)
    return qs.order_by('-created_at')


class GrantApplicationSubmitSchema(Schema):
    grant_id: int
    applicant_name: str
    applicant_email: str
    applicant_phone: str = ''
    proposal_title: str
    proposal_summary: str
    proposed_budget: Optional[float] = None
    duration_months: Optional[int] = None


class GrantApplicationStatusSchema(Schema):
    id: int
    grant_title: str
    applicant_name: str
    proposal_title: str
    status: str
    status_display: str = Field(..., alias="get_status_display")
    reviewer_notes: str
    submitted_at: str
    reviewed_at: Optional[str] = None

    @staticmethod
    def resolve_grant_title(obj):
        return obj.grant.title

    @staticmethod
    def resolve_submitted_at(obj):
        return obj.submitted_at.isoformat()

    @staticmethod
    def resolve_reviewed_at(obj):
        return obj.reviewed_at.isoformat() if obj.reviewed_at else None


@public_router.post("/grant-applications", response=GrantApplicationStatusSchema)
def submit_grant_application(request, data: GrantApplicationSubmitSchema):
    """Submit a new grant application"""
    grant = get_object_or_404(ResearchGrant, id=data.grant_id)
    app = GrantApplication.objects.create(
        grant=grant,
        applicant_name=data.applicant_name,
        applicant_email=data.applicant_email,
        applicant_phone=data.applicant_phone,
        proposal_title=data.proposal_title,
        proposal_summary=data.proposal_summary,
        proposed_budget=data.proposed_budget,
        duration_months=data.duration_months,
    )
    return app


@public_router.get("/grant-applications/{application_id}", response=GrantApplicationStatusSchema)
def get_grant_application_status(request, application_id: int):
    """Check the status of a grant application"""
    return get_object_or_404(GrantApplication, id=application_id)


@public_router.get("/jobs", response=List[JobPostingSchema])
def list_jobs(request):
    """List open job postings"""
    from django.utils import timezone
    return JobPosting.objects.filter(
        status='published',
        application_deadline__gte=timezone.now().date()
    )


class NewsletterSubscribeSchema(Schema):
    email: str
    full_name: Optional[str] = None
    source: Optional[str] = None


class NewsletterSubscribeResultSchema(Schema):
    email: str
    detail: str
    subscribed: bool


@public_router.post("/newsletter", response=NewsletterSubscribeResultSchema)
@ratelimit('newsletter_subscribe', limit=5, window=60)
def subscribe_newsletter(request, data: NewsletterSubscribeSchema):
    """Subscribe an email address to the newsletter (idempotent)."""
    from django.core.exceptions import ValidationError
    from django.core.validators import validate_email

    email = (data.email or '').strip().lower()
    if not email:
        raise HttpError(400, 'Email is required')
    try:
        validate_email(email)
    except ValidationError:
        raise HttpError(400, 'Enter a valid email address')

    subscriber, created = NewsletterSubscriber.objects.get_or_create(
        email=email,
        defaults={
            'full_name': (data.full_name or '').strip(),
            'source': (data.source or 'website').strip() or 'website',
        },
    )
    if not created and not subscriber.is_active:
        subscriber.is_active = True
        subscriber.save(update_fields=['is_active', 'updated_at'])

    detail = 'Thanks for subscribing!' if created else 'You are already subscribed.'
    return {'email': email, 'detail': detail, 'subscribed': True}


class JobApplicationResultSchema(Schema):
    id: int
    reference: str
    job_id: int
    job_title: str
    status: str
    detail: str


@public_router.post("/jobs/{job_id}/applications", response=JobApplicationResultSchema)
@ratelimit('job_application', limit=5, window=60)
def submit_job_application(request, job_id: int):
    """Submit a job application (multipart form with a resume file)."""
    from careers.models import JobApplication
    from core.email import send_templated_email

    job = JobPosting.objects.filter(id=job_id).first()
    if job is None:
        raise HttpError(404, 'Job posting not found')
    if not job.is_open:
        raise HttpError(400, 'Applications for this position are closed')

    def field(name):
        return (request.POST.get(name) or '').strip()

    required = {
        'first_name': field('first_name'),
        'last_name': field('last_name'),
        'email': field('email'),
        'phone': field('phone'),
        'highest_qualification': field('highest_qualification'),
        'cover_letter': field('cover_letter'),
    }
    missing = [key for key, value in required.items() if not value]
    if missing:
        raise HttpError(400, 'Missing required field(s): ' + ', '.join(missing))

    resume = request.FILES.get('resume')
    if resume is None:
        raise HttpError(400, 'A resume/CV file is required')

    years_raw = re.sub(r'\D', '', field('years_of_experience'))
    try:
        years_of_experience = int(years_raw) if years_raw else 0
    except ValueError:
        years_of_experience = 0

    application = JobApplication.objects.create(
        job=job,
        first_name=required['first_name'],
        last_name=required['last_name'],
        email=required['email'],
        phone=required['phone'],
        address=field('address'),
        city=field('city'),
        state=field('state'),
        country=field('country') or 'Nigeria',
        highest_qualification=required['highest_qualification'],
        years_of_experience=years_of_experience,
        current_employer=field('current_employer') or None,
        current_position=field('current_position') or None,
        resume=resume,
        cover_letter=required['cover_letter'],
        linkedin_url=field('linkedin') or None,
        portfolio_url=field('portfolio') or None,
    )
    job.applications_count = (job.applications_count or 0) + 1
    job.save(update_fields=['applications_count'])

    reference = f'JOB-{application.id:05d}'
    send_templated_email(
        subject=f'Application received — {job.title}',
        template='acknowledgement',
        context={
            'university_name': 'Bayelsa Medical University',
            'name': application.first_name,
            'heading': 'Your application has been received',
            'body': (f'Thank you for applying for the position of {job.title}. '
                     'We have received your application and will review it; '
                     'shortlisted candidates will be contacted directly.'),
            'reference': reference,
            'subject_line': job.title,
            'contact_email': 'careers@bmu.edu.ng',
        },
        recipient_list=[application.email],
    )

    return {
        'id': application.id,
        'reference': reference,
        'job_id': job.id,
        'job_title': job.title,
        'status': application.status,
        'detail': 'Your application has been received.',
    }


@public_router.get("/library/books", response=List[BookSchema])
@paginate
def list_books(request, category_id: Optional[int] = None, search: Optional[str] = None):
    """List library books"""
    qs = Book.objects.all()
    if category_id:
        qs = qs.filter(categories__id=category_id)
    if search:
        qs = qs.filter(title__icontains=search) | qs.filter(authors__icontains=search)
    return qs


@public_router.get("/library/digital-resources", response=List[DigitalResourceSchema])
def list_digital_resources(request):
    """List digital library resources"""
    return DigitalResource.objects.filter(is_active=True)


@public_router.get("/library/services", response=List[LibraryServiceSchema])
def list_library_services(request):
    """List library services"""
    return LibraryService.objects.filter(is_active=True)


@public_router.get("/library/stats", response=List[LibraryStatSchema])
def list_library_stats(request):
    """List library statistics"""
    return LibraryStat.objects.filter(is_active=True)


@public_router.get("/library/hours", response=List[LibraryHourSchema])
def list_library_hours(request):
    """List library opening hours"""
    return LibraryHour.objects.filter(is_active=True)


@public_router.get("/library/guidelines", response=List[LibraryGuidelineSchema])
def list_library_guidelines(request):
    """List library guidelines"""
    return LibraryGuideline.objects.filter(is_active=True)


@public_router.get("/deadlines", response=List[DeadlineSchema])
def list_deadlines(request):
    """List important deadlines"""
    return Deadline.objects.filter(is_active=True)


@public_router.get("/testimonials", response=List[TestimonialSchema])
def list_testimonials(request):
    """List active testimonials"""
    return Testimonial.objects.filter(is_active=True)


@public_router.get("/partners", response=List[PartnerSchema])
def list_partners(request):
    """List active partners"""
    return Partner.objects.filter(is_active=True)


@public_router.get("/leadership", response=List[LeadershipSchema])
def list_leadership(request, position: Optional[str] = None):
    """List university leadership"""
    qs = Leadership.objects.filter(is_active=True)
    if position:
        qs = qs.filter(position=position)
    return qs.order_by('display_order')


@public_router.get("/leadership/{id}", response=LeadershipDetailSchema)
def get_leadership(request, id: int):
    """Get leadership details by ID with publications"""
    return get_object_or_404(Leadership.objects.prefetch_related('publications'), id=id, is_active=True)


@public_router.get("/academic-calendar", response=List[AcademicCalendarSchema])
def list_academic_calendar(request, academic_year: Optional[str] = None, term: Optional[str] = None, limit: int = 20):
    """List academic calendar events"""
    qs = AcademicCalendar.objects.filter(is_active=True)
    if academic_year:
        qs = qs.filter(academic_year=academic_year)
    if term:
        qs = qs.filter(term=term)
    return qs[:limit]


@public_router.get("/admission-requirements", response=List[AdmissionRequirementSchema])
def list_admission_requirements(request, category: Optional[str] = None):
    """List admission requirements by category"""
    from admissions.models import AdmissionRequirement
    qs = AdmissionRequirement.objects.filter(is_active=True)
    if category:
        qs = qs.filter(category=category)
    return qs.order_by('category', 'display_order')


@public_router.get("/important-dates", response=List[ImportantDateSchema])
def list_important_dates(request, status: Optional[str] = None):
    """List important dates for admissions"""
    from admissions.models import ImportantDate
    qs = ImportantDate.objects.filter(is_active=True)
    if status:
        qs = qs.filter(status=status)
    return qs.order_by('date')


@public_router.post("/contact", response=ContactResponseSchema)
@ratelimit('contact', limit=5, window=60)
def submit_contact(request, data: ContactCreateSchema):
    """Submit a contact form enquiry"""
    enquiry = ContactEnquiry.objects.create(
        name=data.name,
        email=data.email,
        subject=data.subject,
        message=data.message,
        status='new'
    )

    from django.conf import settings as django_settings
    from core.email import send_templated_email
    base = (django_settings.FRONTEND_URL or '').rstrip('/')
    send_templated_email(
        subject='We have received your enquiry',
        template='acknowledgement',
        context={
            'university_name': 'Bayelsa Medical University',
            'name': data.name,
            'heading': 'Thank you for contacting us',
            'body': ('We have received your message and a member of our team '
                     'will respond to you shortly.'),
            'reference': f'ENQ-{enquiry.id:05d}',
            'subject_line': dict(ContactEnquiry.SUBJECT_CHOICES).get(data.subject, data.subject),
            'contact_email': 'info@bmu.edu.ng',
        },
        recipient_list=[data.email],
    )

    office_email = (
        getattr(django_settings, 'CONTACT_OFFICE_EMAIL', '')
        or getattr(django_settings, 'ADMISSIONS_OFFICE_EMAIL', '')
        or 'info@bmu.edu.ng'
    )
    send_templated_email(
        subject=f'New contact enquiry — {dict(ContactEnquiry.SUBJECT_CHOICES).get(data.subject, data.subject)}',
        template='notification',
        context={
            'name': 'Team',
            'heading': 'New Contact Enquiry',
            'body': f'{data.name} <{data.email}> submitted a new enquiry via the website.',
            'details': [
                {'label': 'Name', 'value': data.name},
                {'label': 'Email', 'value': data.email},
                {'label': 'Subject', 'value': dict(ContactEnquiry.SUBJECT_CHOICES).get(data.subject, data.subject)},
                {'label': 'Message', 'value': data.message},
                {'label': 'Reference', 'value': f'ENQ-{enquiry.id:05d}'},
            ],
            'preheader': 'New contact form enquiry',
            'action_url': f'{base}/admin/content/contactenquiry/{enquiry.id}/change/',
            'action_label': 'View in admin',
        },
        recipient_list=[office_email],
    )

    return enquiry


@public_router.get("/menu-items", response=List[MenuItemSchema])
def list_menu_items(request, location: Optional[str] = None):
    """List active menu items, grouped by location. Returns top-level items with nested children."""
    qs = MenuItem.objects.filter(is_active=True, parent__isnull=True)
    if location:
        qs = qs.filter(location=location)
    items = list(qs.order_by('display_order'))
    for item in items:
        item._prefetched_children = list(
            item.children.filter(is_active=True).order_by('display_order')
        )
    return items


@public_router.get("/utility-links", response=List[UtilityLinkSchema])
def list_utility_links(request):
    """List active utility bar links"""
    return UtilityLink.objects.filter(is_active=True).order_by('display_order')


class PageSectionSchema(Schema):
    id: int
    page_key: str
    section_key: str
    content_type: str
    title: str
    subtitle: str
    data: Any
    display_order: int


@public_router.get("/page-sections/{path:page_key}", response=List[PageSectionSchema])
def list_page_sections(request, page_key: str):
    """List all active sections for a given page key"""
    return PageSection.objects.filter(page_key=page_key, is_active=True).order_by('display_order')


class PublicAlumniSchema(Schema):
    id: int
    user_id: int
    name: str = Field(..., alias="user.full_name")
    graduation_year: int
    program: Optional[str] = Field(None, alias="program.title")
    degree_awarded: Optional[str] = None
    current_role: Optional[str] = Field(None, alias="job_title")
    organization: Optional[str] = Field(None, alias="current_employer")
    career_status: str
    career_status_display: str = Field(..., alias="get_career_status_display")
    is_mentor: bool
    image: Optional[str] = None

    @staticmethod
    def resolve_image(obj):
        if obj.user.profile_image:
            return obj.user.profile_image.url
        return None


@public_router.get("/alumni", response=List[PublicAlumniSchema])
def list_public_alumni(request, year: Optional[int] = None, program_id: Optional[int] = None, limit: int = 6):
    """List alumni profiles for public display (e.g. home page distinguished alumni)"""
    qs = AlumniProfile.objects.filter(user__is_active=True).select_related('user', 'program')
    if year:
        qs = qs.filter(graduation_year=year)
    if program_id:
        qs = qs.filter(program_id=program_id)
    return qs.order_by('-graduation_year')[:limit]


@public_router.get("/alumni/count")
def public_alumni_count(request) -> dict:
    """Total count of active alumni profiles for public display (e.g. home page stat)"""
    count = AlumniProfile.objects.filter(user__is_active=True).count()
    return {"count": count}


class PortalDefinitionSchema(Schema):
    id: int
    title: str
    description: str
    url: str
    icon: str
    color: str
    audience: str
    features: List[str] = []
    display_order: int


@public_router.get("/portal-definitions", response=List[PortalDefinitionSchema])
def list_portal_definitions(request):
    """List active portal definitions"""
    return PortalDefinition.objects.filter(is_active=True).order_by('display_order')


class CentrePageSchema(Schema):
    id: int
    slug: str
    slug_display: str = Field(..., alias="get_slug_display")
    hero_title: str
    hero_subtitle: str
    about_text: str
    contact_email: str
    contact_phone: str
    contact_location: str
    extra_data: dict


@public_router.get("/centre-pages/{slug}", response=CentrePageSchema)
def get_centre_page(request, slug: str):
    """Get a centre page by slug"""
    return get_object_or_404(CentrePage, slug=slug, is_active=True)


@public_router.get("/centre-pages", response=List[CentrePageSchema])
def list_centre_pages(request):
    """List all active centre pages"""
    return CentrePage.objects.filter(is_active=True)


class ArchivedContentSchema(Schema):
    id: int
    content_type: str
    content_type_display: str = Field(..., alias="get_content_type_display")
    title: str
    description: str
    original_date: str
    category: str
    original_url: str
    file_url: str
    file_size: str
    archived_by: str
    display_order: int

    @staticmethod
    def resolve_original_date(obj):
        return obj.original_date.isoformat() if obj.original_date else ''


@public_router.get("/archived-content", response=List[ArchivedContentSchema])
def list_archived_content(request, content_type: Optional[str] = None):
    """List active archived content items"""
    qs = ArchivedContent.objects.filter(is_active=True)
    if content_type:
        qs = qs.filter(content_type=content_type)
    return qs


class InstitutePageSchema(Schema):
    id: int
    name: str
    focus: str
    director: str
    projects_count: int
    description: str
    display_order: int


@public_router.get("/institute-pages", response=List[InstitutePageSchema])
def list_institute_pages(request):
    """List active research institutes"""
    return InstitutePage.objects.filter(is_active=True).order_by('display_order')


class PublicDocumentSchema(Schema):
    id: int
    title: str
    document_type: str
    category: str
    description: Optional[str]
    file: Optional[str]
    download_count: int
    published_at: Optional[str]

    @staticmethod
    def resolve_document_type(obj):
        return obj.file_type

    @staticmethod
    def resolve_file(obj):
        if obj.file:
            return obj.file.url
        return None

    @staticmethod
    def resolve_published_at(obj):
        if obj.created_at:
            return obj.created_at.isoformat()
        return None


class GalleryImageSchema(Schema):
    id: int
    title: str
    description: Optional[str]
    image_url: str
    thumbnail_url: Optional[str]
    category: Optional[str]
    event_date: Optional[str]
    photographer: Optional[str]
    location: Optional[str]
    created_at: str

    @staticmethod
    def resolve_image_url(obj):
        if obj.image:
            return obj.image.url
        return None

    @staticmethod
    def resolve_thumbnail_url(obj):
        if obj.thumbnail:
            return obj.thumbnail.url
        return None

    @staticmethod
    def resolve_event_date(obj):
        if obj.event_date:
            return obj.event_date.isoformat()
        return None

    @staticmethod
    def resolve_created_at(obj):
        return obj.created_at.isoformat()


class FundingOrganizationSchema(Schema):
    id: int
    name: str
    acronym: str
    logo: Optional[str]
    website: str
    description: str
    total_funding: Optional[Decimal] = None
    project_count: int = 0

    @staticmethod
    def resolve_logo(obj):
        if obj.logo:
            return obj.logo.url
        return None

    @staticmethod
    def resolve_total_funding(obj):
        total = obj.projects.aggregate(total=Sum('amount'))['total']
        return total or Decimal('0')

    @staticmethod
    def resolve_project_count(obj):
        return obj.projects.count()


class FundedProjectImageSchema(Schema):
    image: str
    caption: str = ''
    order: int


class FundedProjectSchema(Schema):
    id: int
    title: str
    organization_id: int
    organization_name: str
    amount: Decimal
    principal_investigator: str = ''
    impact: str = ''
    year: int
    status: str
    description: str
    image: Optional[str] = None
    completion_date: Optional[str] = None
    gallery_images: List[FundedProjectImageSchema] = []

    @staticmethod
    def resolve_organization_name(obj):
        return obj.organization.acronym or obj.organization.name

    @staticmethod
    def resolve_gallery_images(obj):
        images = obj.gallery_images.all() if hasattr(obj.gallery_images, 'all') else obj.gallery_images
        return [
            FundedProjectImageSchema(image=img.image.url, caption=img.caption, order=img.order)
            for img in images
        ]

    @staticmethod
    def resolve_completion_date(obj):
        return obj.completion_date.isoformat() if obj.completion_date else None


@public_router.get("/funding-organizations", response=List[FundingOrganizationSchema])
def list_funding_organizations(request):
    """List all funding organizations"""
    return FundingOrganization.objects.filter(is_active=True).order_by('display_order', 'name')


@public_router.get("/funding-organizations/{id}", response=FundingOrganizationSchema)
def get_funding_organization(request, id: int):
    """Get a specific funding organization with its projects"""
    return get_object_or_404(FundingOrganization, id=id, is_active=True)


@public_router.get("/funded-projects", response=List[FundedProjectSchema])
def list_funded_projects(request, organization: Optional[int] = None, year: Optional[int] = None, status: Optional[str] = None):
    """List funded projects with optional filters"""
    qs = FundedProject.objects.filter(is_active=True).select_related('organization')
    if organization:
        qs = qs.filter(organization_id=organization)
    if year:
        qs = qs.filter(year=year)
    if status:
        qs = qs.filter(status=status)
    return qs.order_by('-year', 'display_order')


@public_router.get("/funded-projects/{id}", response=FundedProjectSchema)
def get_funded_project(request, id: int):
    """Get a specific funded project with gallery images"""
    return get_object_or_404(
        FundedProject.objects.select_related('organization').prefetch_related('gallery_images'),
        id=id, is_active=True
    )


class InnovationProgramImageSchema(Schema):
    image: str
    caption: str = ''
    order: int


class InnovationProgramSchema(Schema):
    id: int
    title: str
    slug: str
    subtitle: str = ''
    description: str
    program_type: str
    status: str = 'ongoing'
    year: Optional[int] = None
    lead_unit: str = ''
    cover_image: Optional[str] = None
    thumbnail: Optional[str] = None
    video_url: str = ''
    objectives: list = []
    achievements: list = []
    partners: list = []
    stat_1_label: str = ''
    stat_1_value: str = ''
    stat_2_label: str = ''
    stat_2_value: str = ''
    stat_3_label: str = ''
    stat_3_value: str = ''
    is_featured: bool = False
    gallery_images: List[InnovationProgramImageSchema] = []

    @staticmethod
    def resolve_cover_image(obj):
        return obj.cover_image.url if obj.cover_image else None

    @staticmethod
    def resolve_thumbnail(obj):
        return obj.thumbnail.url if obj.thumbnail else None

    @staticmethod
    def resolve_gallery_images(obj):
        images = obj.gallery_images.all() if hasattr(obj.gallery_images, 'all') else obj.gallery_images
        return [
            InnovationProgramImageSchema(image=img.image.url, caption=img.caption, order=img.order)
            for img in images
        ]


@public_router.get("/innovation-programs", response=List[InnovationProgramSchema])
def list_innovation_programs(request, program_type: Optional[str] = None, featured: Optional[bool] = None):
    """List innovation programs, optionally filtered by type"""
    qs = InnovationProgram.objects.filter(is_active=True).prefetch_related('gallery_images')
    if program_type:
        qs = qs.filter(program_type=program_type)
    if featured:
        qs = qs.filter(is_featured=True)
    return qs.order_by('display_order')


@public_router.get("/innovation-programs/{program_id}", response=InnovationProgramSchema)
def get_innovation_program(request, program_id: int):
    """Get a specific innovation program with its gallery images"""
    program = get_object_or_404(
        InnovationProgram.objects.prefetch_related('gallery_images'),
        id=program_id, is_active=True
    )
    return program


class UniversityProjectImageSchema(Schema):
    image: str
    caption: str = ''
    order: int


class UniversityProjectSchema(Schema):
    id: int
    title: str
    slug: str
    subtitle: str = ''
    description: str
    category: str
    status: str = 'ongoing'
    year: Optional[int] = None
    completion_date: Optional[str] = None
    lead_unit: str = ''
    budget: Optional[Decimal] = None
    image: Optional[str] = None
    video_url: str = ''
    highlights: list = []
    is_featured: bool = False
    gallery_images: List[UniversityProjectImageSchema] = []

    @staticmethod
    def resolve_image(obj):
        return obj.image.url if obj.image else None

    @staticmethod
    def resolve_completion_date(obj):
        return obj.completion_date.isoformat() if obj.completion_date else None

    @staticmethod
    def resolve_gallery_images(obj):
        images = obj.gallery_images.all() if hasattr(obj.gallery_images, 'all') else obj.gallery_images
        return [
            UniversityProjectImageSchema(image=img.image.url, caption=img.caption, order=img.order)
            for img in images
        ]


@public_router.get("/university-projects", response=List[UniversityProjectSchema])
def list_university_projects(request, category: Optional[str] = None, status: Optional[str] = None):
    """List university projects, optionally filtered by category or status"""
    qs = UniversityProject.objects.filter(is_active=True).prefetch_related('gallery_images')
    if category:
        qs = qs.filter(category=category)
    if status:
        qs = qs.filter(status=status)
    return qs.order_by('-year', 'display_order')


@public_router.get("/university-projects/{project_id}", response=UniversityProjectSchema)
def get_university_project(request, project_id: int):
    """Get a specific university project with its gallery images"""
    project = get_object_or_404(
        UniversityProject.objects.prefetch_related('gallery_images'),
        id=project_id, is_active=True
    )
    return project


@public_router.get("/funding-stats")
def funding_stats(request):
    """Aggregate stats for the External Partners page"""
    orgs = FundingOrganization.objects.filter(is_active=True)
    total_funding = FundedProject.objects.filter(is_active=True).aggregate(total=Sum('amount'))['total'] or Decimal('0')
    project_count = FundedProject.objects.filter(is_active=True).count()
    org_count = orgs.count()
    return {
        'total_funding': float(total_funding),
        'project_count': project_count,
        'organization_count': org_count,
        'organizations': [
            {
                'id': o.id,
                'name': o.name,
                'acronym': o.acronym,
                'logo': o.logo.url if o.logo else None,
                'project_count': o.projects.count(),
            }
            for o in orgs
        ],
    }


@public_router.get("/public-documents", response=List[PublicDocumentSchema])
def list_public_documents(request, category: Optional[str] = None, featured: Optional[bool] = None, limit: int = 50):
    """List public downloadable documents"""
    qs = PublicDocument.objects.filter(is_active=True)
    if category:
        qs = qs.filter(category=category)
    if featured is not None:
        qs = qs.filter(is_featured=featured)
    return qs[:limit]


@public_router.get("/public-documents/{id}", response=PublicDocumentSchema)
def get_public_document(request, id: int):
    """Get a specific public document"""
    doc = get_object_or_404(PublicDocument, id=id, is_active=True)
    return doc


@public_router.get("/public-documents/{id}/download")
def download_public_document(request, id: int, view: Optional[bool] = None):
    """Download a public document and track the download count.
    Pass ?view=1 to view inline instead of downloading."""
    doc = get_object_or_404(PublicDocument, id=id, is_active=True)
    if not doc.file:
        raise Http404("Document file not found")
    if not view:
        doc.download_count += 1
        doc.save(update_fields=['download_count'])
    ext = doc.file.name[doc.file.name.rfind('.'):] if '.' in doc.file.name else ''
    response = FileResponse(open(doc.file.path, 'rb'))
    disposition = 'inline' if view else 'attachment'
    response['Content-Disposition'] = f'{disposition}; filename="{doc.title}{ext}"'
    return response


@public_router.get("/page-content", response=List[PageContentSchema])
def list_page_content(request, page: Optional[str] = None):
    """Get page content for static pages"""
    qs = PageContent.objects.filter(is_active=True)
    if page:
        qs = qs.filter(page=page)
    return qs.order_by('display_order')


@public_router.get("/page-content/{page}/{section_key}", response=PageContentSchema)
def get_page_content_section(request, page: str, section_key: str):
    """Get specific section content for a page"""
    return get_object_or_404(PageContent, page=page, section_key=section_key, is_active=True)


# ============================================================================
# Dedicated page content endpoints (replacing generic PageContent for about pages)
# ============================================================================


@public_router.get("/about-page", response=AboutPageSchema)
def get_about_page(request):
    """Get structured content for the About page"""
    page = AboutPage.objects.first()
    if not page:
        return AboutPageSchema(
            hero_title='About Bayelsa Medical University',
            hero_content='',
            stats=[],
            core_values=[],
        )
    return AboutPageSchema(
        hero_title=page.hero_title,
        hero_content=page.hero_content,
        about_main_title=page.about_main_title,
        about_main_content=page.about_main_content,
        mission_content=page.mission_content,
        vision_content=page.vision_content,
        why_choose=page.why_choose or [],
        meta_description=page.meta_description,
        stats=[
            AboutStatSchema(value=s.value, label=s.label, suffix=s.suffix, order=s.order)
            for s in page.stats.all()
        ],
        core_values=[
            AboutCoreValueSchema(icon_name=c.icon_name, title=c.title, description=c.description, order=c.order)
            for c in page.core_values.all()
        ],
    )


@public_router.get("/history-page", response=HistoryPageSchema)
def get_history_page(request):
    """Get structured content for the History page"""
    page = HistoryPage.objects.first()
    if not page:
        return HistoryPageSchema(timeline_events=[])
    return HistoryPageSchema(
        hero_content=page.hero_content,
        meta_description=page.meta_description,
        intro_title=page.intro_title,
        intro_content=page.intro_content,
        intro_image=page.intro_image.url if page.intro_image else None,
        intro_image_caption=page.intro_image_caption,
        intro_images=[
            HistoryIntroImageSchema(image=img.image.url, caption=img.caption, order=img.order)
            for img in page.intro_images.all()
        ],
        stats=[
            HistoryStatSchema(value=page.stat_1_value, label=page.stat_1_label),
            HistoryStatSchema(value=page.stat_2_value, label=page.stat_2_label),
            HistoryStatSchema(value=page.stat_3_value, label=page.stat_3_label),
        ],
        future_title=page.future_title,
        future_content=page.future_content,
        future_quote=page.future_quote,
        timeline_events=[
            TimelineEventSchema(year=e.year, title=e.title, description=e.description, icon_name=e.icon_name, order=e.order)
            for e in page.timeline_events.all()
        ],
    )


@public_router.get("/announcements", response=List[AnnouncementSchema])
def get_announcements(request):
    """Get active announcements for the site-wide modal"""
    from django.utils import timezone
    now = timezone.now()
    qs = Announcement.objects.filter(is_active=True)
    qs = qs.filter(
        Q(start_date__isnull=True) | Q(start_date__lte=now),
        Q(end_date__isnull=True) | Q(end_date__gte=now),
    )
    qs = qs.order_by('order', '-created_at')
    return [
        AnnouncementSchema(
            id=a.id,
            title=a.title,
            content=a.content,
            image=a.image.url if a.image else None,
            announcement_type=a.announcement_type,
            link_url=a.link_url,
            link_text=a.link_text,
            created_at=a.created_at,
        )
        for a in qs
    ]


@public_router.get("/vision-mission-page", response=VisionMissionPageSchema)
def get_vision_mission_page(request):
    """Get structured content for the Vision & Mission page"""
    page = VisionMissionPage.objects.first()
    if not page:
        return VisionMissionPageSchema(strategic_pillars=[], core_values=[])
    return VisionMissionPageSchema(
        hero_content=page.hero_content,
        mission_content=page.mission_content,
        vision_content=page.vision_content,
        meta_description=page.meta_description,
        strategic_pillars=[
            VisionMissionPillarSchema(icon_name=p.icon_name, title=p.title, description=p.description, order=p.order)
            for p in page.strategic_pillars.all()
        ],
        core_values=[
            VisionMissionValueSchema(title=v.title, description=v.description, order=v.order)
            for v in page.core_values.all()
        ],
    )


@public_router.get("/governance-page", response=GovernancePageSchema)
def get_governance_page(request):
    """Get structured content for the Governance page"""
    page = GovernancePage.objects.first()
    if not page:
        return GovernancePageSchema(governing_bodies=[], committees=[], policies=[])
    return GovernancePageSchema(
        hero_content=page.hero_content,
        meta_description=page.meta_description,
        governing_bodies=[
            GovernanceBodySchema(
                title=b.title, role=b.role, description=b.description,
                responsibilities=b.responsibilities or [],
                icon_name=b.icon_name, color=b.color, order=b.order,
            )
            for b in page.governing_bodies.all()
        ],
        committees=[
            GovernanceCommitteeSchema(name=c.name, focus=c.focus, order=c.order)
            for c in page.committees.all()
        ],
        policies=[
            GovernancePolicySchema(title=p.title, description=p.description, order=p.order)
            for p in page.policies.all()
        ],
    )


@public_router.get("/campus-features", response=List[CampusFeatureSchema])
def list_campus_features(request, section_key: Optional[str] = None):
    """List campus life feature cards grouped by section"""
    qs = CampusFeature.objects.filter(is_active=True)
    if section_key:
        qs = qs.filter(section_key=section_key)
    return qs.order_by('section_key', 'display_order')


@public_router.get("/campus-stats", response=List[CampusStatSchema])
def list_campus_stats(request):
    """List campus life statistics"""
    return CampusStat.objects.filter(is_active=True).order_by('display_order')


@public_router.get("/campus-testimonials", response=List[CampusTestimonialSchema])
def list_campus_testimonials(request):
    """List campus life student testimonials"""
    return CampusTestimonial.objects.filter(is_active=True).order_by('display_order', '-created_at')


@public_router.get("/campus-contact", response=CampusContactInfoSchema)
def get_campus_contact(request):
    """Get campus life contact information"""
    obj = CampusContactInfo.objects.first()
    if not obj:
        raise Http404("No campus contact info found")
    return obj


@public_router.get("/contact-info", response=Optional[ContactInfoSchema])
def get_contact_info(request):
    """Get the general university contact details used by the footer"""
    return ContactInfo.objects.first()


@public_router.get("/campus-images", response=List[CampusImageSchema])
def list_campus_images(request):
    """List campus images for the Experience BMU carousel"""
    return CampusImage.objects.filter(is_active=True).order_by('display_order')


@public_router.get("/campus-gallery", response=List[CampusGalleryImageSchema])
def list_campus_gallery(request):
    """List campus gallery images for the Campus Life page"""
    return CampusGalleryImage.objects.filter(is_active=True).order_by('display_order')


@public_router.get("/campus-video", response=Optional[CampusVideoSchema])
def get_campus_video(request):
    """Get the active campus life video for the VideoShowcase section"""
    video = CampusVideo.objects.filter(is_active=True).order_by('display_order').first()
    return video


class FAQSchema(Schema):
    id: int
    question: str
    answer: str
    category: str
    category_display: str = Field(alias="get_category_display")


@public_router.get("/faqs", response=List[FAQSchema])
def list_faqs(request, category: Optional[str] = None):
    """List published FAQs, optionally filtered by category"""
    qs = FAQ.objects.filter(is_active=True).order_by('display_order', 'id')
    if category:
        qs = qs.filter(category=category)
    return qs


@public_router.get("/gallery", response=List[GalleryImageSchema])
@paginate
def list_gallery_images(request, category: Optional[str] = None, featured: Optional[bool] = None):
    """List gallery images with optional filtering"""
    qs = GalleryImage.objects.filter(is_published=True)
    if category:
        qs = qs.filter(category=category)
    if featured is not None:
        qs = qs.filter(is_featured=featured)
    return qs


@public_router.get("/gallery/{id}", response=GalleryImageSchema)
def get_gallery_image(request, id: int):
    """Get a specific gallery image"""
    return get_object_or_404(GalleryImage, id=id, is_published=True)


@public_router.get("/gallery/{id}/download")
def download_gallery_image(request, id: int):
    """Download a gallery image file"""
    obj = get_object_or_404(GalleryImage, id=id, is_published=True)
    if not obj.image:
        raise Http404("Image not found")
    file_path = obj.image.path
    response = FileResponse(open(file_path, 'rb'))
    response['Content-Disposition'] = f'attachment; filename="{obj.title}{obj.image.name[obj.image.name.rfind("."):]}"'
    return response


# ============================================================================
# HERO SLIDES API
# ============================================================================

class HeroSlideSchema(Schema):
    id: int
    title: str
    subtitle: Optional[str]
    description: Optional[str]
    background_image_url: Optional[str]
    background_video: Optional[str]
    overlay_color: Optional[str]
    content_position: Optional[str]
    text_color: Optional[str]
    primary_cta_text: Optional[str]
    primary_cta_url: Optional[str]
    primary_cta_color: Optional[str]
    secondary_cta_text: Optional[str]
    secondary_cta_url: Optional[str]
    secondary_cta_color: Optional[str]

    @staticmethod
    def resolve_background_image_url(obj):
        if obj.background_image:
            return obj.background_image.url
        return None


@public_router.get("/hero-slides", response=List[HeroSlideSchema])
@paginate
def list_hero_slides(request):
    """List published hero slides for homepage carousel"""
    from django.utils import timezone
    now = timezone.now()
    qs = HeroSlide.objects.filter(is_published=True)
    qs = qs.filter(Q(start_date__isnull=True) | Q(start_date__lte=now))
    qs = qs.filter(Q(end_date__isnull=True) | Q(end_date__gte=now))
    return qs.order_by('-is_featured', 'display_order')


@public_router.get("/university-rankings", response=List[UniversityRankingSchema])
def list_university_rankings(request, entry_type: Optional[str] = None):
    """List university rankings, accreditations, and achievements"""
    qs = UniversityRanking.objects.filter(is_active=True)
    if entry_type:
        qs = qs.filter(entry_type=entry_type)
    return qs


@public_router.get("/non-academic-staff", response=List[NonAcademicStaffSchema])
def list_non_academic_staff(request, category: Optional[str] = None):
    """List non-academic staff members"""
    qs = NonAcademicStaff.objects.filter(is_active=True)
    if category:
        qs = qs.filter(category=category)
    return qs


@public_router.get("/non-academic-staff/{id}", response=StaffDetailSchema)
def get_non_academic_staff(request, id: int):
    """Get staff details by ID with publications"""
    return get_object_or_404(NonAcademicStaff.objects.prefetch_related('publications'), id=id, is_active=True)


@public_router.get("/people-stats")
def get_people_stats(request):
    """Get aggregated people statistics for the People page"""
    from academics.models import Leadership, NonAcademicStaff, Department

    leadership_count = Leadership.objects.filter(is_active=True).count()
    staff_count = NonAcademicStaff.objects.filter(is_active=True).count()
    faculty_count = User.objects.filter(role='faculty', is_active=True).count()
    department_count = Department.objects.count()
    total_personnel = leadership_count + staff_count + faculty_count

    return {
        'leadership_count': leadership_count,
        'faculty_count': faculty_count,
        'staff_count': staff_count,
        'total_personnel': total_personnel,
        'department_count': department_count,
    }


@public_router.get("/cta-stats")
def get_cta_stats(request):
    """Get stats for the CTA banner on the home page"""
    from academics.models import Program
    from research.models import ResearchAndDevelopment
    from content.models import InternationalPartner

    undergrad_count = Program.objects.filter(category='undergraduate', is_active=True).count()
    postgrad_count = Program.objects.filter(category='postgraduate', is_active=True).count()
    research_centers = ResearchAndDevelopment.objects.filter(is_active=True).count()
    partners_count = InternationalPartner.objects.filter(is_active=True).count()

    return {
        'undergraduate_programs': undergrad_count,
        'postgraduate_programs': postgrad_count,
        'research_centers': research_centers,
        'international_partners': partners_count,
    }


@public_router.get("/key-metrics", response=List[KeyMetricSchema])
def list_key_metrics(request, category: Optional[str] = None):
    """List key performance metrics"""
    qs = KeyMetric.objects.filter(is_active=True)
    if category:
        qs = qs.filter(category=category)
    return qs


# ============================================================================
# SDG API
# ============================================================================

class SDGSchema(Schema):
    id: int
    number: int
    title: str
    short_title: Optional[str]
    color: str
    icon: Optional[str]
    description: Optional[str]
    contributions: List[str]
    metrics: List[dict]
    progress_data: List[dict]

    @staticmethod
    def resolve_metrics(obj):
        return obj.get_metrics()


@public_router.get("/sdgs", response=List[SDGSchema])
@paginate
def list_sdgs(request, featured: Optional[bool] = None):
    """List SDGs (Sustainable Development Goals)"""
    qs = SDG.objects.filter(is_active=True)
    if featured is not None:
        qs = qs.filter(is_featured=featured)
    return qs.order_by('number')


@public_router.get("/sdgs/{id}", response=SDGSchema)
def get_sdg(request, id: int):
    """Get a specific SDG by ID"""
    return get_object_or_404(SDG, id=id, is_active=True)


# ============================================================================
# IMPACT PROGRAMS API
# ============================================================================

class ImpactProgramSchema(Schema):
    id: int
    title: str
    slug: str
    subtitle: Optional[str]
    description: str
    program_type: str
    program_type_display: str = Field(..., alias="get_program_type_display")
    banner_image_url: Optional[str]
    thumbnail_url: Optional[str]
    stats: List[dict]
    objectives: List[str]
    achievements: List[str]
    partners: List[str]
    gallery_images: List[str]
    location: Optional[str]
    contact_email: Optional[str]
    contact_phone: Optional[str]

    @staticmethod
    def resolve_banner_image_url(obj):
        if obj.banner_image:
            return obj.banner_image.url
        return None

    @staticmethod
    def resolve_thumbnail_url(obj):
        if obj.thumbnail:
            return obj.thumbnail.url
        return None

    @staticmethod
    def resolve_stats(obj):
        return obj.get_stats()


@public_router.get("/impact-programs", response=List[ImpactProgramSchema])
@paginate
def list_impact_programs(request, program_type: Optional[str] = None, featured: Optional[bool] = None):
    """List impact programs and initiatives"""
    qs = ImpactProgram.objects.filter(is_published=True)
    if program_type:
        qs = qs.filter(program_type=program_type)
    if featured is not None:
        qs = qs.filter(is_featured=featured)
    return qs.order_by('-is_featured', 'display_order')


@public_router.get("/impact-programs/{slug}", response=ImpactProgramSchema)
def get_impact_program(request, slug: str):
    """Get a specific impact program by slug"""
    return get_object_or_404(ImpactProgram, slug=slug, is_published=True)


# ============================================================================
# INTERNATIONAL PARTNERS API
# ============================================================================

class InternationalPartnerSchema(Schema):
    id: int
    name: str
    slug: str
    country: str
    city: Optional[str]
    partner_type: str
    partner_type_display: str = Field(..., alias="get_partner_type_display")
    description: str
    website: Optional[str]
    established_year: Optional[int]
    logo_url: Optional[str]
    banner_image_url: Optional[str]
    focus_areas: List[str]
    contact_person: Optional[str]
    contact_email: Optional[str]
    contact_phone: Optional[str]
    students_exchanged: int
    joint_publications: int
    joint_projects: int

    @staticmethod
    def resolve_logo_url(obj):
        if obj.logo:
            return obj.logo.url
        return None

    @staticmethod
    def resolve_banner_image_url(obj):
        if obj.banner_image:
            return obj.banner_image.url
        return None


@public_router.get("/international-partners", response=List[InternationalPartnerSchema])
@paginate
def list_international_partners(request, country: Optional[str] = None, partner_type: Optional[str] = None, featured: Optional[bool] = None):
    """List international partner institutions"""
    qs = InternationalPartner.objects.filter(is_active=True)
    if country:
        qs = qs.filter(country__iexact=country)
    if partner_type:
        qs = qs.filter(partner_type=partner_type)
    if featured is not None:
        qs = qs.filter(is_featured=featured)
    return qs.order_by('-is_featured', 'country', 'name')


@public_router.get("/international-partners/{slug}", response=InternationalPartnerSchema)
def get_international_partner(request, slug: str):
    """Get a specific international partner by slug"""
    return get_object_or_404(InternationalPartner, slug=slug, is_active=True)


# ============================================================================
# MOU AGREEMENTS API
# ============================================================================

class MOUAgreementSchema(Schema):
    id: int
    title: str
    mou_type: str
    mou_type_display: str = Field(..., alias="get_mou_type_display")
    partner: InternationalPartnerSchema
    signed_date: str
    expiry_date: Optional[str]
    duration_years: int
    status: str
    status_display: str = Field(..., alias="get_status_display")
    scope_description: str
    key_activities: List[str]
    benefits: List[str]
    document_file: Optional[str]

    @staticmethod
    def resolve_document_file(obj):
        if obj.document_file:
            return obj.document_file.url
        return None


@public_router.get("/mou-agreements", response=List[MOUAgreementSchema])
@paginate
def list_mou_agreements(request, mou_type: Optional[str] = None, status: Optional[str] = None):
    """List MOU agreements (public only)"""
    qs = MOUAgreement.objects.filter(is_public=True)
    if mou_type:
        qs = qs.filter(mou_type=mou_type)
    if status:
        qs = qs.filter(status=status)
    return qs.order_by('-signed_date')


# ============================================================================
# EXCHANGE PROGRAMS API
# ============================================================================

class ExchangeProgramSchema(Schema):
    id: int
    title: str
    slug: str
    program_type: str
    program_type_display: str = Field(..., alias="get_program_type_display")
    partner: InternationalPartnerSchema
    duration_weeks: int
    start_date: Optional[str]
    end_date: Optional[str]
    application_deadline: Optional[str]
    description: str
    eligibility_criteria: List[str]
    benefits: List[str]
    costs: dict
    total_slots: int
    available_slots: int
    status: str
    status_display: str = Field(..., alias="get_status_display")
    banner_image_url: Optional[str]
    contact_email: Optional[str]

    @staticmethod
    def resolve_start_date(obj):
        return obj.start_date.isoformat() if obj.start_date else None

    @staticmethod
    def resolve_end_date(obj):
        return obj.end_date.isoformat() if obj.end_date else None

    @staticmethod
    def resolve_application_deadline(obj):
        return obj.application_deadline.isoformat() if obj.application_deadline else None

    @staticmethod
    def resolve_banner_image_url(obj):
        if obj.banner_image:
            return obj.banner_image.url
        return None


@public_router.get("/exchange-programs", response=List[ExchangeProgramSchema])
@paginate
def list_exchange_programs(request, program_type: Optional[str] = None, status: Optional[str] = None):
    """List exchange programs"""
    qs = ExchangeProgram.objects.filter(is_published=True)
    if program_type:
        qs = qs.filter(program_type=program_type)
    if status:
        qs = qs.filter(status=status)
    return qs.order_by('-is_featured', 'application_deadline')


@public_router.get("/exchange-programs/{slug}", response=ExchangeProgramSchema)
def get_exchange_program(request, slug: str):
    """Get a specific exchange program by slug"""
    return get_object_or_404(ExchangeProgram, slug=slug, is_published=True)


# ============================================================================
# STUDENT SUPPORT SERVICES API
# ============================================================================

class StudentSupportServiceSchema(Schema):
    id: int
    title: str
    slug: str
    service_type: str
    service_type_display: str = Field(..., alias="get_service_type_display")
    short_description: str
    full_description: str
    icon: Optional[str]
    features: List[str]
    requirements: List[str]
    process_steps: List[str]
    faqs: List[str]
    contact_person: Optional[str]
    contact_email: Optional[str]
    contact_phone: Optional[str]
    office_location: Optional[str]
    office_hours: Optional[str]
    related_documents: List[str]
    useful_links: List[dict]


@public_router.get("/student-support-services", response=List[StudentSupportServiceSchema])
@paginate
def list_student_support_services(request, service_type: Optional[str] = None, featured: Optional[bool] = None):
    """List student support services for international students"""
    qs = StudentSupportService.objects.filter(is_published=True)
    if service_type:
        qs = qs.filter(service_type=service_type)
    if featured is not None:
        qs = qs.filter(is_featured=featured)
    return qs.order_by('service_type', 'display_order')


@public_router.get("/student-support-services/{slug}", response=StudentSupportServiceSchema)
def get_student_support_service(request, slug: str):
    """Get a specific student support service by slug"""
    return get_object_or_404(StudentSupportService, slug=slug, is_published=True)


# ============================================================================
# ACADEMIC UNITS HIERARCHY ENDPOINTS
# ============================================================================

@public_router.get("/academic-units/hierarchy", response=dict)
def get_academic_units_hierarchy(request):
    """Get full hierarchy: Colleges -> Faculties -> Departments"""
    colleges = College.objects.filter(is_active=True).prefetch_related('faculties__departments')
    result = []
    for college in colleges:
        faculties_data = []
        for faculty in college.faculties.filter(is_active=True):
            depts = Department.objects.filter(faculty=faculty, is_active=True)
            faculties_data.append({
                'id': faculty.id,
                'name': faculty.name,
                'slug': faculty.slug,
                'code': faculty.code,
                'leadership_name': faculty.leadership_name,
                'leadership_title': faculty.leadership_title,
                'dean_photo': faculty.dean_photo.url if faculty.dean_photo else None,
                'department_count': depts.count(),
                'departments': [{'id': d.id, 'name': d.name, 'slug': d.slug, 'code': d.code} for d in depts]
            })
        result.append({
            'id': college.id,
            'name': college.name,
            'slug': college.slug,
            'leadership_name': college.leadership_name,
            'leadership_title': college.leadership_title,
            'provost_photo': college.provost_photo.url if college.provost_photo else None,
            'icon_name': college.icon_name,
            'primary_color': college.primary_color,
            'description': college.description,
            'established_year': college.established_year,
            'faculty_count': college.faculty_count,
            'student_count': college.student_count,
            'faculty_members_count': college.faculty_members_count,
            'faculties': faculties_data,
            'programs': [{'id': p.id, 'title': p.title, 'slug': p.slug, 'level': p.level} for p in college.programs.filter(is_active=True)[:10]]
        })
    return {'colleges': result}


@public_router.get("/academic-units/faculties", response=dict)
def list_academic_faculties(request):
    """List all faculties with college info"""
    faculties = FacultyUnit.objects.filter(is_active=True).select_related('college')
    return {
        'faculties': [{
            'id': f.id,
            'name': f.name,
            'slug': f.slug,
            'code': f.code,
            'description': f.description,
            'college_id': f.college_id,
            'college_name': f.college.name if f.college else None,
            'leadership_name': f.leadership_name,
            'leadership_title': f.leadership_title,
            'dean_photo': f.dean_photo.url if f.dean_photo else None,
            'department_count': Department.objects.filter(faculty=f, is_active=True).count(),
        } for f in faculties]
    }


@public_router.get("/academic-units/faculties/{slug}", response=dict)
def get_academic_faculty_detail(request, slug: str):
    """Get faculty detail with departments"""
    faculty = get_object_or_404(FacultyUnit, slug=slug, is_active=True)
    departments = Department.objects.filter(faculty=faculty, is_active=True)
    programs = Program.objects.filter(department__faculty=faculty, is_active=True)
    return {
        'id': faculty.id,
        'name': faculty.name,
        'slug': faculty.slug,
        'code': faculty.code,
        'description': faculty.description,
        'mission_statement': faculty.mission_statement,
        'vision_statement': faculty.vision_statement,
        'college_id': faculty.college_id,
        'college_name': faculty.college.name if faculty.college else None,
        'college_slug': faculty.college.slug if faculty.college else None,
        'leadership_name': faculty.leadership_name,
        'leadership_title': faculty.leadership_title,
        'dean_photo': faculty.dean_photo.url if faculty.dean_photo else None,
        'department_count': len(departments),
        'departments': [{
            'id': d.id,
            'name': d.name,
            'slug': d.slug,
            'code': d.code,
            'description': d.description,
            'leadership_name': d.leadership_name,
            'hod_photo': d.hod_photo.url if d.hod_photo else None,
            'staff_count': d.staff_count,
        } for d in departments],
        'program_count': programs.count(),
    }


@public_router.get("/academic-units/departments/{slug}", response=dict)
def get_academic_department_detail(request, slug: str):
    """Get department detail with staff"""
    department = get_object_or_404(Department, slug=slug, is_active=True)
    
    staff = []
    for user in department.staff_members.filter(is_active=True).select_related('department', 'college')[:20]:
        staff.append({
            'id': user.id,
            'full_name': user.full_name,
            'email': user.email,
            'profile_image': user.profile_image.url if user.profile_image else None,
            'position': user.position,
            'title': user.title,
            'specialization': user.specialization,
            'publications_count': user.publications_count,
        })
    
    programs = Program.objects.filter(department=department, is_active=True)
    
    return {
        'id': department.id,
        'name': department.name,
        'slug': department.slug,
        'code': department.code,
        'description': department.description,
        'faculty_id': department.faculty_id,
        'faculty_name': department.faculty.name if department.faculty else None,
        'faculty_slug': department.faculty.slug if department.faculty else None,
        'college_id': department.college.id if department.college else None,
        'college_name': department.college.name if department.college else None,
        'leadership_name': department.leadership_name,
        'leadership_title': department.leadership_title,
        'hod_photo': department.hod_photo.url if department.hod_photo else None,
        'staff_count': len(staff),
        'staff': staff,
        'programs': [{'id': p.id, 'title': p.title, 'slug': p.slug, 'level': p.level} for p in programs],
    }


@public_router.get("/academic-units/colleges/{slug}", response=dict)
def get_academic_college_detail(request, slug: str):
    """Get college detail for academic-units endpoint"""
    college = get_object_or_404(College, slug=slug, is_active=True)
    faculties = FacultyUnit.objects.filter(college=college, is_active=True)
    departments = Department.objects.filter(faculty__in=faculties, is_active=True)
    programs = Program.objects.filter(college=college, is_active=True)
    
    return {
        'id': college.id,
        'name': college.name,
        'slug': college.slug,
        'description': college.description,
        'overview_content': college.overview_content,
        'mission_statement': college.mission_statement,
        'established_year': college.established_year,
        'leadership_name': college.leadership_name,
        'leadership_title': college.leadership_title,
        'provost_photo': college.provost_photo.url if college.provost_photo else None,
        'faculty_count': college.faculty_count,
        'student_count': college.student_count,
        'faculty_members_count': college.faculty_members_count,
        'primary_color': college.primary_color,
        'icon_name': college.icon_name,
        'banner_image': college.banner_image.url if college.banner_image else None,
        'faculties': [{
            'id': f.id,
            'name': f.name,
            'slug': f.slug,
            'leadership_name': f.leadership_name,
            'dean_photo': f.dean_photo.url if f.dean_photo else None,
            'department_count': Department.objects.filter(faculty=f, is_active=True).count(),
        } for f in faculties],
        'departments': [{
            'id': d.id,
            'name': d.name,
            'slug': d.slug,
            'faculty_name': d.faculty.name if d.faculty else None,
        } for d in departments[:30]],
        'programs': [{
            'id': p.id,
            'title': p.title,
            'slug': p.slug,
            'level': p.level,
            'degree': p.degree,
            'duration': p.duration,
        } for p in programs[:30]],
    }


# ============================================================================
# NEWS CATEGORY ENDPOINTS
# ============================================================================

@public_router.get("/press-releases", response=List[NewsItemSchema])
def list_press_releases(request, limit: int = 20):
    """List press releases (news with category='announcement')"""
    from django.utils import timezone
    return NewsItem.objects.filter(
        is_published=True,
        category='announcement'
    )[:limit]


@public_router.get("/announcements", response=List[NewsItemSchema])
def list_announcements(request, limit: int = 20):
    """List announcements (news with category='announcement')"""
    from django.utils import timezone
    return NewsItem.objects.filter(
        is_published=True,
        category='announcement'
    )[:limit]


# ============================================================================
# PAST EVENTS ENDPOINT
# ============================================================================

@public_router.get("/past-events", response=List[EventSchema])
def list_past_events(request, limit: int = 50):
    """List past events"""
    from django.utils import timezone
    return Event.objects.filter(
        is_published=True,
        event_date__lt=timezone.now()
    ).order_by('-event_date')[:limit]


# ============================================================================
# PUBLIC CHAT ENDPOINTS
# ============================================================================

@public_router.get("/chat/conversations/{session_id}", response=ChatHistorySchema)
def get_chat_conversation(request, session_id: str):
    """Get chat history for a session"""
    try:
        conversation = Conversation.objects.get(session_id=session_id)
        messages = Message.objects.filter(conversation=conversation).order_by('created_at')
        from chat.models import AgentSession
        agent_online = AgentSession.objects.filter(is_online=True).exists()
        
        return {
            'session_id': str(conversation.session_id),
            'messages': [
                {
                    'id': msg.id,
                    'role': msg.role,
                    'content': msg.content,
                    'created_at': msg.created_at.isoformat()
                }
                for msg in messages
            ],
            'agent_online': agent_online
        }
    except Conversation.DoesNotExist:
        return {
            'session_id': session_id,
            'messages': [],
            'agent_online': False
        }


@public_router.post("/chat/conversations/{session_id}/contact")
@ratelimit('chat_contact', limit=10, window=60)
def update_chat_contact(request, session_id: str, data: ContactUpdateSchema):
    """Update contact info for a chat session"""
    try:
        conversation = Conversation.objects.get(session_id=session_id)
        conversation.visitor_name = data.name
        conversation.visitor_email = data.email
        conversation.save()
        return {'ok': True}
    except Conversation.DoesNotExist:
        # Create conversation if it doesn't exist
        Conversation.objects.create(
            session_id=session_id,
            visitor_name=data.name,
            visitor_email=data.email
        )
        return {'ok': True}


@public_router.get("/chat/agent-status")
def get_agent_status(request):
    """Check if any agents are online"""
    from chat.models import AgentSession
    agent_online = AgentSession.objects.filter(is_online=True).exists()
    return {'agent_online': agent_online}


# Add public router to public_api
public_api.add_router("/", public_router)


# ============================================================================
# AUTHENTICATED API ENDPOINTS
# ============================================================================

from accounts.alumni_models import AlumniProfile, AlumniEvent, AlumniDonation
from portals.models import (
    StudentResult, StudentFeePayment, StudentCourse,
    FeeType, FeeStructure, FeeStructureItem,
)


# Schemas for authenticated endpoints
class UserSchema(Schema):
    id: int
    email: str
    first_name: str
    last_name: str
    full_name: str
    role: str
    role_display: str = Field(..., alias="get_role_display")
    phone: Optional[str] = None
    profile_image: Optional[str] = None
    is_email_verified: bool


class LoginSchema(Schema):
    email: str
    password: str


class LoginResponseSchema(Schema):
    access: str
    refresh: str
    user: UserSchema


class AlumniProfileSchema(Schema):
    id: int
    graduation_year: int
    program_id: Optional[int] = None
    current_employer: Optional[str] = None
    job_title: Optional[str] = None
    career_status: str
    career_status_display: str = Field(..., alias="get_career_status_display")
    is_mentor: bool
    professional_summary: Optional[str] = None
    linkedin_url: Optional[str] = None


class StudentResultSchema(Schema):
    session: str
    semester: str
    level: int
    gpa: float
    cgpa: float
    academic_status: str
    degree_classification: Optional[str] = None
    is_published: bool


class StudentFeePaymentSchema(Schema):
    id: int
    fee_type: str = ''
    fee_type_label: str = ''
    fee_type_ref_id: Optional[int] = None
    session: str
    semester: str
    amount: float
    status: str
    status_display: str = Field(..., alias="get_status_display")
    payment_method: str = ''
    payment_reference: str = ''
    paid_at: Optional[datetime] = None
    created_at: datetime


class FeeTypeSchema(Schema):
    id: int
    name: str
    category: str
    category_display: str = Field(..., alias="get_category_display")
    code: str
    description: str
    is_active: bool


class FeeStructureSchema(Schema):
    id: int
    session: str
    level: int
    semester: str
    program_id: Optional[int] = None
    is_indigene: bool
    total_amount: float
    max_installments: int


class FeeStructureItemSchema(Schema):
    id: int
    fee_structure_id: int
    fee_type_id: int
    fee_type_name: str = Field(None, alias="fee_type.name")
    amount: float
    sort_order: int


class FeeStructureCreate(Schema):
    session: str
    level: int
    semester: str = ''
    program_id: Optional[int] = None
    is_indigene: bool = False
    max_installments: int = 2


class OutstandingFeeSchema(Schema):
    allocation_id: int
    fee_type: str
    category: str
    amount: float
    due_date: Optional[str] = None


class DefaulterReportSchema(Schema):
    student_id: int
    student_name: str
    matric_number: str
    level: Optional[int] = None
    outstanding_count: int
    total_outstanding: float
    items: List[OutstandingFeeSchema]


class RemitaInitSchema(Schema):
    status: str
    rrr: str
    order_id: str
    message: Optional[str] = None


class PaymentInitRequest(Schema):
    fee_type_id: Optional[int] = None
    fee_structure_id: Optional[int] = None
    session: str
    semester: str = ''
    gateway: str = 'paystack'
    installment: str = 'full'
    redirect_url: str = ''


class PaymentCallbackSchema(Schema):
    reference: str
    gateway: str = 'paystack'


# Auth router
auth_router = Router(auth=JWTAuth())


@auth_router.post("/login", response=LoginResponseSchema, auth=None)
@ratelimit('login', limit=10, window=60)
def login(request, data: LoginSchema):
    """User login with email and password"""
    try:
        user = User.objects.get(email=data.email)
    except User.DoesNotExist:
        raise HttpError(401, "Invalid credentials")

    user = authenticate(username=user.username, password=data.password)
    if not user or not user.is_active:
        raise HttpError(401, "Invalid credentials")
    
    from accounts.models import UserActivity
    refresh = RefreshToken.for_user(user)
    UserActivity.objects.create(user=user, action='login', description='User logged in')
    
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "user": user
    }


class TokenRefreshInput(Schema):
    refresh: str


class TokenRefreshResponse(Schema):
    access: str
    refresh: str


@auth_router.post("/token/refresh", response=TokenRefreshResponse, auth=None)
def refresh_access_token(request, data: TokenRefreshInput):
    """Exchange a refresh token for a new access token (rotates the refresh token)."""
    from rest_framework_simplejwt.exceptions import TokenError
    try:
        old_refresh = RefreshToken(data.refresh)
        user = old_refresh.user
        old_refresh.blacklist()
    except TokenError:
        raise HttpError(401, 'Invalid or expired refresh token')
    except Exception:
        raise HttpError(401, 'Invalid or expired refresh token')
    new_refresh = RefreshToken.for_user(user)
    return {"access": str(new_refresh.access_token), "refresh": str(new_refresh)}


@auth_router.get("/profile", response=UserSchema)
def get_profile(request):
    """Get current user profile"""
    return request.user


@auth_router.get("/alumni/profile", response=Optional[AlumniProfileSchema])
def get_alumni_profile(request):
    """Get alumni profile for current user"""
    try:
        return AlumniProfile.objects.get(user=request.user)
    except AlumniProfile.DoesNotExist:
        return None


@auth_router.get("/student/results", response=List[StudentResultSchema])
def student_results(request):
    """Get student results"""
    if request.user.role != 'student':
        return []
    return StudentResult.objects.filter(
        student=request.user,
        is_published=True
    ).order_by('-session', '-semester')


@auth_router.get("/student/fees", response=List[StudentFeePaymentSchema])
def student_fees(request, session: str = '', semester: str = ''):
    """Get student fee payments"""
    if request.user.role != 'student':
        return []
    qs = StudentFeePayment.objects.filter(student=request.user)
    if session:
        qs = qs.filter(session=session)
    if semester:
        qs = qs.filter(semester=semester)
    return qs.order_by('-created_at')


@auth_router.get("/student/fees/{payment_id}/receipt")
@ratelimit('student_fee_receipt', limit=20, window=60)
def student_fee_receipt(request, payment_id: int):
    """Download the official student fee payment receipt (A4 PDF)."""
    if request.user.role != 'student':
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    from portals.models import StudentFeePayment

    payment = StudentFeePayment.objects.filter(id=payment_id, student=request.user).first()
    if payment is None:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Payment not found'}, status=404)
    if payment.status != 'completed':
        from django.http import JsonResponse
        return JsonResponse({'error': 'The receipt is only available after payment is completed.'}, status=409)

    from admissions import documents
    return documents.student_fee_receipt_response(request.user, payment)


# ═══════════════════════════════════════════════════════════════
# PHASE 5: FEE & FINANCIAL ENDPOINTS
# ═══════════════════════════════════════════════════════════════


@auth_router.get("/fee-types", response=List[FeeTypeSchema])
def list_fee_types(request):
    """List all active fee types."""
    return FeeType.objects.filter(is_active=True)


@auth_router.post("/admin/fee-structures")
def create_fee_structure(request, data: FeeStructureCreate):
    """Create a new fee structure (admin only)."""
    if request.user.role not in ('admin', 'staff', 'bursary'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from decimal import Decimal
    fs = FeeStructure.objects.create(
        session=data.session,
        level=data.level,
        semester=data.semester,
        program_id=data.program_id if data.program_id else None,
        is_indigene=data.is_indigene,
        max_installments=data.max_installments,
    )
    return {'id': fs.id, 'message': 'Fee structure created'}


class FeeStructureItemCreate(Schema):
    fee_structure_id: int
    fee_type_id: int
    amount: float
    sort_order: int = 0


@auth_router.post("/admin/fee-structure-items")
def create_fee_structure_item(request, data: FeeStructureItemCreate):
    """Add an item to a fee structure."""
    if request.user.role not in ('admin', 'staff', 'bursary'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from decimal import Decimal
    item = FeeStructureItem.objects.create(
        fee_structure_id=data.fee_structure_id,
        fee_type_id=data.fee_type_id,
        amount=Decimal(str(data.amount)),
        sort_order=data.sort_order,
    )
    item.fee_structure.recompute_total()
    return {'id': item.id, 'fee_structure_id': data.fee_structure_id, 'message': 'Item added'}


@auth_router.get("/admin/fee-structures", response=List[FeeStructureSchema])
def list_fee_structures(request, session: str = '', level: int = 0, is_indigene: bool = False):
    """List fee structures."""
    if request.user.role not in ('admin', 'staff', 'bursary'):
        return []
    qs = FeeStructure.objects.select_related('program').all()
    if session:
        qs = qs.filter(session=session)
    if level:
        qs = qs.filter(level=level)
    qs = qs.filter(is_indigene=is_indigene)
    return qs


@auth_router.get("/admin/fee-structures/{structure_id}/items", response=List[FeeStructureItemSchema])
def list_fee_structure_items(request, structure_id: int):
    """List items in a fee structure."""
    if request.user.role not in ('admin', 'staff', 'bursary'):
        return []
    return FeeStructureItem.objects.filter(fee_structure_id=structure_id).select_related('fee_type')


@auth_router.get("/student/fee-structure")
def student_fee_structure(request, session: str = '2024/2025', semester: str = ''):
    """Get the fee structure applicable to the authenticated student."""
    if request.user.role != 'student':
        return None
    from portals.services import FeeService
    return FeeService.get_student_fee_structure(request.user, session, semester)


@auth_router.get("/student/fee-status")
def student_fee_status(request, session: str = '', semester: str = ''):
    """Check fee status for the student – independent of a published result."""
    from portals.services import FeeService
    if not session:
        session = FeeService._latest_active_fee_session()
    if not semester:
        semester = 'First'
    structure = FeeService.get_student_fee_structure(request.user, session, semester)
    is_clear = FeeService.is_fee_clear(request.user, session, semester)
    total = FeeService.total_outstanding(request.user, session, semester)
    installment_due = FeeService.get_installment_due(request.user, session, semester)
    return {
        'is_clear': is_clear,
        'outstanding_total': total,
        'installment_due': installment_due,
        'structure': structure,
    }


@auth_router.get("/admin/defaulter-report")
def defaulter_report(request, session: str = '2024/2025', semester: str = '', level: int = 0):
    """Generate fee defaulter report."""
    if request.user.role not in ('admin', 'staff', 'bursary'):
        return []
    from portals.services import FeeService
    return FeeService.get_defaulter_report(
        session, semester, level=level if level else None,
    )


@auth_router.post("/student/payment/initialize")
def initialize_student_payment(request, data: PaymentInitRequest):
    """Initialize a student fee payment via chosen gateway."""
    if request.user.role != 'student':
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    from decimal import Decimal
    import secrets
    from portals.services import FeeService

    structure = FeeService.get_student_fee_structure(request.user, data.session, data.semester)
    if not structure:
        from django.http import JsonResponse
        return JsonResponse({'error': 'No fee structure found for your session/level'}, status=400)

    order_id = f"BMU-{request.user.id}-{secrets.token_hex(6).upper()}"
    outstanding = Decimal(str(FeeService.total_outstanding(request.user, data.session, data.semester)))
    installment_due = Decimal(str(FeeService.get_installment_due(request.user, data.session, data.semester)))
    amount = outstanding if data.installment == 'full' else (
        installment_due if installment_due < outstanding else outstanding
    )

    payment = StudentFeePayment.objects.create(
        student=request.user,
        fee_structure_id=structure['id'],
        installment=data.installment,
        session=data.session,
        semester=data.semester or '',
        amount=amount,
        amount_paid=amount,
        status='pending',
        payment_method=data.gateway,
        payment_reference=order_id,
    )

    if data.gateway == 'remita':
        from portals.services import RemitaService
        result = RemitaService.initialize_payment(
            student_name=request.user.full_name,
            email=request.user.email,
            amount=amount,
            order_id=order_id,
        )
        payment.gateway_response = result
        payment.save(update_fields=['gateway_response'])
        return {
            'payment_id': payment.id,
            'order_id': order_id,
            'gateway': 'remita',
            'rrr': result.get('rrr', ''),
            'amount': float(amount),
        }
    else:
        # Paystack
        import requests as http_requests
        paystack_secret = getattr(settings, 'PAYSTACK_SECRET_KEY', '')
        headers = {
            'Authorization': f'Bearer {paystack_secret}',
            'Content-Type': 'application/json',
        }
        payload = {
            'email': request.user.email,
            'amount': int(amount * 100),
            'reference': order_id,
            'callback_url': data.redirect_url or '',
        }
        try:
            resp = http_requests.post(
                'https://api.paystack.co/transaction/initialize',
                json=payload, headers=headers, timeout=30,
            )
            body = resp.json()
            payment.gateway_response = body
            payment.save(update_fields=['gateway_response'])
            return {
                'payment_id': payment.id,
                'order_id': order_id,
                'gateway': 'paystack',
                'authorization_url': body.get('data', {}).get('authorization_url', ''),
                'access_code': body.get('data', {}).get('access_code', ''),
                'amount': float(amount),
            }
        except Exception as e:
            return {'error': str(e)}


@auth_router.post("/student/payment/verify")
def verify_student_payment(request, data: PaymentCallbackSchema):
    """Verify a payment after gateway callback."""
    if request.user.role != 'student':
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    payment = StudentFeePayment.objects.filter(
        student=request.user, payment_reference=data.reference,
    ).first()
    if not payment:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Payment not found'}, status=404)

    if payment.status == 'completed':
        return {
            'status': 'completed',
            'payment_id': payment.id,
            'reference': data.reference,
            'message': 'Already verified',
        }

    if data.gateway == 'remita':
        from portals.services import RemitaService
        result = RemitaService.verify_payment(data.reference)
        if result.get('status') == 'success':
            payment.status = 'completed'
            payment.paid_at = timezone.now()
            payment.gateway_response = result
            payment.save(update_fields=['status', 'paid_at', 'gateway_response'])
        return {
            'status': payment.status,
            'payment_id': payment.id,
            'reference': data.reference,
            'rrr': data.reference,
        }
    else:
        # Paystack
        import requests as http_requests
        paystack_secret = getattr(settings, 'PAYSTACK_SECRET_KEY', '')
        headers = {'Authorization': f'Bearer {paystack_secret}'}
        try:
            resp = http_requests.get(
                f'https://api.paystack.co/transaction/verify/{data.reference}',
                headers=headers, timeout=30,
            )
            body = resp.json()
            payment.gateway_response = body
            payment.save(update_fields=['gateway_response'])
            gw = body.get('data', {})
            if gw.get('status') == 'success':
                # Amount charged must equal the expected fee (kobo on Paystack)
                paid_kobo = int(gw.get('amount') or 0)
                expected_kobo = int(float(payment.amount or 0) * 100)
                if paid_kobo == expected_kobo and (gw.get('currency') or 'NGN') == 'NGN':
                    payment.status = 'completed'
                    payment.paid_at = timezone.now()
                    payment.save(update_fields=['status', 'paid_at'])
                else:
                    payment.status = 'failed'
                    payment.save(update_fields=['status'])
            return {
                'status': payment.status,
                'payment_id': payment.id,
                'reference': data.reference,
                'paystack_data': gw,
            }
        except Exception as e:
            return {'error': str(e)}


# ── Bursary Dashboard & Scholarship Verification ──────────────


class ScholarshipVerifySchema(Schema):
    record_id: int
    action: str  # 'verify' | 'reject'
    notes: str = ''


class BursaryDashboardSchema(Schema):
    pending_verifications: int
    total_collections: float = 0.0
    defaulters_count: int = 0
    pending_scholarships: int = 0
    recent_payments: List[dict] = []

    @staticmethod
    def resolve_pending_verifications(obj):
        return obj.get('pending_verifications', 0)

    @staticmethod
    def resolve_total_collections(obj):
        return obj.get('total_collections', 0.0)

    @staticmethod
    def resolve_defaulters_count(obj):
        return obj.get('defaulters_count', 0)

    @staticmethod
    def resolve_pending_scholarships(obj):
        return obj.get('pending_scholarships', 0)

    @staticmethod
    def resolve_recent_payments(obj):
        return obj.get('recent_payments', [])


@auth_router.get("/bursary/dashboard")
def bursary_dashboard(request, session: str = '2024/2025'):
    """Bursary dashboard overview data."""
    if request.user.role not in ('bursary', 'admin', 'staff'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from portals.models import StudentFeePayment, ScholarshipRecord, FeeStructure
    from django.db.models import Sum, Q

    pending_scholarships = ScholarshipRecord.objects.filter(status='pending').count()
    pending_verifications = StudentFeePayment.objects.filter(
        status='pending', is_scholarship=False,
    ).count()
    total_collections = StudentFeePayment.objects.filter(
        status='completed', session=session,
    ).aggregate(total=Sum('amount_paid'))['total'] or 0

    fs_count = FeeStructure.objects.filter(session=session).count()
    from portals.services import FeeService
    defaulters = FeeService.get_defaulter_report(session)
    defaulters_count = len(defaulters) if defaulters else 0

    recent = StudentFeePayment.objects.filter(
        status='completed',
    ).select_related('student', 'fee_structure').order_by('-created_at')[:10]

    return {
        'pending_verifications': pending_verifications,
        'total_collections': float(total_collections),
        'defaulters_count': defaulters_count,
        'pending_scholarships': pending_scholarships,
        'recent_payments': [
            {
                'id': p.id,
                'student': p.student.full_name,
                'amount': float(p.amount_paid),
                'method': p.payment_method,
                'reference': p.payment_reference,
                'date': p.paid_at.isoformat() if p.paid_at else p.created_at.isoformat(),
                'status': p.status,
            }
            for p in recent
        ],
    }


@auth_router.get("/bursary/pending-scholarships")
def bursary_pending_scholarships(request):
    """List scholarship records pending verification."""
    if request.user.role not in ('bursary', 'admin', 'staff'):
        return []
    from portals.models import ScholarshipRecord
    return ScholarshipRecord.objects.filter(status='pending').select_related('student')


@auth_router.get("/bursary/pending-payments")
def bursary_pending_payments(request, session: str = '2024/2025'):
    """List pending fee payments for verification."""
    if request.user.role not in ('bursary', 'admin', 'staff'):
        return []
    from portals.models import StudentFeePayment
    return StudentFeePayment.objects.filter(
        status='pending', is_scholarship=False,
    ).select_related('student', 'fee_structure__items__fee_type').order_by('-created_at')[:50]


@auth_router.post("/bursary/verify-scholarship")
def bursary_verify_scholarship(request, data: ScholarshipVerifySchema):
    """Bursary verifies or rejects a scholarship record."""
    if request.user.role not in ('bursary', 'admin', 'staff'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from portals.models import ScholarshipRecord
    from django.utils import timezone

    try:
        rec = ScholarshipRecord.objects.get(id=data.record_id, status='pending')
    except ScholarshipRecord.DoesNotExist:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Record not found or already processed'}, status=404)

    if data.action == 'verify':
        rec.status = 'verified'
        rec.verified_by = request.user
        rec.verified_at = timezone.now()
        rec.notes = data.notes or 'Verified by bursary'
        rec.save()
        from portals.emails import notify_scholarship_updated
        notify_scholarship_updated(rec, verified=True, note=data.notes)

        return {'message': 'Scholarship verified', 'id': rec.id, 'status': 'verified'}
    elif data.action == 'reject':
        rec.status = 'rejected'
        rec.verified_by = request.user
        rec.verified_at = timezone.now()
        rec.notes = data.notes or 'Rejected by bursary'
        rec.save()
        from portals.emails import notify_scholarship_updated
        notify_scholarship_updated(rec, verified=False, note=data.notes)
        return {'message': 'Scholarship rejected', 'id': rec.id, 'status': 'rejected'}
    else:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Invalid action. Use "verify" or "reject"'}, status=400)


# ── HOD Dashboard ─────────────────────────────────────────────

@auth_router.get("/hod/dashboard")
def hod_dashboard(request, session: str = '2024/2025'):
    """HOD dashboard with department-level stats."""
    if request.user.role not in ('hod', 'faculty', 'staff', 'admin'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from academics.models import Department, Course
    from portals.models import StudentCourse

    try:
        dept = Department.objects.get(hod=request.user)
    except Department.DoesNotExist:
        dept = request.user.department

    dept_name = dept.name if dept else 'N/A'
    total_courses = Course.objects.filter(department=dept, is_active=True).count() if dept else 0

    # Students in programs under this department
    total_students = User.objects.filter(
        role='student', is_active=True, program__department=dept
    ).count() if dept else 0

    # Lecturers (staff/faculty in this department)
    total_lecturers = User.objects.filter(
        role__in=('faculty', 'staff'), is_active=True,
        department=dept,
    ).count() if dept else 0

    pending_approvals = StudentCourse.objects.filter(
        course__department=dept, result_status='submitted',
    ).count() if dept else 0

    courses_list = Course.objects.filter(department=dept, is_active=True)[:10] if dept else []
    approvals_list = StudentCourse.objects.filter(
        course__department=dept, result_status='submitted',
    ).select_related('student', 'course')[:10] if dept else []

    return {
        'total_students': total_students,
        'total_courses': total_courses,
        'total_lecturers': total_lecturers,
        'pending_approvals': pending_approvals,
        'department': dept_name,
        'courses': [
            {'code': c.code, 'title': c.title, 'lecturer': ''}
            for c in courses_list
        ],
        'recent_approvals': [
            {
                'student': sc.student.full_name,
                'course': sc.course.code,
                'status': sc.result_status,
            }
            for sc in approvals_list
        ],
    }


# ── Dean Dashboard ────────────────────────────────────────────

@auth_router.get("/dean/dashboard")
def dean_dashboard(request, session: str = '2024/2025'):
    """Dean dashboard with faculty-level stats."""
    if request.user.role not in ('dean', 'faculty', 'staff', 'admin'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from academics.models import FacultyUnit, Department
    from portals.models import StudentCourse
    from academics.models import Course

    try:
        faculty = FacultyUnit.objects.get(dean=request.user)
    except FacultyUnit.DoesNotExist:
        faculty = None

    faculty_name = faculty.name if faculty else 'All Faculties'
    depts = Department.objects.filter(faculty=faculty) if faculty else Department.objects.none()
    dept_ids = depts.values_list('id', flat=True)

    total_students = User.objects.filter(
        role='student', is_active=True, program__department_id__in=dept_ids,
    ).count() if dept_ids else User.objects.filter(role='student', is_active=True).count()

    total_departments = depts.count() if faculty else Department.objects.count()
    total_lecturers = User.objects.filter(
        role__in=('faculty', 'staff'), is_active=True,
        department_id__in=dept_ids,
    ).count() if dept_ids else User.objects.filter(role__in=('faculty', 'staff'), is_active=True).count()

    pending_approvals = StudentCourse.objects.filter(
        course__department_id__in=dept_ids, result_status='submitted',
    ).count() if dept_ids else StudentCourse.objects.filter(result_status='submitted').count()

    return {
        'total_students': total_students,
        'total_departments': total_departments,
        'total_lecturers': total_lecturers,
        'pending_approvals': pending_approvals,
        'faculty': faculty_name,
        'departments': [
            {
                'name': d.name,
                'students': User.objects.filter(role='student', is_active=True, program__department=d).count(),
                'lecturers': User.objects.filter(role__in=('faculty', 'staff'), is_active=True, department=d).count(),
            }
            for d in (depts if faculty else Department.objects.all())
        ],
        'recent_approvals': [
            {
                'department': getattr(sc.course.department, 'name', ''),
                'course': sc.course.code,
                'count': 1,
            }
            for sc in (
                StudentCourse.objects.filter(
                    course__department_id__in=dept_ids, result_status='submitted',
                ).select_related('student', 'course', 'course__department')[:10]
                if dept_ids else StudentCourse.objects.filter(result_status='submitted').select_related('student', 'course', 'course__department')[:10]
            )
        ],
    }


# ── VC Dashboard ──────────────────────────────────────────────

@auth_router.get("/vc/dashboard")
def vc_dashboard(request, session: str = '2024/2025'):
    """VC dashboard with university-wide stats."""
    if request.user.role not in ('vc', 'admin', 'staff', 'faculty'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from academics.models import College, Program
    from portals.models import StudentResult

    total_students = User.objects.filter(role='student', is_active=True).count()
    total_faculty_members = User.objects.filter(role='faculty', is_active=True).count()
    total_staff = User.objects.filter(role='staff', is_active=True).count()
    total_programs = Program.objects.count()

    avg_result = StudentResult.objects.filter(is_published=True).aggregate(
        avg_cgpa=Avg('cgpa')
    )
    average_gpa = float(avg_result['avg_cgpa']) if avg_result['avg_cgpa'] else 0.0

    # Graduation rate: count student results with cgpa >= 1.0 (graduating)
    total_with_results = StudentResult.objects.filter(is_published=True).values('student').distinct().count()
    graduating = StudentResult.objects.filter(is_published=True, cgpa__gte=1.0).values('student').distinct().count()
    graduation_rate = round((graduating / total_with_results * 100) if total_with_results > 0 else 0)

    colleges = College.objects.filter(is_active=True)
    total_publications = sum(
        User.objects.filter(college=c, role='faculty').aggregate(
            total=Sum('publications_count')
        )['total'] or 0
        for c in colleges
    )

    return {
        'total_students': total_students,
        'total_faculty': total_faculty_members,
        'total_staff': total_staff,
        'total_programs': total_programs,
        'average_gpa': average_gpa,
        'graduation_rate': graduation_rate,
        'colleges': [
            {
                'name': c.name,
                'students': User.objects.filter(college=c, role='student', is_active=True).count(),
            }
            for c in colleges
        ],
        'recent_publications': total_publications,
    }


# ── Registrar Dashboard ──────────────────────────────────────

@auth_router.get("/registrar/dashboard")
def registrar_dashboard(request, session: str = '2024/2025'):
    """Registrar dashboard with enrollment and registration stats."""
    if request.user.role not in ('registrar', 'admin', 'staff'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from academics.models import Program
    from portals.models import Registration

    enrolled_students = User.objects.filter(role='student', is_active=True).count()

    active_sessions = Registration.objects.values_list('academic_year', flat=True).distinct().count()
    if active_sessions == 0:
        active_sessions = 1  # current session

    pending_registrations = Registration.objects.filter(status='submitted').count()
    completed_registrations = Registration.objects.filter(status='registered').count()

    programs = Program.objects.all()
    recent_regs = Registration.objects.filter(
        status__in=('submitted', 'registered'),
    ).select_related('student', 'student__student_profile').order_by('-submitted_at')[:10]

    return {
        'enrolled_students': enrolled_students,
        'active_sessions': active_sessions,
        'pending_registrations': pending_registrations,
        'completed_registrations': completed_registrations,
        'programs': [
            {
                'name': f"{p.degree} {p.title}" if p.degree else p.title,
                'students': User.objects.filter(program=p, role='student', is_active=True).count(),
            }
            for p in programs
        ],
        'recent_registrations': [
            {
                'student': r.student.student_profile.matric_number if hasattr(r.student, 'student_profile') and r.student.student_profile else r.student.full_name,
                'program': r.student.program.title if r.student.program else '',
                'date': r.submitted_at.isoformat() if r.submitted_at else '',
                'status': r.status,
            }
            for r in recent_regs
        ],
    }


# Site-wide Search Schema
class SearchResultItem(Schema):
    id: int
    title: str
    type: str
    slug: Optional[str] = None
    description: Optional[str] = None
    url: str
    image: Optional[str] = None
    metadata: Optional[dict] = None


class SearchResponse(Schema):
    query: str
    total_results: int
    results: List[SearchResultItem]
    authors_count: int
    publications_count: int
    programs_count: int
    news_count: int
    events_count: int


def _search_snippet(text, length=150):
    """Truncate a description for a search result, tolerating None/blank values."""
    text = (text or "").strip()
    if not text:
        return ""
    return text[:length] + "..." if len(text) > length else text


# Site-wide Search Endpoint
@public_router.get("/search", response=SearchResponse)
@ratelimit('site_search', limit=30, window=60)
def site_search(request, q: str = "", limit: int = 20):
    """
    Site-wide search across people, publications, programs, news, events and academic units.

    Every result carries a `url` that matches a frontend route, so results are directly clickable.

    Query parameters:
    - q: Search query string
    - limit: Maximum number of results per category
    """
    if not q or len(q) < 2:
        return {
            "query": q,
            "total_results": 0,
            "results": [],
            "authors_count": 0,
            "publications_count": 0,
            "programs_count": 0,
            "news_count": 0,
            "events_count": 0
        }

    from django.db.models import Q
    results = []

    # Search Faculty members -> /research/faculty/:id
    faculty_member_qs = Faculty.objects.filter(
        Q(is_active=True) &
        (Q(first_name__icontains=q) |
         Q(last_name__icontains=q) |
         Q(email__icontains=q) |
         Q(research_interests__icontains=q) |
         Q(position__icontains=q))
    ).select_related('department', 'college')[:limit]

    for member in faculty_member_qs:
        results.append({
            "id": member.id,
            "title": f"{member.title} {member.first_name} {member.last_name}".strip(),
            "type": "faculty",
            "slug": None,
            "description": " · ".join(filter(None, [
                member.get_position_display(),
                member.department.name if member.department else None,
                member.college.name if member.college else None,
            ])),
            "url": f"/research/faculty/{member.id}",
            "image": member.profile_image.url if member.profile_image else None,
            "metadata": {
                "department": member.department.name if member.department else None,
                "college": member.college.name if member.college else None,
                "position": member.get_position_display(),
                "citations": member.citations
            }
        })

    # Search University leadership -> /about/leadership/:id
    leadership_qs = Leadership.objects.filter(
        Q(is_active=True) &
        (Q(first_name__icontains=q) |
         Q(last_name__icontains=q) |
         Q(position__icontains=q) |
         Q(specific_title__icontains=q))
    ).select_related('department', 'college')[:limit]

    for leader in leadership_qs:
        results.append({
            "id": leader.id,
            "title": f"{leader.title} {leader.first_name} {leader.last_name}".strip(),
            "type": "leadership",
            "slug": None,
            "description": leader.specific_title or leader.get_position_display(),
            "url": f"/about/leadership/{leader.id}",
            "image": leader.photo.url if leader.photo else None,
            "metadata": {
                "position": leader.get_position_display(),
                "department": leader.department.name if leader.department else None,
                "college": leader.college.name if leader.college else None
            }
        })

    authors_count = len(faculty_member_qs) + len(leadership_qs)

    # Search Publications -> /research/publications/:id
    # `authors` is a M2M to academics.Faculty, so the lookup must traverse to a concrete field.
    publication_qs = Publication.objects.filter(
        Q(title__icontains=q) |
        Q(authors__first_name__icontains=q) |
        Q(authors__last_name__icontains=q) |
        Q(authors__email__icontains=q) |
        Q(external_authors__icontains=q) |
        Q(abstract__icontains=q) |
        Q(journal_name__icontains=q)
    ).distinct().order_by('-year')[:limit]

    for pub in publication_qs:
        author_names = ", ".join(
            f"{a.title} {a.first_name} {a.last_name}".strip()
            for a in pub.authors.all()[:5]
        )
        results.append({
            "id": pub.id,
            "title": pub.title,
            "type": "publication",
            "slug": None,
            "description": f"{author_names} ({pub.year})" if author_names else f"({pub.year})",
            "url": f"/research/publications/{pub.id}",
            "image": None,
            "metadata": {
                "year": pub.year,
                "journal": pub.journal_name,
                "publication_type": pub.publication_type,
                "citations": pub.citations
            }
        })
    publications_count = len(publication_qs)

    # Search Programs -> /academics/programs/:slug
    program_qs = Program.objects.filter(
        Q(is_active=True) &
        (Q(title__icontains=q) |
         Q(description__icontains=q) |
         Q(degree__icontains=q) |
         Q(overview__icontains=q))
    )[:limit]

    for prog in program_qs:
        results.append({
            "id": prog.id,
            "title": prog.title,
            "type": "program",
            "slug": prog.slug,
            "description": _search_snippet(prog.description),
            "url": f"/academics/programs/{prog.slug}",
            "image": None,
            "metadata": {
                "degree": prog.degree,
                "duration": prog.duration,
                "level": prog.level
            }
        })
    programs_count = len(program_qs)

    # Search News -> /news/:slug
    news_qs = NewsItem.objects.filter(
        Q(is_published=True) &
        (Q(title__icontains=q) |
         Q(content__icontains=q) |
         Q(excerpt__icontains=q))
    )[:limit]

    for news in news_qs:
        results.append({
            "id": news.id,
            "title": news.title,
            "type": "news",
            "slug": news.slug,
            "description": _search_snippet(news.excerpt),
            "url": f"/news/{news.slug}",
            "image": news.featured_image.url if news.featured_image else None,
            "metadata": {
                "category": news.category,
                "published_at": news.published_at.isoformat() if news.published_at else None,
                "author": news.author
            }
        })
    news_count = len(news_qs)

    # Search Events -> /events/:slug
    event_qs = Event.objects.filter(
        Q(is_published=True) &
        (Q(title__icontains=q) |
         Q(description__icontains=q) |
         Q(category__icontains=q))
    )[:limit]

    for event in event_qs:
        results.append({
            "id": event.id,
            "title": event.title,
            "type": "event",
            "slug": event.slug,
            "description": _search_snippet(event.description),
            "url": f"/events/{event.slug}",
            "image": event.featured_image.url if event.featured_image else None,
            "metadata": {
                "event_date": event.event_date.isoformat() if event.event_date else None,
                "location": event.location,
                "category": event.category
            }
        })
    events_count = len(event_qs)

    # Search Colleges -> /colleges/:slug
    college_qs = College.objects.filter(
        Q(is_active=True) &
        (Q(name__icontains=q) |
         Q(description__icontains=q) |
         Q(overview_content__icontains=q))
    )[:5]

    for college in college_qs:
        results.append({
            "id": college.id,
            "title": college.name,
            "type": "college",
            "slug": college.slug,
            "description": _search_snippet(college.description),
            "url": f"/colleges/{college.slug}",
            "image": college.banner_image.url if college.banner_image else None,
            "metadata": {
                "provost": college.leadership_name,
                "established_year": college.established_year
            }
        })

    # Search Faculties (academic units) -> /faculties/:slug
    faculty_unit_qs = FacultyUnit.objects.filter(
        Q(is_active=True) &
        (Q(name__icontains=q) |
         Q(description__icontains=q) |
         Q(code__icontains=q))
    )[:5]

    for faculty_unit in faculty_unit_qs:
        results.append({
            "id": faculty_unit.id,
            "title": faculty_unit.name,
            "type": "faculty_unit",
            "slug": faculty_unit.slug,
            "description": _search_snippet(faculty_unit.description),
            "url": f"/faculties/{faculty_unit.slug}",
            "image": faculty_unit.banner_image.url if faculty_unit.banner_image else None,
            "metadata": {
                "dean": faculty_unit.leadership_name,
                "college": faculty_unit.college.name if faculty_unit.college else None
            }
        })

    # Search Departments -> /departments/:slug
    dept_qs = Department.objects.filter(
        Q(is_active=True) &
        (Q(name__icontains=q) |
         Q(description__icontains=q) |
         Q(code__icontains=q))
    )[:5]

    for dept in dept_qs:
        results.append({
            "id": dept.id,
            "title": dept.name,
            "type": "department",
            "slug": dept.slug,
            "description": _search_snippet(dept.description),
            "url": f"/departments/{dept.slug}",
            "image": dept.banner_image.url if dept.banner_image else None,
            "metadata": {
                "hod": dept.leadership_name,
                "faculty": dept.faculty.name if dept.faculty else None
            }
        })

    return {
        "query": q,
        "total_results": len(results),
        "results": results,
        "authors_count": authors_count,
        "publications_count": publications_count,
        "programs_count": programs_count,
        "news_count": news_count,
        "events_count": events_count
    }


# ============================================================================
# CPD COURSES API (Public)
# ============================================================================

from portals.models import CPDCourse, CPDEnrollment
import json

class CPDCourseSchema(Schema):
    id: int
    title: str
    slug: str
    code: str
    category: str
    category_display: str = Field(..., alias="get_category_display")
    description: str
    learning_objectives: List[str]
    curriculum: List[str]
    duration_hours: int
    duration_days: int
    credit_hours: int
    delivery_mode: str
    delivery_mode_display: str = Field(..., alias="get_delivery_mode_display")
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    enrollment_deadline: Optional[str] = None
    max_participants: int
    enrolled_count: int
    fee_local: Optional[float] = None
    fee_intl: Optional[float] = None
    instructor_name: str
    status: str
    is_featured: bool
    thumbnail: Optional[str] = None

    @staticmethod
    def resolve_start_date(obj):
        return obj.start_date.isoformat() if obj.start_date else None

    @staticmethod
    def resolve_end_date(obj):
        return obj.end_date.isoformat() if obj.end_date else None

    @staticmethod
    def resolve_enrollment_deadline(obj):
        return obj.enrollment_deadline.isoformat() if obj.enrollment_deadline else None

    @staticmethod
    def resolve_thumbnail(obj):
        return obj.thumbnail.url if obj.thumbnail else None


@public_router.get("/cpd-courses", response=List[CPDCourseSchema])
@paginate
def list_cpd_courses(request, category: Optional[str] = None, delivery_mode: Optional[str] = None):
    """List published CPD courses"""
    qs = CPDCourse.objects.filter(status__in=['published', 'ongoing'])
    if category:
        qs = qs.filter(category=category)
    if delivery_mode:
        qs = qs.filter(delivery_mode=delivery_mode)
    return qs.order_by('-is_featured', 'display_order')


@public_router.get("/cpd-courses/{slug}", response=CPDCourseSchema)
def get_cpd_course(request, slug: str):
    """Get CPD course details by slug"""
    return get_object_or_404(CPDCourse, slug=slug)


class CPDEnrollmentSchema(Schema):
    id: int
    course_id: int
    course_title: str = Field(..., alias="course.title")
    course_code: str = Field(..., alias="course.code")
    course_category: str = Field(..., alias="course.category")
    course_slug: str = Field(..., alias="course.slug")
    course_thumbnail: Optional[str] = None
    course_credit_hours: int = 0
    progress_percentage: int
    status: str
    status_display: str = Field(..., alias="get_status_display")
    completed_at: Optional[datetime] = None
    certificate_issued: bool
    enrolled_at: datetime

    @staticmethod
    def resolve_course_thumbnail(obj):
        return obj.course.thumbnail.url if obj.course and obj.course.thumbnail else None

    @staticmethod
    def resolve_course_credit_hours(obj):
        return obj.course.credit_hours or 0

    @staticmethod
    def resolve_enrolled_at(obj):
        return obj.enrolled_at


# ============================================================================
# AUTHENTICATED PORTAL ENDPOINTS
# ============================================================================

class StudentDashboardSchema(Schema):
    total_courses: int = 0
    current_gpa: Optional[float] = None
    current_cgpa: Optional[float] = None
    total_fees_paid: float = 0
    pending_fees: float = 0
    amount_due: float = 0
    fee_structure: Optional[dict] = None
    upcoming_events: List[dict] = []
    recent_results: List[StudentResultSchema] = []
    enrolled_courses: List[dict] = []
    cpd_enrollments: List[CPDEnrollmentSchema] = []
    notifications: List[dict] = []
    profile_summary: dict = {}
    workflow: dict = {}
    onboarding: dict = {}


@auth_router.get("/student/dashboard", response=StudentDashboardSchema)
def student_dashboard(request):
    """Get student dashboard data"""
    if request.user.role != 'student':
        return StudentDashboardSchema()

    from django.db.models import Sum, Count
    from django.utils import timezone
    from content.models import Event, Announcement
    from portals.models import Registration, HostelAllocation

    results = StudentResult.objects.filter(student=request.user, is_published=True).order_by('-session', '-semester')
    current_result = results.first()

    payments = StudentFeePayment.objects.filter(student=request.user)
    total_paid = payments.filter(status='completed').aggregate(total=Sum('amount_paid'))['total'] or 0
    from portals.services import FeeService
    active_session = current_result.session if current_result else FeeService._latest_active_fee_session()
    active_semester = current_result.semester if current_result else 'First'
    amount_due = float(FeeService.total_outstanding(request.user, active_session, active_semester))
    fee_structure = FeeService.get_student_fee_structure(request.user, active_session, active_semester)

    enrolled = []
    for sc in StudentCourse.objects.filter(student=request.user, session__isnull=False).select_related('course')[:20]:
        enrolled.append({
            'id': sc.id,
            'course_code': sc.course.code,
            'course_title': sc.course.title,
            'credit_units': sc.course.credit_units,
            'total_score': float(sc.total_score) if sc.total_score else None,
            'grade': sc.grade,
            'attendance_percentage': float(sc.attendance_percentage) if sc.attendance_percentage else None,
        })

    upcoming = Event.objects.filter(is_published=True, event_date__gte=timezone.now()).order_by('event_date')[:5]
    cpd_enrolls = CPDEnrollment.objects.filter(user=request.user).select_related('course')[:10]

    notifications = []
    latest_reg = Registration.objects.filter(student=request.user).order_by('-created_at').first()
    if latest_reg:
        status_map = {
            'draft': ('Course Registration Draft', f'Your {latest_reg.academic_year} {latest_reg.semester} registration is still in draft.', 'warning'),
            'submitted': ('Registration Submitted', f'Your {latest_reg.academic_year} {latest_reg.semester} registration is awaiting approval.', 'info'),
            'advisor_approved': ('Advisor Approved', f'Advisor has approved your {latest_reg.academic_year} registration.', 'info'),
            'hod_approved': ('HOD Approved', f'HOD has approved your {latest_reg.academic_year} registration.', 'info'),
            'dean_approved': ('Dean Approved', f'Dean has approved your {latest_reg.academic_year} registration.', 'success'),
            'registered': ('Registration Completed', f'Your {latest_reg.academic_year} registration is complete.', 'success'),
        }
        if latest_reg.status in status_map:
            title, message, ntype = status_map[latest_reg.status]
            notifications.append({'title': title, 'message': message, 'date': timezone.localtime(latest_reg.updated_at).strftime('%b %d, %Y %H:%M'), 'type': ntype})
    if amount_due > 0:
        notifications.append({'title': 'Outstanding Fees', 'message': f'You have ₦{amount_due:,.2f} outstanding for {active_session} {active_semester}.', 'date': timezone.localtime(timezone.now()).strftime('%b %d, %Y %H:%M'), 'type': 'warning'})
    pending_hostel = HostelAllocation.objects.filter(student=request.user, status__in=['pending', 'offered', 'accepted']).order_by('-requested_at').first()
    if pending_hostel:
        notifications.append({'title': 'Hostel Application', 'message': f'Hostel status: {pending_hostel.get_status_display()}.', 'date': timezone.localtime(pending_hostel.updated_at).strftime('%b %d, %Y %H:%M'), 'type': 'info'})
    try:
        from portals.models import TranscriptRequest as _TR, ClearanceRequest as _CR
        latest_tr = _TR.objects.filter(student=request.user).order_by('-updated_at').first()
        if latest_tr:
            ntype = 'success' if latest_tr.status in ('ready','delivered') else ('warning' if latest_tr.status in ('rejected','cancelled') else 'info')
            msg = f'Transcript request is {latest_tr.get_status_display().lower()}.'
            if latest_tr.payment_status not in ('paid','waived'):
                msg += f' Payment: {latest_tr.payment_status}.'
            notifications.append({'title': 'Transcript Request', 'message': msg, 'date': timezone.localtime(latest_tr.updated_at).strftime('%b %d, %Y %H:%M'), 'type': ntype})
        latest_cr = _CR.objects.filter(student=request.user).order_by('-updated_at').first()
        if latest_cr:
            ntype = 'success' if latest_cr.status == 'approved' else ('warning' if latest_cr.status in ('rejected','cancelled') else 'info')
            notifications.append({'title': 'Clearance Request', 'message': f'{latest_cr.get_request_type_display()} is {latest_cr.get_status_display().lower()}.', 'date': timezone.localtime(latest_cr.updated_at).strftime('%b %d, %Y %H:%M'), 'type': ntype})
    except Exception:
        pass
    for ann in Announcement.objects.filter(is_published=True, audience__in=['all', 'students']).order_by('-published_at', '-created_at')[:3]:
        dt = ann.published_at or ann.created_at
        notifications.append({'title': ann.title, 'message': ann.message[:140], 'date': timezone.localtime(dt).strftime('%b %d, %Y %H:%M'), 'type': ann.priority if ann.priority in ('warning', 'success') else 'info'})
    notifications = notifications[:8]

    profile = getattr(request.user, 'student_profile', None)
    profile_summary = {
        'matric_number': getattr(profile, 'matric_number', '') or '',
        'level': getattr(profile, 'current_level', None),
        'semester': getattr(profile, 'current_semester', '') or '',
        'program': request.user.program.title if request.user.program else '',
        'department': request.user.department.name if request.user.department else '',
    }

    # Workflow summary for student dashboard
    reg_status = latest_reg.status if latest_reg else 'not_started'
    reg_label = dict(Registration.STATUS_CHOICES).get(reg_status, 'Not started') if latest_reg else 'Not started'
    hostel_latest = HostelAllocation.objects.filter(student=request.user).order_by('-requested_at').first()
    hostel_status = hostel_latest.status if hostel_latest else 'not_started'
    hostel_label = hostel_latest.get_status_display() if hostel_latest else 'Not started'
    clearance = None
    try:
        from portals.services import ClearanceService
        clearance = ClearanceService.get_clearance_status(request.user, active_session, active_semester)
    except Exception:
        clearance = None
    if clearance:
        all_reqs = [clearance.get('fees_clear'), clearance.get('library_clear'), clearance.get('hostel_clear'), clearance.get('results_published'), clearance.get('no_disciplinary')]
        if all(all_reqs):
            clearance_status, clearance_label = 'cleared', 'Cleared'
        elif any(r is False for r in all_reqs):
            clearance_status, clearance_label = 'pending', 'Pending requirements'
        else:
            clearance_status, clearance_label = 'in_progress', 'In progress'
    else:
        clearance_status, clearance_label = 'unknown', 'Unavailable'
    transcript_latest = TranscriptRequest.objects.filter(student=request.user).order_by('-requested_at').first() if 'TranscriptRequest' in globals() else None
    try:
        from portals.models import TranscriptRequest as _TR
        transcript_latest = _TR.objects.filter(student=request.user).order_by('-requested_at').first()
    except Exception:
        transcript_latest = None
    transcript_status = transcript_latest.status if transcript_latest else 'none'
    transcript_label = transcript_latest.get_status_display() if transcript_latest else 'No request'
    workflow = {
        'registration': {'status': reg_status, 'label': reg_label, 'link': '/portals/student/course-registration', 'detail': f'{latest_reg.academic_year} {latest_reg.semester}' if latest_reg else 'Start registration'},
        'fees': {'status': 'clear' if amount_due <= 0 else 'outstanding', 'label': 'Cleared' if amount_due <= 0 else 'Outstanding', 'link': '/portals/student/fees', 'detail': f'?{amount_due:,.2f} due' if amount_due > 0 else f'{active_session} {active_semester}'},
        'hostel': {'status': hostel_status, 'label': hostel_label, 'link': '/portals/student/hostel', 'detail': hostel_latest.hostel_name if hostel_latest and hostel_latest.hostel_name else 'Apply or track hostel'},
        'clearance': {'status': clearance_status, 'label': clearance_label, 'link': '/portals/student/clearance', 'detail': f'{active_session} {active_semester}'},
        'results': {'status': 'available' if current_result else 'none', 'label': 'Published' if current_result else 'No published result', 'link': '/portals/student/results', 'detail': f'{current_result.session} {current_result.semester}' if current_result else 'Awaiting publication'},
        'transcript': {'status': transcript_status, 'label': transcript_label, 'link': '/portals/student/transcript', 'detail': transcript_latest.purpose if transcript_latest else 'Request official transcript'},
    }

    # Entry/onboarding checklist (bridges admissions acceptance -> active student)
    admission_app = None
    try:
        from admissions.models import Application as AdmissionApplication
        admission_app = AdmissionApplication.objects.filter(applicant=request.user).order_by('-submitted_at', '-updated_at').first()
    except Exception:
        admission_app = None
    profile_complete = bool(getattr(request.user, 'first_name', '') and getattr(request.user, 'last_name', '') and getattr(request.user, 'phone', '') and request.user.program_id and request.user.department_id and getattr(profile, 'current_level', None))
    photo_ok = bool(getattr(request.user, 'profile_image', None) and getattr(request.user.profile_image, 'name', ''))
    docs_ok = bool(getattr(admission_app, 'acceptance_fee_status', '') in ('completed', 'waived')) if admission_app else True
    onboarding_steps = [
        {'key': 'acceptance', 'label': 'Admission offer accepted', 'done': bool(getattr(admission_app, 'provisional_admission_accepted', False)) if admission_app else True, 'link': '/portals/applicant', 'detail': 'Offer accepted' if (not admission_app or admission_app.provisional_admission_accepted) else 'Accept offer in applicant portal'},
        {'key': 'acceptance_fee', 'label': 'Acceptance fee settled', 'done': bool(getattr(admission_app, 'acceptance_fee_paid', lambda: True)()) if admission_app else True, 'link': '/portals/applicant', 'detail': 'Paid/waived' if (not admission_app or admission_app.acceptance_fee_paid()) else 'Pay acceptance fee'},
        {'key': 'profile', 'label': 'Student profile completed', 'done': profile_complete, 'link': '/portals/student/profile', 'detail': 'Profile complete' if profile_complete else 'Complete profile details'},
        {'key': 'photo', 'label': 'Profile photo uploaded', 'done': photo_ok, 'link': '/portals/student/profile', 'detail': 'Photo uploaded' if photo_ok else 'Upload passport photo'},
        {'key': 'registration', 'label': 'Course registration started', 'done': reg_status in ('submitted','advisor_approved','hod_approved','dean_approved','registered'), 'link': '/portals/student/course-registration', 'detail': reg_label},
        {'key': 'fees', 'label': 'School fees cleared', 'done': amount_due <= 0, 'link': '/portals/student/fees', 'detail': 'Cleared' if amount_due <= 0 else f'?{amount_due:,.2f} due'},
    ]
    done_count = sum(1 for s in onboarding_steps if s['done'])
    onboarding = {
        'is_new_student': bool(admission_app) or not bool(getattr(profile, 'matric_number', '')),
        'completed_steps': done_count,
        'total_steps': len(onboarding_steps),
        'progress_percent': int((done_count / len(onboarding_steps)) * 100) if onboarding_steps else 100,
        'matric_number': getattr(profile, 'matric_number', '') or '',
        'matriculated': bool(getattr(profile, 'matriculated_at', None)) or bool(getattr(profile, 'matric_number', '')),
        'steps': onboarding_steps,
    }

    return {
        'total_courses': len(enrolled),
        'current_gpa': float(current_result.gpa) if current_result else None,
        'current_cgpa': float(current_result.cgpa) if current_result else None,
        'total_fees_paid': float(total_paid),
        'pending_fees': float(amount_due),
        'amount_due': float(amount_due),
        'fee_structure': fee_structure,
        'upcoming_events': [{
            'id': e.id,
            'title': e.title,
            'event_date': e.event_date.isoformat() if e.event_date else None,
            'location': e.location,
            'event_type': e.event_type,
        } for e in upcoming],
        'recent_results': [{
            'session': r.session,
            'semester': r.semester,
            'level': r.level,
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'academic_status': r.academic_status,
            'is_published': r.is_published,
        } for r in results[:5]],
        'enrolled_courses': enrolled,
        'cpd_enrollments': [CPDEnrollmentSchema.from_orm(e) for e in cpd_enrolls],
        'notifications': notifications,
        'profile_summary': profile_summary,
        'workflow': workflow,
        'onboarding': onboarding,
    }


# ============================================================================
# COURSE REGISTRATION SCHEMAS
# ============================================================================

class CourseRegistrationSchema(Schema):
    id: int
    academic_year: str
    semester: str
    level: int
    status: str
    total_credit_units: int
    remarks: str = ""
    submitted_at: Optional[datetime] = None
    advisor_approved_at: Optional[datetime] = None
    hod_approved_at: Optional[datetime] = None
    dean_approved_at: Optional[datetime] = None
    registered_at: Optional[datetime] = None
    advisor_name: Optional[str] = None
    hod_name: Optional[str] = None
    dean_name: Optional[str] = None
    created_at: datetime
    courses: List[dict] = []
    curriculum_framework: Optional[str] = None
    min_credit_units: Optional[int] = None
    max_credit_units: Optional[int] = None

    @staticmethod
    def resolve_curriculum_framework(obj):
        program = getattr(obj.student, 'program', None)
        return program.curriculum_framework if program else None

    @staticmethod
    def resolve_min_credit_units(obj):
        program = getattr(obj.student, 'program', None)
        return program.min_credit_units if program else None

    @staticmethod
    def resolve_max_credit_units(obj):
        program = getattr(obj.student, 'program', None)
        return program.max_credit_units if program else None

    @staticmethod
    def resolve_advisor_name(obj):
        return obj.advisor.full_name if obj.advisor else None

    @staticmethod
    def resolve_hod_name(obj):
        return obj.hod.full_name if obj.hod else None

    @staticmethod
    def resolve_dean_name(obj):
        return obj.dean.full_name if obj.dean else None

    @staticmethod
    def resolve_courses(obj):
        from portals.models import RegistrationCourse
        return [{
            'id': rc.id,
            'course_id': rc.course.id,
            'course_code': rc.course.code,
            'course_title': rc.course.title,
            'credit_units': rc.course.credit_units,
            'is_compulsory': rc.is_compulsory,
            'is_gst': rc.course.is_gst,
            'approval_status': rc.approval_status,
            'rejection_reason': rc.rejection_reason,
        } for rc in RegistrationCourse.objects.filter(registration=obj).select_related('course')]


class AvailableCourseSchema(Schema):
    id: int
    code: str
    title: str
    credit_units: int
    level: int
    course_type: str
    is_gst: bool = False
    semester: str
    capacity: int
    enrolled_count: int
    available_slots: int
    has_prerequisites_met: bool = True
    has_conflict: bool = False
    is_selected: bool = False


class AddCourseInput(Schema):
    course_id: int


class RegistrationActionInput(Schema):
    registration_id: int
    course_id: Optional[int] = None


class ApproveCourseInput(Schema):
    registration_id: int
    course_id: Optional[int] = None
    action: str = 'approved'  # approved / rejected
    rejection_reason: str = ""


# ============================================================================
# COURSE REGISTRATION ENDPOINTS
# ============================================================================

@auth_router.get("/student/registrations")
def list_registrations(request):
    """List all registrations for the authenticated student"""
    from portals.models import Registration
    regs = Registration.objects.filter(student=request.user).order_by('-academic_year', '-semester')
    return [CourseRegistrationSchema.from_orm(r).model_dump() for r in regs]


@auth_router.post("/student/registration/init")
def init_registration(request):
    """Create or get current registration for the student"""
    from portals.models import Registration
    from accounts.models import StudentProfile
    from django.utils import timezone
    now = timezone.now()

    profile = StudentProfile.objects.filter(user=request.user).first()
    if not profile:
        return {"error": "Student profile not found"}

    # Determine academic year and semester
    year = now.year
    academic_year = f"{year - 1}/{year}" if now.month < 9 else f"{year}/{year + 1}"
    semester = 'first' if now.month < 9 else 'second'

    reg, created = Registration.objects.get_or_create(
        student=request.user,
        academic_year=academic_year,
        semester=semester,
        defaults={
            'level': profile.current_level,
            'status': 'draft',
        },
    )

    # Auto-load compulsory + GST courses for new or draft registrations
    if created or reg.status == 'draft':
        from portals.services import RegistrationService
        svc = RegistrationService(reg)
        if created:
            svc.load_compulsory_courses()
        svc.load_gst_courses()

    return CourseRegistrationSchema.from_orm(reg)


@auth_router.get("/student/registration/current", response=CourseRegistrationSchema)
def current_registration(request):
    """Get the student's current registration"""
    from portals.models import Registration
    from django.utils import timezone
    now = timezone.now()
    academic_year = f"{now.year - 1}/{now.year}" if now.month < 9 else f"{now.year}/{now.year + 1}"
    semester = 'first' if now.month < 9 else 'second'

    reg = Registration.objects.filter(
        student=request.user,
        academic_year=academic_year,
        semester=semester,
    ).first()

    if not reg:
        return Registration(
            id=0, academic_year=academic_year, semester=semester,
            level=0, status='none', total_credit_units=0, remarks='',
            created_at=now,
        )

    return CourseRegistrationSchema.from_orm(reg)


@auth_router.get("/student/registration/available-courses", response=List[AvailableCourseSchema])
def available_courses(request):
    """List courses available for the student's level and program"""
    from portals.models import Registration, RegistrationCourse
    from django.utils import timezone
    now = timezone.now()
    academic_year = f"{now.year - 1}/{now.year}" if now.month < 9 else f"{now.year}/{now.year + 1}"
    semester = 'first' if now.month < 9 else 'second'

    profile = request.user.student_profile if hasattr(request.user, 'student_profile') else None
    if not profile:
        return []

    reg = Registration.objects.filter(
        student=request.user, academic_year=academic_year, semester=semester
    ).first()

    selected_course_ids = set()
    if reg:
        selected_course_ids = set(
            RegistrationCourse.objects.filter(registration=reg).values_list('course_id', flat=True)
        )

    from portals.models import StudentCourse
    from django.db.models import Exists, OuterRef
    base_qs = Course.objects.filter(
        level=profile.current_level,
        is_active=True,
    ).filter(
        Q(semester=semester) | Q(semester='both')
    )

    # Scope to courses offered in the student's program; GST courses are
    # university-wide, and courses with no program links stay open/legacy.
    program = getattr(request.user, 'program', None)
    if program:
        has_link = Course.programs.through.objects.filter(course_id=OuterRef('pk'))
        courses = base_qs.annotate(_has_programs=Exists(has_link)).filter(
            Q(programs=program) | Q(_has_programs=False)
        ).distinct().prefetch_related('schedules', 'prerequisites')
    else:
        courses = base_qs.prefetch_related('schedules', 'prerequisites')

    # Exclude courses already satisfied via transfer credit awards
    from academics.models import CreditAward
    satisfied_course_ids = set(
        CreditAward.objects.filter(student=request.user)
        .exclude(target_curriculum_course__course__isnull=True)
        .values_list('target_curriculum_course__course_id', flat=True)
    )
    if satisfied_course_ids:
        courses = courses.exclude(id__in=satisfied_course_ids)

    result = []
    for c in courses:
        prereqs_met = all(
            StudentCourse.objects.filter(
                student=request.user,
                course=prereq,
                grade__in=['A', 'B+', 'B', 'C+', 'C', 'D'],
            ).exists()
            for prereq in c.prerequisites.all()
        )

        has_conflict = False
        if reg:
            from portals.services import RegistrationService
            svc = RegistrationService(reg)
            has_conflict = len(svc.check_timetable_conflict(c)) > 0

        result.append({
            'id': c.id,
            'code': c.code,
            'title': c.title,
            'credit_units': c.credit_units,
            'level': c.level,
            'course_type': c.course_type,
            'is_gst': c.is_gst,
            'semester': c.semester,
            'capacity': c.capacity,
            'enrolled_count': c.enrolled_count,
            'available_slots': c.available_slots,
            'has_prerequisites_met': prereqs_met,
            'has_conflict': has_conflict,
            'is_selected': c.id in selected_course_ids,
        })

    return result


@auth_router.post("/student/registration/add-course")
def add_course_to_registration(request, data: AddCourseInput):
    """Add a course to the current registration"""
    from portals.models import Registration
    from academics.models import Course
    from django.utils import timezone
    now = timezone.now()
    academic_year = f"{now.year - 1}/{now.year}" if now.month < 9 else f"{now.year}/{now.year + 1}"
    semester = 'first' if now.month < 9 else 'second'

    reg = Registration.objects.filter(
        student=request.user, academic_year=academic_year, semester=semester, status='draft'
    ).first()
    if not reg:
        return {"error": "No active draft registration"}

    course = get_object_or_404(Course, id=data.course_id)

    # Block courses already satisfied via transfer credit awards
    from academics.models import CreditAward
    if CreditAward.objects.filter(
        student=request.user,
        target_curriculum_course__course=course,
    ).exists():
        return {"error": f"{course.code} is already satisfied via transfer credit"}

    from portals.services import RegistrationService, RegistrationError
    svc = RegistrationService(reg)
    try:
        svc.add_course(course)
        return {"message": f"{course.code} added successfully", "total_units": reg.total_credit_units}
    except RegistrationError as e:
        return {"error": str(e)}


@auth_router.post("/student/registration/remove-course")
def remove_course_from_registration(request, data: AddCourseInput):
    """Remove a course from the current registration"""
    from portals.models import Registration
    from academics.models import Course
    from django.utils import timezone
    now = timezone.now()
    academic_year = f"{now.year - 1}/{now.year}" if now.month < 9 else f"{now.year}/{now.year + 1}"
    semester = 'first' if now.month < 9 else 'second'

    reg = Registration.objects.filter(
        student=request.user, academic_year=academic_year, semester=semester, status='draft'
    ).first()
    if not reg:
        return {"error": "No active draft registration"}

    course = get_object_or_404(Course, id=data.course_id)

    from portals.services import RegistrationService, RegistrationError
    svc = RegistrationService(reg)
    try:
        svc.remove_course(course)
        return {"message": f"{course.code} removed", "total_units": reg.total_credit_units}
    except RegistrationError as e:
        return {"error": str(e)}


@auth_router.post("/student/registration/submit")
def submit_registration(request):
    """Submit the current registration for approval"""
    from portals.models import Registration
    from django.utils import timezone
    now = timezone.now()
    academic_year = f"{now.year - 1}/{now.year}" if now.month < 9 else f"{now.year}/{now.year + 1}"
    semester = 'first' if now.month < 9 else 'second'

    reg = Registration.objects.filter(
        student=request.user, academic_year=academic_year, semester=semester, status='draft'
    ).first()
    if not reg:
        return {"error": "No active draft registration"}

    course_count = reg.courses.count()
    if course_count == 0:
        return {"error": "Add at least one course before submitting"}

    from portals.services import RegistrationService
    svc = RegistrationService(reg)
    try:
        svc.submit()
        return {"message": "Registration submitted for review", "status": "submitted"}
    except Exception as e:
        return {"error": str(e)}


# ── Advisor Approval Endpoints ─────────────────────────────────


@auth_router.get("/advisor/pending-registrations", response=List[CourseRegistrationSchema])
def advisor_pending_registrations(request):
    """List registrations awaiting advisor approval"""
    from portals.models import Registration
    if request.user.role not in ('faculty', 'staff', 'admin'):
        return []

    return Registration.objects.filter(status='submitted').order_by('-submitted_at')


@auth_router.post("/advisor/approve-registration")
def advisor_approve_registration(request, data: RegistrationActionInput):
    """Approve a registration (advisor)"""
    if request.user.role not in ('faculty', 'staff', 'admin'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from portals.models import Registration
    reg = get_object_or_404(Registration, id=data.registration_id, status='submitted')

    from portals.services import RegistrationService
    svc = RegistrationService(reg)
    try:
        svc.approve_by_advisor(request.user)
        from portals.emails import notify_registration_approved
        notify_registration_approved(reg, 'Academic Advisor')
        return {"message": "Registration approved by advisor", "status": "advisor_approved"}
    except Exception as e:
        return {"error": str(e)}


@auth_router.post("/advisor/approve-course")
def advisor_approve_course(request, data: ApproveCourseInput):
    """Approve or reject a specific course within a registration"""
    if request.user.role not in ('faculty', 'staff', 'admin'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from portals.models import RegistrationCourse
    rc = get_object_or_404(
        RegistrationCourse,
        id=data.course_id,
        registration_id=data.registration_id,
    )

    rc.approval_status = data.action
    rc.approved_by = request.user
    if data.action == 'rejected':
        rc.rejection_reason = data.rejection_reason
    rc.save(update_fields=['approval_status', 'approved_by', 'rejection_reason'])

    if data.action == 'rejected':
        from portals.emails import notify_course_rejected
        notify_course_rejected(rc.registration, rc.course.code, data.rejection_reason)

    return {"message": f"Course {rc.course.code} {data.action}", "course_id": rc.id}


# ── HOD Approval Endpoints ─────────────────────────────────────


@auth_router.get("/hod/pending-registrations", response=List[CourseRegistrationSchema])
def hod_pending_registrations(request):
    """List registrations awaiting HOD approval"""
    from portals.models import Registration
    if request.user.role not in ('hod', 'faculty', 'staff', 'admin'):
        return []

    return Registration.objects.filter(status='advisor_approved').order_by('-advisor_approved_at')


@auth_router.post("/hod/approve-registration")
def hod_approve_registration(request, data: RegistrationActionInput):
    """Approve a registration (HOD)"""
    if request.user.role not in ('hod', 'faculty', 'staff', 'admin'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from portals.models import Registration
    reg = get_object_or_404(Registration, id=data.registration_id, status='advisor_approved')

    from portals.services import RegistrationService
    svc = RegistrationService(reg)
    try:
        svc.approve_by_hod(request.user)
        from portals.emails import notify_registration_approved
        notify_registration_approved(reg, 'Head of Department')
        return {"message": "Registration approved by HOD", "status": "hod_approved"}
    except Exception as e:
        return {"error": str(e)}


# ── Dean Approval Endpoints ────────────────────────────────────


@auth_router.get("/dean/pending-registrations", response=List[CourseRegistrationSchema])
def dean_pending_registrations(request):
    """List registrations awaiting Dean approval"""
    from portals.models import Registration
    if request.user.role not in ('dean', 'faculty', 'staff', 'admin'):
        return []

    return Registration.objects.filter(status='hod_approved').order_by('-hod_approved_at')


@auth_router.post("/dean/approve-registration")
def dean_approve_registration(request, data: RegistrationActionInput):
    """Approve a registration (Dean)"""
    if request.user.role not in ('dean', 'faculty', 'staff', 'admin'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from portals.models import Registration
    reg = get_object_or_404(Registration, id=data.registration_id, status='hod_approved')

    from portals.services import RegistrationService
    svc = RegistrationService(reg)
    try:
        svc.approve_by_dean(request.user)
        from portals.emails import notify_registration_approved
        notify_registration_approved(reg, 'Dean')
        return {"message": "Registration approved by Dean", "status": "dean_approved"}
    except Exception as e:
        return {"error": str(e)}


@auth_router.post("/dean/finalize-registration")
def dean_finalize_registration(request, data: RegistrationActionInput):
    """Finalize registration - create StudentCourse records"""
    if request.user.role not in ('dean', 'faculty', 'staff', 'admin'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from portals.models import Registration
    reg = get_object_or_404(Registration, id=data.registration_id, status='dean_approved')

    from portals.services import RegistrationService
    svc = RegistrationService(reg)
    try:
        created = svc.finalize()
        from portals.emails import notify_registration_finalized
        from portals.models import RegistrationCourse
        approved_courses = list(RegistrationCourse.objects.filter(
            registration=reg, approval_status='approved',
        ).select_related('course'))
        try:
            notify_registration_finalized(reg, len(approved_courses), approved_courses)
        except Exception:
            pass
        return {
            "message": f"Registration finalized. {created} courses enrolled.",
            "status": "registered",
            "courses_created": created,
        }
    except Exception as e:
        return {"error": str(e)}


class AlumniDashboardSchema(Schema):
    profile: Optional[dict] = None
    updates: List[dict] = []
    events: List[dict] = []
    featured: List[dict] = []
    sections: List[dict] = []
    networking_suggestions: List[dict] = []


@auth_router.get("/alumni/dashboard", response=AlumniDashboardSchema)
def alumni_dashboard(request):
    """Get alumni dashboard data"""
    from accounts.alumni_models import AlumniProfile, AlumniEvent, AlumniDonation
    from django.utils import timezone

    profile = AlumniProfile.objects.filter(user=request.user).select_related('user', 'program').first()

    upcoming = AlumniEvent.objects.filter(event_date__gte=timezone.now()).order_by('event_date')[:5]
    recent = AlumniEvent.objects.order_by('-event_date')[:3]

    donations = AlumniDonation.objects.filter(donor=profile)
    total_donated = sum(d.amount for d in donations)

    other_alumni = AlumniProfile.objects.exclude(user=request.user).filter(
        allow_networking=True
    ).select_related('user')[:10]

    profile_dict = None
    if profile:
        profile_dict = {
            'grad_year': str(profile.graduation_year) if profile.graduation_year else None,
            'program': profile.program.title if profile.program else None,
            'current_role': profile.job_title or None,
            'organization': profile.current_employer or None,
            'location': 'Bayelsa, Nigeria',
            'bio': profile.professional_summary or '',
            'phone': request.user.phone or '',
        }

    updates = []
    if other_alumni.exists():
        updates.append({
            'title': 'Mentorship network expanded - new connections available',
            'date': 'Just now',
            'type': 'mentorship',
        })
    for e in recent:
        updates.append({
            'title': e.title,
            'date': e.event_date.strftime('%b %d, %Y'),
            'type': 'event',
        })

    events = [{
        'title': e.title,
        'date': e.event_date.strftime('%B %d, %Y'),
        'location': e.location or 'BMU Campus',
        'type': e.get_event_type_display(),
    } for e in upcoming]

    featured = [{
        'name': ap.user.full_name,
        'role': ap.job_title or 'Alumnus',
        'organization': ap.current_employer or 'BMU Alumnus',
        'year': str(ap.graduation_year),
    } for ap in other_alumni]

    alumni_count = AlumniProfile.objects.count()
    sections = [
        {'title': 'Alumni Directory', 'description': 'Connect with fellow graduates', 'count': str(alumni_count)},
        {'title': 'Events', 'description': 'Reunions & networking', 'count': str(AlumniEvent.objects.count())},
        {'title': 'Mentorship', 'description': 'Give back to students',
         'count': str(AlumniProfile.objects.filter(is_mentor=True).count()) if AlumniProfile.objects.filter(is_mentor=True).exists() else None},
        {'title': 'Job Board', 'description': 'Career opportunities', 'count': None},
        {'title': 'Transcripts', 'description': 'Request documents', 'count': None},
        {'title': 'Give Back', 'description': 'Support your alma mater', 'count': None},
    ]

    return {
        'profile': profile_dict,
        'updates': updates,
        'events': events,
        'featured': featured,
        'sections': sections,
        'networking_suggestions': [{
            'id': ap.user.id,
            'full_name': ap.user.full_name,
            'graduation_year': ap.graduation_year,
            'current_employer': ap.current_employer,
            'job_title': ap.job_title,
            'profile_image': ap.user.profile_image.url if ap.user.profile_image else None,
        } for ap in other_alumni],
    }


class DonationCreateSchema(Schema):
    amount: float
    purpose: Optional[str] = 'General Fund'
    category: Optional[str] = None
    is_anonymous: bool = False
    redirect_url: Optional[str] = None


class DonationVerifySchema(Schema):
    reference: str


@auth_router.post("/alumni/donate/initialize")
def alumni_donate_initialize(request, data: DonationCreateSchema):
    """Initialize alumni donation payment via Paystack."""
    from accounts.alumni_models import AlumniProfile, AlumniDonation
    import secrets, requests as http_requests
    from django.conf import settings

    if request.user.role != 'alumni':
        return {"error": "Only alumni can donate"}
    profile = AlumniProfile.objects.filter(user=request.user).first()
    if not profile:
        return {"error": "Alumni profile not found"}
    if data.amount <= 0:
        return {"error": "Enter a valid donation amount"}

    purpose = (data.purpose or '').strip() or 'General Fund'
    reference = f"BMU-DON-{request.user.id}-{secrets.token_hex(6).upper()}"
    donation = AlumniDonation.objects.create(
        donor=profile,
        amount=data.amount,
        currency='NGN',
        purpose=purpose,
        is_anonymous=data.is_anonymous,
        payment_method='paystack',
        payment_reference=reference,
    )

    paystack_secret = getattr(settings, 'PAYSTACK_SECRET_KEY', '')
    if settings.PAYSTACK_TEST_MODE or not paystack_secret:
        return {
            "status": "initialized",
            "donation_id": donation.id,
            "reference": reference,
            "amount": float(donation.amount),
            "authorization_url": data.redirect_url or '',
            "mock": True,
            "message": "Donation initialized (test mode). Use verify to complete.",
        }

    payload = {
        'email': request.user.email,
        'amount': int(float(data.amount) * 100),
        'reference': reference,
        'callback_url': data.redirect_url or '',
        'metadata': {'donation_id': donation.id, 'purpose': purpose, 'user_id': request.user.id},
    }
    try:
        resp = http_requests.post(
            'https://api.paystack.co/transaction/initialize',
            json=payload,
            headers={'Authorization': f'Bearer {paystack_secret}', 'Content-Type': 'application/json'},
            timeout=30,
        )
        body = resp.json()
        if resp.status_code != 200 or not body.get('status'):
            donation.delete()
            return {"error": body.get('message') or "Payment gateway initialization failed"}
        return {
            "status": "initialized",
            "donation_id": donation.id,
            "reference": reference,
            "amount": float(donation.amount),
            "authorization_url": body.get('data', {}).get('authorization_url', ''),
            "access_code": body.get('data', {}).get('access_code', ''),
        }
    except Exception as e:
        donation.delete()
        return {"error": str(e)}


@auth_router.post("/alumni/donate/verify")
def alumni_donate_verify(request, data: DonationVerifySchema):
    """Verify alumni donation payment."""
    from accounts.alumni_models import AlumniProfile, AlumniDonation
    import requests as http_requests
    from django.conf import settings

    profile = AlumniProfile.objects.filter(user=request.user).first()
    if not profile:
        return {"error": "Alumni profile not found"}
    donation = AlumniDonation.objects.filter(donor=profile, payment_reference=data.reference).first()
    if not donation:
        return {"error": "Donation not found"}

    # In test mode/no gateway config, mark as verified for local/dev completion.
    paystack_secret = getattr(settings, 'PAYSTACK_SECRET_KEY', '')
    if settings.PAYSTACK_TEST_MODE or not paystack_secret:
        return {"status": "success", "reference": data.reference, "donation_id": donation.id, "amount": float(donation.amount), "verified": True}

    try:
        resp = http_requests.get(
            f"https://api.paystack.co/transaction/verify/{data.reference}",
            headers={'Authorization': f'Bearer {paystack_secret}'},
            timeout=30,
        )
        body = resp.json()
        gw = body.get('data', {})
        ok = body.get('status') and gw.get('status') == 'success' and int(gw.get('amount') or 0) == int(float(donation.amount) * 100)
        if not ok:
            return {"error": "Payment verification failed", "status": gw.get('status', 'failed')}
        return {"status": "success", "reference": data.reference, "donation_id": donation.id, "amount": float(donation.amount), "verified": True}
    except Exception as e:
        return {"error": str(e)}


@auth_router.get("/alumni/donations")
def alumni_donations(request):
    """List the current alumni user's donations."""
    from accounts.alumni_models import AlumniProfile, AlumniDonation
    profile = AlumniProfile.objects.filter(user=request.user).first()
    if not profile:
        return []
    donations = AlumniDonation.objects.filter(donor=profile).select_related('donor', 'donor__user')
    return [{
        'id': d.id,
        'amount': float(d.amount),
        'currency': d.currency,
        'purpose': d.purpose or '',
        'is_anonymous': d.is_anonymous,
        'payment_reference': d.payment_reference,
        'donated_at': d.donated_at.isoformat(),
    } for d in donations]


@auth_router.get("/alumni/events", response=List[dict])
def alumni_events(request):
    """List alumni events"""
    from accounts.alumni_models import AlumniEvent
    from django.utils import timezone
    events = AlumniEvent.objects.filter(event_date__gte=timezone.now()).order_by('event_date')[:20]
    return [{
        'id': e.id,
        'title': e.title,
        'description': e.description,
        'event_date': e.event_date.isoformat() if e.event_date else None,
        'location': e.location,
        'event_type': e.event_type,
        'is_virtual': e.is_virtual,
        'virtual_link': e.virtual_link,
    } for e in events]


# ═══════════════════════════════════════════════════════════════
# LIBRARY CIRCULATION
# ═══════════════════════════════════════════════════════════════


class BookLoanSchema(Schema):
    id: int
    book_id: int
    book_title: str
    authors: str
    status: str
    status_display: str
    requested_at: datetime
    loaned_at: Optional[datetime] = None
    due_date: Optional[date] = None
    returned_at: Optional[datetime] = None
    renewed_count: int = 0
    is_overdue: bool = False


@auth_router.get("/library/my-loans", response=List[BookLoanSchema])
def my_book_loans(request):
    """List the current user's book loans"""
    from library.models import BookLoan
    from django.utils import timezone
    loans = BookLoan.objects.filter(student=request.user).select_related('book')[:50]
    result = []
    for loan in loans:
        overdue = (
            loan.status == 'borrowed'
            and loan.due_date is not None
            and loan.due_date < timezone.now().date()
        )
        result.append({
            'id': loan.id,
            'book_id': loan.book_id,
            'book_title': loan.book.title,
            'authors': loan.book.authors,
            'status': loan.status,
            'status_display': loan.get_status_display(),
            'requested_at': loan.requested_at,
            'loaned_at': loan.loaned_at,
            'due_date': loan.due_date,
            'returned_at': loan.returned_at,
            'renewed_count': loan.renewed_count,
            'is_overdue': overdue,
        })
    return result


@auth_router.post("/library/books/{book_id}/borrow")
def borrow_book(request, book_id: int):
    """Borrow a library book (creates a checkout record)"""
    if request.user.role not in ('student', 'alumni', 'staff', 'faculty'):
        return {"error": "Only students and staff can borrow books"}
    from library.models import Book, BookLoan
    from django.utils import timezone

    book = get_object_or_404(Book, id=book_id)

    active = BookLoan.objects.filter(
        student=request.user, book=book, status__in=['requested', 'borrowed'],
    ).first()
    if active:
        return {"error": f"You already have a loan for '{book.title}'", "loan_id": active.id}

    if book.available_copies <= 0:
        return {"error": f"'{book.title}' is currently unavailable - all copies are on loan"}

    book.available_copies -= 1
    book.save(update_fields=['available_copies'])

    loan = BookLoan.objects.create(
        book=book,
        student=request.user,
        status='borrowed',
        loaned_at=timezone.now(),
        due_date=timezone.now().date() + timezone.timedelta(days=BookLoan.LOAN_DAYS),
    )
    return {
        "message": f"'{book.title}' checked out successfully",
        "loan_id": loan.id,
        "due_date": loan.due_date.isoformat(),
    }


@auth_router.post("/library/loans/{loan_id}/return")
def return_book(request, loan_id: int):
    """Return a borrowed book"""
    from library.models import BookLoan
    from django.utils import timezone
    loan = get_object_or_404(BookLoan, id=loan_id, student=request.user)
    if loan.status not in ('borrowed', 'overdue'):
        return {"error": "Loan is not in an active borrowed state"}

    loan.status = 'returned'
    loan.returned_at = timezone.now()
    loan.save(update_fields=['status', 'returned_at'])

    loan.book.available_copies = min(loan.book.available_copies + 1, loan.book.total_copies)
    loan.book.save(update_fields=['available_copies'])

    return {"message": f"'{loan.book.title}' returned successfully", "loan_id": loan.id}


@auth_router.post("/library/loans/{loan_id}/renew")
def renew_book(request, loan_id: int):
    """Renew a borrowed book"""
    from library.models import BookLoan
    from django.utils import timezone
    loan = get_object_or_404(BookLoan, id=loan_id, student=request.user)
    if loan.status not in ('borrowed', 'overdue'):
        return {"error": "Loan is not in an active borrowed state"}
    if loan.renewed_count >= BookLoan.MAX_RENEWALS:
        return {"error": "Maximum renewals reached for this book"}

    new_due = (loan.due_date or timezone.now().date()) + timezone.timedelta(days=BookLoan.RENEW_DAYS)
    loan.due_date = new_due
    loan.renewed_count += 1
    loan.status = 'borrowed'
    loan.save(update_fields=['due_date', 'renewed_count', 'status'])

    return {
        "message": f"Loan renewed; new due date {new_due}",
        "due_date": new_due.isoformat(),
        "renewed_count": loan.renewed_count,
    }


# ═══════════════════════════════════════════════════════════════
# STUDENT PROFILE / CLEARANCE / HOSTEL
# ═══════════════════════════════════════════════════════════════


class StudentProfileUpdate(Schema):
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    state_of_origin: Optional[str] = None
    lga_of_origin: Optional[str] = None
    nationality: Optional[str] = None
    nok_full_name: Optional[str] = None
    nok_relationship: Optional[str] = None
    nok_phone: Optional[str] = None
    nok_email: Optional[str] = None
    nok_address: Optional[str] = None


@auth_router.get("/student/profile")
def get_student_profile(request):
    """Get the authenticated student's profile data."""
    if request.user.role != 'student':
        return {"error": "Only students can access this endpoint"}
    from accounts.models import StudentProfile
    profile = StudentProfile.objects.filter(user=request.user).first()
    return {
        'user': {
            'full_name': request.user.full_name,
            'email': request.user.email,
            'phone': request.user.phone or '',
            'student_id': request.user.student_id or '',
            'program': request.user.program.title if request.user.program else '',
            'address': request.user.address or '',
            'city': request.user.city or '',
            'state': request.user.state or '',
            'profile_image': request.user.profile_image.url if request.user.profile_image else None,
        },
        'profile': {
            'matric_number': profile.matric_number if profile else '',
            'current_level': profile.current_level if profile else 100,
            'current_semester': profile.current_semester if profile else 'first',
            'admission_type': profile.admission_type if profile else '',
            'entry_mode': profile.entry_mode if profile else '',
            'admission_date': profile.admission_date.isoformat() if profile and profile.admission_date else None,
            'state_of_origin': profile.state_of_origin if profile else '',
            'lga_of_origin': profile.lga_of_origin if profile else '',
            'nationality': profile.nationality if profile else '',
            'nok_full_name': profile.nok_full_name if profile else '',
            'nok_relationship': profile.nok_relationship if profile else '',
            'nok_phone': profile.nok_phone if profile else '',
            'nok_email': profile.nok_email if profile else '',
            'nok_address': profile.nok_address if profile else '',
        },
    }


@auth_router.put("/student/profile")
def update_student_profile(request, data: StudentProfileUpdate):
    """Update the authenticated student's profile data."""
    if request.user.role != 'student':
        return {"error": "Only students can access this endpoint"}
    from accounts.models import StudentProfile

    profile, _ = StudentProfile.objects.get_or_create(user=request.user, defaults={'current_level': 100})

    payload = data.model_dump(exclude_unset=True)

    if 'phone' in payload and payload.get('phone') is not None:
        request.user.phone = payload['phone']
    for f in ('address', 'city', 'state'):
        if f in payload and payload.get(f) is not None:
            setattr(request.user, f, payload[f])
    if any(f in payload for f in ('address', 'city', 'state')) or 'phone' in payload:
        request.user.save()

    for f in ('state_of_origin', 'lga_of_origin', 'nationality',
              'nok_full_name', 'nok_relationship', 'nok_phone', 'nok_email', 'nok_address'):
        if f in payload and payload.get(f) is not None:
            setattr(profile, f, payload[f])
    profile.save()

    return {"message": "Profile updated successfully"}

@auth_router.post("/student/profile/photo")
def upload_student_profile_photo(request, file: UploadedFile = File(...)):
    if request.user.role != 'student':
        return {"error": "Only students can access this endpoint"}
    allowed = {'image/jpeg', 'image/png', 'image/webp'}
    ctype = (getattr(file, 'content_type', '') or '').lower()
    if ctype and ctype not in allowed:
        return {"error": "Only JPG, PNG, or WEBP images are allowed"}
    if getattr(file, 'size', 0) and file.size > 3 * 1024 * 1024:
        return {"error": "Image must be 3MB or less"}
    request.user.profile_image = file
    request.user.save(update_fields=['profile_image'])
    return {
        "message": "Profile photo updated successfully",
        "profile_image": request.user.profile_image.url if request.user.profile_image else None,
    }


def _ensure_clearance_signoffs(clearance_request):
    from portals.models import ClearanceSignoff
    defaults = [
        ('department', 'pending'),
        ('bursary', 'pending'),
        ('library', 'pending'),
        ('hostel', 'pending'),
        ('registry', 'pending'),
    ]
    for office, status in defaults:
        ClearanceSignoff.objects.get_or_create(request=clearance_request, office=office, defaults={'status': status})
    return list(clearance_request.signoffs.select_related('reviewed_by').all())


def _sync_clearance_request_status(clearance_request):
    signoffs = list(clearance_request.signoffs.all())
    if not signoffs:
        return clearance_request.status
    statuses = {s.status for s in signoffs}
    if 'rejected' in statuses:
        new_status = 'rejected'
    elif statuses == {'approved'}:
        new_status = 'approved'
    elif statuses.issubset({'pending'}):
        new_status = 'pending'
    else:
        new_status = 'in_review'
    if clearance_request.status != new_status:
        clearance_request.status = new_status
        clearance_request.save(update_fields=['status', 'updated_at'])
    return new_status


def _serialize_clearance_signoff(s):
    return {
        'office': s.office,
        'office_label': s.get_office_display(),
        'status': s.status,
        'notes': s.notes or '',
        'reviewed_by': getattr(getattr(s, 'reviewed_by', None), 'full_name', '') or getattr(getattr(s, 'reviewed_by', None), 'email', '') or '',
        'reviewed_at': s.reviewed_at.isoformat() if s.reviewed_at else '',
    }


def _student_clearance_payload(user):
    from django.utils import timezone
    from portals.services import FeeService
    from accounts.models import StudentProfile
    from portals.models import Registration, StudentResult, ClearanceRequest
    from library.models import BookLoan

    now = timezone.now()
    academic_year = f"{now.year - 1}/{now.year}" if now.month < 9 else f"{now.year}/{now.year + 1}"
    semester = 'first' if now.month < 9 else 'second'
    profile = StudentProfile.objects.filter(user=user).select_related('user').first()
    reg = Registration.objects.filter(student=user, academic_year=academic_year, semester=semester).first()
    results = StudentResult.objects.filter(student=user, is_published=True).exists()
    fees_clear = FeeService.is_fee_clear(user, academic_year, semester)
    active_loans = BookLoan.objects.filter(student=user, status__in=['borrowed', 'overdue']).exists()
    def item(title, done, detail):
        return {'title': title, 'status': 'complete' if done else 'pending', 'detail': detail}
    items = [
        item('Student Profile Completed', bool(profile and profile.matric_number), f"Matric: {profile.matric_number if profile and profile.matric_number else 'Not set'}"),
        item('Fees Cleared', fees_clear, f"{academic_year} {semester} semester"),
        item('Course Registration', bool(reg and reg.status in ('submitted', 'advisor_approved', 'hod_approved', 'dean_approved', 'registered')), f"{reg.get_status_display() if reg else 'No registration for current session'}"),
        item('Results Published', results, 'At least one published result found'),
        item('Library Records Clear', not active_loans, 'No overdue or active book loans'),
    ]
    reqs = ClearanceRequest.objects.filter(student=user).order_by('-requested_at')[:20]
    out = []
    for r in reqs:
        signoffs = _ensure_clearance_signoffs(r)
        _sync_clearance_request_status(r)
        out.append({
            'id': r.id, 'request_type': r.request_type, 'session': r.session, 'semester': r.semester,
            'status': r.status, 'student_note': r.student_note or '', 'admin_notes': r.admin_notes or '',
            'requested_at': r.requested_at.isoformat() if r.requested_at else '',
            'signoffs': [_serialize_clearance_signoff(s) for s in signoffs],
        })
    return {
        'academic_year': academic_year, 'semester': semester,
        'student': {
            'name': getattr(user, 'full_name', '') or getattr(user, 'email', ''),
            'email': getattr(user, 'email', ''),
            'matric_number': getattr(profile, 'matric_number', '') or '',
            'program': getattr(getattr(user, 'program', None), 'title', '') or '',
            'department': getattr(getattr(user, 'department', None), 'name', '') or '',
            'faculty': getattr(getattr(getattr(user, 'department', None), 'faculty', None), 'name', '') or '',
            'level': getattr(profile, 'current_level', None),
        },
        'completed': sum(1 for i in items if i['status'] == 'complete'), 'total': len(items),
        'items': items, 'eligible': all(i['status'] == 'complete' for i in items),
        'requests': out,
    }


@auth_router.get("/student/clearance")
def student_clearance(request):
    if request.user.role != 'student':
        return {"error": "Only students can access this endpoint"}
    return _student_clearance_payload(request.user)


class ClearanceRequestIn(Schema):
    request_type: str = 'semester'
    student_note: Optional[str] = None


@auth_router.post("/student/clearance/request")
def create_clearance_request(request, data: ClearanceRequestIn):
    if request.user.role != 'student':
        return {"error": "Only students can request clearance"}
    from portals.models import ClearanceRequest
    payload = _student_clearance_payload(request.user)
    req_type = (data.request_type or 'semester').strip().lower()
    if req_type not in ('semester', 'final'):
        return {"error": "Invalid clearance request type"}
    existing = ClearanceRequest.objects.filter(student=request.user, request_type=req_type, session=payload['academic_year'], semester=payload['semester'], status__in=['pending','in_review','approved']).first()
    if existing:
        return {"error": "A clearance request already exists for this period", "request_id": existing.id}
    if not payload['eligible']:
        return {"error": "Clearance requirements are not complete yet"}
    obj = ClearanceRequest.objects.create(student=request.user, request_type=req_type, session=payload['academic_year'], semester=payload['semester'], status='pending', student_note=(data.student_note or '').strip())
    _ensure_clearance_signoffs(obj)
    _sync_clearance_request_status(obj)
    return {"message": "Clearance request submitted", "id": obj.id}


@auth_router.get('/admin/clearance-requests')
def admin_clearance_requests(request, status: str = '', request_type: str = ''):
    if request.user.role not in ('admin', 'staff', 'registrar', 'hod', 'bursary', 'dean', 'faculty'):
        return []
    from portals.models import ClearanceRequest
    qs = ClearanceRequest.objects.select_related('student').prefetch_related('signoffs').all().order_by('-requested_at')
    if status: qs = qs.filter(status=status)
    if request_type: qs = qs.filter(request_type=request_type)
    rows = []
    for r in qs[:200]:
        signoffs = _ensure_clearance_signoffs(r)
        _sync_clearance_request_status(r)
        rows.append({
            'id': r.id, 'student_name': getattr(r.student,'full_name','') or getattr(r.student,'email',''),
            'student_email': getattr(r.student,'email',''),
            'student_matric': getattr(getattr(r.student,'student_profile',None),'matric_number',''),
            'request_type': r.request_type, 'session': r.session, 'semester': r.semester, 'status': r.status,
            'student_note': r.student_note or '', 'admin_notes': r.admin_notes or '',
            'requested_at': r.requested_at.isoformat() if r.requested_at else '',
            'signoffs': [_serialize_clearance_signoff(s) for s in signoffs],
        })
    return rows


class ClearanceStatusUpdate(Schema):
    status: str
    admin_notes: Optional[str] = None


class ClearanceSignoffUpdate(Schema):
    office: str
    status: str
    notes: Optional[str] = None


@auth_router.put('/admin/clearance-requests/{request_id}/status')
def admin_update_clearance_request(request, request_id: int, data: ClearanceStatusUpdate):
    if request.user.role not in ('admin', 'staff'):
        return {'error': 'Access denied'}
    from portals.models import ClearanceRequest
    obj = ClearanceRequest.objects.filter(id=request_id).first()
    if not obj: return {'error': 'Clearance request not found'}
    new_status = (data.status or '').strip().lower()
    if new_status not in ('pending','in_review','approved','rejected','cancelled'):
        return {'error': 'Invalid status'}
    obj.status = new_status
    if data.admin_notes is not None: obj.admin_notes = (data.admin_notes or '').strip()
    obj.reviewed_by = request.user
    obj.save(update_fields=['status','admin_notes','reviewed_by','updated_at'])
    return {'message': 'Clearance request updated'}


@auth_router.put('/admin/clearance-requests/{request_id}/signoff')
def admin_update_clearance_signoff(request, request_id: int, data: ClearanceSignoffUpdate):
    role = request.user.role
    allowed_roles = {'admin', 'staff', 'registrar', 'hod', 'bursary', 'dean', 'faculty'}
    if role not in allowed_roles:
        return {'error': 'Access denied'}
    from portals.models import ClearanceRequest, ClearanceSignoff
    from django.utils import timezone
    obj = ClearanceRequest.objects.filter(id=request_id).first()
    if not obj:
        return {'error': 'Clearance request not found'}
    office = (data.office or '').strip().lower()
    status = (data.status or '').strip().lower()
    valid_offices = {k for k, _ in ClearanceSignoff.OFFICE_CHOICES}
    if office not in valid_offices:
        return {'error': 'Invalid office'}
    if status not in ('pending', 'approved', 'rejected'):
        return {'error': 'Invalid signoff status'}

    office_role_map = {
        'department': {'admin','staff','registrar','hod','dean','faculty'},
        'bursary': {'admin','staff','registrar','bursary'},
        'library': {'admin','staff','registrar'},
        'hostel': {'admin','staff','registrar','dean'},
        'registry': {'admin','staff','registrar'},
    }
    if role not in office_role_map.get(office, set()):
        return {'error': f'Role not allowed to sign off {office}'}

    _ensure_clearance_signoffs(obj)
    signoff = ClearanceSignoff.objects.filter(request=obj, office=office).first()
    signoff.status = status
    if data.notes is not None:
        signoff.notes = (data.notes or '').strip()
    signoff.reviewed_by = request.user
    signoff.reviewed_at = timezone.now()
    signoff.save(update_fields=['status', 'notes', 'reviewed_by', 'reviewed_at'])
    _sync_clearance_request_status(obj)
    obj.refresh_from_db()
    signoffs = list(obj.signoffs.select_related('reviewed_by').all())
    return {'message': 'Clearance signoff updated', 'status': obj.status, 'signoffs': [_serialize_clearance_signoff(s) for s in signoffs]}


def _current_session():
    from django.utils import timezone
    now = timezone.now()
    return f"{now.year - 1}/{now.year}" if now.month < 9 else f"{now.year}/{now.year + 1}"


def _allocation_dict(a):
    student = getattr(a, 'student', None)
    profile = getattr(student, 'student_profile', None) if student else None
    return {
        'id': a.id,
        'student_id': a.student_id,
        'student_name': getattr(student, 'full_name', '') or getattr(student, 'email', '') or f'Student #{a.student_id}',
        'student_email': getattr(student, 'email', '') or '',
        'matric_number': getattr(profile, 'matric_number', '') or '',
        'hostel_name': a.hostel_name,
        'room_number': a.room_number,
        'bed_space': a.bed_space,
        'status': a.status,
        'status_display': a.get_status_display(),
        'allocation_type': a.allocation_type,
        'allocation_type_display': a.get_allocation_type_display(),
        'payment_status': a.payment_status,
        'payment_amount': float(a.payment_amount),
        'payment_deadline': a.payment_deadline.isoformat() if a.payment_deadline else None,
        'paid_at': a.paid_at.isoformat() if a.paid_at else None,
        'requested_at': a.requested_at.isoformat(),
        'allocated_at': a.allocated_at.isoformat() if a.allocated_at else None,
        'responded_at': a.responded_at.isoformat() if a.responded_at else None,
    }


@auth_router.get("/student/hostel")
def student_hostel(request):
    """Get the student's hostel allocation + eligibility for the current session."""
    from portals.models import HostelAllocation
    from portals.services import HostelService
    session = _current_session()
    allocation = HostelAllocation.objects.filter(
        student=request.user, session=session,
    ).order_by('-requested_at').first()
    eligibility = HostelService.check_eligibility(request.user, session)
    return {
        'session': session,
        'allocation': _allocation_dict(allocation) if allocation else None,
        'eligibility': eligibility,
        'fee_amount': 100000,
        'payment_days': 4,
    }


@auth_router.get("/student/hostel/availability")
def student_hostel_availability(request):
    """Browse available hostels/bed spaces for the student's gender."""
    from portals.services import HostelService
    session = _current_session()
    gender = HostelService.get_student_gender(request.user)
    hostels = HostelService.get_available_hostels(session, gender)
    total_available = sum(h['total_available'] for h in hostels)
    return {
        'session': session,
        'gender': gender,
        'hostels': hostels,
        'total_available': total_available,
        'no_spaces': total_available == 0,
        'message': 'No available bed spaces for this academic session' if total_available == 0 else None,
    }


@auth_router.get("/student/hostel/room/{room_id}/spaces")
def student_hostel_room_spaces(request, room_id: int):
    """List bed spaces in a specific room."""
    from portals.services import HostelService
    session = _current_session()
    try:
        return HostelService.get_room_bed_spaces(room_id, session)
    except Exception:
        return {'error': 'Room not found'}


class HostelApplyInput(Schema):
    session: str = ''


@auth_router.post("/student/hostel/apply")
def student_hostel_apply(request, data: HostelApplyInput):
    """Apply for hostel — system auto-assigns first available space."""
    from portals.services import HostelService
    session = data.session or _current_session()
    result = HostelService.apply_for_hostel(request.user, session)
    if 'error' in result:
        return result
    return result


@auth_router.post("/student/hostel/{allocation_id}/accept")
def student_hostel_accept(request, allocation_id: int):
    """Accept an offered allocation."""
    from portals.services import HostelService
    result = HostelService.student_accept(allocation_id, request.user)
    if 'error' in result:
        return result
    return result


@auth_router.post("/student/hostel/{allocation_id}/reject")
def student_hostel_reject(request, allocation_id: int):
    """Reject an offered allocation - space returns to pool."""
    from portals.services import HostelService
    result = HostelService.student_reject(allocation_id, request.user)
    if 'error' in result:
        return result
    return result


@auth_router.post("/student/hostel/{allocation_id}/cancel")
def student_hostel_cancel(request, allocation_id: int):
    """Cancel a pending application."""
    from portals.models import HostelAllocation
    allocation = get_object_or_404(HostelAllocation, id=allocation_id, student=request.user)
    if allocation.status != 'pending':
        return {"error": "Only pending applications can be cancelled"}
    allocation.status = 'cancelled'
    allocation.save(update_fields=['status'])
    return {"message": "Hostel application cancelled"}


@auth_router.get("/student/hostel/card")
def student_hostel_card(request):
    """Get allocation card data for the student's active allocation."""
    from portals.models import HostelAllocation
    from portals.services import HostelService
    session = _current_session()
    allocation = HostelAllocation.objects.filter(
        student=request.user, session=session, status='allocated',
    ).first()
    if not allocation:
        return {'error': 'No active allocation found'}
    return HostelService.get_allocation_card_data(allocation)


@auth_router.get("/student/hostel/rules")
def student_hostel_rules(request):
    """Get hostel rules and penalties."""
    from portals.services import HostelService
    return {'rules': HostelService.get_rules()}


# ── Admin / Supervisor endpoints ──────────────────────────────

@auth_router.get("/admin/hostels")
def admin_hostels(request):
    """List all hostels with room/bed occupancy overview."""
    if request.user.role not in ('admin', 'staff', 'dean'):
        return []
    from portals.models import Hostel, HostelRoom, BedSpace, HostelReservation
    from django.db.models import Count, Q
    session = _current_session()
    reserved_rooms = HostelService._reserved_room_ids(session)

    hostels = Hostel.objects.filter(is_active=True).prefetch_related('rooms__bed_spaces')
    result = []
    for h in hostels:
        total_spaces = 0
        available = 0
        allocated = 0
        reserved = 0
        rooms = []
        for room in h.rooms.filter(is_active=True):
            spaces = list(room.bed_spaces.all())
            room_total = len(spaces)
            room_avail = sum(1 for s in spaces if s.status == 'available')
            room_alloc = sum(1 for s in spaces if s.status == 'allocated')
            is_reserved = room.id in reserved_rooms
            if is_reserved:
                reserved += room_total
            else:
                total_spaces += room_total
                available += room_avail
                allocated += room_alloc
            rooms.append({
                'id': room.id,
                'room_number': room.room_number,
                'capacity': room.capacity,
                'available': room_avail,
                'allocated': room_alloc,
                'is_reserved': is_reserved,
            })
        result.append({
            'id': h.id,
            'name': h.name,
            'campus': h.campus,
            'gender': h.gender,
            'condition_notes': h.condition_notes,
            'total_spaces': total_spaces,
            'available': available,
            'allocated': allocated,
            'reserved_spaces': reserved,
            'rooms': rooms,
        })
    return result


class HostelCreateInput(Schema):
    name: str
    campus: str
    gender: str = 'mixed'
    condition_notes: str = ''


@auth_router.post("/admin/hostels")
def admin_create_hostel(request, data: HostelCreateInput):
    """Create a new hostel building."""
    if request.user.role != 'admin':
        return {'error': 'Admin only'}
    from portals.models import Hostel
    hostel = Hostel.objects.create(
        name=data.name, campus=data.campus, gender=data.gender,
        condition_notes=data.condition_notes,
    )
    return {'id': hostel.id, 'message': 'Hostel created'}


class HostelRoomCreateInput(Schema):
    hostel_id: int
    room_number: str
    beds_count: int = 4


@auth_router.post("/admin/hostels/rooms")
def admin_create_room(request, data: HostelRoomCreateInput):
    """Create a room and auto-generate its bed spaces."""
    if request.user.role not in ('admin', 'staff'):
        return {'error': 'Admin/staff only'}
    from portals.models import HostelRoom, BedSpace
    try:
        hostel = Hostel.objects.get(id=data.hostel_id, is_active=True)
    except Hostel.DoesNotExist:
        return {'error': 'Hostel not found'}

    room = HostelRoom.objects.create(
        hostel=hostel, room_number=data.room_number, beds_count=data.beds_count,
    )
    # Auto-generate bed spaces: beds_count beds × 2 positions
    for bed_num in range(1, data.beds_count + 1):
        for pos in ('up', 'down'):
            BedSpace.objects.create(
                room=room, bed_number=bed_num, position=pos, status='available',
            )
    return {'id': room.id, 'message': f'Room created with {data.beds_count * 2} bed spaces'}


@auth_router.get("/admin/hostel/allocations")
def admin_hostel_allocations(request, session: str = '', status: str = ''):
    """List all hostel allocations for admin/supervisor/dean."""
    if request.user.role not in ('admin', 'staff', 'dean', 'hod'):
        return []
    from portals.models import HostelAllocation
    session = session or _current_session()
    qs = HostelAllocation.objects.filter(session=session).select_related('student', 'bed_space_obj__room__hostel')
    if status:
        qs = qs.filter(status=status)
    return [_allocation_dict(a) for a in qs.order_by('-requested_at')[:200]]


class HostelApproveInput(Schema):
    allocation_id: int


@auth_router.post("/admin/hostel/allocations/approve")
def admin_approve_allocation(request, data: HostelApproveInput):
    """Approve a pending hostel application."""
    if request.user.role not in ('admin', 'staff', 'dean'):
        return {'error': 'Unauthorized'}
    from portals.services import HostelService
    result = HostelService.approve_application(data.allocation_id, request.user)
    return result


@auth_router.post("/admin/hostel/allocations/reject")
def admin_reject_allocation(request, data: HostelApproveInput):
    """Reject a pending hostel application."""
    if request.user.role not in ('admin', 'staff', 'dean'):
        return {'error': 'Unauthorized'}
    from portals.services import HostelService
    result = HostelService.reject_application(data.allocation_id, request.user)
    return result


class HostelManualAllocateInput(Schema):
    student_id: int
    bed_space_id: int
    session: str = ''


@auth_router.post("/admin/hostel/manual-allocate")
def admin_manual_allocate(request, data: HostelManualAllocateInput):
    """Manually allocate a student to a bed space (e.g., reserved room)."""
    if request.user.role != 'admin':
        return {'error': 'Admin only'}
    from portals.services import HostelService
    session = data.session or _current_session()
    result = HostelService.manual_allocate(
        data.student_id, data.bed_space_id, session, request.user,
    )
    return result


class HostelReservationInput(Schema):
    room_id: int
    reserved_for: str
    purpose: str = ''
    session: str = ''
    notes: str = ''


@auth_router.get("/admin/hostel/reservations")
def admin_hostel_reservations(request, session: str = ''):
    """List hostel room reservations."""
    if request.user.role not in ('admin', 'staff', 'dean'):
        return []
    from portals.models import HostelReservation
    session = session or _current_session()
    qs = HostelReservation.objects.filter(session=session).select_related('room__hostel', 'created_by')
    return [{
        'id': r.id,
        'room_id': r.room_id,
        'room_number': r.room.room_number,
        'hostel_name': r.room.hostel.name,
        'campus': r.room.hostel.campus,
        'reserved_for': r.reserved_for,
        'purpose': r.purpose,
        'session': r.session,
        'is_active': r.is_active,
        'notes': r.notes,
        'created_at': r.created_at.isoformat(),
    } for r in qs]


@auth_router.post("/admin/hostel/reservations")
def admin_create_reservation(request, data: HostelReservationInput):
    """Reserve a room for a stakeholder (excluded from general pool)."""
    if request.user.role != 'admin':
        return {'error': 'Admin only'}
    from portals.models import HostelReservation, HostelRoom
    try:
        room = HostelRoom.objects.select_related('hostel').get(id=data.room_id)
    except HostelRoom.DoesNotExist:
        return {'error': 'Room not found'}
    session = data.session or _current_session()
    # Deactivate existing active reservation for this room+session
    HostelReservation.objects.filter(room=room, session=session, is_active=True).update(is_active=False)
    # Mark all bed spaces in room as reserved
    from portals.models import BedSpace
    BedSpace.objects.filter(room=room).update(status='reserved')
    reservation = HostelReservation.objects.create(
        room=room, reserved_for=data.reserved_for, purpose=data.purpose,
        session=session, notes=data.notes, created_by=request.user,
    )
    return {'id': reservation.id, 'message': 'Room reserved'}


@auth_router.delete("/admin/hostel/reservations/{reservation_id}")
def admin_delete_reservation(request, reservation_id: int):
    """Remove a reservation - room returns to general pool."""
    if request.user.role != 'admin':
        return {'error': 'Admin only'}
    from portals.models import HostelReservation, BedSpace
    try:
        res = HostelReservation.objects.get(id=reservation_id)
    except HostelReservation.DoesNotExist:
        return {'error': 'Reservation not found'}
    res.is_active = False
    res.save(update_fields=['is_active'])
    # Release bed spaces back to available (only those not allocated)
    BedSpace.objects.filter(room=res.room, status='reserved').update(status='available')
    return {'message': 'Reservation removed - room returned to general pool'}


@auth_router.post("/admin/hostel/auto-allocate")
def admin_auto_allocate(request):
    """Trigger auto-allocation for 100-level fee-cleared students."""
    if request.user.role != 'admin':
        return {'error': 'Admin only'}
    from portals.services import HostelService
    session = _current_session()
    count = HostelService.auto_allocate_100level(session)
    return {'message': f'Auto-allocated {count} bed spaces', 'count': count}


@auth_router.post("/admin/hostel/expire-unpaid")
def admin_expire_unpaid(request):
    """Expire allocations past payment deadline."""
    if request.user.role != 'admin':
        return {'error': 'Admin only'}
    from portals.services import HostelService
    session = _current_session()
    count = HostelService.expire_unpaid_allocations(session)
    return {'message': f'Expired {count} unpaid allocations', 'count': count}


@auth_router.get("/admin/hostel/rules")
def admin_hostel_rules(request):
    """List hostel rules."""
    if request.user.role not in ('admin', 'staff', 'dean'):
        return []
    from portals.services import HostelService
    return HostelService.get_rules()


class HostelRuleInput(Schema):
    title: str
    description: str
    penalty: str = ''
    category: str = 'general'
    display_order: int = 0


@auth_router.post("/admin/hostel/rules")
def admin_create_rule(request, data: HostelRuleInput):
    """Create a hostel rule."""
    if request.user.role != 'admin':
        return {'error': 'Admin only'}
    from portals.models import HostelRule
    rule = HostelRule.objects.create(
        title=data.title, description=data.description, penalty=data.penalty,
        category=data.category, display_order=data.display_order,
    )
    return {'id': rule.id, 'message': 'Rule created'}


class CPDEnrollmentCreateSchema(Schema):
    course_id: int


@auth_router.post("/cpd/enroll", response=CPDEnrollmentSchema)
def cpd_enroll(request, data: CPDEnrollmentCreateSchema):
    """Enroll in a CPD course"""
    course = get_object_or_404(CPDCourse, id=data.course_id)
    enrollment, created = CPDEnrollment.objects.get_or_create(
        user=request.user,
        course=course,
        defaults={'status': 'enrolled'}
    )
    if created:
        course.enrolled_count += 1
        course.save(update_fields=['enrolled_count'])
    return enrollment


@auth_router.get("/cpd/enrollments", response=List[CPDEnrollmentSchema])
def cpd_enrollments(request):
    """Get current user's CPD enrollments"""
    return CPDEnrollment.objects.filter(user=request.user).select_related('course').order_by('-enrolled_at')


class CPDProgressSchema(Schema):
    progress_percentage: int
    status: str = 'in_progress'


@auth_router.put("/cpd/enrollments/{enrollment_id}/progress", response=CPDEnrollmentSchema)
def cpd_update_progress(request, enrollment_id: int, data: CPDProgressSchema):
    """Update progress for a CPD enrollment"""
    enrollment = get_object_or_404(CPDEnrollment, id=enrollment_id, user=request.user)
    enrollment.progress_percentage = max(0, min(100, int(data.progress_percentage)))
    enrollment.status = data.status or ('completed' if enrollment.progress_percentage >= 100 else 'in_progress')
    if enrollment.progress_percentage >= 100:
        enrollment.status = 'completed'
        enrollment.completed_at = enrollment.completed_at or timezone.now()
        enrollment.certificate_issued = True
    elif enrollment.progress_percentage > 0 and enrollment.status == 'enrolled':
        enrollment.status = 'in_progress'
    enrollment.save(update_fields=['progress_percentage', 'status', 'completed_at', 'certificate_issued', 'updated_at'])
    return enrollment


# ============================================================================
# APPLICANT PORTAL ENDPOINTS
# ============================================================================

@auth_router.get("/applicant/applications", response=List[dict])
def applicant_applications(request):
    """Get current user's applications"""
    from admissions.models import Application
    apps = Application.objects.filter(applicant=request.user).order_by('-submitted_at')[:10]
    return [{
        'id': a.id,
        'first_name': a.first_name,
        'last_name': a.last_name,
        'program_title': a.program.title if a.program else None,
        'status': a.status,
        'progress_percentage': a.progress_percentage,
        'payment_status': a.payment_status,
        'submitted_at': a.submitted_at.isoformat() if a.submitted_at else None,
    } for a in apps]


# ============================================================================
# ADMIN DASHBOARD ENDPOINTS
# ============================================================================

class AdminDashboardSchema(Schema):
    total_users: int = 0
    total_students: int = 0
    total_faculty: int = 0
    total_staff: int = 0
    total_applications: int = 0
    pending_applications: int = 0
    total_events: int = 0
    total_news: int = 0
    total_programs: int = 0
    total_colleges: int = 0
    recent_applications: List[dict] = []
    recent_enquiries: List[dict] = []


@auth_router.get("/admin/dashboard", response=AdminDashboardSchema)
def admin_dashboard(request):
    """Get admin dashboard stats"""
    if not request.user.is_authenticated or request.user.role not in ('admin', 'staff'):
        return AdminDashboardSchema()
    
    from admissions.models import Application
    from content.models import ContactEnquiry
    
    return {
        'total_users': User.objects.count(),
        'total_students': User.objects.filter(role='student', is_active=True).count(),
        'total_faculty': User.objects.filter(role='faculty', is_active=True).count(),
        'total_staff': User.objects.filter(role='staff', is_active=True).count(),
        'total_applications': Application.objects.count(),
        'pending_applications': Application.objects.filter(status='submitted').count(),
        'total_events': Event.objects.count(),
        'total_news': NewsItem.objects.count(),
        'total_programs': Program.objects.count(),
        'total_colleges': College.objects.count(),
        'recent_applications': [{
            'id': a.id,
            'name': f"{a.first_name} {a.last_name}",
            'program': a.program.title if a.program else '',
            'status': a.status,
            'submitted_at': a.submitted_at.isoformat() if a.submitted_at else None,
        } for a in Application.objects.order_by('-submitted_at')[:10]],
        'recent_enquiries': [{
            'id': e.id,
            'name': e.name,
            'subject': e.get_subject_display(),
            'status': e.status,
            'created_at': e.created_at.isoformat(),
        } for e in ContactEnquiry.objects.order_by('-created_at')[:10]],
    }


# ═══════════════════════════════════════════════════════════════
# GRADE & RESULT MANAGEMENT ENDPOINTS
# ═══════════════════════════════════════════════════════════════

class CourseResultSchema(Schema):
    id: int
    student_id: int
    student_name: str = ''
    matric_number: str = ''
    course_id: int
    course_code: str = ''
    course_title: str = ''
    credit_units: int = 0
    ca_count: int = 2
    assignment_score: Optional[float] = None
    exam_score: Optional[float] = None
    total_score: Optional[float] = None
    grade: str = ''
    grade_point: Optional[float] = None
    result_status: str = 'draft'
    attendance_percentage: Optional[float] = None
    passed: Optional[bool] = None
    pass_mark: Optional[float] = None
    ca_scores: List[dict] = []

    @staticmethod
    def resolve_student_name(obj):
        return getattr(obj, 'student_name', '') or (obj.student.full_name if hasattr(obj, 'student') else '')

    @staticmethod
    def resolve_matric_number(obj):
        if hasattr(obj, 'matric_number') and obj.matric_number:
            return obj.matric_number
        p = getattr(getattr(obj, 'student', None), 'student_profile', None)
        return p.matric_number if p else ''

    @staticmethod
    def resolve_course_code(obj):
        return getattr(obj, 'course_code', '') or (obj.course.code if hasattr(obj, 'course') else '')

    @staticmethod
    def resolve_course_title(obj):
        return getattr(obj, 'course_title', '') or (obj.course.title if hasattr(obj, 'course') else '')

    @staticmethod
    def resolve_credit_units(obj):
        return getattr(obj, 'credit_units', 0) or (obj.course.credit_units if hasattr(obj, 'course') else 0)

    @staticmethod
    def resolve_ca_count(obj):
        return getattr(obj, 'ca_count', 0) or (obj.course.ca_count if hasattr(obj, 'course') else 2)

    @staticmethod
    def resolve_ca_scores(obj):
        if hasattr(obj, 'assessments'):
            return [
                {
                    'ca_number': a.ca_number,
                    'title': a.title,
                    'score': float(a.score) if a.score is not None else None,
                    'max_score': float(a.max_score),
                    'weight': float(a.weight),
                }
                for a in obj.assessments.all()
            ]
        return []


class CAScoreSchema(Schema):
    ca_number: int
    score: Optional[float] = None
    title: str = ''
    max_score: float = 100
    weight: float = 1


class GradeInputSchema(Schema):
    student_id: int
    assignment_score: Optional[float] = None
    exam_score: Optional[float] = None
    attendance_percentage: Optional[float] = None
    ca_scores: List[CAScoreSchema] = []


class GradeUploadSchema(Schema):
    session: str
    semester: str
    course_id: int
    scores: List[GradeInputSchema]


class ResultApprovalSchema(Schema):
    student_course_ids: List[int]
    rejection_reason: str = ''


class StudentResultDetailSchema(Schema):
    session: str
    semester: str
    level: int
    gpa: float
    cgpa: float
    academic_status: str
    degree_classification: Optional[str] = None
    is_published: bool
    courses: List[CourseResultSchema] = []
    carryover: List[dict] = []


# ── Lecturer: list courses with students for grade entry ──────

@auth_router.get("/lecturer/courses/students", response=List[CourseResultSchema])
def lecturer_course_students(request, session: str, semester: str, course_id: int):
    """List students enrolled in a course for grade entry (lecturer view)"""
    if request.user.role not in ('faculty', 'staff', 'admin'):
        return []
    students = StudentCourse.objects.filter(
        session=session, semester=semester, course_id=course_id,
    ).select_related('student', 'course', 'student__student_profile').prefetch_related('assessments')
    return students


# ── Lecturer: save/scores grades ──────────────────────────────

@auth_router.post("/lecturer/grades/save")
def lecturer_save_grades(request, data: GradeUploadSchema):
    """Save CA/exam scores for a batch of students (draft)"""
    if request.user.role not in ('faculty', 'staff', 'admin'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    from portals.models import CourseAssessment
    updated = 0
    for entry in data.scores:
        sc = StudentCourse.objects.filter(
            session=data.session, semester=data.semester,
            course_id=data.course_id, student_id=entry.student_id,
        ).first()
        if not sc:
            continue

        # Save individual CA scores
        if entry.ca_scores:
            for ca in entry.ca_scores:
                assessment, _ = CourseAssessment.objects.update_or_create(
                    student_course=sc,
                    ca_number=ca.ca_number,
                    defaults={
                        'title': ca.title,
                        'score': ca.score,
                        'max_score': ca.max_score,
                        'weight': ca.weight,
                    }
                )
        else:
            # Legacy: direct assignment_score
            sc.assignment_score = entry.assignment_score

        sc.exam_score = entry.exam_score
        sc.attendance_percentage = entry.attendance_percentage
        from portals.services import GradeService
        sc = GradeService.update_course_result(sc)
        sc.save(update_fields=['assignment_score', 'exam_score', 'total_score', 'grade', 'grade_point', 'attendance_percentage'])
        updated += 1

    return {'saved': updated, 'message': f'{updated} grades saved as draft'}


# ── Lecturer: submit grades for approval ──────────────────────

@auth_router.post("/lecturer/grades/submit")
def lecturer_submit_grades(request, data: GradeUploadSchema):
    """Submit grades for HOD approval"""
    if request.user.role not in ('faculty', 'staff', 'admin'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    from django.utils import timezone
    from portals.models import CourseAssessment
    updated = 0
    for entry in data.scores:
        sc = StudentCourse.objects.filter(
            session=data.session, semester=data.semester,
            course_id=data.course_id, student_id=entry.student_id,
        ).first()
        if not sc:
            continue

        # Save individual CA scores
        if entry.ca_scores:
            for ca in entry.ca_scores:
                assessment, _ = CourseAssessment.objects.update_or_create(
                    student_course=sc,
                    ca_number=ca.ca_number,
                    defaults={
                        'title': ca.title,
                        'score': ca.score,
                        'max_score': ca.max_score,
                        'weight': ca.weight,
                    }
                )
        else:
            # Legacy: direct assignment_score
            sc.assignment_score = entry.assignment_score

        sc.exam_score = entry.exam_score
        sc.attendance_percentage = entry.attendance_percentage
        from portals.services import GradeService
        sc = GradeService.update_course_result(sc)
        sc.result_status = 'submitted'
        sc.submitted_by = request.user
        sc.submitted_at = timezone.now()
        sc.save()
        updated += 1

    return {'submitted': updated, 'message': f'{updated} grades submitted for HOD approval'}


# ── Lecturer: list courses I teach ────────────────────────────

@auth_router.get("/lecturer/courses", response=List[dict])
def lecturer_courses(request, session: str, semester: str):
    """List courses the lecturer teaches via their schedule assignments"""
    if request.user.role not in ('faculty', 'staff', 'admin'):
        return []
    from academics.models import CourseSchedule, Course
    from portals.models import StudentCourse
    sched_course_ids = list(CourseSchedule.objects.filter(
        instructor=request.user,
    ).values_list('course_id', flat=True).distinct())
    enrolled_course_ids = list(StudentCourse.objects.filter(
        session=session, semester=semester,
    ).values_list('course_id', flat=True).distinct())
    course_ids = sched_course_ids if sched_course_ids else enrolled_course_ids
    courses = Course.objects.filter(id__in=course_ids, is_active=True)
    return [{'id': c.id, 'code': c.code, 'title': c.title, 'credit_units': c.credit_units, 'ca_count': c.ca_count} for c in courses]


# ── HOD: pending result approvals ─────────────────────────────

class PendingResultSchema(Schema):
    student_course_id: int
    student_name: str = ''
    matric_number: str = ''
    course_code: str = ''
    course_title: str = ''
    assignment_score: Optional[float] = None
    exam_score: Optional[float] = None
    total_score: Optional[float] = None
    grade: str = ''

    @staticmethod
    def resolve_student_name(obj):
        return obj.student.full_name

    @staticmethod
    def resolve_matric_number(obj):
        p = getattr(obj.student, 'student_profile', None)
        return p.matric_number if p else ''

    @staticmethod
    def resolve_course_code(obj):
        return obj.course.code

    @staticmethod
    def resolve_course_title(obj):
        return obj.course.title


@auth_router.get("/hod/pending-results", response=List[PendingResultSchema])
def hod_pending_results(request, session: str, semester: str, course_id: Optional[int] = None):
    """List results awaiting HOD approval"""
    if request.user.role not in ('faculty', 'staff', 'admin', 'hod'):
        return []
    qs = StudentCourse.objects.filter(
        result_status='submitted', session=session, semester=semester,
    )
    if course_id:
        qs = qs.filter(course_id=course_id)
    qs = qs.select_related('student', 'course', 'student__student_profile')
    return qs


def _notify_submitting_lecturers(student_course_ids, rejection_reason, author_label):
    """Email the lecturers who submitted the rejected result rows (never raises)."""
    try:
        from portals.models import StudentCourse
        from portals.emails import notify_results_rejected
        rows = list(StudentCourse.objects.filter(id__in=student_course_ids)
                    .exclude(submitted_by=None)
                    .select_related('submitted_by', 'course', 'student'))
        if not rows:
            return
        sample = rows[0]
        by_lecturer = {}
        for row in rows:
            by_lecturer.setdefault(row.submitted_by, []).append(row)
        for lecturer, lst in by_lecturer.items():
            notify_results_rejected(
                recipient=lecturer.email,
                student_name=lst[0].student.full_name,
                course_codes=sorted({r.course.code for r in lst}),
                data=types.SimpleNamespace(
                    session=sample.session,
                    semester=sample.semester,
                    rejection_reason=rejection_reason,
                ),
                author_label=author_label,
            )
    except Exception:
        pass


@auth_router.post("/hod/approve-results")
def hod_approve_results(request, data: ResultApprovalSchema):
    """HOD approves/rejects submitted results"""
    if request.user.role not in ('faculty', 'staff', 'admin', 'hod'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from django.utils import timezone
    if data.rejection_reason:
        # Rejection: move to 'rejected' (lecturer can correct + resubmit)
        updated = StudentCourse.objects.filter(
            id__in=data.student_course_ids, result_status='submitted'
        ).update(
            result_status='rejected',
            rejection_reason=data.rejection_reason,
        )
        _notify_submitting_lecturers(data.student_course_ids, data.rejection_reason, 'Head of Department')
        return {'rejected': updated, 'message': f'{updated} results rejected'}
    updated = StudentCourse.objects.filter(
        id__in=data.student_course_ids, result_status='submitted'
    ).update(
        result_status='hod_approved',
        hod_approved_by=request.user,
        hod_approved_at=timezone.now(),
        rejection_reason='',
    )
    return {'approved': updated, 'message': f'{updated} results approved'}


# ── Dean: pending result approvals ────────────────────────────

@auth_router.get("/dean/pending-results", response=List[PendingResultSchema])
def dean_pending_results(request, session: str, semester: str, course_id: Optional[int] = None):
    """List results awaiting Dean approval"""
    if request.user.role not in ('faculty', 'staff', 'admin', 'dean'):
        return []
    qs = StudentCourse.objects.filter(
        result_status='hod_approved', session=session, semester=semester,
    )
    if course_id:
        qs = qs.filter(course_id=course_id)
    qs = qs.select_related('student', 'course', 'student__student_profile')
    return qs


@auth_router.post("/dean/approve-results")
def dean_approve_results(request, data: ResultApprovalSchema):
    """Dean approves/rejects HOD-approved results"""
    if request.user.role not in ('faculty', 'staff', 'admin', 'dean'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from django.utils import timezone
    if data.rejection_reason:
        updated = StudentCourse.objects.filter(
            id__in=data.student_course_ids, result_status='hod_approved'
        ).update(
            result_status='rejected',
            rejection_reason=data.rejection_reason,
        )
        _notify_submitting_lecturers(data.student_course_ids, data.rejection_reason, 'Dean')
        return {'rejected': updated, 'message': f'{updated} results rejected'}
    updated = StudentCourse.objects.filter(
        id__in=data.student_course_ids, result_status='hod_approved'
    ).update(
        result_status='dean_approved',
        dean_approved_by=request.user,
        dean_approved_at=timezone.now(),
        rejection_reason='',
    )
    return {'approved': updated, 'message': f'{updated} results approved'}


# ── Senate / Admin: final approval ────────────────────────────

@auth_router.get("/admin/pending-senate-results", response=List[PendingResultSchema])
def senate_pending_results(request, session: str, semester: str, course_id: Optional[int] = None):
    """List results awaiting Senate approval"""
    if request.user.role not in ('admin', 'staff'):
        return []
    qs = StudentCourse.objects.filter(
        result_status='dean_approved', session=session, semester=semester,
    )
    if course_id:
        qs = qs.filter(course_id=course_id)
    qs = qs.select_related('student', 'course', 'student__student_profile')
    return qs


@auth_router.post("/admin/senate-approve-results")
def senate_approve_results(request, data: ResultApprovalSchema):
    """Senate gives final approval to results"""
    if request.user.role not in ('admin', 'staff'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from django.utils import timezone
    if data.rejection_reason:
        updated = StudentCourse.objects.filter(
            id__in=data.student_course_ids, result_status='dean_approved'
        ).update(
            result_status='rejected',
            rejection_reason=data.rejection_reason,
        )
        _notify_submitting_lecturers(data.student_course_ids, data.rejection_reason, 'Senate')
        return {'rejected': updated, 'message': f'{updated} results rejected'}
    updated = StudentCourse.objects.filter(
        id__in=data.student_course_ids, result_status='dean_approved'
    ).update(
        result_status='senate_approved',
        senate_approved_by=request.user,
        senate_approved_at=timezone.now(),
        rejection_reason='',
    )
    return {'approved': updated, 'message': f'{updated} results senate-approved'}


# ── Batch publish after senate approval ───────────────────────

class BatchPublishSchema(Schema):
    session: str
    semester: str
    student_ids: Optional[List[int]] = None


@auth_router.post("/admin/batch-publish-results")
def batch_publish_results(request, data: BatchPublishSchema):
    """Compute GPA/CGPA and publish results for all students in a session/semester"""
    if request.user.role not in ('admin', 'staff'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    from portals.services import GpaService
    students = StudentCourse.objects.filter(
        session=data.session, semester=data.semester,
        result_status__in=['senate_approved', 'published'],
    ).values_list('student_id', flat=True).distinct()

    if data.student_ids:
        students = [s for s in students if s in data.student_ids]

    published = 0
    for sid in students:
        from accounts.models import User
        student = User.objects.get(id=sid)
        GpaService.publish_semester_results(student, data.session, data.semester, approved_by=request.user)
        published += 1

    return {'published': published, 'message': f'{published} student results published'}


# ── Student: view detailed results with course breakdown ──────

@auth_router.get("/student/results/detail", response=List[StudentResultDetailSchema])
def student_results_detail(request):
    """Get detailed results with per-course breakdown and carryover info"""
    if request.user.role != 'student':
        return []

    from portals.services import GpaService
    results = StudentResult.objects.filter(student=request.user, is_published=True).order_by('-session', '-semester')
    detail = []
    for r in results:
        courses = StudentCourse.objects.filter(
            student=request.user, session=r.session, semester=r.semester,
            is_published=True,
        ).select_related('course')
        carryover = GpaService.detect_carryover(request.user, r.session, r.semester)
        detail.append({
            'session': r.session,
            'semester': r.semester,
            'level': r.level,
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'academic_status': r.academic_status,
            'degree_classification': r.degree_classification,
            'is_published': r.is_published,
            'courses': [{
                'id': sc.id,
                'student_id': sc.student_id,
                'student_name': sc.student.full_name,
                'matric_number': getattr(getattr(sc.student, 'student_profile', None), 'matric_number', ''),
                'course_id': sc.course_id,
                'course_code': sc.course.code,
                'course_title': sc.course.title,
                'credit_units': sc.course.credit_units,
                'assignment_score': float(sc.assignment_score) if sc.assignment_score else None,
                'exam_score': float(sc.exam_score) if sc.exam_score else None,
                'total_score': float(sc.total_score) if sc.total_score else None,
                'grade': sc.grade,
                'grade_point': float(sc.grade_point) if sc.grade_point else None,
                'result_status': sc.result_status,
                'attendance_percentage': float(sc.attendance_percentage) if sc.attendance_percentage else None,
                'passed': GpaService.is_course_pass(sc) if sc.grade else None,
                'pass_mark': float(GpaService.pass_mark_for(sc.course)),
            } for sc in courses],
            'carryover': carryover,
        })
    return detail


# ── Student: check carryover status ───────────────────────────

@auth_router.get("/student/carryover")
def student_carryover(request):
    """Get all carryover courses for the student"""
    if request.user.role != 'student':
        return []
    from portals.services import GpaService
    results = StudentResult.objects.filter(student=request.user, is_published=True)
    all_carryover = []
    for r in results:
        carryover = GpaService.detect_carryover(request.user, r.session, r.semester)
        all_carryover.extend(carryover)
    return all_carryover


# ── HOD: Department result summary ────────────────────────────

@auth_router.get("/hod/results/summary")
def hod_results_summary(request, session: str, semester: str):
    """Department-wide result summary for HOD."""
    if request.user.role not in ('hod', 'faculty', 'staff', 'admin'):
        return {}
    from academics.models import Department
    from portals.models import StudentResult, StudentCourse
    from django.db.models import Avg, Count, Q

    # Get HOD's department
    try:
        dept = Department.objects.get(hod=request.user)
    except Department.DoesNotExist:
        dept = request.user.department

    if not dept:
        return {'error': 'No department assigned'}

    # Get students in this department
    students = User.objects.filter(
        Q(department=dept) | Q(program__department=dept),
        role='student', is_active=True,
    ).distinct()

    # Get published results for this session/semester
    results = StudentResult.objects.filter(
        student__in=students,
        session=session,
        semester=semester,
        is_published=True,
    ).select_related('student', 'student__student_profile')

    # Compute summary statistics
    total_students = results.count()
    avg_gpa = results.aggregate(avg=Avg('gpa'))['avg'] or 0
    avg_cgpa = results.aggregate(avg=Avg('cgpa'))['avg'] or 0

    # Classification distribution
    classification_dist = results.values('degree_classification').annotate(
        count=Count('id')
    ).order_by('-count')

    # Academic status distribution
    status_dist = results.values('academic_status').annotate(
        count=Count('id')
    ).order_by('-count')

    # Top performers
    top_performers = results.order_by('-cgpa')[:10]

    # Students needing attention (probation/fail)
    at_risk = results.filter(
        Q(academic_status='probation') | Q(degree_classification='probation')
    ).order_by('cgpa')[:10]

    return {
        'department': dept.name,
        'session': session,
        'semester': semester,
        'total_students': total_students,
        'average_gpa': float(f'{avg_gpa:.2f}'),
        'average_cgpa': float(f'{avg_cgpa:.2f}'),
        'classification_distribution': list(classification_dist),
        'academic_status_distribution': list(status_dist),
        'top_performers': [{
            'student_id': r.student_id,
            'student_name': r.student.full_name,
            'matric_number': getattr(getattr(r.student, 'student_profile', None), 'matric_number', ''),
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'degree_classification': r.degree_classification,
        } for r in top_performers],
        'at_risk_students': [{
            'student_id': r.student_id,
            'student_name': r.student.full_name,
            'matric_number': getattr(getattr(r.student, 'student_profile', None), 'matric_number', ''),
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'degree_classification': r.degree_classification,
            'academic_status': r.academic_status,
        } for r in at_risk],
    }


# ── Dean: Faculty result summary ──────────────────────────────

@auth_router.get("/dean/results/summary")
def dean_results_summary(request, session: str, semester: str):
    """Faculty-wide result summary for Dean."""
    if request.user.role not in ('dean', 'faculty', 'staff', 'admin'):
        return {}
    from academics.models import FacultyUnit, Department
    from portals.models import StudentResult
    from django.db.models import Avg, Count, Q

    # Get Dean's faculty
    try:
        faculty = FacultyUnit.objects.get(dean=request.user)
        depts = Department.objects.filter(faculty=faculty)
    except FacultyUnit.DoesNotExist:
        # If no faculty, get all departments
        depts = Department.objects.all()

    dept_ids = depts.values_list('id', flat=True)

    # Get students in these departments
    students = User.objects.filter(
        Q(department_id__in=dept_ids) | Q(program__department_id__in=dept_ids),
        role='student', is_active=True,
    ).distinct()

    # Get published results
    results = StudentResult.objects.filter(
        student__in=students,
        session=session,
        semester=semester,
        is_published=True,
    ).select_related('student', 'student__student_profile', 'student__program', 'student__program__department')

    # Compute summary statistics
    total_students = results.count()
    avg_gpa = results.aggregate(avg=Avg('gpa'))['avg'] or 0
    avg_cgpa = results.aggregate(avg=Avg('cgpa'))['avg'] or 0

    # Classification distribution
    classification_dist = results.values('degree_classification').annotate(
        count=Count('id')
    ).order_by('-count')

    # Academic status distribution
    status_dist = results.values('academic_status').annotate(
        count=Count('id')
    ).order_by('-count')

    # Department breakdown
    dept_breakdown = results.values(
        'student__program__department__name'
    ).annotate(
        student_count=Count('student', distinct=True),
        avg_cgpa=Avg('cgpa'),
    ).order_by('-avg_cgpa')

    # Top performers
    top_performers = results.order_by('-cgpa')[:20]

    # Students needing attention
    at_risk = results.filter(
        Q(academic_status='probation') | Q(degree_classification='probation')
    ).order_by('cgpa')[:20]

    return {
        'faculty': faculty.name if faculty else 'All Faculties',
        'session': session,
        'semester': semester,
        'total_students': total_students,
        'average_gpa': float(f'{avg_gpa:.2f}'),
        'average_cgpa': float(f'{avg_cgpa:.2f}'),
        'classification_distribution': list(classification_dist),
        'academic_status_distribution': list(status_dist),
        'department_breakdown': [{
            'department': d['student__program__department__name'] or 'Unassigned',
            'student_count': d['student_count'],
            'avg_cgpa': float(f'{d["avg_cgpa"]:.2f}') if d['avg_cgpa'] else 0,
        } for d in dept_breakdown],
        'top_performers': [{
            'student_id': r.student_id,
            'student_name': r.student.full_name,
            'matric_number': getattr(getattr(r.student, 'student_profile', None), 'matric_number', ''),
            'department': r.student.program.department.name if r.student.program and r.student.program.department else '',
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'degree_classification': r.degree_classification,
        } for r in top_performers],
        'at_risk_students': [{
            'student_id': r.student_id,
            'student_name': r.student.full_name,
            'matric_number': getattr(getattr(r.student, 'student_profile', None), 'matric_number', ''),
            'department': r.student.program.department.name if r.student.program and r.student.program.department else '',
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'degree_classification': r.degree_classification,
            'academic_status': r.academic_status,
        } for r in at_risk],
    }


# ── Result Archive ────────────────────────────────────────────

@auth_router.get("/results/archive")
def results_archive(request, session: str = '', semester: str = '', department_id: int = 0,
                    level: int = 0, classification: str = '', search: str = ''):
    """Searchable archive of published results."""
    if request.user.role not in ('admin', 'staff', 'hod', 'dean', 'faculty'):
        return []
    from portals.models import StudentResult
    from academics.models import Department
    from django.db.models import Q

    qs = StudentResult.objects.filter(is_published=True).select_related(
        'student', 'student__student_profile', 'student__program', 'student__program__department'
    ).order_by('-session', '-semester', 'student__last_name')

    # Apply filters
    if session:
        qs = qs.filter(session=session)
    if semester:
        qs = qs.filter(semester=semester)
    if level:
        qs = qs.filter(level=level)
    if classification:
        qs = qs.filter(degree_classification=classification)
    if department_id:
        qs = qs.filter(student__program__department_id=department_id)
    if search:
        qs = qs.filter(
            Q(student__first_name__icontains=search) |
            Q(student__last_name__icontains=search) |
            Q(student__student_profile__matric_number__icontains=search)
        )

    # Scope for HOD/Dean
    if request.user.role in ('hod', 'dean'):
        from api import _academic_scope
        scope = _academic_scope(request.user)
        if scope is not None:
            qs = qs.filter(student__program__department_id__in=scope)

    return [{
        'id': r.id,
        'student_id': r.student_id,
        'student_name': r.student.full_name,
        'matric_number': getattr(getattr(r.student, 'student_profile', None), 'matric_number', ''),
        'department': r.student.program.department.name if r.student.program and r.student.program.department else '',
        'program': r.student.program.title if r.student.program else '',
        'session': r.session,
        'semester': r.semester,
        'level': r.level,
        'gpa': float(r.gpa),
        'cgpa': float(r.cgpa),
        'academic_status': r.academic_status,
        'degree_classification': r.degree_classification,
        'courses_taken': r.courses_taken,
        'total_units': r.total_units,
        'is_published': r.is_published,
    } for r in qs[:500]]


# ── Result Print View (Senate Presentation) ───────────────────

@auth_router.get("/results/print/{result_id}")
def result_print_view(request, result_id: int):
    """Get detailed result data for printing (senate presentation format)."""
    if request.user.role not in ('admin', 'staff', 'hod', 'dean', 'faculty'):
        return {}
    from portals.models import StudentResult, StudentCourse
    from portals.services import GpaService

    result = get_object_or_404(StudentResult, id=result_id, is_published=True)
    student = result.student

    # Get all courses for this result
    courses = StudentCourse.objects.filter(
        student=student,
        session=result.session,
        semester=result.semester,
        is_published=True,
    ).select_related('course', 'course__department').order_by('course__code')

    # Get carryover
    carryover = GpaService.detect_carryover(student, result.session, result.semester)

    # Get student profile
    profile = getattr(student, 'student_profile', None)

    return {
        'student': {
            'id': student.id,
            'name': student.full_name,
            'matric_number': getattr(profile, 'matric_number', ''),
            'email': student.email,
            'phone': getattr(profile, 'phone', ''),
            'department': student.program.department.name if student.program and student.program.department else '',
            'program': student.program.title if student.program else '',
            'level': result.level,
        },
        'result': {
            'session': result.session,
            'semester': result.semester,
            'level': result.level,
            'gpa': float(result.gpa),
            'cgpa': float(result.cgpa),
            'academic_status': result.academic_status,
            'degree_classification': result.degree_classification,
            'courses_taken': result.courses_taken,
            'total_units': result.total_units,
            'is_published': result.is_published,
        },
        'courses': [{
            'id': sc.id,
            'course_code': sc.course.code,
            'course_title': sc.course.title,
            'credit_units': sc.course.credit_units,
            'department': sc.course.department.name if sc.course.department else '',
            'assignment_score': float(sc.assignment_score) if sc.assignment_score else None,
            'exam_score': float(sc.exam_score) if sc.exam_score else None,
            'total_score': float(sc.total_score) if sc.total_score else None,
            'grade': sc.grade,
            'grade_point': float(sc.grade_point) if sc.grade_point else None,
            'passed': GpaService.is_course_pass(sc) if sc.grade else None,
            'pass_mark': float(GpaService.pass_mark_for(sc.course)),
        } for sc in courses],
        'carryover': carryover,
        'summary': {
            'total_courses': len(courses),
            'passed_courses': sum(1 for sc in courses if GpaService.is_course_pass(sc)),
            'failed_courses': sum(1 for sc in courses if not GpaService.is_course_pass(sc)),
            'total_credit_units': sum(sc.course.credit_units for sc in courses),
            'carryover_units': sum(c['credit_units'] for c in carryover),
        }
    }


# ── HOD: View all student results in department ───────────────

@auth_router.get("/hod/students/results")
def hod_students_results(request, session: str = '', semester: str = '', level: int = 0):
    """Get all student results in HOD's department."""
    if request.user.role not in ('hod', 'faculty', 'staff', 'admin'):
        return []
    from academics.models import Department
    from portals.models import StudentResult
    from django.db.models import Q

    # Get HOD's department (use first if multiple)
    dept = Department.objects.filter(hod=request.user).first()
    if not dept:
        dept = request.user.department

    if not dept:
        return []

    # Get students in this department
    students = User.objects.filter(
        Q(department=dept) | Q(program__department=dept),
        role='student', is_active=True,
    ).distinct()

    # Get published results
    results = StudentResult.objects.filter(
        student__in=students,
        is_published=True,
    ).select_related('student', 'student__student_profile', 'student__program', 'student__program__department')

    # Apply filters
    if session:
        results = results.filter(session=session)
    if semester:
        results = results.filter(semester=semester)
    if level:
        results = results.filter(level=level)

    results = results.order_by('student__first_name', 'student__last_name', '-session', '-semester')

    # Build response with course details
    response = []
    for r in results:
        # Get courses for this result
        courses = StudentCourse.objects.filter(
            student=r.student,
            session=r.session,
            semester=r.semester,
            is_published=True,
        ).select_related('course').order_by('course__code')
        
        course_list = [{
            'course_code': sc.course.code,
            'course_title': sc.course.title,
            'credit_units': sc.course.credit_units,
            'ca_score': float(sc.ca_score) if sc.ca_score else 0,
            'exam_score': float(sc.exam_score) if sc.exam_score else 0,
            'total_score': float(sc.total_score) if sc.total_score else 0,
            'grade': sc.grade or '',
            'grade_point': float(sc.grade_point) if sc.grade_point else 0,
        } for sc in courses]
        
        response.append({
            'id': r.id,
            'student_id': r.student_id,
            'student_name': r.student.full_name,
            'matric_number': getattr(getattr(r.student, 'student_profile', None), 'matric_number', ''),
            'program': r.student.program.title if r.student.program else '',
            'department': r.student.program.department.name if r.student.program and r.student.program.department else '',
            'session': r.session,
            'semester': r.semester,
            'level': r.level,
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'academic_status': r.academic_status,
            'degree_classification': r.degree_classification,
            'courses_taken': r.courses_taken,
            'total_units': r.total_units,
            'courses': course_list,
        })
    
    return response


# ── Dean: View all student results in faculty ────────────────

@auth_router.get("/dean/students/results")
def dean_students_results(request, session: str = '', semester: str = '', level: int = 0):
    """Get all student results in Dean's faculty."""
    if request.user.role not in ('dean', 'faculty', 'staff', 'admin'):
        return []
    from academics.models import FacultyUnit, Department
    from portals.models import StudentResult
    from django.db.models import Q

    # Get Dean's faculty (use first if multiple)
    faculty = FacultyUnit.objects.filter(dean=request.user).first()
    if faculty:
        depts = Department.objects.filter(faculty=faculty)
    else:
        # If no faculty, get all departments
        depts = Department.objects.all()

    dept_ids = depts.values_list('id', flat=True)

    # Get students in these departments
    students = User.objects.filter(
        Q(department_id__in=dept_ids) | Q(program__department_id__in=dept_ids),
        role='student', is_active=True,
    ).distinct()

    # Get published results
    results = StudentResult.objects.filter(
        student__in=students,
        is_published=True,
    ).select_related('student', 'student__student_profile', 'student__program', 'student__program__department')

    # Apply filters
    if session:
        results = results.filter(session=session)
    if semester:
        results = results.filter(semester=semester)
    if level:
        results = results.filter(level=level)

    results = results.order_by('student__first_name', 'student__last_name', '-session', '-semester')

    # Build response with course details
    response = []
    for r in results:
        # Get courses for this result
        courses = StudentCourse.objects.filter(
            student=r.student,
            session=r.session,
            semester=r.semester,
            is_published=True,
        ).select_related('course').order_by('course__code')
        
        course_list = [{
            'course_code': sc.course.code,
            'course_title': sc.course.title,
            'credit_units': sc.course.credit_units,
            'ca_score': float(sc.ca_score) if sc.ca_score else 0,
            'exam_score': float(sc.exam_score) if sc.exam_score else 0,
            'total_score': float(sc.total_score) if sc.total_score else 0,
            'grade': sc.grade or '',
            'grade_point': float(sc.grade_point) if sc.grade_point else 0,
        } for sc in courses]
        
        response.append({
            'id': r.id,
            'student_id': r.student_id,
            'student_name': r.student.full_name,
            'matric_number': getattr(getattr(r.student, 'student_profile', None), 'matric_number', ''),
            'program': r.student.program.title if r.student.program else '',
            'department': r.student.program.department.name if r.student.program and r.student.program.department else '',
            'session': r.session,
            'semester': r.semester,
            'level': r.level,
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'academic_status': r.academic_status,
            'degree_classification': r.degree_classification,
            'courses_taken': r.courses_taken,
            'total_units': r.total_units,
            'courses': course_list,
        })
    
    return response


# ── HOD/Dean: View individual student transcript ──────────────

@auth_router.get("/hod/student/transcript/{student_id}")
def hod_student_transcript(request, student_id: int):
    """Get complete transcript for a student in HOD's department."""
    if request.user.role not in ('hod', 'faculty', 'staff', 'admin'):
        return {}
    from academics.models import Department
    from portals.models import StudentResult, StudentCourse
    from portals.services import GpaService

    # Get HOD's department (use first if multiple)
    dept = Department.objects.filter(hod=request.user).first()
    if not dept:
        dept = request.user.department

    # Verify student is in department (admin can view all)
    student = get_object_or_404(User, id=student_id, role='student')
    if request.user.role != 'admin':
        if not dept:
            return {}
        if student.department != dept and (not student.program or student.program.department != dept):
            return {}

    # Get all published results
    results = StudentResult.objects.filter(student=student, is_published=True).order_by('session', 'semester')
    if not results.exists():
        return {}

    # Build transcript data
    semesters = []
    for r in results:
        courses = StudentCourse.objects.filter(
            student=student, session=r.session, semester=r.semester, is_published=True,
        ).select_related('course').order_by('course__code')
        semesters.append({
            'session': r.session,
            'semester': r.semester,
            'level': r.level,
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'academic_status': r.academic_status,
            'degree_classification': r.degree_classification,
            'courses': [{
                'id': sc.id,
                'course_code': sc.course.code,
                'course_title': sc.course.title,
                'credit_units': sc.course.credit_units,
                'assignment_score': float(sc.assignment_score) if sc.assignment_score else None,
                'exam_score': float(sc.exam_score) if sc.exam_score else None,
                'total_score': float(sc.total_score) if sc.total_score else None,
                'grade': sc.grade,
                'grade_point': float(sc.grade_point) if sc.grade_point else None,
                'passed': GpaService.is_course_pass(sc) if sc.grade else None,
            } for sc in courses],
        })

    profile = getattr(student, 'student_profile', None)
    return {
        'student': {
            'id': student.id,
            'name': student.full_name,
            'matric_number': getattr(profile, 'matric_number', ''),
            'email': student.email,
            'program': student.program.title if student.program else '',
            'department': student.program.department.name if student.program and student.program.department else '',
        },
        'semesters': semesters,
        'cgpa': float(GpaService.compute_cgpa(student)),
        'total_semesters': len(semesters),
    }


@auth_router.get("/dean/student/transcript/{student_id}")
def dean_student_transcript(request, student_id: int):
    """Get complete transcript for a student in Dean's faculty."""
    if request.user.role not in ('dean', 'faculty', 'staff', 'admin'):
        return {}
    from academics.models import FacultyUnit, Department
    from portals.models import StudentResult, StudentCourse
    from portals.services import GpaService

    # Get Dean's faculty (use first if multiple)
    faculty = FacultyUnit.objects.filter(dean=request.user).first()
    if faculty:
        depts = Department.objects.filter(faculty=faculty)
    else:
        depts = Department.objects.all()

    dept_ids = depts.values_list('id', flat=True)

    # Verify student is in faculty (admin can view all)
    student = get_object_or_404(User, id=student_id, role='student')
    if request.user.role == 'admin':
        pass  # Admin can view any student
    elif student.department_id not in dept_ids and (not student.program or student.program.department_id not in dept_ids):
        return {}

    # Get all published results
    results = StudentResult.objects.filter(student=student, is_published=True).order_by('session', 'semester')
    if not results.exists():
        return {}

    # Build transcript data
    semesters = []
    for r in results:
        courses = StudentCourse.objects.filter(
            student=student, session=r.session, semester=r.semester, is_published=True,
        ).select_related('course').order_by('course__code')
        semesters.append({
            'session': r.session,
            'semester': r.semester,
            'level': r.level,
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'academic_status': r.academic_status,
            'degree_classification': r.degree_classification,
            'courses': [{
                'id': sc.id,
                'course_code': sc.course.code,
                'course_title': sc.course.title,
                'credit_units': sc.course.credit_units,
                'assignment_score': float(sc.assignment_score) if sc.assignment_score else None,
                'exam_score': float(sc.exam_score) if sc.exam_score else None,
                'total_score': float(sc.total_score) if sc.total_score else None,
                'grade': sc.grade,
                'grade_point': float(sc.grade_point) if sc.grade_point else None,
                'passed': GpaService.is_course_pass(sc) if sc.grade else None,
            } for sc in courses],
        })

    profile = getattr(student, 'student_profile', None)
    return {
        'student': {
            'id': student.id,
            'name': student.full_name,
            'matric_number': getattr(profile, 'matric_number', ''),
            'email': student.email,
            'program': student.program.title if student.program else '',
            'department': student.program.department.name if student.program and student.program.department else '',
        },
        'semesters': semesters,
        'cgpa': float(GpaService.compute_cgpa(student)),
        'total_semesters': len(semesters),
    }


# ── Student: Get transcript data as JSON ──────────────────────

@auth_router.get("/student/transcript/data")
def student_transcript_data(request):
    """Get complete transcript data for the authenticated student."""
    if request.user.role != 'student':
        return {}
    from portals.models import StudentResult, StudentCourse
    from portals.services import GpaService

    student = request.user
    results = StudentResult.objects.filter(student=student, is_published=True).order_by('session', 'semester')
    if not results.exists():
        return {}

    # Build transcript data
    semesters = []
    for r in results:
        courses = StudentCourse.objects.filter(
            student=student, session=r.session, semester=r.semester, is_published=True,
        ).select_related('course').order_by('course__code')
        semesters.append({
            'session': r.session,
            'semester': r.semester,
            'level': r.level,
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'academic_status': r.academic_status,
            'degree_classification': r.degree_classification,
            'courses': [{
                'id': sc.id,
                'course_code': sc.course.code,
                'course_title': sc.course.title,
                'credit_units': sc.course.credit_units,
                'assignment_score': float(sc.assignment_score) if sc.assignment_score else None,
                'exam_score': float(sc.exam_score) if sc.exam_score else None,
                'total_score': float(sc.total_score) if sc.total_score else None,
                'grade': sc.grade,
                'grade_point': float(sc.grade_point) if sc.grade_point else None,
                'passed': GpaService.is_course_pass(sc) if sc.grade else None,
            } for sc in courses],
        })

    profile = getattr(student, 'student_profile', None)
    return {
        'student': {
            'id': student.id,
            'name': student.full_name,
            'matric_number': getattr(profile, 'matric_number', ''),
            'email': student.email,
            'program': student.program.title if student.program else '',
            'department': student.program.department.name if student.program and student.program.department else '',
        },
        'semesters': semesters,
        'cgpa': float(GpaService.compute_cgpa(student)),
        'total_semesters': len(semesters),
    }


# --- Application / Admissions Endpoints ---

class SubjectSchema(Schema):
    subject: str
    grade: str

class AcademicRecordSchema(Schema):
    institution: str
    qualification: str
    year_of_completion: int
    grade: Optional[str] = None
    subjects: Optional[List[SubjectSchema]] = None

def _optional_auth_user(request):
    """Resolve a signed-in user on public endpoints.

    ``public_api`` is registered without an auth class, so ``request.user`` is
    always anonymous there even when the client sends a Bearer token. Endpoints
    that attach submitted records to an account resolve the user here so a
    logged-in applicant's submission lands on their profile.
    """
    user = getattr(request, 'user', None)
    if user is not None and getattr(user, 'is_authenticated', False):
        return user
    header = request.META.get('HTTP_AUTHORIZATION', '')
    if not header.startswith('Bearer '):
        return None
    token = header.split(' ', 1)[1].strip()
    try:
        from ninja_auth import JWTAuth
        return JWTAuth().authenticate(request, token)
    except Exception:
        return None


class ApplicationSubmitSchema(Schema):
    first_name: str
    last_name: str
    email: str
    phone: str
    date_of_birth: str = ''
    gender: str = ''
    address: str = ''
    nationality: str = ''
    state_of_origin: str = ''
    lga: str = ''
    program_id: int
    student_type: str = 'LOCAL'
    jamb_registration_number: str = ''
    academic_records: Optional[List[AcademicRecordSchema]] = None

class ApplicationStatusSchema(Schema):
    id: str
    public_id: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    program: str
    student_type: str
    jamb_registration_number: Optional[str] = None
    status: str
    status_display: str
    progress_percentage: int
    payment_status: str
    payment_amount: Optional[float] = None
    payment_currency: Optional[str] = None
    payment_method: Optional[str] = None
    payment_reference: Optional[str] = None
    paid_at: Optional[str] = None
    fee: Optional[float] = None
    fee_currency: Optional[str] = None
    submitted_at: Optional[str] = None
    is_editable: bool = False
    revision_due_at: Optional[str] = None
    revision_note: Optional[str] = None
    revision_expired: bool = False
    provisional_admission_accepted: bool = False
    provisional_admission_accepted_at: Optional[str] = None
    acceptance_fee_amount: Optional[float] = None
    acceptance_fee_admin_fee: Optional[float] = None
    acceptance_fee_gateway_fee: Optional[float] = None
    acceptance_fee_total: Optional[float] = None
    acceptance_fee_currency: Optional[str] = None
    acceptance_fee_status: Optional[str] = None
    acceptance_fee_reference: Optional[str] = None
    acceptance_fee_session: Optional[str] = None
    acceptance_fee_paid_at: Optional[str] = None


def _application_fee(application):
    """Return ``(amount, currency)`` for an application's programme fee."""
    program = application.program
    if application.student_type == 'INTL':
        return program.application_fee_intl, 'USD'
    return program.application_fee_local, 'NGN'


def _to_decimal(value):
    """Best-effort conversion of a settings/DB value to ``Decimal``."""
    try:
        return Decimal(str(value if value not in (None, '') else '0'))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal('0')


def _payment_breakdown(application):
    """Compute the full amount to charge for an application's fee.

    The applicant pays the programme's application fee, plus an administrative
    service fee, plus a small convenience fee covering the gateway's own
    transaction charge. Returns a dict with ``base``, ``service_fee``,
    ``gateway_fee``, ``total``, ``currency`` and an optional ``split_code``
    (NGN only, only when split payments are enabled).
    """
    program = application.program
    if application.student_type == 'INTL':
        base = _to_decimal(program.effective_application_fee_intl())
        if base <= 0:
            base = _to_decimal(getattr(settings, 'PAYSTACK_APPLICATION_FEE', '0'))
        service = _to_decimal(getattr(settings, 'PAYSTACK_ADMIN_FEE_USD', '0'))
        currency = 'USD'
    else:
        base = _to_decimal(program.effective_application_fee_local())
        if base <= 0:
            base = _to_decimal(getattr(settings, 'PAYSTACK_APPLICATION_FEE', '0'))
        service = _to_decimal(getattr(settings, 'PAYSTACK_ADMIN_FEE', '0'))
        currency = 'NGN'

    subtotal = base + service
    rate = _to_decimal(getattr(settings, 'PAYSTACK_GATEWAY_FEE_RATE', '0.015'))
    gateway_fee = (subtotal * rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    total = (subtotal + gateway_fee).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    split_code = None
    if currency == 'NGN' and getattr(settings, 'USE_SPLIT_PAYMENT', False):
        code = (getattr(settings, 'PAYSTACK_SPLIT_CODE', '') or '').strip()
        split_code = code or None

    return {
        'base': base,
        'service_fee': service,
        'gateway_fee': gateway_fee,
        'total': total,
        'currency': currency,
        'split_code': split_code,
    }


def _finalize_application_payment(application):
    """Mark an application's fee as paid and run the follow-up side effects."""
    application.payment_status = 'completed'
    application.paid_at = timezone.now()
    application.save()

    step = application.steps.filter(name='payment_verified').first()
    if step:
        step.status = 'completed'
        step.completed_at = timezone.now()
        step.save()

    if application.status == 'draft':
        application.status = 'submitted'
        application.submitted_at = timezone.now()
        application.save()
        from admissions.emails import notify_application_submitted
        notify_application_submitted(application)

    from admissions.emails import send_payment_receipt
    send_payment_receipt(application)

@public_router.post("/applications", response=ApplicationStatusSchema)
@ratelimit('application_submit', limit=5, window=60)
def submit_application(request, data: ApplicationSubmitSchema):
    """Submit a new application (creates a draft)"""
    from admissions.models import Application
    from academics.models import Program

    program = get_object_or_404(Program, id=data.program_id, is_active=True)
    if not program.applications_open:
        raise HttpError(400, "Applications for this program are currently closed.")

    from django.core.exceptions import ValidationError
    from django.db import IntegrityError
    from admissions.validators import validate_jamb_registration_number

    jamb = None
    if (data.jamb_registration_number or '').strip():
        try:
            jamb = validate_jamb_registration_number(data.jamb_registration_number)
        except ValidationError as exc:
            raise HttpError(400, exc.messages[0])
    elif program.level == 'undergraduate':
        raise HttpError(400, "A JAMB registration number is required for undergraduate applications.")

    if jamb and Application.objects.filter(jamb_registration_number=jamb).exists():
        raise HttpError(400, "This JAMB registration number has already been used on another application.")

    from django.utils import timezone
    try:
        app = Application.objects.create(
            first_name=data.first_name,
            last_name=data.last_name,
            email=data.email,
            phone=data.phone,
            program=program,
            student_type=data.student_type,
            jamb_registration_number=jamb,
            status='submitted',
            progress_percentage=30,
            submitted_at=timezone.now(),
            date_of_birth=data.date_of_birth or '2000-01-01',
            gender=data.gender or 'other',
            address=data.address or '',
            nationality=data.nationality or '',
            state_of_origin=data.state_of_origin or '',
            lga=data.lga or '',
            previous_institution='',
            payment_currency='USD' if data.student_type == 'INTL' else 'NGN',
            applicant=_optional_auth_user(request),
        )
    except IntegrityError:
        raise HttpError(400, "This JAMB registration number has already been used on another application.")

    for record_data in (data.academic_records or []):
        from admissions.models import AcademicRecord
        subjects_list = None
        if record_data.subjects:
            subjects_list = [{'subject': s.subject, 'grade': s.grade} for s in record_data.subjects]
        AcademicRecord.objects.create(
            application=app,
            type=record_data.qualification,
            institution_name=record_data.institution,
            year_of_completion=record_data.year_of_completion,
            grade=record_data.grade or '',
            subjects=subjects_list,
        )

    from admissions.emails import notify_application_submitted
    notify_application_submitted(app)

    breakdown = _payment_breakdown(app)
    return {
        'id': app.id,
        'public_id': str(app.public_id),
        'first_name': app.first_name,
        'last_name': app.last_name,
        'email': app.email,
        'phone': app.phone,
        'program': app.program.title,
        'student_type': app.student_type,
        'jamb_registration_number': app.jamb_registration_number or None,
        'status': app.status,
        'status_display': app.get_status_display(),
        'progress_percentage': app.progress_percentage,
        'payment_status': 'pending',
        'payment_amount': float(breakdown['total']),
        'payment_currency': breakdown['currency'],
        'fee': float(breakdown['base']),
        'fee_currency': breakdown['currency'],
        'submitted_at': app.submitted_at.isoformat() if app.submitted_at else None,
        'is_editable': app.is_editable,
        'revision_due_at': app.revision_due_at.isoformat() if app.revision_due_at else None,
        'revision_note': app.revision_note or None,
        'revision_expired': app.revision_expired,
    }

@public_router.get("/applications/{application_id}/status", response=ApplicationStatusSchema)
@ratelimit('application_status', limit=30, window=60)
def get_application_status(request, application_id: str):
    """Check application status.

    Accepts the unguessable ``public_id`` (UUID) and returns full details.
    Legacy sequential IDs (BMU-YYYY-XXXX) are still honoured for old email
    links but return only non-sensitive status fields — those IDs are
    enumerable and must never expose applicant PII.
    """
    import uuid as uuid_lib
    from admissions.models import Application
    from ninja.errors import HttpError

    app = None
    expose_pii = False
    try:
        pid = uuid_lib.UUID(str(application_id))
        app = Application.objects.filter(public_id=pid).first()
        expose_pii = app is not None
    except (ValueError, AttributeError, TypeError):
        pass
    if app is None:
        app = Application.objects.filter(id=application_id).first()
    if app is None:
        raise HttpError(404, 'Application not found')

    status_display = dict(Application.STATUS_CHOICES).get(app.status, app.status)
    breakdown = _payment_breakdown(app)
    if app.payment_amount is not None:
        display_amount = float(app.payment_amount)
        display_currency = app.payment_currency or breakdown['currency']
    else:
        display_amount = float(breakdown['total'])
        display_currency = breakdown['currency']
    payload = {
        'id': app.id,
        'public_id': str(app.public_id),
        'program': app.program.title,
        'student_type': app.student_type,
        'status': app.status,
        'status_display': status_display,
        'progress_percentage': app.progress_percentage,
        'payment_status': app.payment_status,
        'payment_amount': display_amount,
        'payment_currency': display_currency,
        'payment_method': app.payment_method,
        'payment_reference': app.payment_reference,
        'paid_at': app.paid_at.isoformat() if app.paid_at else None,
        'fee': float(breakdown['base']),
        'fee_currency': breakdown['currency'],
        'submitted_at': app.submitted_at.isoformat() if app.submitted_at else None,
        'is_editable': app.is_editable,
        'revision_due_at': app.revision_due_at.isoformat() if app.revision_due_at else None,
        'revision_note': app.revision_note or None,
        'revision_expired': app.revision_expired,
        'provisional_admission_accepted': app.provisional_admission_accepted,
        'provisional_admission_accepted_at': (
            app.provisional_admission_accepted_at.isoformat()
            if app.provisional_admission_accepted_at else None
        ),
        'acceptance_fee_amount': (
            float(app.acceptance_fee_amount)
            if app.acceptance_fee_amount is not None else None
        ),
        'acceptance_fee_admin_fee': (
            float(app.acceptance_fee_admin_fee)
            if app.acceptance_fee_admin_fee is not None else None
        ),
        'acceptance_fee_gateway_fee': (
            float(app.acceptance_fee_gateway_fee)
            if app.acceptance_fee_gateway_fee is not None else None
        ),
        'acceptance_fee_total': (
            float(app.acceptance_fee_total)
            if app.acceptance_fee_total is not None else None
        ),
        'acceptance_fee_currency': app.acceptance_fee_currency,
        'acceptance_fee_status': app.acceptance_fee_status,
        'acceptance_fee_reference': app.acceptance_fee_reference or None,
        'acceptance_fee_session': app.acceptance_fee_session or None,
        'acceptance_fee_paid_at': (
            app.acceptance_fee_paid_at.isoformat()
            if app.acceptance_fee_paid_at else None
        ),
    }
    if expose_pii:
        payload.update({
            'first_name': app.first_name,
            'last_name': app.last_name,
            'email': app.email,
            'phone': app.phone,
            'jamb_registration_number': app.jamb_registration_number or None,
        })
    return payload


def _public_application(application_id: str):
    """Resolve an application from its unguessable public_id (UUID).

    Only the public_id is accepted: the sequential application id is
    enumerable and must never authorise a public action.
    """
    import uuid as uuid_lib
    from admissions.models import Application
    from ninja.errors import HttpError

    try:
        pid = uuid_lib.UUID(str(application_id))
    except (ValueError, AttributeError, TypeError):
        raise HttpError(404, 'Application not found')
    app = Application.objects.filter(public_id=pid).first()
    if app is None:
        raise HttpError(404, 'Application not found')
    return app


def _public_accepted_application(application_id: str):
    """Resolve an accepted application from its unguessable public_id (UUID).

    Only the public_id is accepted: the sequential BMU id is enumerable and
    must never authorise a document download.
    """
    import uuid as uuid_lib
    from admissions.models import Application
    from ninja.errors import HttpError

    try:
        pid = uuid_lib.UUID(str(application_id))
    except (ValueError, AttributeError, TypeError):
        raise HttpError(404, 'Application not found')
    app = Application.objects.filter(public_id=pid).first()
    if app is None:
        raise HttpError(404, 'Application not found')
    if app.status != 'accepted':
        raise HttpError(409, 'The admission letter is only available after an offer of admission has been made.')
    return app


@public_router.get("/applications/{application_id}/success-letter")
@ratelimit('application_letter', limit=20, window=60)
def get_success_letter(request, application_id: str):
    """Download the provisional letter of admission (A4 PDF) for an accepted application."""
    from admissions import documents
    return documents.success_letter_response(_public_accepted_application(application_id))


@public_router.get("/applications/{application_id}/oath-form")
@ratelimit('application_oath', limit=20, window=60)
def get_oath_form(request, application_id: str):
    """Download the statutory declaration / matriculation oath form (A4 PDF)."""
    from admissions import documents
    return documents.oath_form_response(_public_accepted_application(application_id))


class ApplicationPaymentInitResponse(Schema):
    authorization_url: str
    access_code: str
    reference: str


@public_router.post(
    "/applications/{application_id}/initialize-payment",
    response=ApplicationPaymentInitResponse,
)
@ratelimit('application_pay_init', limit=10, window=60)
def initialize_application_payment(request, application_id: str):
    """Initialize a Paystack payment for an application's fee.

    The unguessable ``public_id`` is required. The expected amount is derived
    server-side from the programme fee so the client can never dictate it.
    """
    import requests as http_requests
    from ninja.errors import HttpError

    app = _public_application(application_id)
    if app.payment_status == 'completed':
        raise HttpError(400, 'This application has already been paid for.')

    breakdown = _payment_breakdown(app)
    currency = breakdown['currency']
    total = breakdown['total']
    reference = f'ADM-{app.id}-{int(datetime.now().timestamp())}'

    app.payment_method = 'paystack'
    app.payment_amount = total
    app.payment_currency = currency
    app.payment_reference = reference
    app.payment_status = 'pending'
    app.save(update_fields=[
        'payment_method', 'payment_amount', 'payment_currency',
        'payment_reference', 'payment_status',
    ])

    if settings.PAYSTACK_TEST_MODE or (settings.DEBUG and not settings.PAYSTACK_SECRET_KEY):
        return {
            'authorization_url': '',
            'access_code': 'demo_access_code',
            'reference': reference,
        }
    if not settings.PAYSTACK_SECRET_KEY:
        raise HttpError(503, 'Payment gateway is not configured.')

    callback_url = (
        f"{settings.FRONTEND_URL.rstrip('/')}/apply/status/{app.public_id}"
        f'?reference={reference}'
    )
    payload = {
        'email': app.email,
        'amount': int(total * 100),
        'reference': reference,
        'callback_url': callback_url,
        'currency': currency,
        'metadata': {
            'application_id': app.id,
            'public_id': str(app.public_id),
            'application_fee': float(breakdown['base']),
            'service_fee': float(breakdown['service_fee']),
            'gateway_fee': float(breakdown['gateway_fee']),
        },
    }
    if breakdown['split_code']:
        payload['split_code'] = breakdown['split_code']
    headers = {
        'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}',
        'Content-Type': 'application/json',
    }
    try:
        response = http_requests.post(
            'https://api.paystack.co/transaction/initialize',
            json=payload,
            headers=headers,
            timeout=30,
        )
    except Exception:
        raise HttpError(502, 'Unable to reach the payment gateway. Please try again.')

    if response.status_code != 200:
        raise HttpError(502, 'Payment gateway initialization failed')
    result = response.json()
    if not result.get('status'):
        raise HttpError(502, result.get('message', 'Payment initialization failed'))

    data = result['data']
    return {
        'authorization_url': data['authorization_url'],
        'access_code': data['access_code'],
        'reference': data['reference'],
    }


class ApplicationPaymentVerifyResponse(Schema):
    status: str
    message: str
    payment_status: str
    paid_at: Optional[str] = None


@public_router.get(
    "/applications/{application_id}/verify-payment",
    response=ApplicationPaymentVerifyResponse,
)
@ratelimit('application_pay_verify', limit=30, window=60)
def verify_application_payment(request, application_id: str, reference: str):
    """Verify a Paystack payment and mark the application fee as paid."""
    import requests as http_requests
    from ninja.errors import HttpError

    app = _public_application(application_id)

    if app.payment_status == 'completed':
        return {
            'status': 'success',
            'message': 'Payment already verified',
            'payment_status': 'completed',
            'paid_at': app.paid_at.isoformat() if app.paid_at else None,
        }

    if app.payment_reference != reference:
        raise HttpError(400, 'Payment reference does not match this application.')

    simulate = settings.PAYSTACK_TEST_MODE or (
        settings.DEBUG and not settings.PAYSTACK_SECRET_KEY
    )
    if not simulate:
        if not settings.PAYSTACK_SECRET_KEY:
            raise HttpError(503, 'Payment verification unavailable: gateway is not configured.')
        headers = {'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}'}
        try:
            response = http_requests.get(
                f'https://api.paystack.co/transaction/verify/{reference}',
                headers=headers,
                timeout=30,
            )
        except Exception:
            raise HttpError(502, 'Unable to verify payment with the gateway. Please try again.')
        if response.status_code != 200:
            raise HttpError(502, 'Payment verification failed')
        result = response.json()
        gw = result.get('data') or {}
        if not result.get('status') or gw.get('status') != 'success':
            app.payment_status = 'failed'
            app.save(update_fields=['payment_status'])
            return {
                'status': 'failed',
                'message': 'Payment verification failed',
                'payment_status': 'failed',
                'paid_at': None,
            }

        expected_kobo = int(Decimal(str(app.payment_amount or 0)) * 100)
        if int(gw.get('amount') or 0) != expected_kobo:
            app.payment_status = 'failed'
            app.save(update_fields=['payment_status'])
            return {
                'status': 'failed',
                'message': 'Payment amount does not match the application fee',
                'payment_status': 'failed',
                'paid_at': None,
            }

    _finalize_application_payment(app)
    return {
        'status': 'success',
        'message': 'Payment verified successfully' if not simulate else 'Payment verified (demo mode)',
        'payment_status': 'completed',
        'paid_at': app.paid_at.isoformat() if app.paid_at else None,
    }


def _finalize_acceptance_fee_payment(app, reference):
    """Mark the acceptance fee paid and promote the applicant to a student."""
    from django.db import transaction
    from admissions.views import activate_student_account

    with transaction.atomic():
        app.acceptance_fee_status = 'completed'
        app.acceptance_fee_reference = reference
        app.acceptance_fee_paid_at = timezone.now()
        app.save(update_fields=[
            'acceptance_fee_status',
            'acceptance_fee_reference',
            'acceptance_fee_paid_at',
        ])
        return activate_student_account(app, reference=reference)


@public_router.post(
    "/applications/{application_id}/initialize-acceptance-fee",
    response=ApplicationPaymentInitResponse,
)
@ratelimit('application_acceptance_pay_init', limit=10, window=60)
def initialize_acceptance_fee_payment(request, application_id: str):
    """Initialize a Paystack payment for an accepted applicant's acceptance fee."""
    import requests as http_requests
    from ninja.errors import HttpError

    from admissions.services import ensure_acceptance_fee

    app = _public_application(application_id)
    if app.status != 'accepted':
        raise HttpError(409, 'The acceptance fee is only available after an offer of admission.')
    if not app.provisional_admission_accepted:
        raise HttpError(409, 'Please accept your offer of admission first.')
    if app.acceptance_fee_status in ('completed', 'waived'):
        raise HttpError(400, 'The acceptance fee has already been settled.')

    amount, currency, _session = ensure_acceptance_fee(app)
    if amount is None or amount <= 0:
        raise HttpError(409, 'The acceptance fee for this admission session has not been configured.')
    total = app.acceptance_fee_total or amount

    reference = f'ACF-{app.id}-{int(datetime.now().timestamp())}'
    app.acceptance_fee_reference = reference
    app.acceptance_fee_status = 'pending'
    app.save(update_fields=['acceptance_fee_reference', 'acceptance_fee_status'])

    if settings.PAYSTACK_TEST_MODE or (settings.DEBUG and not settings.PAYSTACK_SECRET_KEY):
        return {
            'authorization_url': '',
            'access_code': 'demo_access_code',
            'reference': reference,
        }
    if not settings.PAYSTACK_SECRET_KEY:
        raise HttpError(503, 'Payment gateway is not configured.')

    callback_url = (
        f"{settings.FRONTEND_URL.rstrip('/')}/portals/applicant"
        f'?acceptance_reference={reference}'
    )
    payload = {
        'email': app.email,
        'amount': int(total * 100),
        'reference': reference,
        'callback_url': callback_url,
        'currency': currency,
        'metadata': {
            'application_id': app.id,
            'public_id': str(app.public_id),
            'payment_type': 'acceptance_fee',
            'acceptance_fee': float(amount),
            'admin_fee': float(app.acceptance_fee_admin_fee or 0),
            'gateway_fee': float(app.acceptance_fee_gateway_fee or 0),
            'total': float(total),
            'session': app.acceptance_fee_session,
        },
    }
    headers = {
        'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}',
        'Content-Type': 'application/json',
    }
    try:
        response = http_requests.post(
            'https://api.paystack.co/transaction/initialize',
            json=payload,
            headers=headers,
            timeout=30,
        )
    except Exception:
        raise HttpError(502, 'Unable to reach the payment gateway. Please try again.')

    if response.status_code != 200:
        raise HttpError(502, 'Payment gateway initialization failed')
    result = response.json()
    if not result.get('status'):
        raise HttpError(502, result.get('message', 'Payment initialization failed'))

    data = result['data']
    return {
        'authorization_url': data['authorization_url'],
        'access_code': data['access_code'],
        'reference': data['reference'],
    }


@public_router.get(
    "/applications/{application_id}/verify-acceptance-fee",
    response=ApplicationPaymentVerifyResponse,
)
@ratelimit('application_acceptance_pay_verify', limit=30, window=60)
def verify_acceptance_fee_payment(request, application_id: str, reference: str):
    """Verify an acceptance-fee payment and activate the student account."""
    import requests as http_requests
    from ninja.errors import HttpError

    from admissions.services import ensure_acceptance_fee

    app = _public_application(application_id)

    if app.acceptance_fee_status in ('completed', 'waived'):
        return {
            'status': 'success',
            'message': 'Acceptance fee already verified',
            'payment_status': app.acceptance_fee_status,
            'paid_at': (
                app.acceptance_fee_paid_at.isoformat()
                if app.acceptance_fee_paid_at else None
            ),
        }

    if not app.acceptance_fee_reference or app.acceptance_fee_reference != reference:
        raise HttpError(400, 'Payment reference does not match this application.')

    ensure_acceptance_fee(app)

    simulate = settings.PAYSTACK_TEST_MODE or (
        settings.DEBUG and not settings.PAYSTACK_SECRET_KEY
    )
    if not simulate:
        if not settings.PAYSTACK_SECRET_KEY:
            raise HttpError(503, 'Payment verification unavailable: gateway is not configured.')
        headers = {'Authorization': f'Bearer {settings.PAYSTACK_SECRET_KEY}'}
        try:
            response = http_requests.get(
                f'https://api.paystack.co/transaction/verify/{reference}',
                headers=headers,
                timeout=30,
            )
        except http_requests.exceptions.Timeout:
            raise HttpError(504, 'Payment gateway timed out. Please try again.')
        except http_requests.exceptions.ConnectionError:
            raise HttpError(502, 'Unable to connect to payment gateway. Please try again.')
        except Exception:
            raise HttpError(502, 'Unable to verify payment with the gateway. Please try again.')
        if response.status_code != 200:
            raise HttpError(502, 'Payment verification failed')
        try:
            result = response.json()
        except ValueError:
            raise HttpError(502, 'Invalid response from payment gateway.')
        gw = result.get('data') or {}
        if not result.get('status') or gw.get('status') != 'success':
            app.acceptance_fee_status = 'failed'
            app.save(update_fields=['acceptance_fee_status'])
            return {
                'status': 'failed',
                'message': 'Payment verification failed',
                'payment_status': 'failed',
                'paid_at': None,
            }

        expected_kobo = int(Decimal(str(
            app.acceptance_fee_total or app.acceptance_fee_amount or 0
        )) * 100)
        if int(gw.get('amount') or 0) != expected_kobo:
            app.acceptance_fee_status = 'failed'
            app.save(update_fields=['acceptance_fee_status'])
            return {
                'status': 'failed',
                'message': 'Payment amount does not match the acceptance fee',
                'payment_status': 'failed',
                'paid_at': None,
            }

    _finalize_acceptance_fee_payment(app, reference)
    return {
        'status': 'success',
        'message': (
            'Acceptance fee verified successfully'
            if not simulate else 'Acceptance fee verified (demo mode)'
        ),
        'payment_status': 'completed',
        'paid_at': app.acceptance_fee_paid_at.isoformat() if app.acceptance_fee_paid_at else None,
    }


@public_router.get("/applications/{application_id}/receipt")
@ratelimit('application_receipt', limit=20, window=60)
def get_payment_receipt(request, application_id: str):
    """Download the official payment receipt (A4 PDF) for a paid application."""
    from admissions import documents
    from ninja.errors import HttpError

    app = _public_application(application_id)
    if app.payment_status != 'completed':
        raise HttpError(409, 'The receipt is only available after payment is completed.')
    return documents.receipt_response(app)


DOCUMENT_TYPE_CHOICES = [
    'passport_photo', 'birth_certificate', 'academic_transcripts',
    'certificate_of_origin', 'english_proficiency', 'reference_letters', 'other',
]


@public_router.post("/applications/{application_id}/documents")
@ratelimit('application_doc', limit=15, window=60)
def upload_application_document(request, application_id: str):
    """Upload a document for an existing application (public, no auth).

    Only accepts the unguessable public_id (UUID) — the sequential
    application ID is enumerable and must not authorise uploads.
    """
    import uuid as uuid_lib
    from admissions.models import Application, ApplicationDocument
    from ninja.errors import HttpError

    try:
        pid = uuid_lib.UUID(str(application_id))
    except (ValueError, AttributeError, TypeError):
        raise HttpError(404, 'Application not found')
    app = Application.objects.filter(public_id=pid).first()
    if app is None:
        raise HttpError(404, 'Application not found')
    document_type = request.POST.get('document_type', 'other')
    uploaded_file = request.FILES.get('file')

    if not uploaded_file:
        from django.http import JsonResponse
        return JsonResponse({'error': 'No file provided'}, status=400)

    if document_type not in DOCUMENT_TYPE_CHOICES:
        from django.http import JsonResponse
        return JsonResponse({'error': f'Invalid document type: {document_type}'}, status=400)

    doc = ApplicationDocument.objects.create(
        application=app,
        name=document_type,
        file=uploaded_file,
    )

    return {
        'id': doc.id,
        'name': doc.name,
        'file_url': doc.file.url,
        'status': doc.status,
    }


# ═══════════════════════════════════════════════════════════════
# PHASE 4: PROGRESSION ENGINE
# ═══════════════════════════════════════════════════════════════

class ProgressionResultSchema(Schema):
    id: int
    student_id: int
    student_name: str = ''
    matric_number: str = ''
    session: str
    from_level: int
    to_level: int
    decision: str
    reason: str
    gpa: Optional[float] = None
    cgpa: Optional[float] = None
    carryover_units: int = 0
    total_units: int = 0
    is_reviewed: bool = False
    processed_at: Optional[str] = None

    @staticmethod
    def resolve_processed_at(obj):
        return obj.processed_at.isoformat() if obj.processed_at else None

    @staticmethod
    def resolve_student_name(obj):
        return obj.student.full_name

    @staticmethod
    def resolve_matric_number(obj):
        p = getattr(obj.student, 'student_profile', None)
        return p.matric_number if p else ''


@auth_router.post("/admin/progression/evaluate", response=List[ProgressionResultSchema])
def evaluate_progression(request, session: str, student_ids: Optional[List[int]] = None):
    """Evaluate progression for all students (or specific ones) at session end."""
    if request.user.role not in ('admin', 'staff'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from portals.services import ProgressionService
    records = ProgressionService.evaluate_session(session, processed_by=request.user, student_ids=student_ids)
    return records


@auth_router.get("/admin/progression/results", response=List[ProgressionResultSchema])
def list_progression_results(request, session: str):
    """List progression records for a session."""
    if request.user.role not in ('admin', 'staff'):
        return []
    from portals.models import ProgressionRecord
    qs = ProgressionRecord.objects.filter(session=session).select_related('student', 'student__student_profile')
    return qs


@auth_router.get("/student/progression")
def student_progression(request):
    """Get the current student's latest progression record."""
    if request.user.role != 'student':
        return None
    from portals.models import ProgressionRecord
    rec = ProgressionRecord.objects.filter(student=request.user).order_by('-session').first()
    if not rec:
        return None
    p = getattr(request.user, 'student_profile', None)
    return {
        'id': rec.id,
        'session': rec.session,
        'from_level': rec.from_level,
        'to_level': rec.to_level,
        'decision': rec.decision,
        'reason': rec.reason,
        'gpa': float(rec.gpa) if rec.gpa else None,
        'cgpa': float(rec.cgpa) if rec.cgpa else None,
        'carryover_units': rec.carryover_units,
        'total_units': rec.total_units,
        'is_reviewed': rec.is_reviewed,
        'matric_number': p.matric_number if p else '',
    }


# ═══════════════════════════════════════════════════════════════
# PHASE 4: ANALYTICS DASHBOARD
# ═══════════════════════════════════════════════════════════════

@auth_router.get("/admin/analytics/overview")
def analytics_overview(request, session: str):
    """High-level academic analytics for VC/Registrar/Dean dashboards."""
    if request.user.role not in ('admin', 'staff', 'faculty'):
        return {}
    from portals.models import StudentResult, StudentCourse, ProgressionRecord
    from django.db.models import Count, Avg, Sum

    total_students = StudentResult.objects.filter(session=session).values('student').distinct().count()
    published_results = StudentResult.objects.filter(session=session, is_published=True)

    status_dist = list(published_results.values('academic_status').annotate(count=Count('id')).order_by('academic_status'))
    avg_gpa = published_results.aggregate(avg=Avg('gpa'))['avg'] or 0
    avg_cgpa = published_results.aggregate(avg=Avg('cgpa'))['avg'] or 0

    progression_counts = list(ProgressionRecord.objects.filter(session=session).values('decision').annotate(count=Count('id')))

    return {
        'total_students': total_students,
        'total_results': published_results.count(),
        'average_gpa': float(f'{avg_gpa:.2f}'),
        'average_cgpa': float(f'{avg_cgpa:.2f}'),
        'status_distribution': list(status_dist),
        'progression_distribution': list(progression_counts),
    }


@auth_router.get("/admin/analytics/program-performance")
def program_performance(request, session: str):
    """Per-program GPA/CGPA breakdown."""
    from portals.models import StudentResult
    from django.db.models import Avg, Count

    data = (StudentResult.objects.filter(session=session, is_published=True)
            .values('student__program__title', 'student__program__degree')
            .annotate(
                student_count=Count('student', distinct=True),
                avg_gpa=Avg('gpa'),
                avg_cgpa=Avg('cgpa'),
            ).order_by('-avg_gpa'))

    return [
        {
            'program': d['student__program__title'] or 'Unassigned',
            'degree': d['student__program__degree'] or '',
            'student_count': d['student_count'],
            'avg_gpa': float(f'{d["avg_gpa"]:.2f}') if d['avg_gpa'] else 0,
            'avg_cgpa': float(f'{d["avg_cgpa"]:.2f}') if d['avg_cgpa'] else 0,
        }
        for d in data
    ]


@auth_router.get("/admin/analytics/grade-distribution")
def grade_distribution(request, session: str, semester: str):
    """Grade distribution across all courses in a session/semester."""
    from portals.models import StudentCourse
    from django.db.models import Count

    data = (StudentCourse.objects.filter(session=session, semester=semester, is_published=True)
            .values('course__code', 'course__title', 'grade')
            .annotate(count=Count('id'))
            .order_by('course__code', 'grade'))

    return list(data)


# ═══════════════════════════════════════════════════════════════
# PHASE 4: ATTENDANCE SYSTEM (QR CODE)
# ═══════════════════════════════════════════════════════════════

class CreateAttendanceSessionSchema(Schema):
    course_id: int
    schedule_id: Optional[int] = None
    session_date: str
    start_time: str
    end_time: str


@auth_router.post("/lecturer/attendance/create-session")
def create_attendance_session(request, data: CreateAttendanceSessionSchema):
    """Create a QR-coded attendance session for a course."""
    if request.user.role not in ('faculty', 'staff', 'admin'):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    import secrets
    from portals.models import AttendanceSession
    from datetime import datetime

    session = AttendanceSession.objects.create(
        course_id=data.course_id,
        schedule_id=data.schedule_id,
        session_date=datetime.strptime(data.session_date, '%Y-%m-%d').date(),
        start_time=datetime.strptime(data.start_time, '%H:%M').time(),
        end_time=datetime.strptime(data.end_time, '%H:%M').time(),
        qr_code_token=secrets.token_urlsafe(32),
        created_by=request.user,
    )
    return {
        'id': session.id,
        'qr_code_token': session.qr_code_token,
        'qr_url': f'/api/auth/attendance/scan/{session.qr_code_token}',
        'message': 'Attendance session created',
    }


@auth_router.post("/attendance/scan/{token}")
def scan_attendance(request, token: str):
    """Student scans QR token to mark attendance."""
    if request.user.role != 'student':
        return {'error': 'Unauthorized'}
    from portals.models import AttendanceSession, AttendanceRecord

    try:
        session = AttendanceSession.objects.get(qr_code_token=token, is_active=True)
    except AttendanceSession.DoesNotExist:
        return {'error': 'Invalid or expired QR code'}

    AttendanceRecord.objects.get_or_create(
        session=session, student=request.user,
        defaults={'ip_address': request.META.get('REMOTE_ADDR')},
    )
    return {'message': f'Attendance marked for {session.course.code}', 'course': session.course.code}


@auth_router.get("/student/attendance")
def student_attendance(request, session: str = '', semester: str = ''):
    """Get the student's attendance stats per course."""
    if request.user.role != 'student':
        return []
    from portals.models import AttendanceSession, AttendanceRecord
    from django.db.models import Count, Q
    from django.utils import timezone

    if not session or not semester:
        now = timezone.now()
        session = session or (f"{now.year - 1}/{now.year}" if now.month < 9 else f"{now.year}/{now.year + 1}")
        semester = semester or ('first' if now.month < 9 else 'second')
    semester = semester.capitalize()

    course_attendance = (AttendanceSession.objects.filter(
        course__enrolled_students__student=request.user,
        course__enrolled_students__session=session,
        course__enrolled_students__semester=semester,
    ).values('course_id', 'course__code', 'course__title')
      .annotate(
          total_sessions=Count('id', distinct=True),
          attended=Count('id', filter=Q(records__student=request.user), distinct=True),
      ))

    return [
        {
            'course_id': c['course_id'],
            'course_code': c['course__code'],
            'course_title': c['course__title'],
            'total_sessions': c['total_sessions'],
            'attended': c['attended'],
            'percentage': round(c['attended'] / c['total_sessions'] * 100, 1) if c['total_sessions'] > 0 else 0,
        }
        for c in course_attendance
    ]


@auth_router.get("/lecturer/attendance/course/{course_id}")
def lecturer_course_attendance(request, course_id: int, session: str, semester: str):
    """Lecturer views attendance summary for a course."""
    if request.user.role not in ('faculty', 'staff', 'admin'):
        return []
    from portals.models import AttendanceSession, AttendanceRecord, StudentCourse
    from django.db.models import Count, Q
    from django.contrib.auth import get_user_model

    User = get_user_model()
    students = StudentCourse.objects.filter(
        course_id=course_id, session=session, semester=semester,
    ).select_related('student', 'student__student_profile')

    sessions = AttendanceSession.objects.filter(course_id=course_id).order_by('session_date')

    result = []
    for sc in students:
        p = getattr(sc.student, 'student_profile', None)
        attended = AttendanceRecord.objects.filter(
            session__course_id=course_id, student=sc.student,
        ).count()
        result.append({
            'student_id': sc.student.id,
            'student_name': sc.student.full_name,
            'matric_number': p.matric_number if p else '',
            'total_sessions': sessions.count(),
            'attended': attended,
            'percentage': round(attended / sessions.count() * 100, 1) if sessions.count() > 0 else 0,
        })

    return result


# ═══════════════════════════════════════════════════════════════
# PHASE 4: TRANSCRIPT GENERATION
# ═══════════════════════════════════════════════════════════════

from django.http import HttpResponse
from io import BytesIO
from datetime import date


def _logo_data_uri():
    import base64, os
    path = os.path.join(os.path.dirname(__file__), 'portals', 'static', 'portals', 'bmu_logo.png')
    if os.path.isfile(path):
        with open(path, 'rb') as f:
            data = f.read()
        return f'data:image/png;base64,{base64.b64encode(data).decode()}'
    return ''


@auth_router.get("/student/transcript")
def generate_transcript(request, format: str = 'pdf'):
    """Generate official transcript PDF for the authenticated student."""
    if request.user.role != 'student':
        from django.http import JsonResponse
        return JsonResponse({'error': 'Only students can request transcripts'}, status=403)

    from portals.models import StudentResult, StudentCourse
    from portals.services import GpaService

    student = request.user
    results = StudentResult.objects.filter(student=student, is_published=True).order_by('session', 'semester')
    if not results.exists():
        return HttpResponse('No published results found', status=404)

    p = getattr(student, 'student_profile', None)
    student_info = {
        'full_name': student.full_name,
        'matric_number': p.matric_number if p else '',
        'program': getattr(student, 'program', None),
        'entry_year': results.first().session.split('/')[0] if results.first() else '',
    }

    semesters = []
    total_cumulative_units = 0
    for r in results:
        courses = StudentCourse.objects.filter(
            student=student, session=r.session, semester=r.semester, is_published=True,
        ).select_related('course').order_by('course__code')
        semesters.append({
            'session': r.session,
            'semester': r.semester,
            'level': r.level,
            'gpa': float(r.gpa),
            'cgpa': float(r.cgpa),
            'courses': courses,
            'total_units': r.total_units,
        })
        total_cumulative_units += r.total_units

    logo_uri = _logo_data_uri()
    cgpa = float(GpaService.compute_cgpa(student))

    from django.template.loader import render_to_string
    from xhtml2pdf import pisa

    ctx = {
        'student': student_info,
        'semesters': semesters,
        'cgpa': cgpa,
        'total_units': total_cumulative_units,
        'generated_date': date.today(),
        'logo_data_uri': logo_uri,
    }

    html = render_to_string('portals/transcript.html', ctx)
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode('UTF-8')), result)
    if pdf.err:
        return HttpResponse('Error generating PDF', status=500)

    filename = f"transcript_{student.full_name.replace(' ', '_')}.pdf"
    response = HttpResponse(result.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


# ═══════════════════════════════════════════════════════════════

# ------------------------------------------------------------
# Student transcript requests (official processing workflow)
# ------------------------------------------------------------

class TranscriptRequestIn(Schema):
    purpose: str
    delivery_method: str = 'pickup'
    destination_email: Optional[str] = None
    destination_address: Optional[str] = None
    copies: int = 1
    notes: Optional[str] = None
    payment_reference: Optional[str] = None


def _serialize_transcript_request(req) -> dict:
    return {
        'id': req.id,
        'purpose': req.purpose,
        'delivery_method': req.delivery_method,
        'destination_email': req.destination_email or '',
        'destination_address': req.destination_address or '',
        'copies': req.copies,
        'notes': req.notes or '',
        'status': req.status,
        'admin_notes': req.admin_notes or '',
        'payment_status': getattr(req, 'payment_status', 'unpaid') or 'unpaid',
        'payment_reference': getattr(req, 'payment_reference', '') or '',
        'amount': float(req.amount) if getattr(req, 'amount', None) is not None else None,
        'attachment_url': req.attachment.url if getattr(req, 'attachment', None) and req.attachment else '',
        'requested_at': req.requested_at.isoformat() if req.requested_at else '',
        'updated_at': req.updated_at.isoformat() if req.updated_at else '',
    }


@auth_router.get('/student/transcript/requests')
def student_transcript_requests(request):
    if request.user.role != 'student':
        return []
    from portals.models import TranscriptRequest
    qs = TranscriptRequest.objects.filter(student=request.user).order_by('-requested_at')
    return [_serialize_transcript_request(r) for r in qs]


@auth_router.post('/student/transcript/requests')
def create_transcript_request(request, data: TranscriptRequestIn):
    if request.user.role != 'student':
        return {'error': 'Only students can request transcripts'}
    from portals.models import TranscriptRequest

    delivery = (data.delivery_method or 'pickup').strip().lower()
    if delivery not in {'pickup', 'email', 'courier'}:
        return {'error': 'Invalid delivery method'}
    purpose = (data.purpose or '').strip()
    if not purpose:
        return {'error': 'Purpose is required'}
    copies = max(1, min(int(data.copies or 1), 10))
    destination_email = (data.destination_email or '').strip()
    destination_address = (data.destination_address or '').strip()
    if delivery == 'email' and not destination_email:
        return {'error': 'Destination email is required for email delivery'}
    if delivery == 'courier' and not destination_address:
        return {'error': 'Destination address is required for courier delivery'}

    req = TranscriptRequest.objects.create(
        student=request.user,
        purpose=purpose,
        delivery_method=delivery,
        destination_email=destination_email,
        destination_address=destination_address,
        copies=copies,
        notes=(data.notes or '').strip(),
        payment_reference=(data.payment_reference or '').strip(),
        payment_status='pending' if (data.payment_reference or '').strip() else 'unpaid',
        status='pending',
    )
    return {'message': 'Transcript request submitted', 'request': _serialize_transcript_request(req)}


@auth_router.post('/student/transcript/requests/{request_id}/attachment')
def upload_transcript_request_attachment(request, request_id: int, file: UploadedFile = File(...)):
    if request.user.role != 'student':
        return {'error': 'Only students can upload transcript attachments'}
    from portals.models import TranscriptRequest
    req = TranscriptRequest.objects.filter(id=request_id, student=request.user).first()
    if not req:
        return {'error': 'Transcript request not found'}
    if req.status not in ('pending', 'processing'):
        return {'error': 'Cannot upload attachment for this request status'}
    allowed = {'.pdf', '.jpg', '.jpeg', '.png'}
    ext = os.path.splitext(getattr(file, 'name', '') or '')[1].lower()
    if ext not in allowed:
        return {'error': 'Only PDF/JPG/PNG files are allowed'}
    if getattr(file, 'size', 0) > 5 * 1024 * 1024:
        return {'error': 'File too large (max 5MB)'}
    req.attachment = file
    req.save(update_fields=['attachment', 'updated_at'])
    return {'message': 'Attachment uploaded', 'request': _serialize_transcript_request(req)}


class TranscriptPaymentInitIn(Schema):
    gateway: str = 'paystack'
    redirect_url: Optional[str] = None


@auth_router.post('/student/transcript/requests/{request_id}/initialize-payment')
@ratelimit('transcript_pay_init', limit=10, window=60)
def initialize_transcript_payment(request, request_id: int, data: TranscriptPaymentInitIn):
    """Initialize transcript processing payment (Paystack/Remita)."""
    if request.user.role != 'student':
        return {'error': 'Only students can pay for transcript requests'}
    from portals.models import TranscriptRequest
    from portals.services import RemitaService
    from decimal import Decimal
    import secrets, requests as http_requests
    req = TranscriptRequest.objects.filter(id=request_id, student=request.user).first()
    if not req:
        return {'error': 'Transcript request not found'}
    if req.payment_status in ('paid', 'waived'):
        return {'error': 'Transcript request is already paid/waived'}
    amount = Decimal(str(req.amount)) if req.amount is not None else Decimal('10000.00') * max(1, int(req.copies or 1))
    req.amount = amount
    order_id = f"BMU-TR-{req.id}-{secrets.token_hex(4).upper()}"
    req.payment_reference = order_id
    req.payment_status = 'pending'
    if (data.gateway or 'paystack').lower() == 'remita':
        result = RemitaService.initialize_payment(request.user.full_name or request.user.email, request.user.email, amount, order_id)
        req.save(update_fields=['amount','payment_reference','payment_status','updated_at'])
        return {'payment_id': req.id, 'order_id': order_id, 'gateway': 'remita', 'rrr': result.get('rrr',''), 'amount': float(amount), 'request': _serialize_transcript_request(req)}
    paystack_secret = getattr(settings, 'PAYSTACK_SECRET_KEY', '')
    if settings.PAYSTACK_TEST_MODE or (settings.DEBUG and not paystack_secret):
        req.save(update_fields=['amount','payment_reference','payment_status','updated_at'])
        return {'payment_id': req.id, 'order_id': order_id, 'gateway': 'paystack', 'authorization_url': '', 'access_code': 'demo_access_code', 'reference': order_id, 'amount': float(amount), 'request': _serialize_transcript_request(req)}
    if not paystack_secret:
        return {'error': 'Paystack is not configured'}
    headers = {'Authorization': f'Bearer {paystack_secret}', 'Content-Type': 'application/json'}
    payload = {'email': request.user.email, 'amount': int(amount * 100), 'reference': order_id, 'callback_url': data.redirect_url or f"{settings.FRONTEND_URL.rstrip('/')}/portals/student/transcript?tr_reference={order_id}"}
    resp = http_requests.post('https://api.paystack.co/transaction/initialize', json=payload, headers=headers, timeout=30)
    body = resp.json()
    if not body.get('status'):
        return {'error': body.get('message') or 'Failed to initialize Paystack payment'}
    req.save(update_fields=['amount','payment_reference','payment_status','updated_at'])
    return {'payment_id': req.id, 'order_id': order_id, 'gateway': 'paystack', 'authorization_url': body.get('data', {}).get('authorization_url', ''), 'access_code': body.get('data', {}).get('access_code', ''), 'amount': float(amount), 'request': _serialize_transcript_request(req)}


class TranscriptPaymentVerifyIn(Schema):
    reference: str
    gateway: str = 'paystack'


@auth_router.post('/student/transcript/requests/{request_id}/verify-payment')
@ratelimit('transcript_pay_verify', limit=20, window=60)
def verify_transcript_payment(request, request_id: int, data: TranscriptPaymentVerifyIn):
    if request.user.role != 'student':
        return {'error': 'Only students can verify transcript payments'}
    from portals.models import TranscriptRequest
    from portals.services import RemitaService
    import requests as http_requests
    req = TranscriptRequest.objects.filter(id=request_id, student=request.user).first()
    if not req:
        return {'error': 'Transcript request not found'}
    if req.payment_status in ('paid', 'waived'):
        return {'status': 'paid', 'request': _serialize_transcript_request(req), 'message': 'Already verified'}
    if req.payment_reference and data.reference != req.payment_reference:
        return {'error': 'Payment reference mismatch'}
    if (data.gateway or 'paystack').lower() == 'remita':
        result = RemitaService.verify_payment(data.reference)
        if result.get('status') == 'success':
            req.payment_status = 'paid'
            req.payment_reference = data.reference
            req.save(update_fields=['payment_status','payment_reference','updated_at'])
        return {'status': req.payment_status, 'request': _serialize_transcript_request(req), 'gateway_data': result}
    paystack_secret = getattr(settings, 'PAYSTACK_SECRET_KEY', '')
    if settings.PAYSTACK_TEST_MODE or (settings.DEBUG and not paystack_secret):
        req.payment_status = 'paid'
        req.payment_reference = data.reference
        req.save(update_fields=['payment_status','payment_reference','updated_at'])
        return {'status': 'paid', 'request': _serialize_transcript_request(req), 'message': 'Payment verified (demo mode)'}
    if not paystack_secret:
        return {'error': 'Paystack is not configured'}
    resp = http_requests.get(f'https://api.paystack.co/transaction/verify/{data.reference}', headers={'Authorization': f'Bearer {paystack_secret}'}, timeout=30)
    body = resp.json()
    gw = body.get('data', {})
    expected_kobo = int(float(req.amount or 0) * 100)
    if body.get('status') and gw.get('status') == 'success' and int(gw.get('amount') or 0) == expected_kobo:
        req.payment_status = 'paid'
        req.payment_reference = data.reference
        req.save(update_fields=['payment_status','payment_reference','updated_at'])
        return {'status': 'paid', 'request': _serialize_transcript_request(req)}
    return {'status': req.payment_status, 'error': 'Payment not verified', 'gateway_data': gw}

@auth_router.put('/student/transcript/requests/{request_id}/cancel')
def cancel_transcript_request(request, request_id: int):
    if request.user.role != 'student':
        return {'error': 'Only students can cancel transcript requests'}
    from portals.models import TranscriptRequest
    req = TranscriptRequest.objects.filter(id=request_id, student=request.user).first()
    if not req:
        return {'error': 'Transcript request not found'}
    if req.status not in ('pending',):
        return {'error': 'Only pending requests can be cancelled'}
    req.status = 'cancelled'
    req.save(update_fields=['status', 'updated_at'])
    return {'message': 'Transcript request cancelled', 'request': _serialize_transcript_request(req)}



class TranscriptRequestStatusUpdate(Schema):
    status: str
    admin_notes: Optional[str] = None
    payment_status: Optional[str] = None


@auth_router.get('/admin/transcript-requests')
def admin_transcript_requests(request, status: str = ''):
    if request.user.role not in ('admin', 'staff'):
        return []
    from portals.models import TranscriptRequest
    qs = TranscriptRequest.objects.select_related('student').all().order_by('-requested_at')
    if status:
        qs = qs.filter(status=status)
    rows = []
    for r in qs:
        item = _serialize_transcript_request(r)
        item['student_name'] = getattr(r.student, 'full_name', '') or getattr(r.student, 'email', '')
        item['student_email'] = getattr(r.student, 'email', '')
        item['student_matric'] = getattr(getattr(r.student, 'student_profile', None), 'matric_number', '')
        rows.append(item)
    return rows


@auth_router.put('/admin/transcript-requests/{request_id}/status')
def admin_update_transcript_request_status(request, request_id: int, data: TranscriptRequestStatusUpdate):
    if request.user.role not in ('admin', 'staff'):
        return {'error': 'Access denied'}
    from portals.models import TranscriptRequest
    req = TranscriptRequest.objects.filter(id=request_id).first()
    if not req:
        return {'error': 'Transcript request not found'}
    new_status = (data.status or '').strip().lower()
    if new_status not in {'pending', 'processing', 'ready', 'delivered', 'rejected', 'cancelled'}:
        return {'error': 'Invalid status'}
    req.status = new_status
    if data.admin_notes is not None:
        req.admin_notes = (data.admin_notes or '').strip()
    if data.payment_status:
        ps = data.payment_status.strip().lower()
        if ps not in {'unpaid','pending','paid','waived'}:
            return {'error': 'Invalid payment status'}
        req.payment_status = ps
    req.processed_by = request.user
    fields = ['status', 'admin_notes', 'processed_by', 'updated_at']
    if data.payment_status:
        fields.append('payment_status')
    req.save(update_fields=fields)
    return {'message': 'Transcript request updated', 'request': _serialize_transcript_request(req)}

# PHASE 4: GRADUATION LIST & NYSC BATCH
# ═══════════════════════════════════════════════════════════════

MIN_GRADUATION_CGPA = Decimal('1.00')



def _student_graduation_snapshot(student, session: str):
    from portals.models import StudentResult, StudentCourse, GraduationApplication
    from decimal import Decimal
    results = StudentResult.objects.filter(student=student, is_published=True)
    cgpa = results.aggregate(total=Sum('gpa'))['total'] or 0
    cgpa_count = results.count()
    cgpa_avg = Decimal(str(cgpa)) / Decimal(str(cgpa_count)) if cgpa_count > 0 else Decimal('0')
    carryover_count = StudentCourse.objects.filter(student=student, is_published=True, grade__in=['F','E']).count()
    total_published = StudentCourse.objects.filter(student=student, is_published=True).count()
    is_eligible = cgpa_avg >= MIN_GRADUATION_CGPA and carryover_count == 0 and total_published > 0
    app = GraduationApplication.objects.filter(student=student, session=session).order_by('-requested_at').first()
    return {
        'session': session, 'cgpa': float(cgpa_avg), 'carryovers': carryover_count,
        'total_courses': total_published, 'is_eligible': is_eligible,
        'application': ({'id': app.id, 'status': app.status, 'session': app.session, 'student_note': app.student_note or '', 'admin_notes': app.admin_notes or '', 'requested_at': app.requested_at.isoformat() if app.requested_at else ''} if app else None),
    }


@auth_router.get('/student/graduation')
def student_graduation_status(request, session: str = ''):
    if request.user.role != 'student':
        return {'error': 'Only students can access this endpoint'}
    session = session or _current_session()
    return _student_graduation_snapshot(request.user, session)


class GraduationApplyIn(Schema):
    session: Optional[str] = None
    student_note: Optional[str] = None


@auth_router.post('/student/graduation/apply')
def student_graduation_apply(request, data: GraduationApplyIn):
    if request.user.role != 'student':
        return {'error': 'Only students can apply for graduation'}
    from portals.models import GraduationApplication
    session = (data.session or _current_session()).strip()
    snap = _student_graduation_snapshot(request.user, session)
    existing = GraduationApplication.objects.filter(student=request.user, session=session).exclude(status='cancelled').first()
    if existing:
        return {'error': 'A graduation application already exists for this session', 'application': snap['application']}
    app = GraduationApplication.objects.create(student=request.user, session=session, status='pending', cgpa=snap['cgpa'], total_carryovers=snap['carryovers'], is_eligible=snap['is_eligible'], student_note=(data.student_note or '').strip())
    return {'message': 'Graduation application submitted', 'id': app.id}


@auth_router.get('/admin/graduation-applications')
def admin_graduation_applications(request, status: str = '', session: str = ''):
    if request.user.role not in ('admin', 'staff'):
        return []
    from portals.models import GraduationApplication
    qs = GraduationApplication.objects.select_related('student').all().order_by('-requested_at')
    if status: qs = qs.filter(status=status)
    if session: qs = qs.filter(session=session)
    return [{'id': r.id, 'student_name': getattr(r.student,'full_name','') or getattr(r.student,'email',''), 'student_email': getattr(r.student,'email',''), 'student_matric': getattr(getattr(r.student,'student_profile',None),'matric_number',''), 'session': r.session, 'status': r.status, 'cgpa': float(r.cgpa) if r.cgpa is not None else None, 'carryovers': r.total_carryovers, 'is_eligible': r.is_eligible, 'student_note': r.student_note or '', 'admin_notes': r.admin_notes or '', 'requested_at': r.requested_at.isoformat() if r.requested_at else ''} for r in qs[:200]]


class GraduationStatusUpdate(Schema):
    status: str
    admin_notes: Optional[str] = None


@auth_router.put('/admin/graduation-applications/{app_id}/status')
def admin_update_graduation_application(request, app_id: int, data: GraduationStatusUpdate):
    if request.user.role not in ('admin', 'staff'):
        return {'error': 'Access denied'}
    from portals.models import GraduationApplication
    obj = GraduationApplication.objects.filter(id=app_id).first()
    if not obj: return {'error': 'Graduation application not found'}
    new_status = (data.status or '').strip().lower()
    if new_status not in ('pending','approved','rejected','cancelled'):
        return {'error': 'Invalid status'}
    obj.status = new_status
    if data.admin_notes is not None: obj.admin_notes = (data.admin_notes or '').strip()
    obj.reviewed_by = request.user
    obj.save(update_fields=['status','admin_notes','reviewed_by','updated_at'])
    return {'message': 'Graduation application updated'}

@auth_router.get("/admin/graduation/eligibility")
def graduation_eligibility(request, session: str):
    """Generate graduation eligibility list for a session (final year)."""
    if request.user.role not in ('admin', 'staff'):
        return []
    from portals.models import StudentResult, StudentCourse, ProgressionRecord
    from django.contrib.auth import get_user_model
    from decimal import Decimal
    from django.db.models import Q

    User = get_user_model()
    students = User.objects.filter(role='student')

    result = []
    for student in students:
        results = StudentResult.objects.filter(student=student, is_published=True)
        if not results.exists():
            continue

        cgpa = results.aggregate(total=Sum('gpa'))['total'] or 0
        cgpa_count = results.count()
        cgpa_avg = Decimal(str(cgpa)) / Decimal(str(cgpa_count)) if cgpa_count > 0 else Decimal('0')

        carryover_count = StudentCourse.objects.filter(
            student=student, is_published=True,
            grade__in=['F', 'E'],
        ).count()

        total_published = StudentCourse.objects.filter(
            student=student, is_published=True,
        ).count()

        p = getattr(student, 'student_profile', None)
        prog = getattr(student, 'program', None)

        is_eligible = (
            cgpa_avg >= MIN_GRADUATION_CGPA
            and carryover_count == 0
            and total_published > 0
        )

        result.append({
            'student_id': student.id,
            'student_name': student.full_name,
            'matric_number': p.matric_number if p else '',
            'program': prog.title if prog else '',
            'degree': prog.degree if prog else '',
            'cgpa': float(f'{cgpa_avg:.2f}'),
            'total_courses': total_published,
            'carryover_count': carryover_count,
            'is_eligible': is_eligible,
        })

    result.sort(key=lambda x: (-x['is_eligible'], -x['cgpa'], x['student_name']))
    return result


@auth_router.get("/admin/graduation/eligible", response=List[dict])
def graduation_eligible_list(request, session: str):
    """Return only eligible graduates."""
    data = graduation_eligibility(request, session)
    return [d for d in data if d['is_eligible']]


@auth_router.get("/admin/nysc/batch")
def nysc_batch(request, session: str):
    """Generate NYSC batch upload (CSV-style data) for eligible graduates."""
    from decimal import Decimal

    eligible = graduation_eligibility(request, session)
    eligible = [d for d in eligible if d['is_eligible']]

    batch = []
    for i, s in enumerate(eligible, 1):
        batch.append({
            's_no': i,
            'surname': s['student_name'].split()[-1] if s['student_name'] else '',
            'first_name': ' '.join(s['student_name'].split()[:-1]) if s['student_name'] else '',
            'middle_name': '',
            'matric_number': s['matric_number'],
            'programme': s['degree'],
            'cgpa': s['cgpa'],
            'class_of_degree': _classify_degree(s['cgpa']),
            'graduation_session': session,
        })

    return batch


def _classify_degree(cgpa: float) -> str:
    if cgpa >= 4.50:
        return 'First Class'
    elif cgpa >= 3.50:
        return 'Second Class Upper'
    elif cgpa >= 2.40:
        return 'Second Class Lower'
    elif cgpa >= 1.50:
        return 'Third Class'
    else:
        return 'Pass'


# ============================================================================
# ACADEMIC MANAGEMENT (Courses, Programs, Curriculum) — admin/HOD/dean
# ============================================================================

def _academic_scope(user):
    """Return set of department IDs the user may manage, or None for unrestricted.

    admin/staff → None (all). hod → their department(s). dean → departments
    under their faculty unit(s).
    """
    if user.role in ('admin', 'staff'):
        return None
    dept_ids = set()
    if user.role == 'hod':
        dept_ids.update(
            Department.objects.filter(hod=user).values_list('id', flat=True)
        )
        if getattr(user, 'department_id', None):
            dept_ids.add(user.department_id)
    elif user.role == 'dean':
        fac_ids = FacultyUnit.objects.filter(dean=user).values_list('id', flat=True)
        dept_ids.update(
            Department.objects.filter(faculty_id__in=fac_ids).values_list('id', flat=True)
        )
    return dept_ids


def _can_manage(user) -> bool:
    return user.role in ('admin', 'staff', 'hod', 'dean')


def _in_scope(dept_ids, dept_id) -> bool:
    return dept_ids is None or dept_id in dept_ids


class CourseInput(Schema):
    code: str
    title: str
    description: str = ''
    credit_units: int = 3
    lecture_hours: int = 0
    lab_hours: int = 0
    tutorial_hours: int = 0
    capacity: int = 0
    course_type: str = 'core'
    is_gst: bool = False
    level: int = 100
    semester: str = 'first'
    department_id: int
    pass_mark: Optional[float] = None
    program_ids: List[int] = []
    prerequisite_ids: List[int] = []


class CourseUpdateInput(Schema):
    title: Optional[str] = None
    description: Optional[str] = None
    credit_units: Optional[int] = None
    lecture_hours: Optional[int] = None
    lab_hours: Optional[int] = None
    tutorial_hours: Optional[int] = None
    capacity: Optional[int] = None
    course_type: Optional[str] = None
    is_gst: Optional[bool] = None
    level: Optional[int] = None
    semester: Optional[str] = None
    department_id: Optional[int] = None
    pass_mark: Optional[float] = None
    program_ids: Optional[List[int]] = None
    prerequisite_ids: Optional[List[int]] = None
    is_active: Optional[bool] = None


class ProgramUpdateInput(Schema):
    curriculum_framework: Optional[str] = None
    min_credit_units: Optional[int] = None
    max_credit_units: Optional[int] = None
    is_active: Optional[bool] = None


class CurriculumYearInput(Schema):
    year_label: str
    year_number: int
    description: str = ''


class CurriculumYearUpdateInput(Schema):
    year_label: Optional[str] = None
    year_number: Optional[int] = None
    description: Optional[str] = None


class CurriculumCourseInput(Schema):
    name: str
    course_id: Optional[int] = None
    display_order: int = 0
    is_core: bool = True


class CurriculumCourseUpdateInput(Schema):
    name: Optional[str] = None
    course_id: Optional[int] = None
    display_order: Optional[int] = None
    is_core: Optional[bool] = None


def _course_dict(c):
    return {
        'id': c.id, 'code': c.code, 'title': c.title, 'description': c.description,
        'credit_units': c.credit_units, 'lecture_hours': c.lecture_hours,
        'lab_hours': c.lab_hours, 'tutorial_hours': c.tutorial_hours,
        'capacity': c.capacity, 'enrolled_count': c.enrolled_count,
        'course_type': c.course_type, 'is_gst': c.is_gst, 'level': c.level,
        'semester': c.semester, 'is_active': c.is_active,
        'pass_mark': float(c.pass_mark) if c.pass_mark is not None else None,
        'department_id': c.department_id,
        'department_name': c.department.name if c.department else '',
        'program_ids': list(c.programs.values_list('id', flat=True)),
        'prerequisite_ids': list(c.prerequisites.values_list('id', flat=True)),
    }


def _program_dict(p):
    return {
        'id': p.id, 'title': p.title, 'slug': p.slug, 'degree': p.degree,
        'level': p.level, 'category': p.category,
        'curriculum_framework': p.curriculum_framework,
        'min_credit_units': p.min_credit_units,
        'max_credit_units': p.max_credit_units,
        'department_id': p.department_id,
        'department_name': p.department.name if p.department else '',
        'is_active': p.is_active,
    }


@auth_router.get("/admin/courses", response=List[dict])
def admin_list_courses(request, department_id: int = 0, level: int = 0,
                       is_gst: Optional[bool] = None, search: str = '',
                       include_inactive: bool = False):
    """List courses for academic management (admin/hod/dean scoped)."""
    if not _can_manage(request.user):
        return []
    scope = _academic_scope(request.user)
    qs = Course.objects.select_related('department').prefetch_related('programs', 'prerequisites')
    if not include_inactive:
        qs = qs.filter(is_active=True)
    if scope is not None:
        qs = qs.filter(department_id__in=scope)
    if department_id:
        qs = qs.filter(department_id=department_id)
    if level:
        qs = qs.filter(level=level)
    if is_gst is not None:
        qs = qs.filter(is_gst=is_gst)
    if search:
        qs = qs.filter(Q(code__icontains=search) | Q(title__icontains=search))
    return [_course_dict(c) for c in qs.order_by('code')]


@auth_router.post("/admin/courses")
def admin_create_course(request, data: CourseInput):
    """Create a course (admin/hod/dean scoped to department)."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, data.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    if Course.objects.filter(code=data.code).exists():
        return {'error': f"Course code {data.code} already exists"}
    if data.pass_mark is not None and not (0 <= data.pass_mark <= 100):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Pass mark must be between 0 and 100'}, status=400)
    dept = get_object_or_404(Department, id=data.department_id)
    c = Course.objects.create(
        code=data.code, title=data.title, description=data.description,
        credit_units=data.credit_units, lecture_hours=data.lecture_hours,
        lab_hours=data.lab_hours, tutorial_hours=data.tutorial_hours,
        capacity=data.capacity, course_type=data.course_type, is_gst=data.is_gst,
        level=data.level, semester=data.semester, department=dept,
        pass_mark=data.pass_mark,
    )
    if data.program_ids:
        c.programs.set(Program.objects.filter(id__in=data.program_ids))
    if data.prerequisite_ids:
        c.prerequisites.set(Course.objects.filter(id__in=data.prerequisite_ids))
    return _course_dict(c)


@auth_router.put("/admin/courses/{course_id}")
def admin_update_course(request, course_id: int, data: CourseUpdateInput):
    """Update a course."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    c = get_object_or_404(Course, id=course_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, c.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    if data.department_id is not None and not _in_scope(scope, data.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)

    for field in ('title', 'description', 'credit_units', 'lecture_hours',
                  'lab_hours', 'tutorial_hours', 'capacity', 'course_type',
                  'is_gst', 'level', 'semester', 'is_active'):
        val = getattr(data, field)
        if val is not None:
            setattr(c, field, val)
    if data.department_id is not None:
        c.department = get_object_or_404(Department, id=data.department_id)
    # pass_mark: explicit null clears the override (falls back to dept default)
    fields_set = getattr(data, 'model_fields_set', None) or getattr(data, '__fields_set__', set())
    if 'pass_mark' in fields_set:
        if data.pass_mark is not None and not (0 <= data.pass_mark <= 100):
            from django.http import JsonResponse
            return JsonResponse({'error': 'Pass mark must be between 0 and 100'}, status=400)
        c.pass_mark = data.pass_mark
    c.save()
    if data.program_ids is not None:
        c.programs.set(Program.objects.filter(id__in=data.program_ids))
    if data.prerequisite_ids is not None:
        c.prerequisites.set(Course.objects.filter(id__in=data.prerequisite_ids))
    return _course_dict(c)


@auth_router.delete("/admin/courses/{course_id}")
def admin_delete_course(request, course_id: int):
    """Deactivate a course (soft delete)."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    c = get_object_or_404(Course, id=course_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, c.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    c.is_active = False
    c.save(update_fields=['is_active'])
    return {'message': f'{c.code} deactivated'}


@auth_router.get("/admin/programs", response=List[dict])
def admin_list_programs(request, include_inactive: bool = False):
    """List programs for academic management."""
    if not _can_manage(request.user):
        return []
    scope = _academic_scope(request.user)
    qs = Program.objects.select_related('department')
    if not include_inactive:
        qs = qs.filter(is_active=True)
    if scope is not None:
        qs = qs.filter(department_id__in=scope)
    return [_program_dict(p) for p in qs.order_by('title')]


@auth_router.put("/admin/programs/{program_id}")
def admin_update_program(request, program_id: int, data: ProgramUpdateInput):
    """Update program curriculum framework and credit load limits."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    p = get_object_or_404(Program, id=program_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, p.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    if data.curriculum_framework is not None:
        if data.curriculum_framework not in ('bmas', 'ccmas'):
            return {'error': 'curriculum_framework must be bmas or ccmas'}
        p.curriculum_framework = data.curriculum_framework
    if data.min_credit_units is not None:
        p.min_credit_units = data.min_credit_units
    if data.max_credit_units is not None:
        p.max_credit_units = data.max_credit_units
    if data.is_active is not None:
        p.is_active = data.is_active
    p.save()
    return _program_dict(p)


@auth_router.get("/admin/programs/{program_id}/curriculum", response=List[dict])
def admin_get_curriculum(request, program_id: int):
    """Get a program's curriculum structure (years + courses)."""
    if not _can_manage(request.user):
        return []
    p = get_object_or_404(Program, id=program_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, p.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    years = ProgramCurriculumYear.objects.filter(program=p).prefetch_related(
        'courses__course'
    ).order_by('year_number')
    return [{
        'id': y.id,
        'year_label': y.year_label,
        'year_number': y.year_number,
        'description': y.description,
        'courses': [{
            'id': cc.id,
            'name': cc.name,
            'course_id': cc.course_id,
            'course_code': cc.course.code if cc.course else '',
            'course_title': cc.course.title if cc.course else '',
            'credit_units': cc.course.credit_units if cc.course else 0,
            'display_order': cc.display_order,
            'is_core': cc.is_core,
        } for cc in y.courses.all()],
    } for y in years]


@auth_router.post("/admin/programs/{program_id}/curriculum/years")
def admin_create_curriculum_year(request, program_id: int, data: CurriculumYearInput):
    """Add a curriculum year to a program."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    p = get_object_or_404(Program, id=program_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, p.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    y = ProgramCurriculumYear.objects.create(
        program=p, year_label=data.year_label,
        year_number=data.year_number, description=data.description,
    )
    return {'id': y.id, 'year_label': y.year_label, 'year_number': y.year_number}


@auth_router.put("/admin/curriculum-years/{year_id}")
def admin_update_curriculum_year(request, year_id: int, data: CurriculumYearUpdateInput):
    """Update a curriculum year."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    y = get_object_or_404(ProgramCurriculumYear, id=year_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, y.program.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    for field in ('year_label', 'year_number', 'description'):
        val = getattr(data, field)
        if val is not None:
            setattr(y, field, val)
    y.save()
    return {'id': y.id, 'year_label': y.year_label, 'year_number': y.year_number}


@auth_router.delete("/admin/curriculum-years/{year_id}")
def admin_delete_curriculum_year(request, year_id: int):
    """Delete a curriculum year (cascades to its courses)."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    y = get_object_or_404(ProgramCurriculumYear, id=year_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, y.program.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    y.delete()
    return {'message': 'Curriculum year deleted'}


@auth_router.post("/admin/curriculum-years/{year_id}/courses")
def admin_add_curriculum_course(request, year_id: int, data: CurriculumCourseInput):
    """Add a course to a curriculum year."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    y = get_object_or_404(ProgramCurriculumYear, id=year_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, y.program.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    course = None
    if data.course_id:
        course = get_object_or_404(Course, id=data.course_id)
    cc = ProgramCurriculumCourse.objects.create(
        curriculum_year=y, course=course, name=data.name,
        display_order=data.display_order, is_core=data.is_core,
    )
    return {
        'id': cc.id, 'name': cc.name, 'course_id': cc.course_id,
        'display_order': cc.display_order, 'is_core': cc.is_core,
    }


@auth_router.put("/admin/curriculum-courses/{cc_id}")
def admin_update_curriculum_course(request, cc_id: int, data: CurriculumCourseUpdateInput):
    """Update a curriculum course entry (e.g., toggle is_core)."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    cc = get_object_or_404(ProgramCurriculumCourse, id=cc_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, cc.curriculum_year.program.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    if data.name is not None:
        cc.name = data.name
    if data.course_id is not None:
        cc.course = get_object_or_404(Course, id=data.course_id)
    if data.display_order is not None:
        cc.display_order = data.display_order
    if data.is_core is not None:
        cc.is_core = data.is_core
    cc.save()
    return {
        'id': cc.id, 'name': cc.name, 'course_id': cc.course_id,
        'display_order': cc.display_order, 'is_core': cc.is_core,
    }


@auth_router.delete("/admin/curriculum-courses/{cc_id}")
def admin_delete_curriculum_course(request, cc_id: int):
    """Remove a course from a curriculum year."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    cc = get_object_or_404(ProgramCurriculumCourse, id=cc_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, cc.curriculum_year.program.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    cc.delete()
    return {'message': 'Curriculum course removed'}


@auth_router.get("/admin/curriculum-check/{program_id}", response=dict)
def admin_curriculum_check(request, program_id: int):
    """Check a program's curriculum against its NUC framework (70/30 split)."""
    if not _can_manage(request.user):
        return {}
    p = get_object_or_404(Program, id=program_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, p.department_id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    from portals.services import check_curriculum_split
    return check_curriculum_split(p)


# ── Departments (pass mark management) ────────────────────────

class DepartmentPassMarkInput(Schema):
    pass_mark: float
    transfer_min_cgpa: Optional[float] = None


def _department_dict(d):
    return {
        'id': d.id,
        'name': d.name,
        'slug': d.slug,
        'code': d.code,
        'faculty_id': d.faculty_id,
        'faculty_name': d.faculty.name if d.faculty else '',
        'college_id': d.college_id,
        'hod_id': d.hod_id,
        'hod_name': d.hod.full_name if d.hod else (d.hod_display_name or ''),
        'pass_mark': float(d.pass_mark),
        'transfer_min_cgpa': float(d.transfer_min_cgpa) if d.transfer_min_cgpa else None,
        'student_count': d.student_count,
        'staff_count': d.staff_count,
    }


@auth_router.get("/admin/departments", response=List[dict])
def admin_list_departments(request):
    """List departments visible to the user (scoped for hod/dean)."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from academics.models import Department
    scope = _academic_scope(request.user)
    qs = Department.objects.select_related('faculty', 'college', 'hod').order_by('name')
    if scope is not None:
        qs = qs.filter(id__in=scope)
    return [_department_dict(d) for d in qs]


@auth_router.put("/admin/departments/{department_id}")
def admin_update_department(request, department_id: int, data: DepartmentPassMarkInput):
    """Update a department's pass mark and transfer CGPA (admin/hod/dean scoped)."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    from academics.models import Department
    d = get_object_or_404(Department, id=department_id)
    scope = _academic_scope(request.user)
    if not _in_scope(scope, d.id):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Outside your department scope'}, status=403)
    if not (0 <= data.pass_mark <= 100):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Pass mark must be between 0 and 100'}, status=400)
    d.pass_mark = data.pass_mark
    if data.transfer_min_cgpa is not None:
        if not (0 <= data.transfer_min_cgpa <= 5.0):
            from django.http import JsonResponse
            return JsonResponse({'error': 'Transfer min CGPA must be between 0 and 5.0'}, status=400)
        d.transfer_min_cgpa = data.transfer_min_cgpa
    d.save(update_fields=['pass_mark', 'transfer_min_cgpa'])
    return _department_dict(d)


# ── Department Transfers ──────────────────────────────────────

class TransferInitiateInput(Schema):
    student_id: Optional[int] = None  # required for staff/hod/admin; ignored for students (self)
    to_department_id: int
    to_program_id: int
    reason: str = ''
    level_entered: int = 200
    effective_session: str = ''
    effective_semester: str = ''


class TransferDecisionInput(Schema):
    approve: bool
    reason: str = ''


class TransferMappingInput(Schema):
    source_course_id: int
    target_curriculum_course_id: int
    credit_units_awarded: int = 0


class TransferReviewInput(Schema):
    mappings: List[TransferMappingInput] = []
    notes: str = ''


def _transfer_dict(t, detail=False):
    d = {
        'id': t.id,
        'student_id': t.student_id,
        'student_name': t.student.full_name,
        'student_matric': getattr(getattr(t.student, 'student_profile', None), 'matric_number', '') or '',
        'from_department_id': t.from_department_id,
        'from_department': t.from_department.name,
        'to_department_id': t.to_department_id,
        'to_department': t.to_department.name,
        'from_program_id': t.from_program_id,
        'from_program': t.from_program.title,
        'to_program_id': t.to_program_id,
        'to_program': t.to_program.title,
        'reason': t.reason,
        'level_entered': t.level_entered,
        'effective_session': t.effective_session,
        'effective_semester': t.effective_semester,
        'status': t.status,
        'status_display': t.get_status_display(),
        'rejection_reason': t.rejection_reason,
        'notes': t.notes,
        'created_at': t.created_at.isoformat() if t.created_at else None,
        'initiated_by_name': t.initiated_by.full_name if t.initiated_by else '',
        'source_hod_at': t.source_hod_at.isoformat() if t.source_hod_at else None,
        'source_dean_at': t.source_dean_at.isoformat() if t.source_dean_at else None,
        'target_hod_at': t.target_hod_at.isoformat() if t.target_hod_at else None,
        'target_dean_at': t.target_dean_at.isoformat() if t.target_dean_at else None,
    }
    if detail:
        d['mappings'] = [{
            'id': m.id,
            'source_course_id': m.source_course_id,
            'source_course_code': m.source_course.code,
            'source_course_title': m.source_course.title,
            'target_curriculum_course_id': m.target_curriculum_course_id,
            'target_name': m.target_curriculum_course.name,
            'target_course_code': m.target_curriculum_course.course.code if m.target_curriculum_course.course else '',
            'credit_units_awarded': m.credit_units_awarded,
        } for m in t.mappings.select_related('source_course', 'target_curriculum_course__course')]
        d['credit_awards'] = [{
            'id': ca.id,
            'source_course_code': ca.source_course.code,
            'target_name': ca.target_curriculum_course.name,
            'credit_units': ca.credit_units,
            'grade': ca.grade,
        } for ca in t.credit_awards.select_related('source_course', 'target_curriculum_course')]
    return d


def _transfer_for_user(request, transfer_id):
    """Fetch a transfer the user is allowed to see, or None."""
    from academics.models import DepartmentTransfer
    t = get_object_or_404(DepartmentTransfer.objects.select_related(
        'student', 'student__student_profile', 'from_department', 'to_department',
        'from_program', 'to_program',
    ), id=transfer_id)
    u = request.user
    if u.role in ('admin', 'staff'):
        return t
    if u.role == 'student' and t.student_id == u.id:
        return t
    scope = _academic_scope(u)
    if scope is not None and (t.from_department_id in scope or t.to_department_id in scope):
        return t
    return None


@auth_router.get("/admin/students", response=List[dict])
def admin_list_students(request, department_id: int = 0, search: str = ''):
    """List students (scoped for hod/dean) — for pickers like transfer initiation."""
    if not _can_manage(request.user):
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    qs = User.objects.filter(role='student').select_related('student_profile', 'department', 'program', 'program__department')
    scope = _academic_scope(request.user)
    if scope is not None:
        qs = qs.filter(Q(department_id__in=scope) | Q(program__department_id__in=scope))
    if department_id:
        qs = qs.filter(department_id=department_id)
    if search:
        qs = qs.filter(
            Q(first_name__icontains=search) | Q(last_name__icontains=search) |
            Q(email__icontains=search) |
            Q(student_profile__matric_number__icontains=search)
        )
    from portals.services import TransferService as _TS
    return [{
        'id': s.id,
        'name': s.full_name,
        'email': s.email,
        'matric_number': getattr(getattr(s, 'student_profile', None), 'matric_number', '') or '',
        'department_id': (_TS.student_department(s).id if _TS.student_department(s) else None),
        'department': (_TS.student_department(s).name if _TS.student_department(s) else ''),
        'program_id': s.program_id,
        'program': s.program.title if s.program else '',
        'level': getattr(getattr(s, 'student_profile', None), 'current_level', 100),
    } for s in qs.order_by('first_name', 'last_name')[:200]]


@auth_router.post("/transfers")
def transfer_initiate(request, data: TransferInitiateInput):
    """Student initiates their own transfer; staff/hod/admin may initiate for a student."""
    u = request.user
    from academics.models import DepartmentTransfer
    from portals.services import TransferService, TransferError
    if u.role == 'student':
        student = u
    elif u.role in ('admin', 'staff', 'hod'):
        if not data.student_id:
            from django.http import JsonResponse
            return JsonResponse({'error': 'student_id is required'}, status=400)
        student = get_object_or_404(User, id=data.student_id, role='student')
        # HOD may only initiate for students in their own department(s)
        if u.role == 'hod':
            scope = _academic_scope(u)
            sdept = TransferService.student_department(student)
            if scope is not None and (sdept is None or sdept.id not in scope):
                from django.http import JsonResponse
                return JsonResponse({'error': 'Student is outside your department scope'}, status=403)
    else:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    to_dept = get_object_or_404(Department, id=data.to_department_id)
    to_prog = get_object_or_404(Program, id=data.to_program_id)
    try:
        t = TransferService.initiate(
            student=student, to_department=to_dept, to_program=to_prog,
            reason=data.reason, level_entered=data.level_entered,
            effective_session=data.effective_session,
            effective_semester=data.effective_semester, user=u,
        )
    except TransferError as e:
        from django.http import JsonResponse
        return JsonResponse({'error': str(e)}, status=400)
    return _transfer_dict(t)


@auth_router.get("/transfers", response=List[dict])
def transfer_list(request, status: str = ''):
    """List transfers visible to the user (scoped)."""
    from academics.models import DepartmentTransfer
    u = request.user
    qs = DepartmentTransfer.objects.select_related(
        'student', 'from_department', 'to_department', 'from_program', 'to_program',
    ).order_by('-created_at')
    if u.role == 'student':
        qs = qs.filter(student=u)
    elif u.role in ('hod', 'dean'):
        scope = _academic_scope(u)
        if scope is not None:
            qs = qs.filter(Q(from_department_id__in=scope) | Q(to_department_id__in=scope))
    if status:
        qs = qs.filter(status=status)
    return [_transfer_dict(t) for t in qs[:200]]


@auth_router.get("/transfers/suggestions", response=dict)
def transfer_suggestions(request):
    """CGPA-based suggested departments/programs the student could transfer into."""
    u = request.user
    if u.role != 'student':
        from django.http import JsonResponse
        return JsonResponse({'error': 'Only students can view transfer suggestions'}, status=403)
    from portals.services import TransferService
    result = TransferService.suggest_programs(u)
    # Add transfer window status
    window_open, window_reason = TransferService._check_transfer_window(u)
    result['transfer_window_open'] = window_open
    result['transfer_window_reason'] = window_reason
    return result


@auth_router.get("/transfers/window-status", response=dict)
def transfer_window_status(request):
    """Check if the transfer window is currently open for the student."""
    u = request.user
    if u.role != 'student':
        from django.http import JsonResponse
        return JsonResponse({'error': 'Only students can check transfer window'}, status=403)
    from portals.services import TransferService
    window_open, window_reason = TransferService._check_transfer_window(u)
    return {
        'transfer_window_open': window_open,
        'transfer_window_reason': window_reason,
    }


@auth_router.get("/transfers/{transfer_id}", response=dict)
def transfer_detail(request, transfer_id: int):
    t = _transfer_for_user(request, transfer_id)
    if t is None:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Not found or outside your scope'}, status=404)
    return _transfer_dict(t, detail=True)


@auth_router.get("/transfers/{transfer_id}/student-courses", response=List[dict])
def transfer_student_courses(request, transfer_id: int):
    """Passed courses in the source department — for the equivalence mapping UI."""
    t = _transfer_for_user(request, transfer_id)
    if t is None:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Not found or outside your scope'}, status=404)
    from portals.services import TransferService
    courses = TransferService._student_passed_courses(t.student, t.from_department)
    return [{
        'student_course_id': sc.id,
        'course_id': sc.course_id,
        'course_code': sc.course.code,
        'course_title': sc.course.title,
        'credit_units': sc.course.credit_units,
        'grade': sc.grade,
        'total_score': float(sc.total_score) if sc.total_score else None,
        'session': sc.session,
        'semester': sc.semester,
    } for sc in courses]


@auth_router.get("/transfers/{transfer_id}/target-curriculum", response=List[dict])
def transfer_target_curriculum(request, transfer_id: int):
    """Curriculum requirements of the target program — mapping targets."""
    t = _transfer_for_user(request, transfer_id)
    if t is None:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Not found or outside your scope'}, status=404)
    from portals.services import TransferService
    ccs = TransferService.target_curriculum_courses(t.to_program)
    return [{
        'id': cc.id,
        'name': cc.name,
        'year_label': cc.curriculum_year.year_label,
        'year_number': cc.curriculum_year.year_number,
        'display_order': cc.display_order,
        'is_core': cc.is_core,
        'course_id': cc.course_id,
        'course_code': cc.course.code if cc.course else '',
        'credit_units': cc.course.credit_units if cc.course else 0,
    } for cc in ccs]


@auth_router.post("/transfers/{transfer_id}/source-hod-decision")
def transfer_source_hod_decision(request, transfer_id: int, data: TransferDecisionInput):
    """HOD of the source department approves or rejects the student's request."""
    from academics.models import DepartmentTransfer
    from portals.services import TransferService, TransferError
    t = get_object_or_404(DepartmentTransfer, id=transfer_id)
    u = request.user
    is_hod = TransferService.hod_for_department(t.from_department) == u or u.role in ('admin', 'staff')
    if not is_hod:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Only the source department HOD can decide'}, status=403)
    try:
        TransferService.source_hod_decision(t, u, data.approve, data.reason)
    except TransferError as e:
        from django.http import JsonResponse
        return JsonResponse({'error': str(e)}, status=400)
    return _transfer_dict(t)


@auth_router.post("/transfers/{transfer_id}/source-dean-decision")
def transfer_source_dean_decision(request, transfer_id: int, data: TransferDecisionInput):
    """Dean of the source department approves or rejects."""
    from academics.models import DepartmentTransfer
    from portals.services import TransferService, TransferError
    t = get_object_or_404(DepartmentTransfer, id=transfer_id)
    u = request.user
    is_dean = TransferService.dean_for_department(t.from_department) == u or u.role in ('admin', 'staff')
    if not is_dean:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Only the source department dean can decide'}, status=403)
    try:
        TransferService.source_dean_decision(t, u, data.approve, data.reason)
    except TransferError as e:
        from django.http import JsonResponse
        return JsonResponse({'error': str(e)}, status=400)
    return _transfer_dict(t)


@auth_router.post("/transfers/{transfer_id}/target-review")
def transfer_target_review(request, transfer_id: int, data: TransferReviewInput):
    """HOD of the target department reviews and sets equivalences."""
    from academics.models import DepartmentTransfer
    from portals.services import TransferService, TransferError
    t = get_object_or_404(DepartmentTransfer, id=transfer_id)
    u = request.user
    is_hod = TransferService.hod_for_department(t.to_department) == u or u.role in ('admin', 'staff')
    if not is_hod:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Only the target department HOD can review'}, status=403)
    try:
        TransferService.target_hod_review(
            t, u,
            mappings=[m.dict() for m in data.mappings],
            notes=data.notes,
        )
    except TransferError as e:
        from django.http import JsonResponse
        return JsonResponse({'error': str(e)}, status=400)
    return _transfer_dict(t)


@auth_router.post("/transfers/{transfer_id}/target-dean-decision")
def transfer_target_dean_decision(request, transfer_id: int, data: TransferDecisionInput):
    """Dean of the target department gives final approval."""
    from academics.models import DepartmentTransfer
    from portals.services import TransferService, TransferError
    t = get_object_or_404(DepartmentTransfer, id=transfer_id)
    u = request.user
    is_dean = TransferService.dean_for_department(t.to_department) == u or u.role in ('admin', 'staff')
    if not is_dean:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Only the target department dean can decide'}, status=403)
    try:
        TransferService.target_dean_decision(t, u, data.approve, data.reason)
    except TransferError as e:
        from django.http import JsonResponse
        return JsonResponse({'error': str(e)}, status=400)
    return _transfer_dict(t)


# Add auth router to api
api.add_router("/auth", auth_router)

# Add chat admin router
from chat.api import chat_router
api.add_router("/chat", chat_router)

# Add app routers
from academics.ninja_api import router as academics_router
from accounts.ninja_api import router as accounts_router

api.add_router("/academics", academics_router)
api.add_router("/auth", accounts_router)
