import axiosInstance from '../lib/axios';
import axios from 'axios';

// Backwards compatibility export
export const apiClient = axiosInstance;

import type {
  Program,
  Faculty,
  College,
  SDGData,
  SDGRichData,
  NewsItem,
  ResearchCenter,
  PageContentSection,
  LeadershipProfile,
  HeroSlideData,
  TestimonialData,
  PublicDocumentData,
  UniversityRankingData,
  NonAcademicStaffData,
  PeopleStatsData,
  CTAStatsData,
  KeyMetricData,
  PartnerData,
  InternationalPartnerData,
  PublicationData,
  GrantData,
  GrantApplicationData,
  GrantApplicationSubmitData,
  EventData,
  EventRegistrationData,
  EventRegistrationInput,
  PaymentInitializeInput,
  PaymentInitializeResponse,
  PaymentVerifyResponse,
  FundingOrganizationData,
  FundedProjectData,
  InnovationProgramData,
  UniversityProjectData,
  SearchResponseData,
  SearchResultItemData,
  ExchangeProgramData,
  StudentSupportServiceData,
  CampusFeatureData,
  CampusStatData,
  CampusTestimonialData,
  CampusContactInfoData,
  CampusImageData,
  CampusVideoData,
  ContactInfoData,
  JobPostingData,
  CPDCourseData,
  ImpactProgramData,
  LibraryServiceData,
  LibraryStatData,
  LibraryHourData,
  LibraryGuidelineData,
  DeadlineData,
  AboutPageData,
  HistoryPageData,
  VisionMissionPageData,
  GovernancePageData,
  AnnouncementData,
  FundingStatsData,
  AcademicEventData,
  AdmissionRequirementData,
  ImportantDateData,
  BookData,
  DigitalResourceData,
  ApplicationData,
  GalleryImageData,
  CampusGalleryImageData,
} from './mockData';
import {
  mockEvents,
  mockGalleryImages,
  mockCampusFeatures,
  mockCampusStats,
  mockCampusTestimonials,
  mockCampusContactInfo,
   mockCampusImages,
  mockCampusGalleryImages,
  mockCampusVideo,
  mockContactInfo,
  
  mockPartners,
} from './mockData';
import {
  mockPrograms,
  mockProgramDetails,
  mockFaculty,
  mockColleges,
  mockSDGMetrics,
  mockSDGs,
  mockNews,
  mockResearchCenters,
  mockPageContent,
  mockLeadership,
  mockHeroSlides,
  mockTestimonials,
  mockPublicDocuments,
  mockUniversityRankings,
  mockNonAcademicStaff,
  mockKeyMetrics,
  mockInternationalPartners,
  mockPublications,
  mockResearchGrants,
  mockPeopleStats,
  mockCTAStats,
  mockFundingOrganizations,
  mockFundedProjects,
  mockFundingStats,
  mockAcademicEvents,
  mockAdmissionRequirements,
  mockImportantDates,
  mockBooks,
  mockDigitalResources,
  mockExchangePrograms,
  mockSupportServices,
  mockJobPostings,
  mockCPDCourses,
  mockImpactPrograms,
  mockInnovationPrograms,
  mockUniversityProjects,
  mockLibraryServices,
  mockLibraryStats,
  mockLibraryHours,
  mockLibraryGuidelines,
  mockDeadlines,
} from './mockData';

export interface FacultyUnitData {
  id: number;
  name: string;
  slug: string;
  code: string;
  description: string;
  college_id: number | null;
  college_name: string | null;
  college_slug: string | null;
  leadership_name: string;
  department_count: number;
  staff_count: number;
  student_count: number;
  is_standalone: boolean;
}

export const ALLOW_API_MOCKS =
  import.meta.env.DEV || import.meta.env.VITE_ALLOW_API_MOCKS === 'true';

function mockOrThrow<T>(endpoint: string, mock: T | (() => T), caught?: unknown): T {
  if (ALLOW_API_MOCKS) {
    return typeof mock === 'function' ? (mock as () => T)() : mock;
  }
  if (caught instanceof Error) {
    console.error(`API request failed (${endpoint}); mocks disabled in production.`, caught);
    throw caught;
  }
  throw new Error(`API request to ${endpoint} returned no data and mocks are disabled in production.`);
}

export async function fetchWithFallback<T>(
  endpoint: string,
  mockData: T | (() => T),
  params?: Record<string, unknown>,
  extractItems?: boolean
): Promise<T> {
  try {
    const response = await apiClient.get(endpoint, { params });
    let data = response.data;

    if (extractItems && data && Array.isArray(data.items)) {
      data = data.items;
    }

    return data as T;
  } catch (error) {
    if (!ALLOW_API_MOCKS) {
      console.error(`API request failed (${endpoint}); mocks disabled.`, error);
      throw error;
    }
    // Development only — fall through to mock data.
  }

  if (typeof mockData === 'function') {
    return (mockData as () => T)();
  }
  return mockData as T;
}

interface FetchProgramsParams {
  level?: 'undergraduate' | 'masters' | 'phd' | 'certificate';
  studentType?: 'local' | 'international';
}

export const fetchPrograms = async (params: FetchProgramsParams = {}): Promise<Program[] | Record<string, Program[]>> => {
  const { level } = params;

  const mock = () => {
    if (level && (mockPrograms as Record<string, Program[]>)[level]) {
      return (mockPrograms as Record<string, Program[]>)[level];
    }
    return [
      ...mockPrograms.undergraduate,
      ...mockPrograms.masters,
      ...mockPrograms.phd,
      ...mockPrograms.certificate
    ];
  };

  return fetchWithFallback('/public/programs', mock, params as unknown as Record<string, unknown>, true);
};

export const fetchProgramBySlug = async (slug: string): Promise<Program | undefined> => {
  const mock = () => {
    if (mockProgramDetails[slug]) return mockProgramDetails[slug];
    const all = [
      ...mockPrograms.undergraduate,
      ...mockPrograms.masters,
      ...mockPrograms.phd,
      ...mockPrograms.certificate
    ];
    return all.find(p => p.slug === slug);
  };
  return fetchWithFallback(`/public/programs/${slug}`, mock);
};

export interface ApplyProgramApi {
  id: number;
  title: string;
  degree?: string;
  level: string;
  level_display?: string;
  duration: string;
  college_name?: string;
  application_fee_local: number;
  application_fee_intl: number;
}

export const fetchApplyPrograms = async (): Promise<ApplyProgramApi[]> => {
  try {
    const response = await apiClient.get('/public/apply/programs');
    return (response.data as ApplyProgramApi[]) || [];
  } catch {
    return [];
  }
};

export interface PaymentFeesApi {
  service_fee_local: number;
  service_fee_intl: number;
  gateway_fee_rate: number;
}

export const fetchPaymentFees = async (): Promise<PaymentFeesApi> => {
  try {
    const response = await apiClient.get('/public/payment-fees');
    const data = response.data as Partial<PaymentFeesApi> | undefined;
    return {
      service_fee_local: Number(data?.service_fee_local) || 0,
      service_fee_intl: Number(data?.service_fee_intl) || 0,
      gateway_fee_rate: Number(data?.gateway_fee_rate) || 0,
    };
  } catch {
    return { service_fee_local: 0, service_fee_intl: 0, gateway_fee_rate: 0 };
  }
};

interface FetchFacultyParams {
  college?: string;
  department?: string;
  search?: string;
}

function mapFacultyFromApi(raw: Record<string, unknown>): Faculty {
  return {
    id: raw.id as number,
    title: (raw.title as string) || '',
    firstName: (raw.first_name as string) || '',
    lastName: (raw.last_name as string) || '',
    fullName: (raw.full_name as string) || `${raw.first_name} ${raw.last_name}`,
    email: (raw.email as string) || '',
    department: (raw.department_name as string) || (raw.department as string) || '',
    college: (raw.college_name as string) || (raw.college as string) || '',
    position: (raw.position as string) || '',
    positionDisplay: (raw.get_position_display as string) || (raw.position_display as string) || '',
    researchInterests: (raw.research_interests as string) || '',
    bio: (raw.bio as string) || '',
    orcidId: (raw.orcid_id as string) || undefined,
    googleScholarUrl: (raw.google_scholar_url as string) || undefined,
    researchgateUrl: (raw.researchgate_url as string) || undefined,
    citations: (raw.citations as number) || 0,
    hIndex: (raw.h_index as number) || 0,
    i10Index: (raw.i10_index as number) || 0,
    profileImage: (raw.profile_image as string) || '',
    publications: (raw.publications as Faculty['publications']) || [],
    customLinks: (raw.custom_links as Faculty['customLinks']) || [],
  };
}

export const fetchFaculty = async (params: FetchFacultyParams = {}): Promise<Faculty[]> => {
  const mock = () => {
    let faculty = [...mockFaculty];
    if (params.college) faculty = faculty.filter(f => f.college === params.college);
    if (params.department) faculty = faculty.filter(f => f.department === params.department);
    if (params.search) {
      const q = params.search.toLowerCase();
      faculty = faculty.filter(f =>
        f.firstName.toLowerCase().includes(q) ||
        f.lastName.toLowerCase().includes(q) ||
        f.department.toLowerCase().includes(q)
      );
    }
    return faculty;
  };
  try {
    const response = await apiClient.get('/public/faculty', { params: params as unknown as Record<string, unknown> });
    let data = response.data;
    if (data && Array.isArray(data.items)) data = data.items;
    if (Array.isArray(data)) return data.map(mapFacultyFromApi);
  } catch (error) {
    return mockOrThrow('/public/faculty', mock, error);
  }
  return mockOrThrow('/public/faculty', mock);
};

export const fetchFacultyById = async (id: string | number): Promise<Faculty | undefined> => {
  const mock = () => mockFaculty.find(f => f.id === parseInt(id as string));
  try {
    const response = await apiClient.get(`/public/faculty/${id}`);
    if (response.data) return mapFacultyFromApi(response.data);
  } catch (error) {
    return mockOrThrow(`/public/faculty/${id}`, mock, error);
  }
  return mockOrThrow(`/public/faculty/${id}`, mock);
};

const normalizeCollege = (raw: Record<string, unknown>): College => {
  const pick = <T,>(...keys: string[]): T | undefined => {
    for (const key of keys) {
      const value = raw[key];
      if (value !== undefined && value !== null) return value as T;
    }
    return undefined;
  };
  return {
    ...(raw as unknown as College),
    id: Number(pick<number>('id') ?? 0),
    name: pick<string>('name') ?? '',
    slug: pick<string>('slug') ?? '',
    description: pick<string>('description') ?? '',
    establishedYear: pick<number>('establishedYear', 'established_year') ?? 0,
    facultyCount: pick<number>('facultyCount', 'faculty_count'),
    studentCount: pick<number>('studentCount', 'student_count'),
    facultyMembersCount: pick<number>('facultyMembersCount', 'faculty_members_count'),
    departmentCount: pick<number>('departmentCount', 'department_count'),
    programCount: pick<number>('programCount', 'program_count'),
    primaryColor: pick<string>('primaryColor', 'primary_color'),
    secondaryColor: pick<string>('secondaryColor', 'secondary_color'),
    iconName: pick<string>('iconName', 'icon_name'),
    previewImage: pick<string>('previewImage', 'preview_image'),
    deanName: pick<string>('deanName', 'dean_name', 'leadership_name'),
    directorName: pick<string>('directorName', 'director_name'),
    programs: pick<string[]>('programs') ?? [],
    departments: pick<string[]>('departments') ?? [],
  };
};

export const fetchColleges = async (): Promise<College[]> => {
  const data = await fetchWithFallback<College[]>('/public/colleges', () => [...mockColleges], undefined, true);
  return data.map((college) => normalizeCollege(college as unknown as Record<string, unknown>));
};

export const fetchCollegeBySlug = async (slug: string): Promise<College | undefined> => {
  const mock = () => mockColleges.find(c => c.slug === slug);
  return fetchWithFallback(`/public/colleges/${slug}`, mock);
};

export const fetchFaculties = async (): Promise<FacultyUnitData[]> => {
  return fetchWithFallback('/public/faculties', () => {
    const collegesData = mockColleges;
    const faculties: FacultyUnitData[] = [];
    for (const c of collegesData) {
      for (const f of c.faculties || []) {
        faculties.push({
          id: f.id, name: f.name, slug: f.slug, code: f.code || '',
          description: f.description || '', college_id: c.id, college_name: c.name,
          college_slug: c.slug, leadership_name: f.dean_name || '', department_count: f.department_count || 0,
          staff_count: f.staff_count ?? 0, student_count: f.student_count ?? 0,
          is_standalone: false,
        });
      }
    }
    return faculties;
  });
};

export const fetchPageContent = async (page?: string): Promise<PageContentSection[]> => {
  const mock = () => {
    let items = [...mockPageContent];
    if (page) items = items.filter(s => s.page === page);
    return items;
  };
  const params = page ? { page } as unknown as Record<string, unknown> : undefined;
  return fetchWithFallback('/public/page-content', mock, params);
};

export const fetchAboutPage = async (): Promise<AboutPageData> => {
  return fetchWithFallback('/public/about-page', () => ({
    hero_title: 'About Bayelsa Medical University',
    hero_content: 'Bayelsa Medical University is a beacon of excellence in medical education, research, and compassionate care, committed to developing the next generation of healthcare leaders and innovators.',
    about_main_title: 'About the Bayelsa Medical University',
    about_main_content: 'BMU is a specialised medical university established to raise crops of professionally competent personnel in the multi-disciplinary study of medicine and allied medical sciences that are capable of identifying health needs and challenges of society and proffering solutions to such issues for the well-being of mankind.',
    mission_content: 'BMU advances healthcare through quality education, evidence-based research, and compassionate service. We train competent professionals, foster innovation, and partner with communities to improve health outcomes locally and globally.',
    vision_content: 'To be a leading African medical university recognized globally for excellence in health education, research, innovation, and community impact.',
    meta_description: 'BMU is a specialised medical university established to raise crops of professionally competent personnel in the multi-disciplinary study of medicine and allied medical sciences.',
    stats: [
      { value: '2019', label: 'Established', suffix: '', order: 1 },
      { value: '2,148', label: 'Students', suffix: '', order: 2 },
      { value: '7', label: 'Faculties', suffix: '', order: 3 },
      { value: '25', label: 'Departments', suffix: '', order: 4 },
    ],
    why_choose: [
      { icon_name: 'FlaskConical', title: 'Cutting-Edge Learning, Real-World Impact', description: 'At Bayelsa Medical University, our modern labs, world-class faculty, and hands-on training prepare students to lead in healthcare, science, and research \u2014 right from the heart of the Niger Delta.' },
      { icon_name: 'Heart', title: 'Excellence Rooted in Purpose', description: "We don't just teach medicine \u2014 we nurture purpose. BMU offers a student-centered education that empowers you to serve, innovate, and make a lasting difference in your community and beyond." },
      { icon_name: 'BadgeCheck', title: 'Affordable Quality, Global Standards', description: 'BMU combines affordability with international best practices, giving you access to quality education, clinical exposure, and global career opportunities \u2014 all within a supportive learning environment.' },
      { icon_name: 'Award', title: 'Academic Excellence', description: "At BMU, academic excellence isn't just a goal \u2014 it's our culture. With experienced faculty, rigorous programs, and a commitment to innovation, we equip students to excel locally and compete globally." },
    ],
    core_values: [
      { icon_name: 'HeartHandshake', title: 'Service', description: 'We believe that delivering excellent service to humanity is also serving God.', order: 1 },
      { icon_name: 'Shield', title: 'Integrity', description: 'We are committed to upholding the truth and intellectual honesty in all our endeavors.', order: 2 },
      { icon_name: 'Heart', title: 'Compassion', description: 'We show kindness and care towards our students, staff, and patients.', order: 3 },
      { icon_name: 'Target', title: 'Dedication', description: 'We are dedicated to engaging in innovative medical science practices that will translate into improved quality of life for people.', order: 4 },
      { icon_name: 'ClipboardCheck', title: 'Accountability', description: 'We are accountable for all our everyday decisions and actions to our institution, stakeholders, and society in general.', order: 5 },
      { icon_name: 'Users', title: 'Collaboration', description: "We value teamwork and support for each other in every way possible to achieve the University's purpose.", order: 6 },
      { icon_name: 'Sparkles', title: 'Passion', description: 'We demonstrate uncommon enthusiasm and commitment to our work, students, staff, and patients.', order: 7 },
    ],
  }));
};

export const fetchHistoryPage = async (): Promise<HistoryPageData> => {
  return fetchWithFallback('/public/history-page', () => ({
    hero_content: 'Bayelsa Medical University (BMU) was established to address critical healthcare manpower shortages in the Niger Delta region and Nigeria at large, growing into one of Nigeria\'s fastest-growing medical universities.',
    meta_description: 'Explore the journey of Bayelsa Medical University from its establishment to becoming one of Nigeria\'s fastest-growing medical universities.',
    intro_title: 'About the Bayelsa Medical University',
    intro_content: `Bayelsa Medical University (BMU) was established in 2019 by the Bayelsa State Government under the leadership of His Excellency, Governor Henry Seriake Dickson, as part of a strategic vision to address critical healthcare manpower shortages in the Niger Delta region and Nigeria at large. The institution was conceived to be a world-class, technology-driven medical university that would produce highly skilled doctors, dentists, pharmacists, and allied health professionals to improve healthcare delivery in Nigeria.\n\nBMU is a specialised medical university established to raise crops of professionally competent personnel in the multi-disciplinary study of medicine and allied medical sciences that are capable of identifying health needs and challenges of society and proffering solutions to such issues for the well-being of mankind. It began with two pioneer faculties: Basic Medical Sciences (Anatomy, Physiology, Biochemistry) and Clinical Sciences (MBBS programme), with Prof. Ebitimitula Nicholas Etebu appointed as the pioneer Vice-Chancellor.\n\nToday, BMU is one of Nigeria's fastest-growing medical universities, known for technology-enhanced learning (AI, VR, and simulation-based training), strong clinical exposure (early patient interaction from Year 3), research focus (tropical diseases, public health, and medical innovation), and state government support ensuring sustainable growth.`,
    intro_image_caption: 'BMU Campus Development',
    intro_image: null,
    intro_images: [],
    stats: [
      { value: '2,148', label: 'Students' },
      { value: '7', label: 'Faculties' },
      { value: '25', label: 'Departments' },
    ],
    future_title: 'Looking Ahead',
    future_content: `Plans for postgraduate medical programmes (Residencies, MSc, PhD), the ongoing establishment of a satellite campus at Sampou, Kolokuma/Opokuma Local Government Area, and increased collaborations with global medical institutions.`,
    future_quote: '"Together, we are not just building a university. We are building a legacy of excellence, innovation, and impact." \u2014 Professor Dimie Ogoina, Vice-Chancellor',
    timeline_events: [
      { year: '2018', title: 'Establishment', description: 'BMU was established via the Bayelsa Medical University Law enacted by the Bayelsa State House of Assembly, beginning with two pioneer faculties: Basic Medical Sciences and Clinical Sciences (MBBS programme).', icon_name: 'Building2', order: 1 },
      { year: '2019', title: 'University Founded', description: 'BMU admitted its first students with foundational programs in Medicine and Nursing to address regional healthcare needs, and secured full accreditation from the National Universities Commission (NUC) for its MBBS programme.', icon_name: 'GraduationCap', order: 2 },
      { year: '2021', title: 'Expansion and Growth', description: 'The university expanded to include new faculties such as Pharmaceutical Sciences, Dentistry, Health Sciences, and Sciences, alongside accelerated development of the permanent campus along Imgbi Road.', icon_name: 'Award', order: 3 },
      { year: '2023', title: 'Campus Expansion', description: 'Opened a state-of-the-art teaching hospital and advanced research laboratories, including VR/AR-equipped medical simulation labs, modern lecture halls, and student hostels.', icon_name: 'Building2', order: 4 },
      { year: '2024', title: 'Academic Growth', description: 'Launched the postgraduate school and several new specialty programs, attracting international students and further strengthening research capacity.', icon_name: 'GraduationCap', order: 5 },
      { year: '2025', title: 'Global Recognition', description: 'Forged key partnerships with leading global universities and established a high-fidelity simulation lab, positioning BMU among Nigeria\'s fastest-growing medical universities.', icon_name: 'Globe', order: 6 },
    ],
  }));
};

export const fetchVisionMissionPage = async (): Promise<VisionMissionPageData> => {
  return fetchWithFallback('/public/vision-mission-page', () => ({
    hero_content: 'Bayelsa Medical University advances healthcare through quality education, evidence-based research, and compassionate service, guided by a compelling vision and a transformative mission.',
    mission_content: 'BMU advances healthcare through quality education, evidence-based research, and compassionate service. We train competent professionals, foster innovation, and partner with communities to improve health outcomes locally and globally.',
    vision_content: 'To be a leading African medical university recognized globally for excellence in health education, research, innovation, and community impact.',
    meta_description: 'Discover BMU\'s vision to be a leading African medical university and our mission to advance healthcare through quality education, evidence-based research, and compassionate service.',
    strategic_pillars: [
      { icon_name: 'Award', title: 'Academic Excellence', description: 'Strengthening quality assurance, curriculum innovation, faculty development, and student engagement to deliver teaching and assessment aligned with global best practices.', order: 1 },
      { icon_name: 'Leaf', title: 'Sustainability', description: 'Ensuring long-term financial and environmental sustainability through diversified revenue streams, entrepreneurship, and the integration of green technologies such as solar energy and energy-efficient systems.', order: 2 },
      { icon_name: 'Users', title: 'Partnerships & Engagement', description: 'Building strong collaborations with local, national, and international institutions, and deepening community outreach to directly address the health needs of Bayelsa State, the Niger Delta, and beyond.', order: 3 },
      { icon_name: 'Lightbulb', title: 'Innovation & Technology', description: 'Integrating advanced technologies \u2014 Artificial Intelligence (AI), Virtual Reality (VR), the Internet of Things (IoT), and telemedicine \u2014 into education, research, and administration.', order: 4 },
      { icon_name: 'Microscope', title: 'Research Excellence', description: 'Establishing Centers of Excellence and a Global Research Incubator and Accelerator Hub to nurture high-impact research, attract international scholars, and reward outstanding academic and scientific achievement.', order: 5 },
      { icon_name: 'HeartHandshake', title: 'Empowerment & Welfare', description: 'Creating a supportive and safe environment that prioritizes the welfare, career development, and mentorship of students and staff, fostering a community that is motivated, proud, and committed to excellence.', order: 6 },
    ],
    core_values: [
      { title: 'Service', description: 'We believe that delivering excellent service to humanity is also serving God.', order: 1 },
      { title: 'Integrity', description: 'We are committed to upholding the truth and intellectual honesty in all our endeavors.', order: 2 },
      { title: 'Compassion', description: 'We show kindness and care towards our students, staff, and patients.', order: 3 },
      { title: 'Dedication', description: 'We are dedicated to engaging in innovative medical science practices that will translate into improved quality of life for people.', order: 4 },
      { title: 'Accountability', description: 'We are accountable for all our everyday decisions and actions to our institution, stakeholders, and society in general.', order: 5 },
      { title: 'Collaboration', description: 'We value teamwork and support for each other in every way possible to achieve the University\'s purpose.', order: 6 },
      { title: 'Passion', description: 'We demonstrate uncommon enthusiasm and commitment to our work, students, staff, and patients.', order: 7 },
    ],
  }));
};

export const fetchGovernancePage = async (): Promise<GovernancePageData> => {
  return fetchWithFallback('/public/governance-page', () => ({
    hero_content: 'Transparent, accountable, and effective governance structures that ensure the highest standards of institutional leadership and academic excellence.',
    meta_description: '',
    governing_bodies: [
      { title: 'University Council', role: 'Supreme Governing Body', description: 'The highest decision-making body responsible for the overall policy, governance, and strategic direction of the university.', responsibilities: ['Approve major policies', 'Oversee financial management', 'Appoint key officials', 'Ensure institutional accountability'], icon_name: 'Building2', color: '#1E1E1E', order: 1 },
      { title: 'University Senate', role: 'Academic Authority', description: 'The highest academic body responsible for academic standards, curriculum development, and research oversight.', responsibilities: ['Academic policy formulation', 'Curriculum approval', 'Research standards', 'Student discipline (academic)'], icon_name: 'Users', color: '#A51C30', order: 2 },
      { title: 'Management Board', role: 'Executive Body', description: 'The day-to-day administrative leadership team implementing policies and managing university operations.', responsibilities: ['Operational management', 'Resource allocation', 'Staff administration', 'Implementation of policies'], icon_name: 'Gavel', color: '#1E1E1E', order: 3 },
    ],
    committees: [
      { name: 'Finance & General Purposes Committee', focus: 'Financial oversight and resource management', order: 1 },
      { name: 'Appointments & Promotions Committee', focus: 'Staff appointments and career progression', order: 2 },
      { name: 'Tender Board', focus: 'Procurement and contract approvals', order: 3 },
      { name: 'Academic Planning Committee', focus: 'Strategic academic development', order: 4 },
      { name: 'Research Ethics Committee', focus: 'Research ethics and compliance', order: 5 },
      { name: 'Quality Assurance Committee', focus: 'Quality standards and accreditation', order: 6 },
    ],
    policies: [
      { title: 'Academic Integrity Policy', description: 'Maintaining highest standards in research and teaching', order: 1 },
      { title: 'Anti-Corruption Policy', description: 'Zero tolerance for corruption in all university dealings', order: 2 },
      { title: 'Gender Policy', description: 'Promoting gender equality and inclusion across all levels', order: 3 },
      { title: 'Environmental Sustainability Policy', description: 'Commitment to eco-friendly campus operations', order: 4 },
      { title: 'Student Code of Conduct', description: 'Guidelines for ethical student behavior', order: 5 },
      { title: 'Staff Welfare Policy', description: 'Ensuring staff wellbeing and professional development', order: 6 },
    ],
  }));
};

export const fetchAnnouncements = async (): Promise<AnnouncementData[]> => {
  return fetchWithFallback('/public/announcements', () => []);
};

export const fetchLeadership = async (): Promise<LeadershipProfile[]> => {
  return fetchWithFallback('/public/leadership', () => [...mockLeadership]);
};

export const fetchLeadershipById = async (id: string | number): Promise<LeadershipProfile | undefined> => {
  const mock = () => mockLeadership.find(l => l.id === parseInt(id as string));
  return fetchWithFallback(`/public/leadership/${id}`, mock);
};

export const fetchHeroSlides = async (): Promise<HeroSlideData[]> => {
  return fetchWithFallback('/public/hero-slides', () => [...mockHeroSlides], undefined, true);
};

export const fetchTestimonials = async (): Promise<TestimonialData[]> => {
  return fetchWithFallback('/public/testimonials', () => [...mockTestimonials]);
};

export const fetchPublicDocuments = async (category?: string): Promise<PublicDocumentData[]> => {
  const mock = () => {
    let docs = [...mockPublicDocuments];
    if (category) docs = docs.filter(d => d.category === category);
    return docs;
  };
  const params = category ? { category } as unknown as Record<string, unknown> : undefined;
  return fetchWithFallback('/public/public-documents', mock, params, true);
};

export const fetchFundingOrganizations = async (): Promise<FundingOrganizationData[]> => {
  return fetchWithFallback('/public/funding-organizations', () => [...mockFundingOrganizations], undefined, true);
};

export const fetchFundedProjects = async (params?: { organization?: number; year?: number; status?: string }): Promise<FundedProjectData[]> => {
  const mock = () => {
    let items = [...mockFundedProjects];
    if (params?.organization) items = items.filter(p => p.organization_id === params.organization);
    if (params?.year) items = items.filter(p => p.year === params.year);
    if (params?.status) items = items.filter(p => p.status === params.status);
    return items;
  };
  return fetchWithFallback('/public/funded-projects', mock, params as unknown as Record<string, unknown> | undefined, true);
};

export const fetchFundedProjectById = async (id: number): Promise<FundedProjectData | null> => {
  const mock = () => mockFundedProjects.find(p => p.id === id) || null;
  return fetchWithFallback(`/public/funded-projects/${id}`, mock);
};

export const fetchInnovationPrograms = async (programType?: string): Promise<InnovationProgramData[]> => {
  const mock = () => {
    let items = [...mockInnovationPrograms];
    if (programType) items = items.filter(p => p.program_type === programType);
    return items;
  };
  const params = programType ? { program_type: programType } as unknown as Record<string, unknown> : undefined;
  return fetchWithFallback('/public/innovation-programs', mock, params, true);
};

export const fetchInnovationProgramById = async (id: number): Promise<InnovationProgramData | null> => {
  const mock = () => mockInnovationPrograms.find(p => p.id === id) || null;
  return fetchWithFallback(`/public/innovation-programs/${id}`, mock);
};

export const fetchUniversityProjects = async (params?: { category?: string; status?: string }): Promise<UniversityProjectData[]> => {
  const mock = () => {
    let items = [...mockUniversityProjects];
    if (params?.category) items = items.filter(p => p.category === params.category);
    if (params?.status) items = items.filter(p => p.status === params.status);
    return items;
  };
  return fetchWithFallback('/public/university-projects', mock, params as unknown as Record<string, unknown> | undefined, true);
};

export const fetchUniversityProjectById = async (id: number): Promise<UniversityProjectData | null> => {
  const mock = () => mockUniversityProjects.find(p => p.id === id) || null;
  return fetchWithFallback(`/public/university-projects/${id}`, mock);
};

export const fetchFundingStats = async (): Promise<FundingStatsData> => {
  return fetchWithFallback('/public/funding-stats', () => ({ ...mockFundingStats }));
};

export const fetchAcademicCalendar = async (): Promise<AcademicEventData[]> => {
  return fetchWithFallback('/public/academic-calendar', () => [...mockAcademicEvents], undefined, true);
};

export const fetchAdmissionRequirements = async (category?: string): Promise<AdmissionRequirementData[]> => {
  const url = category ? `/public/admission-requirements?category=${category}` : '/public/admission-requirements';
  return fetchWithFallback(url, () => {
    let items = [...mockAdmissionRequirements];
    if (category) items = items.filter(r => r.category === category);
    return items;
  }, undefined, true);
};

export const fetchImportantDates = async (): Promise<ImportantDateData[]> => {
  return fetchWithFallback('/public/important-dates', () => [...mockImportantDates], undefined, true);
};

export const fetchBooks = async (): Promise<BookData[]> => {
  return fetchWithFallback('/public/library/books', () => [...mockBooks], undefined, true);
};

export const fetchDigitalResources = async (): Promise<DigitalResourceData[]> => {
  return fetchWithFallback('/public/library/digital-resources', () => [...mockDigitalResources], undefined, true);
};

export const fetchLibraryServices = async (): Promise<LibraryServiceData[]> => {
  return fetchWithFallback('/public/library/services', () => [...mockLibraryServices], undefined, true);
};

export const fetchLibraryStats = async (): Promise<LibraryStatData[]> => {
  return fetchWithFallback('/public/library/stats', () => [...mockLibraryStats], undefined, true);
};

export const fetchLibraryHours = async (): Promise<LibraryHourData[]> => {
  return fetchWithFallback('/public/library/hours', () => [...mockLibraryHours], undefined, true);
};

export const fetchLibraryGuidelines = async (): Promise<LibraryGuidelineData[]> => {
  return fetchWithFallback('/public/library/guidelines', () => [...mockLibraryGuidelines], undefined, true);
};

export const fetchDeadlines = async (): Promise<DeadlineData[]> => {
  return fetchWithFallback('/public/deadlines', () => [...mockDeadlines], undefined, true);
};

export const fetchExchangePrograms = async (): Promise<ExchangeProgramData[]> => {
  return fetchWithFallback('/public/exchange-programs', () => [...mockExchangePrograms], undefined, true);
};

export const fetchStudentSupportServices = async (): Promise<StudentSupportServiceData[]> => {
  return fetchWithFallback('/public/student-support-services', () => [...mockSupportServices], undefined, true);
};

export const fetchJobs = async (): Promise<JobPostingData[]> => {
  return fetchWithFallback('/public/jobs', () => [...mockJobPostings], undefined, true);
};

export const fetchCPDCourses = async (): Promise<CPDCourseData[]> => {
  return fetchWithFallback('/public/cpd-courses', () => [...mockCPDCourses], undefined, true);
};

export const fetchImpactPrograms = async (programType?: string): Promise<ImpactProgramData[]> => {
  const mock = () => {
    let items = [...mockImpactPrograms];
    if (programType) items = items.filter(p => p.program_type === programType);
    return items;
  };
  const params = programType ? { program_type: programType } as unknown as Record<string, unknown> : undefined;
  return fetchWithFallback('/public/impact-programs', mock, params, true);
};

export const fetchPublicationById = async (id: string): Promise<PublicationData | null> => {
  const all = await fetchPublications();
  return all.find((p: PublicationData) => String(p.id) === id) || null;
};

export const fetchSearchResults = async (query: string, limit: number = 20): Promise<SearchResponseData> => {
  const mock = (): SearchResponseData => {
    const needle = query.trim().toLowerCase();
    const matches = (...values: (string | null | undefined)[]) =>
      values.some((value) => (value || '').toLowerCase().includes(needle));

    const results: SearchResultItemData[] = [];

    mockNews
      .filter((item) => matches(item.title, item.excerpt, item.category))
      .forEach((item) => results.push({
        id: item.id, title: item.title, type: 'news', slug: item.slug,
        description: item.excerpt, url: `/news/${item.slug}`, image: null, metadata: null,
      }));

    mockPublications
      .filter((item) => matches(item.title, item.journal, item.abstract, ...item.authors))
      .forEach((item) => results.push({
        id: item.id, title: item.title, type: 'publication', slug: null,
        description: `${item.authors.join(', ')} (${item.year})`,
        url: `/research/publications/${item.id}`, image: null,
        metadata: { year: item.year, journal: item.journal },
      }));

    mockFaculty
      .filter((item) => matches(item.firstName, item.lastName, item.position, item.researchInterests))
      .forEach((item) => results.push({
        id: item.id, title: `${item.title} ${item.firstName} ${item.lastName}`.trim(),
        type: 'faculty', slug: null,
        description: [item.positionDisplay || item.position, item.department].filter(Boolean).join(' · '),
        url: `/research/faculty/${item.id}`, image: null, metadata: null,
      }));

    const programs = [
      ...mockPrograms.undergraduate,
      ...mockPrograms.masters,
      ...mockPrograms.phd,
      ...mockPrograms.certificate,
    ];
    programs
      .filter((item) => matches(item.title, item.requirements, item.department, item.college))
      .forEach((item) => results.push({
        id: item.id, title: item.title, type: 'program', slug: item.slug,
        description: item.department || item.college || item.duration,
        url: `/academics/programs/${item.slug}`, image: null, metadata: null,
      }));

    mockColleges
      .filter((item) => matches(item.name, item.description))
      .forEach((item) => results.push({
        id: item.id, title: item.name, type: 'college', slug: item.slug,
        description: item.description, url: `/colleges/${item.slug}`,
        image: null, metadata: null,
      }));

    return {
      query,
      total_results: results.length,
      results: results.slice(0, limit),
      authors_count: results.filter((item) => item.type === 'faculty' || item.type === 'leadership').length,
      publications_count: results.filter((item) => item.type === 'publication').length,
      programs_count: results.filter((item) => item.type === 'program').length,
      news_count: results.filter((item) => item.type === 'news').length,
      events_count: results.filter((item) => item.type === 'event').length,
    };
  };

  return fetchWithFallback(
    `/public/search?q=${encodeURIComponent(query)}&limit=${limit}`,
    mock,
    undefined,
    false
  );
};

export const submitContactEnquiry = async (data: { name: string; email: string; subject: string; message: string }) => {
  const response = await apiClient.post('/public/contact', data);
  return response.data;
};

export interface NewsletterSubscribeInput {
  email: string;
  full_name?: string;
  source?: string;
}

export interface NewsletterSubscribeResult {
  email: string;
  detail: string;
  subscribed: boolean;
}

export const subscribeNewsletter = async (data: NewsletterSubscribeInput): Promise<NewsletterSubscribeResult> => {
  const response = await apiClient.post('/public/newsletter', data);
  return response.data;
};

export interface JobApplicationInput {
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  highest_qualification: string;
  years_of_experience: number;
  cover_letter: string;
  resume: File;
  address?: string;
  city?: string;
  state?: string;
  country?: string;
  linkedin?: string;
  portfolio?: string;
}

export interface JobApplicationResult {
  id: number;
  reference: string;
  job_id: number;
  job_title: string;
  status: string;
  detail: string;
}

export const submitJobApplication = async (
  jobId: number,
  data: JobApplicationInput
): Promise<JobApplicationResult> => {
  const formData = new FormData();
  Object.entries(data).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      formData.append(key, value as string | Blob);
    }
  });
  const response = await apiClient.post(`/public/jobs/${jobId}/applications`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

export interface AcademicRecordPayload {
  institution: string;
  qualification: string;
  year_of_completion: number;
  grade?: string;
  subjects?: { subject: string; grade: string }[];
}

export const submitApplication = async (data: {
    first_name: string;
    last_name: string;
    email: string;
    phone: string;
    date_of_birth?: string;
    gender?: string;
    address?: string;
    nationality?: string;
    state_of_origin?: string;
    lga?: string;
    program_id: number;
    student_type: string;
    entry_mode?: string;
    jamb_registration_number?: string;
    de_jamb_registration_number?: string;
    academic_records?: AcademicRecordPayload[];
}): Promise<ApplicationData> => {
  const response = await apiClient.post('/public/applications', data);
  return response.data;
};

export const uploadApplicationDocument = async (
  applicationId: string,
  documentType: string,
  file: File
): Promise<{ id: number; name: string; file_url: string; status: string }> => {
  const formData = new FormData();
  formData.append('document_type', documentType);
  formData.append('file', file);
  const response = await apiClient.post(`/public/applications/${applicationId}/documents`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
};

export const checkApplicationStatus = async (applicationId: string): Promise<ApplicationData | null> => {
  if (!applicationId) return null;
  try {
    const response = await apiClient.get(`/public/applications/${encodeURIComponent(applicationId)}/status`);
    return response.data;
  } catch (err) {
    if (axios.isAxiosError(err) && err.response?.status === 404) return null;
    throw err;
  }
};

export type AdmissionDocumentKind = 'success-letter' | 'oath-form' | 'receipt';

const ADMISSION_DOCUMENT_FILENAMES: Record<AdmissionDocumentKind, string> = {
  'success-letter': 'screening_success_letter',
  'oath-form': 'statutory_declaration',
  receipt: 'payment_receipt',
};

export const downloadAdmissionDocument = async (
  applicationId: string,
  kind: AdmissionDocumentKind,
  options: { public?: boolean } = {}
): Promise<void> => {
  const base = (apiClient.defaults.baseURL || '/api').replace(/\/$/, '');
  const path = options.public
    ? `${base}/public/applications/${encodeURIComponent(applicationId)}/${kind}`
    : `${base}/v1/admissions/applications/${encodeURIComponent(applicationId)}/${kind}/`;

  const headers: Record<string, string> = {};
  if (!options.public) {
    const token = localStorage.getItem('bmu_access_token');
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(path, { headers });
  if (!response.ok) {
    let detail = 'Unable to download this document right now.';
    try {
      const text = await response.text();
      if (text) detail = text.replace(/\s+/g, ' ').trim();
    } catch {
      /* keep default message */
    }
    throw new Error(detail);
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `${ADMISSION_DOCUMENT_FILENAMES[kind]}_${applicationId}.pdf`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
};

export interface AdmissionPaymentInitResult {
  authorization_url: string;
  access_code: string;
  reference: string;
}

export interface AdmissionPaymentVerifyResult {
  status: string;
  message: string;
  payment_status: string;
  paid_at?: string | null;
}

export const initializeAdmissionPayment = async (
  applicationId: string
): Promise<AdmissionPaymentInitResult> => {
  const response = await apiClient.post(
    `/public/applications/${encodeURIComponent(applicationId)}/initialize-payment`
  );
  return response.data;
};

export const verifyAdmissionPayment = async (
  applicationId: string,
  reference: string
): Promise<AdmissionPaymentVerifyResult> => {
  const response = await apiClient.get(
    `/public/applications/${encodeURIComponent(applicationId)}/verify-payment`,
    { params: { reference } }
  );
  return response.data;
};

export interface AdmissionPaymentStart {
  redirected: boolean;
  reference: string;
}

/**
 * Initialize an application fee payment. When a real gateway URL is returned
 * the browser is redirected to Paystack; otherwise (demo/no gateway) the caller
 * receives the reference so it can verify immediately.
 */
export const startAdmissionPayment = async (
  applicationId: string
): Promise<AdmissionPaymentStart> => {
  const init = await initializeAdmissionPayment(applicationId);
  if (init.authorization_url && /^https?:\/\//i.test(init.authorization_url)) {
    window.location.assign(init.authorization_url);
    return { redirected: true, reference: init.reference };
  }
  return { redirected: false, reference: init.reference };
};

export interface AcceptanceFeeResult {
  message: string;
  acceptance_fee_amount: number;
  acceptance_fee_admin_fee: number;
  acceptance_fee_gateway_fee: number;
  acceptance_fee_total: number;
  acceptance_fee_currency: string;
  acceptance_fee_session: string;
  acceptance_fee_status: string;
}

export const acceptProvisionalAdmission = async (
  applicationId: string
): Promise<AcceptanceFeeResult> => {
  const response = await apiClient.post(
    `/v1/admissions/applications/${encodeURIComponent(applicationId)}/accept-provisional/`
  );
  return response.data;
};

export const initializeAcceptanceFeePayment = async (
  applicationId: string
): Promise<AdmissionPaymentInitResult> => {
  const response = await apiClient.post(
    `/public/applications/${encodeURIComponent(applicationId)}/initialize-acceptance-fee`
  );
  return response.data;
};

export const verifyAcceptanceFeePayment = async (
  applicationId: string,
  reference: string
): Promise<AdmissionPaymentVerifyResult> => {
  const response = await apiClient.get(
    `/public/applications/${encodeURIComponent(applicationId)}/verify-acceptance-fee`,
    { params: { reference } }
  );
  return response.data;
};

/**
 * Initialize an acceptance fee payment. When a real gateway URL is returned the
 * browser is redirected to Paystack; otherwise (demo/no gateway) the caller
 * receives the reference so it can verify immediately.
 */
export const startAcceptanceFeePayment = async (
  applicationId: string
): Promise<AdmissionPaymentStart> => {
  const init = await initializeAcceptanceFeePayment(applicationId);
  if (init.authorization_url && /^https?:\/\//i.test(init.authorization_url)) {
    window.location.assign(init.authorization_url);
    return { redirected: true, reference: init.reference };
  }
  return { redirected: false, reference: init.reference };
};

export interface StudentFeeStructureItem {
  fee_type: string;
  category: string;
  amount: number;
}

export interface StudentFeeStructure {
  id: number;
  session: string;
  level: number;
  semester: string;
  is_indigene: boolean;
  total_amount: number;
  max_installments: number;
  items: StudentFeeStructureItem[];
}

export interface StudentFeeStatus {
  is_clear: boolean;
  outstanding_total: number;
  installment_due: number;
  structure: StudentFeeStructure | null;
}

export interface StudentFeePayment {
  id: number;
  fee_type: string;
  fee_type_label: string;
  fee_type_ref_id: number | null;
  session: string;
  semester: string;
  amount: number;
  status: string;
  status_display: string;
  payment_method: string;
  payment_reference: string;
  paid_at: string | null;
  created_at: string;
}

export const fetchStudentFeeStatus = async (
  session: string,
  semester: string
): Promise<StudentFeeStatus> => {
  const response = await apiClient.get('/auth/student/fee-status', {
    params: { session, semester },
  });
  return response.data;
};

export const fetchStudentFees = async (): Promise<StudentFeePayment[]> => {
  const response = await apiClient.get('/auth/student/fees');
  return response.data;
};

export const downloadStudentFeeReceipt = async (paymentId: number): Promise<void> => {
  const response = await apiClient.get(`/auth/student/fees/${paymentId}/receipt`, {
    responseType: 'blob',
  });
  const url = URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = `student_payment_receipt_${paymentId}.pdf`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
};

export const fetchUniversityRankings = async (entryType?: string): Promise<UniversityRankingData[]> => {
  const mock = () => {
    let items = [...mockUniversityRankings];
    if (entryType) items = items.filter(r => r.entry_type === entryType);
    return items;
  };
  const params = entryType ? { entry_type: entryType } as unknown as Record<string, unknown> : undefined;
  return fetchWithFallback('/public/university-rankings', mock, params, true);
};

export const fetchNonAcademicStaff = async (category?: string): Promise<NonAcademicStaffData[]> => {
  const mock = () => {
    let staff = [...mockNonAcademicStaff];
    if (category) staff = staff.filter(s => s.category === category);
    return staff;
  };
  const params = category ? { category } as unknown as Record<string, unknown> : undefined;
  return fetchWithFallback('/public/non-academic-staff', mock, params, true);
};

export const fetchNonAcademicStaffById = async (id: string | number): Promise<NonAcademicStaffData | undefined> => {
  const mock = () => mockNonAcademicStaff.find(s => s.id === parseInt(id as string));
  return fetchWithFallback(`/public/non-academic-staff/${id}`, mock);
};

export const fetchPeopleStats = async (): Promise<PeopleStatsData> => {
  return fetchWithFallback('/public/people-stats', () => ({ ...mockPeopleStats }));
};

export const fetchCTAStats = async (): Promise<CTAStatsData> => {
  return fetchWithFallback('/public/cta-stats', () => ({ ...mockCTAStats }));
};

export const fetchPartners = async (): Promise<PartnerData[]> => {
  return fetchWithFallback('/public/partners', () => [...mockPartners], undefined, true);
};

export const fetchKeyMetrics = async (category?: string): Promise<KeyMetricData[]> => {
  const mock = () => {
    let items = [...mockKeyMetrics];
    if (category) items = items.filter(m => m.category === category);
    return items;
  };
  const params = category ? { category } as unknown as Record<string, unknown> : undefined;
  return fetchWithFallback('/public/key-metrics', mock, params, true);
};

export const fetchSDGMetrics = async (): Promise<Record<string, SDGData>> => {
  return fetchWithFallback('/public/sdg-metrics', () => ({ ...mockSDGMetrics }));
};

export const fetchSDGs = async (): Promise<SDGRichData[]> => {
  return fetchWithFallback('/public/sdgs', () => [...mockSDGs], undefined, true);
};

interface FetchNewsParams {
  limit?: number;
}

export const fetchNews = async (params: FetchNewsParams = {}): Promise<NewsItem[]> => {
  const mock = () => {
    let news = [...mockNews];
    if (params.limit) news = news.slice(0, params.limit);
    return news;
  };
  return fetchWithFallback('/public/news', mock, params as unknown as Record<string, unknown>);
};

export const fetchNewsBySlug = async (slug: string): Promise<NewsItem | undefined> => {
  const mock = () => mockNews.find(n => n.slug === slug);
  return fetchWithFallback(`/public/news/${slug}`, mock);
};

export const fetchResearchCenters = async (): Promise<ResearchCenter[]> => {
  const data = await fetchWithFallback('/public/research-development', () => [...mockResearchCenters]);
  return data.length > 0 ? data : [...mockResearchCenters];
};

interface HomeStats {
  researchPapers: number;
  students: number;
  faculty: number;
  partners: number;
}

export const fetchHomeStats = async (): Promise<HomeStats> => {
  const mock = () => ({
    researchPapers: 1247,
    students: 3500,
    faculty: 450,
    partners: 28
  });
  const raw = await fetchWithFallback<Record<string, unknown>>('/public/home-stats', mock);
  return {
    researchPapers: (raw.research_papers ?? raw.researchPapers ?? 0) as number,
    students: (raw.students ?? 0) as number,
    faculty: (raw.faculty ?? 0) as number,
    partners: (raw.partners ?? 0) as number,
  };
};

interface EventItem {
  id: number;
  title: string;
  date: string;
  location: string;
  type: string;
}

interface FetchEventsParams {
  limit?: number;
}

export const fetchEvents = async (params: FetchEventsParams = {}): Promise<EventItem[]> => {
  const mock = () => {
    const events: EventItem[] = [
      { id: 1, title: "Admission Deadline for Undergraduate Programs", date: "2025-06-30", location: "Online", type: "Deadline" },
      { id: 2, title: "International Conference on Tropical Medicine", date: "2025-07-15", location: "BMU Campus, Yenagoa", type: "Conference" },
      { id: 3, title: "CPD Workshop: Advanced Biostatistics", date: "2025-05-20", location: "Virtual", type: "Workshop" }
    ];
    if (params.limit) return events.slice(0, params.limit);
    return events;
  };
  return fetchWithFallback('/public/events', mock, params as unknown as Record<string, unknown>);
};

export const fetchInternationalPartners = async (): Promise<InternationalPartnerData[]> => {
  return fetchWithFallback(
    '/public/international-partners',
    mockInternationalPartners,
    undefined,
    true
  );
};

export const fetchAllInternationalPartners = async (): Promise<InternationalPartnerData[]> => {
  return fetchWithFallback(
    '/public/international-partners',
    mockInternationalPartners,
    undefined,
    true
  );
};

const mapPublication = (raw: Record<string, unknown>): PublicationData => ({
  id: raw.id as number,
  title: raw.title as string,
  authors: (raw.authors_list as string[]) || [],
  journal: (raw.journal_name as string) || '',
  year: raw.year as number,
  type: raw.publication_type as string,
  doi: raw.doi as string | undefined,
  citations: (raw.citations as number) || 0,
  category: (raw.category as string) || '',
  abstract: raw.abstract as string | undefined,
  keywords: raw.keywords ? (raw.keywords as string).split(',').map((k: string) => k.trim()) : undefined,
  volume: raw.volume as string | undefined,
  issue: raw.issue as string | undefined,
  pages: raw.pages as string | undefined,
});

export const submitGrantApplication = async (data: GrantApplicationSubmitData): Promise<GrantApplicationData> => {
  const mock = (): GrantApplicationData => {
    const mockId = Math.floor(Math.random() * 10000);
    return {
      id: mockId,
      grant_id: data.grant_id,
      grant_title: '',
      applicant_name: data.applicant_name,
      applicant_email: data.applicant_email,
      applicant_phone: data.applicant_phone || '',
      proposal_title: data.proposal_title,
      proposal_summary: data.proposal_summary,
      proposed_budget: data.proposed_budget || null,
      duration_months: data.duration_months || null,
      status: 'pending',
      status_display: 'Pending Review',
      reviewer_notes: '',
      submitted_at: new Date().toISOString(),
      reviewed_at: null,
    };
  };
  try {
    const response = await apiClient.post('/public/grant-applications', data);
    return response.data;
  } catch (error) {
    return mockOrThrow('/public/grant-applications', mock, error);
  }
};

export const getGrantApplicationStatus = async (applicationId: number): Promise<GrantApplicationData> => {
  try {
    const response = await apiClient.get(`/public/grant-applications/${applicationId}`);
    return response.data;
  } catch {
    throw new Error('Application not found');
  }
};

export const fetchAllEvents = async (): Promise<EventData[]> => {
  const mock = () => mockEvents;
  try {
    const response = await apiClient.get('/public/events');
    const items = response.data?.items || response.data;
    if (Array.isArray(items)) {
      return items;
    }
  } catch (error) {
    return mockOrThrow('/public/events', mock, error);
  }
  return mockOrThrow('/public/events', mock);
};

export const registerForEvent = async (data: EventRegistrationInput): Promise<EventRegistrationData> => {
  const mock = (): EventRegistrationData => ({
    id: Math.floor(Math.random() * 10000),
    event_id: data.event_id,
    name: data.name,
    email: data.email,
    status: 'registered',
    status_display: 'Registered',
    amount_paid: null,
    payment_status: 'completed',
    payment_status_display: 'Completed',
    payment_reference: '',
    paid_at: null,
    registered_at: new Date().toISOString(),
  });
  try {
    const response = await apiClient.post('/public/event-registrations', data);
    return response.data;
  } catch (error) {
    return mockOrThrow('/public/event-registrations', mock, error);
  }
};

export const initializeEventPayment = async (data: PaymentInitializeInput): Promise<PaymentInitializeResponse> => {
  const mock = (): PaymentInitializeResponse => ({
    authorization_url: '',
    access_code: 'demo_access_code',
    reference: `EVT-DEMO-${Date.now()}`,
    registration_id: Math.floor(Math.random() * 10000),
  });
  try {
    const response = await apiClient.post('/public/event-registrations/initialize-payment', data);
    return response.data;
  } catch (error) {
    return mockOrThrow('/public/event-registrations/initialize-payment', mock, error);
  }
};

export const verifyEventPayment = async (reference: string): Promise<PaymentVerifyResponse> => {
  const mock = (): PaymentVerifyResponse => ({
    status: 'success',
    message: 'Payment verified (demo mode)',
    registration: {
      id: Math.floor(Math.random() * 10000),
      event_id: 0,
      name: '',
      email: '',
      status: 'registered',
      status_display: 'Registered',
      amount_paid: 0,
      payment_status: 'completed',
      payment_status_display: 'Completed',
      payment_reference: reference,
      paid_at: new Date().toISOString(),
      registered_at: new Date().toISOString(),
    },
  });
  try {
    const response = await apiClient.get('/public/event-registrations/verify-payment', { params: { reference } });
    return response.data;
  } catch (error) {
    return mockOrThrow('/public/event-registrations/verify-payment', mock, error);
  }
};

export const fetchGalleryImages = async (): Promise<GalleryImageData[]> => {
  const mock = () => mockGalleryImages;
  try {
    const response = await apiClient.get('/public/gallery');
    const data = response.data?.items || response.data;
    if (Array.isArray(data)) {
      return data;
    }
  } catch (error) {
    return mockOrThrow('/public/gallery', mock, error);
  }
  return mockOrThrow('/public/gallery', mock);
};

export const downloadPublicDocument = (docId: number): void => {
  const url = `/api/public/public-documents/${docId}/download`;
  const link = document.createElement('a');
  link.href = url;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
};

export const downloadGalleryImage = (imageId: number, title: string): void => {
  const url = `/api/public/gallery/${imageId}/download`;
  const link = document.createElement('a');
  link.href = url;
  link.download = title;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
};

export const fetchResearchGrants = async (): Promise<GrantData[]> => {
  return fetchWithFallback(
    '/public/research-grants',
    mockResearchGrants,
    undefined,
    true
  );
};

export const fetchPublications = async (): Promise<PublicationData[]> => {
  const mock = () => mockPublications;
  try {
    const response = await apiClient.get('/public/publications');
    let data = response.data;
    if (data && Array.isArray(data.items)) {
      data = data.items;
    }
    if (Array.isArray(data)) {
      return data.map(mapPublication);
    }
  } catch (error) {
    return mockOrThrow('/public/publications', mock, error);
  }
  return mockOrThrow('/public/publications', mock);
};

export const fetchCampusFeatures = async (sectionKey?: string): Promise<CampusFeatureData[]> => {
  const mock = () =>
    sectionKey
      ? mockCampusFeatures.filter((f) => f.section_key === sectionKey)
      : mockCampusFeatures;
  try {
    const response = await apiClient.get('/public/campus-features', { params: { section_key: sectionKey } });
    let data = response.data;
    if (data && Array.isArray(data.items)) {
      data = data.items;
    }
    if (Array.isArray(data)) {
      return data;
    }
  } catch (error) {
    return mockOrThrow('/public/campus-features', mock, error);
  }
  return mockOrThrow('/public/campus-features', mock);
};

export const fetchCampusStats = async (): Promise<CampusStatData[]> => {
  const mock = () => mockCampusStats;
  try {
    const response = await apiClient.get('/public/campus-stats');
    let data = response.data;
    if (data && Array.isArray(data.items)) {
      data = data.items;
    }
    if (Array.isArray(data)) {
      return data;
    }
  } catch (error) {
    return mockOrThrow('/public/campus-stats', mock, error);
  }
  return mockOrThrow('/public/campus-stats', mock);
};

export const fetchCampusTestimonials = async (): Promise<CampusTestimonialData[]> => {
  const mock = () => mockCampusTestimonials;
  try {
    const response = await apiClient.get('/public/campus-testimonials');
    let data = response.data;
    if (data && Array.isArray(data.items)) {
      data = data.items;
    }
    if (Array.isArray(data)) {
      return data;
    }
  } catch (error) {
    return mockOrThrow('/public/campus-testimonials', mock, error);
  }
  return mockOrThrow('/public/campus-testimonials', mock);
};

export const fetchCampusContact = async (): Promise<CampusContactInfoData | null> => {
  const mock = () => mockCampusContactInfo;
  try {
    const response = await apiClient.get('/public/campus-contact');
    const data = response.data;
    if (data && typeof data === 'object' && data.id) {
      return data;
    }
  } catch (error) {
    return mockOrThrow('/public/campus-contact', mock, error);
  }
  return mockOrThrow('/public/campus-contact', mock);
};

export const fetchContactInfo = async (): Promise<ContactInfoData | null> => {
  const mock = () => mockContactInfo;
  try {
    const response = await apiClient.get('/public/contact-info');
    const data = response.data;
    if (data && typeof data === 'object' && data.id) {
      return data;
    }
  } catch (error) {
    return mockOrThrow('/public/contact-info', mock, error);
  }
  return mockOrThrow('/public/contact-info', mock);
};

export const fetchCampusImages = async (): Promise<CampusImageData[]> => {
  const mock = () => mockCampusImages;
  try {
    const response = await apiClient.get('/public/campus-images');
    let data = response.data;
    if (data && Array.isArray(data.items)) {
      data = data.items;
    }
    if (Array.isArray(data)) {
      return data;
    }
  } catch (error) {
    return mockOrThrow('/public/campus-images', mock, error);
  }
  return mockOrThrow('/public/campus-images', mock);
};

export const fetchCampusGallery = async (): Promise<CampusGalleryImageData[]> => {
  const mock = () => mockCampusGalleryImages;
  try {
    const response = await apiClient.get('/public/campus-gallery');
    const data = response.data;
    if (data && Array.isArray(data.items)) {
      return data.items;
    }
    if (Array.isArray(data)) {
      return data;
    }
  } catch (error) {
    return mockOrThrow('/public/campus-gallery', mock, error);
  }
  return mockOrThrow('/public/campus-gallery', mock);
};

export const fetchCampusVideo = async (): Promise<CampusVideoData | null> => {
  const mock = () => mockCampusVideo;
  try {
    const response = await apiClient.get('/public/campus-video');
    const data = response.data;
    if (data && typeof data === 'object' && data.id) {
      return data;
    }
  } catch (error) {
    return mockOrThrow('/public/campus-video', mock, error);
  }
  return mockOrThrow('/public/campus-video', mock);
};

export interface FAQData {
  id: number;
  question: string;
  answer: string;
  category: string;
  category_display: string;
}

export const fetchFAQs = async (category?: string): Promise<FAQData[]> => {
  return fetchWithFallback(
    '/public/faqs',
    () => [] as FAQData[],
    category ? { category } : undefined,
    false
  );
};

export interface AvailableCourse {
  id: number;
  code: string;
  title: string;
  credit_units: number;
  level: number;
  course_type: string;
  is_gst: boolean;
  semester: string;
  capacity: number;
  enrolled_count: number;
  available_slots: number;
  has_prerequisites_met: boolean;
  has_conflict: boolean;
  is_selected: boolean;
}

export interface RegistrationCourseItem {
  id: number;
  course_id: number;
  course_code: string;
  course_title: string;
  credit_units: number;
  is_compulsory: boolean;
  is_gst: boolean;
  approval_status: string;
  rejection_reason: string;
}

export interface CurrentRegistration {
  id: number;
  academic_year: string;
  semester: string;
  level: number;
  status: string;
  total_credit_units: number;
  remarks: string;
  courses: RegistrationCourseItem[];
  max_credit_units: number;
  min_credit_units: number;
  curriculum_framework: string;
}

// ============================================================================
// Navigation & Menu API
// ============================================================================

export interface MenuItemData {
  id: number;
  label: string;
  url: string;
  is_external: boolean;
  parent_id: number | null;
  location: string;
  icon: string;
  description: string;
  column: number;
  display_order: number;
  children: MenuItemData[];
}

export interface UtilityLinkData {
  id: number;
  label: string;
  url: string;
  display_order: number;
}

export interface FacultyCustomLinkData {
  id: number;
  label: string;
  url: string;
  display_order: number;
}

export interface PageSectionData {
  id: number;
  page_key: string;
  section_key: string;
  content_type: string;
  title: string;
  subtitle: string;
  data: unknown;
  display_order: number;
}

export interface PortalDefinitionData {
  id: number;
  title: string;
  description: string;
  url: string;
  icon: string;
  color: string;
  audience: string;
  features: Record<string, unknown>;
  display_order: number;
}

export interface CentrePageData {
  id: number;
  slug: string;
  slug_display: string;
  hero_title: string;
  hero_subtitle: string;
  about_text: string;
  contact_email: string;
  contact_phone: string;
  contact_location: string;
  extra_data: Record<string, unknown>;
}

export interface ArchivedContentData {
  id: number;
  content_type: string;
  content_type_display: string;
  title: string;
  description: string;
  original_date: string;
  category: string;
  original_url: string;
  file_url: string;
  file_size: string;
  archived_by: string;
  display_order: number;
}

export interface InstitutePageData {
  id: number;
  name: string;
  focus: string;
  director: string;
  projects_count: number;
  description: string;
  display_order: number;
}

export const fetchPageSections = async (pageKey: string): Promise<PageSectionData[]> => {
  return fetchWithFallback(`/public/page-sections/${pageKey}`, () => [] as PageSectionData[]);
};

export interface AlumniData {
  id: number;
  user_id: number;
  name: string;
  graduation_year: number;
  program?: string | null;
  degree_awarded?: string | null;
  current_role?: string | null;
  organization?: string | null;
  career_status: string;
  career_status_display: string;
  is_mentor: boolean;
  image?: string | null;
}

export const fetchAlumni = async (limit = 6): Promise<AlumniData[]> => {
  return fetchWithFallback('/public/alumni', () => [] as AlumniData[], { limit });
};

export const fetchAlumniCount = async (): Promise<number> => {
  const res = await fetchWithFallback<{ count: number }>('/public/alumni/count', () => ({ count: 0 }));
  return res.count;
};

export const fetchPortalDefinitions = async (): Promise<PortalDefinitionData[]> => {
  return fetchWithFallback('/public/portal-definitions', () => [] as PortalDefinitionData[]);
};

export const fetchCentrePages = async (): Promise<CentrePageData[]> => {
  return fetchWithFallback('/public/centre-pages', () => [] as CentrePageData[]);
};

export const fetchCentrePage = async (slug: string): Promise<CentrePageData | null> => {
  return fetchWithFallback(`/public/centre-pages/${slug}`, () => null);
};

export const fetchArchivedContent = async (contentType?: string): Promise<ArchivedContentData[]> => {
  const url = contentType
    ? `/public/archived-content?content_type=${contentType}`
    : '/public/archived-content';
  return fetchWithFallback(url, () => [] as ArchivedContentData[]);
};

export const fetchInstitutePages = async (): Promise<InstitutePageData[]> => {
  return fetchWithFallback('/public/institute-pages', () => [] as InstitutePageData[]);
};

export const fetchMenuItems = async (location?: string): Promise<MenuItemData[]> => {
  const params: Record<string, string> = {};
  if (location) params.location = location;
  return fetchWithFallback('/public/menu-items', () => [] as MenuItemData[], params as unknown as Record<string, unknown>);
};

export const fetchUtilityLinks = async (): Promise<UtilityLinkData[]> => {
  return fetchWithFallback('/public/utility-links', () => [] as UtilityLinkData[]);
};

export const registrationApi = {
  getAvailableCourses: async (): Promise<AvailableCourse[]> => {
    const res = await apiClient.get('/auth/student/registration/available-courses');
    return res.data;
  },

  getCurrent: async (): Promise<CurrentRegistration | null> => {
    try {
      const res = await apiClient.get('/auth/student/registration/current');
      return res.data;
    } catch {
      return null;
    }
  },

  init: async (): Promise<CurrentRegistration> => {
    const res = await apiClient.post('/auth/student/registration/init');
    return res.data;
  },

  addCourse: async (courseId: number): Promise<{ message: string; total_units: number }> => {
    const res = await apiClient.post('/auth/student/registration/add-course', { course_id: courseId });
    return res.data;
  },

  removeCourse: async (courseId: number): Promise<{ message: string; total_units: number }> => {
    const res = await apiClient.post('/auth/student/registration/remove-course', { course_id: courseId });
    return res.data;
  },

  submit: async (): Promise<{ message: string; status: string }> => {
    const res = await apiClient.post('/auth/student/registration/submit');
    return res.data;
  },

  listAll: async (): Promise<CurrentRegistration[]> => {
    const res = await apiClient.get('/auth/student/registrations');
    return res.data;
  },
};

// ============================================================================
// Academic Management API (admin / HOD / dean)
// ============================================================================

export interface ManagedCourse {
  id: number;
  code: string;
  title: string;
  description: string;
  credit_units: number;
  lecture_hours: number;
  lab_hours: number;
  tutorial_hours: number;
  capacity: number;
  enrolled_count: number;
  course_type: string;
  is_gst: boolean;
  level: number;
  semester: string;
  is_active: boolean;
  pass_mark: number | null;
  department_id: number | null;
  department_name: string;
  program_ids: number[];
  prerequisite_ids: number[];
}

export interface ManagedProgram {
  id: number;
  title: string;
  slug: string;
  degree: string;
  level: string;
  category: string;
  curriculum_framework: 'bmas' | 'ccmas';
  min_credit_units: number;
  max_credit_units: number;
  department_id: number | null;
  department_name: string;
  is_active: boolean;
}

export interface CurriculumCourseEntry {
  id: number;
  name: string;
  course_id: number | null;
  course_code: string;
  course_title: string;
  credit_units: number;
  display_order: number;
  is_core: boolean;
}

export interface CurriculumYearEntry {
  id: number;
  year_label: string;
  year_number: number;
  description: string;
  courses: CurriculumCourseEntry[];
}

export interface ManagedDepartment {
  id: number;
  name: string;
  slug: string;
  code: string;
  faculty_id: number | null;
  faculty_name: string;
  college_id: number | null;
  hod_id: number | null;
  hod_name: string;
  pass_mark: number;
  student_count: number;
  staff_count: number;
}

export interface CurriculumCheck {
  framework: string;
  core_units: number;
  elective_units: number;
  total_units: number;
  core_pct: number;
  elective_pct: number;
  warnings: string[];
}

export interface CourseInputPayload {
  code: string;
  title: string;
  description?: string;
  credit_units?: number;
  lecture_hours?: number;
  lab_hours?: number;
  tutorial_hours?: number;
  capacity?: number;
  course_type?: string;
  is_gst?: boolean;
  level?: number;
  semester?: string;
  department_id: number;
  pass_mark?: number | null;
  program_ids?: number[];
  prerequisite_ids?: number[];
}

// ── Department Transfers ─────────────────────────────────────

export interface DepartmentTransfer {
  id: number;
  student_id: number;
  student_name: string;
  student_matric: string;
  from_department_id: number;
  from_department: string;
  to_department_id: number;
  to_department: string;
  from_program_id: number;
  from_program: string;
  to_program_id: number;
  to_program: string;
  reason: string;
  level_entered: number;
  effective_session: string;
  effective_semester: string;
  status: string;
  status_display: string;
  rejection_reason: string;
  notes: string;
  created_at: string | null;
  initiated_by_name: string;
  source_hod_at: string | null;
  source_dean_at: string | null;
  target_hod_at: string | null;
  target_dean_at: string | null;
  mappings?: TransferMapping[];
  credit_awards?: CreditAward[];
}

export interface TransferSuggestion {
  program_id: number;
  program_title: string;
  program_level: string;
  department_id: number;
  department_name: string;
  min_cgpa: number | null;
  eligible: boolean;
}

export interface TransferSuggestions {
  cgpa: number;
  current_department_id: number | null;
  current_program_id: number | null;
  suggestions: TransferSuggestion[];
  transfer_window_open?: boolean;
  transfer_window_reason?: string | null;
}

export interface TransferMapping {
  id: number;
  source_course_id: number;
  source_course_code: string;
  source_course_title: string;
  target_curriculum_course_id: number;
  target_name: string;
  target_course_code: string;
  credit_units_awarded: number;
}

export interface CreditAward {
  id: number;
  source_course_code: string;
  target_name: string;
  credit_units: number;
  grade: string;
}

export interface TransferStudentCourse {
  student_course_id: number;
  course_id: number;
  course_code: string;
  course_title: string;
  credit_units: number;
  grade: string;
  total_score: number | null;
  session: string;
  semester: string;
}

export interface TransferCurriculumCourse {
  id: number;
  name: string;
  year_label: string;
  year_number: number;
  display_order: number;
  is_core: boolean;
  course_id: number | null;
  course_code: string;
  credit_units: number;
}

export interface PickerStudent {
  id: number;
  name: string;
  email: string;
  matric_number: string;
  department_id: number | null;
  department: string;
  program_id: number | null;
  program: string;
  level: number;
}

export const studentApi = {
  list: async (params?: { department_id?: number; search?: string }): Promise<PickerStudent[]> => {
    const res = await apiClient.get('/auth/admin/students', { params });
    return res.data;
  },
};

export const transferApi = {
  list: async (status?: string): Promise<DepartmentTransfer[]> => {
    const res = await apiClient.get('/auth/transfers', { params: status ? { status } : {} });
    return res.data;
  },
  get: async (id: number): Promise<DepartmentTransfer> => {
    const res = await apiClient.get(`/auth/transfers/${id}`);
    return res.data;
  },
  initiate: async (data: {
    student_id?: number; to_department_id: number; to_program_id: number;
    reason?: string; level_entered?: number; effective_session?: string; effective_semester?: string;
  }): Promise<DepartmentTransfer> => {
    const res = await apiClient.post('/auth/transfers', data);
    return res.data;
  },
  suggestions: async (): Promise<TransferSuggestions> => {
    const res = await apiClient.get('/auth/transfers/suggestions');
    return res.data;
  },
  windowStatus: async (): Promise<{ transfer_window_open: boolean; transfer_window_reason: string | null }> => {
    const res = await apiClient.get('/auth/transfers/window-status');
    return res.data;
  },
  studentCourses: async (id: number): Promise<TransferStudentCourse[]> => {
    const res = await apiClient.get(`/auth/transfers/${id}/student-courses`);
    return res.data;
  },
  targetCurriculum: async (id: number): Promise<TransferCurriculumCourse[]> => {
    const res = await apiClient.get(`/auth/transfers/${id}/target-curriculum`);
    return res.data;
  },
  sourceHodDecision: async (id: number, approve: boolean, reason = ''): Promise<DepartmentTransfer> => {
    const res = await apiClient.post(`/auth/transfers/${id}/source-hod-decision`, { approve, reason });
    return res.data;
  },
  sourceDeanDecision: async (id: number, approve: boolean, reason = ''): Promise<DepartmentTransfer> => {
    const res = await apiClient.post(`/auth/transfers/${id}/source-dean-decision`, { approve, reason });
    return res.data;
  },
  targetReview: async (id: number, mappings: { source_course_id: number; target_curriculum_course_id: number; credit_units_awarded?: number }[], notes = ''): Promise<DepartmentTransfer> => {
    const res = await apiClient.post(`/auth/transfers/${id}/target-review`, { mappings, notes });
    return res.data;
  },
  targetDeanDecision: async (id: number, approve: boolean, reason = ''): Promise<DepartmentTransfer> => {
    const res = await apiClient.post(`/auth/transfers/${id}/target-dean-decision`, { approve, reason });
    return res.data;
  },
};

export const academicApi = {
  // Courses
  listCourses: async (params?: { department_id?: number; level?: number; is_gst?: boolean; search?: string; include_inactive?: boolean }): Promise<ManagedCourse[]> => {
    const res = await apiClient.get('/auth/admin/courses', { params });
    return res.data;
  },
  createCourse: async (data: CourseInputPayload): Promise<ManagedCourse> => {
    const res = await apiClient.post('/auth/admin/courses', data);
    return res.data;
  },
  updateCourse: async (id: number, data: Partial<CourseInputPayload> & { is_active?: boolean }): Promise<ManagedCourse> => {
    const res = await apiClient.put(`/auth/admin/courses/${id}`, data);
    return res.data;
  },
  deleteCourse: async (id: number): Promise<{ message: string }> => {
    const res = await apiClient.delete(`/auth/admin/courses/${id}`);
    return res.data;
  },

  // Programs
  listPrograms: async (includeInactive = false): Promise<ManagedProgram[]> => {
    const res = await apiClient.get('/auth/admin/programs', { params: { include_inactive: includeInactive } });
    return res.data;
  },
  updateProgram: async (id: number, data: { curriculum_framework?: string; min_credit_units?: number; max_credit_units?: number; is_active?: boolean }): Promise<ManagedProgram> => {
    const res = await apiClient.put(`/auth/admin/programs/${id}`, data);
    return res.data;
  },

  // Curriculum
  getCurriculum: async (programId: number): Promise<CurriculumYearEntry[]> => {
    const res = await apiClient.get(`/auth/admin/programs/${programId}/curriculum`);
    return res.data;
  },
  createCurriculumYear: async (programId: number, data: { year_label: string; year_number: number; description?: string }): Promise<{ id: number }> => {
    const res = await apiClient.post(`/auth/admin/programs/${programId}/curriculum/years`, data);
    return res.data;
  },
  updateCurriculumYear: async (yearId: number, data: { year_label?: string; year_number?: number; description?: string }): Promise<{ id: number }> => {
    const res = await apiClient.put(`/auth/admin/curriculum-years/${yearId}`, data);
    return res.data;
  },
  deleteCurriculumYear: async (yearId: number): Promise<{ message: string }> => {
    const res = await apiClient.delete(`/auth/admin/curriculum-years/${yearId}`);
    return res.data;
  },
  addCurriculumCourse: async (yearId: number, data: { name: string; course_id?: number | null; display_order?: number; is_core?: boolean }): Promise<CurriculumCourseEntry> => {
    const res = await apiClient.post(`/auth/admin/curriculum-years/${yearId}/courses`, data);
    return res.data;
  },
  updateCurriculumCourse: async (ccId: number, data: { name?: string; course_id?: number | null; display_order?: number; is_core?: boolean }): Promise<CurriculumCourseEntry> => {
    const res = await apiClient.put(`/auth/admin/curriculum-courses/${ccId}`, data);
    return res.data;
  },
  deleteCurriculumCourse: async (ccId: number): Promise<{ message: string }> => {
    const res = await apiClient.delete(`/auth/admin/curriculum-courses/${ccId}`);
    return res.data;
  },
  checkCurriculum: async (programId: number): Promise<CurriculumCheck> => {
    const res = await apiClient.get(`/auth/admin/curriculum-check/${programId}`);
    return res.data;
  },

  // Departments (pass mark)
  listDepartments: async (): Promise<ManagedDepartment[]> => {
    const res = await apiClient.get('/auth/admin/departments');
    return res.data;
  },
  updateDepartmentPassMark: async (id: number, passMark: number): Promise<ManagedDepartment> => {
    const res = await apiClient.put(`/auth/admin/departments/${id}`, { pass_mark: passMark });
    return res.data;
  },
};

export interface LoginResponse {
  access: string;
  refresh: string;
  user: {
    id: number;
    email: string;
    first_name: string;
    last_name: string;
    full_name: string;
    role: string;
    role_display: string;
  };
}

export interface RegisterPayload {
  email: string;
  password: string;
  confirm_password: string;
  first_name: string;
  last_name: string;
  role: string;
}

export interface ProfileUpdatePayload {
  first_name?: string;
  last_name?: string;
  phone?: string;
  profile_image?: string;
}

export const authApi = {
  login: async (email: string, password: string): Promise<LoginResponse> => {
    const res = await apiClient.post('/auth/login', { email, password });
    return res.data;
  },

  register: async (data: RegisterPayload): Promise<LoginResponse> => {
    const res = await apiClient.post('/v1/auth/register/', data);
    return res.data;
  },

  getProfile: async () => {
    const res = await apiClient.get('/auth/profile');
    return res.data;
  },

  updateProfile: async (data: ProfileUpdatePayload) => {
    const res = await apiClient.put('/v1/auth/profile/update/', data);
    return res.data;
  },

  changePassword: async (old_password: string, new_password: string) => {
    const res = await apiClient.post('/v1/auth/password/change/', {
      old_password,
      new_password,
    });
    return res.data;
  },

  requestPasswordReset: async (email: string) => {
    const res = await apiClient.post('/v1/auth/password/reset/', { email });
    return res.data;
  },

  confirmPasswordReset: async (
    email: string,
    code: string,
    new_password: string,
    new_password_confirm: string
  ) => {
    const res = await apiClient.post('/v1/auth/password/reset/confirm/', {
      email,
      code,
      new_password,
      new_password_confirm,
    });
    return res.data;
  },
};

export interface CourseResult {
  id: number;
  student_id: number;
  student_name: string;
  matric_number: string;
  course_id: number;
  course_code: string;
  course_title: string;
  credit_units: number;
  ca_count?: number;
  assignment_score: number | null;
  exam_score: number | null;
  total_score: number | null;
  grade: string;
  grade_point: number | null;
  result_status: string;
  attendance_percentage: number | null;
  ca_scores?: CAScore[];
}

export interface SemesterResult {
  session: string;
  semester: string;
  level: number;
  gpa: number;
  cgpa: number;
  academic_status: string;
  degree_classification?: string;
  is_published: boolean;
  courses: CourseResult[];
  carryover: CourseResult[];
}

export interface LecturerCourse {
  id: number;
  code: string;
  title: string;
  credit_units: number;
  ca_count: number;
}

export interface CAScore {
  ca_number: number;
  score: number | null;
  title: string;
  max_score: number;
  weight: number;
}

export interface GradeEntry {
  student_id: number;
  assignment_score: number | null;
  exam_score: number | null;
  attendance_percentage: number | null;
  ca_scores?: CAScore[];
}

export interface GradeUploadPayload {
  session: string;
  semester: string;
  course_id: number;
  scores: GradeEntry[];
}

export const resultsApi = {
  getDetail: async (): Promise<SemesterResult[]> => {
    const res = await apiClient.get('/auth/student/results/detail');
    return res.data;
  },
};

export interface ResultSummary {
  department?: string;
  faculty?: string;
  session: string;
  semester: string;
  total_students: number;
  average_gpa: number;
  average_cgpa: number;
  classification_distribution: Array<{ degree_classification: string; count: number }>;
  academic_status_distribution: Array<{ academic_status: string; count: number }>;
  department_breakdown?: Array<{ department: string; student_count: number; avg_cgpa: number }>;
  top_performers: Array<{
    student_id: number;
    student_name: string;
    matric_number: string;
    department?: string;
    gpa: number;
    cgpa: number;
    degree_classification: string;
  }>;
  at_risk_students: Array<{
    student_id: number;
    student_name: string;
    matric_number: string;
    department?: string;
    gpa: number;
    cgpa: number;
    degree_classification: string;
    academic_status: string;
  }>;
}

export interface ResultArchiveItem {
  id: number;
  student_id: number;
  student_name: string;
  matric_number: string;
  department: string;
  program: string;
  session: string;
  semester: string;
  level: number;
  gpa: number;
  cgpa: number;
  academic_status: string;
  degree_classification: string;
  courses_taken: number;
  total_units: number;
  is_published: boolean;
}

export interface ResultPrintData {
  student: {
    id: number;
    name: string;
    matric_number: string;
    email: string;
    phone: string;
    department: string;
    program: string;
    level: number;
  };
  result: {
    session: string;
    semester: string;
    level: number;
    gpa: number;
    cgpa: number;
    academic_status: string;
    degree_classification: string;
    courses_taken: number;
    total_units: number;
    is_published: boolean;
  };
  courses: Array<{
    id: number;
    course_code: string;
    course_title: string;
    credit_units: number;
    department: string;
    assignment_score: number | null;
    exam_score: number | null;
    total_score: number | null;
    grade: string;
    grade_point: number | null;
    passed: boolean | null;
    pass_mark: number;
  }>;
  carryover: Array<{
    course_id: number;
    course_code: string;
    course_title: string;
    credit_units: number;
    grade: string;
    session: string;
    semester: string;
  }>;
  summary: {
    total_courses: number;
    passed_courses: number;
    failed_courses: number;
    total_credit_units: number;
    carryover_units: number;
  };
}

export interface TranscriptCourse {
  id: number;
  course_code: string;
  course_title: string;
  credit_units: number;
  assignment_score: number | null;
  exam_score: number | null;
  total_score: number | null;
  grade: string;
  grade_point: number | null;
  passed: boolean | null;
}

export interface TranscriptSemester {
  session: string;
  semester: string;
  level: number;
  gpa: number;
  cgpa: number;
  academic_status: string;
  degree_classification: string;
  courses: TranscriptCourse[];
}

export interface TranscriptData {
  student: {
    id: number;
    name: string;
    matric_number: string;
    email: string;
    program: string;
    department: string;
  };
  semesters: TranscriptSemester[];
  cgpa: number;
  total_semesters: number;
}

export interface TranscriptRequestRecord {
  id: number;
  purpose: string;
  delivery_method: 'pickup' | 'email' | 'courier' | string;
  destination_email: string;
  destination_address: string;
  copies: number;
  notes: string;
  status: 'pending' | 'processing' | 'ready' | 'delivered' | 'rejected' | 'cancelled' | string;
  admin_notes: string;
  payment_status?: 'unpaid' | 'pending' | 'paid' | 'waived' | string;
  payment_reference?: string;
  amount?: number | null;
  attachment_url?: string;
  requested_at: string;
  updated_at: string;
}

export interface StudentResultSummary {
  id: number;
  student_id: number;
  student_name: string;
  matric_number: string;
  program: string;
  department: string;
  session: string;
  semester: string;
  level: number;
  gpa: number;
  cgpa: number;
  academic_status: string;
  degree_classification: string;
  courses_taken: number;
  total_units: number;
  courses?: Array<{
    course_code: string;
    course_title: string;
    credit_units: number;
    ca_score: number;
    exam_score: number;
    total_score: number;
    grade: string;
    grade_point: number;
  }>;
}

export const resultApi = {
  getHodSummary: async (session: string, semester: string): Promise<ResultSummary> => {
    const res = await apiClient.get('/auth/hod/results/summary', { params: { session, semester } });
    return res.data;
  },
  getDeanSummary: async (session: string, semester: string): Promise<ResultSummary> => {
    const res = await apiClient.get('/auth/dean/results/summary', { params: { session, semester } });
    return res.data;
  },
  getArchive: async (params?: {
    session?: string;
    semester?: string;
    department_id?: number;
    level?: number;
    classification?: string;
    search?: string;
  }): Promise<ResultArchiveItem[]> => {
    const res = await apiClient.get('/auth/results/archive', { params });
    return res.data;
  },
  getPrintData: async (resultId: number): Promise<ResultPrintData> => {
    const res = await apiClient.get(`/auth/results/print/${resultId}`);
    return res.data;
  },
  getStudentTranscript: async (): Promise<TranscriptData> => {
    const res = await apiClient.get('/auth/student/transcript/data');
    return res.data;
  },
  getHodStudentsResults: async (params?: {
    session?: string;
    semester?: string;
    level?: number;
  }): Promise<StudentResultSummary[]> => {
    const res = await apiClient.get('/auth/hod/students/results', { params });
    return res.data;
  },
  getDeanStudentsResults: async (params?: {
    session?: string;
    semester?: string;
    level?: number;
  }): Promise<StudentResultSummary[]> => {
    const res = await apiClient.get('/auth/dean/students/results', { params });
    return res.data;
  },
  getHodStudentTranscript: async (studentId: number): Promise<TranscriptData> => {
    const res = await apiClient.get(`/auth/hod/student/transcript/${studentId}`);
    return res.data;
  },
  getDeanStudentTranscript: async (studentId: number): Promise<TranscriptData> => {
    const res = await apiClient.get(`/auth/dean/student/transcript/${studentId}`);
    return res.data;
  },
  getTranscriptRequests: async (): Promise<TranscriptRequestRecord[]> => {
    const res = await apiClient.get('/auth/student/transcript/requests');
    return res.data || [];
  },
  createTranscriptRequest: async (payload: {
    purpose: string;
    delivery_method: string;
    destination_email?: string;
    destination_address?: string;
    copies: number;
    notes?: string;
    payment_reference?: string;
  }): Promise<{ message?: string; error?: string; request?: TranscriptRequestRecord }> => {
    const res = await apiClient.post('/auth/student/transcript/requests', payload);
    return res.data;
  },
  uploadTranscriptRequestAttachment: async (id: number, file: File): Promise<{ message?: string; error?: string; request?: TranscriptRequestRecord }> => {
    const form = new FormData();
    form.append('file', file);
    const res = await apiClient.post(`/auth/student/transcript/requests/${id}/attachment`, form, { headers: { 'Content-Type': 'multipart/form-data' } });
    return res.data;
  },
  initializeTranscriptPayment: async (id: number, payload: { gateway?: string; redirect_url?: string } = {}): Promise<any> => {
    const res = await apiClient.post(`/auth/student/transcript/requests/${id}/initialize-payment`, payload);
    return res.data;
  },
  verifyTranscriptPayment: async (id: number, payload: { reference: string; gateway?: string }): Promise<any> => {
    const res = await apiClient.post(`/auth/student/transcript/requests/${id}/verify-payment`, payload);
    return res.data;
  },
  getAdminTranscriptRequests: async (status?: string): Promise<Array<TranscriptRequestRecord & { student_name?: string; student_email?: string; student_matric?: string }>> => {
    const res = await apiClient.get('/auth/admin/transcript-requests', { params: status ? { status } : undefined });
    return res.data || [];
  },
  updateTranscriptRequestStatus: async (id: number, payload: { status: string; admin_notes?: string; payment_status?: string }): Promise<{ message?: string; error?: string; request?: TranscriptRequestRecord }> => {
    const res = await apiClient.put(`/auth/admin/transcript-requests/${id}/status`, payload);
    return res.data;
  },
  cancelTranscriptRequest: async (id: number): Promise<{ message?: string; error?: string; request?: TranscriptRequestRecord }> => {
    const res = await apiClient.put(`/auth/student/transcript/requests/${id}/cancel`);
    return res.data;
  },
  getStudentClearance: async (): Promise<any> => (await apiClient.get('/auth/student/clearance')).data,
  createClearanceRequest: async (payload: { request_type: string; student_note?: string }): Promise<any> => (await apiClient.post('/auth/student/clearance/request', payload)).data,
  getAdminClearanceRequests: async (status?: string, request_type?: string): Promise<any[]> => (await apiClient.get('/auth/admin/clearance-requests', { params: { status, request_type } })).data || [],
  updateClearanceRequestStatus: async (id: number, payload: { status: string; admin_notes?: string }): Promise<any> => (await apiClient.put(`/auth/admin/clearance-requests/${id}/status`, payload)).data,
  updateClearanceSignoff: async (id: number, payload: { office: string; status: string; notes?: string }): Promise<any> => (await apiClient.put(`/auth/admin/clearance-requests/${id}/signoff`, payload)).data,
  getStudentGraduation: async (session?: string): Promise<any> => (await apiClient.get('/auth/student/graduation', { params: session ? { session } : undefined })).data,
  applyStudentGraduation: async (payload: { session?: string; student_note?: string }): Promise<any> => (await apiClient.post('/auth/student/graduation/apply', payload)).data,
  getAdminGraduationApplications: async (status?: string, session?: string): Promise<any[]> => (await apiClient.get('/auth/admin/graduation-applications', { params: { status, session } })).data || [],
  updateGraduationApplicationStatus: async (id: number, payload: { status: string; admin_notes?: string }): Promise<any> => (await apiClient.put(`/auth/admin/graduation-applications/${id}/status`, payload)).data,
};

export interface PendingResult {
  student_course_id: number;
  student_name: string;
  matric_number: string;
  course_code: string;
  course_title: string;
  assignment_score: number | null;
  exam_score: number | null;
  total_score: number | null;
  grade: string;
}

export const approvalApi = {
  getHodPending: async (session: string, semester: string, courseId?: number): Promise<PendingResult[]> => {
    const params: Record<string, string> = { session, semester };
    if (courseId) params.course_id = String(courseId);
    const res = await apiClient.get('/auth/hod/pending-results', { params });
    return res.data;
  },
  hodApprove: async (studentCourseIds: number[], rejectionReason = ''): Promise<{ approved: number; message: string }> => {
    const res = await apiClient.post('/auth/hod/approve-results', { student_course_ids: studentCourseIds, rejection_reason: rejectionReason });
    return res.data;
  },
  getDeanPending: async (session: string, semester: string, courseId?: number): Promise<PendingResult[]> => {
    const params: Record<string, string> = { session, semester };
    if (courseId) params.course_id = String(courseId);
    const res = await apiClient.get('/auth/dean/pending-results', { params });
    return res.data;
  },
  deanApprove: async (studentCourseIds: number[]): Promise<{ approved: number; message: string }> => {
    const res = await apiClient.post('/auth/dean/approve-results', { student_course_ids: studentCourseIds });
    return res.data;
  },
  getSenatePending: async (session: string, semester: string, courseId?: number): Promise<PendingResult[]> => {
    const params: Record<string, string> = { session, semester };
    if (courseId) params.course_id = String(courseId);
    const res = await apiClient.get('/auth/admin/pending-senate-results', { params });
    return res.data;
  },
  senateApprove: async (studentCourseIds: number[]): Promise<{ approved: number; message: string }> => {
    const res = await apiClient.post('/auth/admin/senate-approve-results', { student_course_ids: studentCourseIds });
    return res.data;
  },
  batchPublish: async (session: string, semester: string, studentIds?: number[]): Promise<{ published: number; message: string }> => {
    const res = await apiClient.post('/auth/admin/batch-publish-results', { session, semester, student_ids: studentIds });
    return res.data;
  },
};

export const lecturerApi = {
  getCourses: async (session: string, semester: string): Promise<LecturerCourse[]> => {
    const res = await apiClient.get('/auth/lecturer/courses', { params: { session, semester } });
    return res.data;
  },
  getCourseStudents: async (session: string, semester: string, courseId: number): Promise<CourseResult[]> => {
    const res = await apiClient.get('/auth/lecturer/courses/students', { params: { session, semester, course_id: courseId } });
    return res.data;
  },
  saveGrades: async (payload: GradeUploadPayload): Promise<{ saved: number; message: string }> => {
    const res = await apiClient.post('/auth/lecturer/grades/save', payload);
    return res.data;
  },
  submitGrades: async (payload: GradeUploadPayload): Promise<{ submitted: number; message: string }> => {
    const res = await apiClient.post('/auth/lecturer/grades/submit', payload);
    return res.data;
  },
};


// ============================================================================
// CHAT ADMIN API
// ============================================================================

export interface ChatConversation {
  id: number;
  session_id: string;
  visitor_name: string;
  visitor_email: string;
  status: string;
  is_active: boolean;
  agent_assigned_id: number | null;
  agent_assigned_name: string;
  created_at: string;
  updated_at: string;
  last_message: string;
  message_count: number;
}

export interface ChatConversationDetail extends ChatConversation {
  agent_assigned_at: string | null;
  messages: Array<{
    id: number;
    role: string;
    content: string;
    created_at: string;
  }>;
}

export interface ChatConversationStats {
  total: number;
  active: number;
  agent_handling: number;
  ended: number;
  unassigned: number;
}

export interface ChatAutoResponseEntry {
  id: number;
  trigger_keywords: string;
  question_pattern: string;
  response_text: string;
  category: string;
  category_display: string;
  priority: number;
  is_active: boolean;
  use_count: number;
  created_at: string;
  updated_at: string;
}

export const chatAdminApi = {
  getConversations: async (status?: string): Promise<ChatConversation[]> => {
    const params: Record<string, string> = {};
    if (status) params.status = status;
    const res = await apiClient.get('/chat/conversations', { params });
    return res.data;
  },

  getConversationStats: async (): Promise<ChatConversationStats> => {
    const res = await apiClient.get('/chat/conversations/stats');
    return res.data;
  },

  getConversationDetail: async (id: number): Promise<ChatConversationDetail> => {
    const res = await apiClient.get(`/chat/conversations/${id}`);
    return res.data;
  },

  joinConversation: async (id: number): Promise<{ ok: boolean; message: string }> => {
    const res = await apiClient.post(`/chat/conversations/${id}/join`);
    return res.data;
  },

  leaveConversation: async (id: number): Promise<{ ok: boolean; message: string }> => {
    const res = await apiClient.post(`/chat/conversations/${id}/leave`);
    return res.data;
  },

  endConversation: async (id: number): Promise<{ ok: boolean; message: string }> => {
    const res = await apiClient.post(`/chat/conversations/${id}/end`);
    return res.data;
  },

  sendMessage: async (id: number, content: string): Promise<{ ok: boolean; message: { id: number; role: string; content: string; created_at: string } }> => {
    const res = await apiClient.post(`/chat/conversations/${id}/send`, { content });
    return res.data;
  },

  toggleAgentStatus: async (isOnline: boolean): Promise<{ ok: boolean; is_online: boolean }> => {
    const res = await apiClient.post('/chat/agent-status', { is_online: isOnline });
    return res.data;
  },

  getAutoResponses: async (category?: string): Promise<ChatAutoResponseEntry[]> => {
    const params: Record<string, string> = {};
    if (category) params.category = category;
    const res = await apiClient.get('/chat/auto-responses', { params });
    return res.data;
  },

  createAutoResponse: async (data: { trigger_keywords: string; question_pattern?: string; response_text: string; category?: string; priority?: number; is_active?: boolean }): Promise<ChatAutoResponseEntry> => {
    const res = await apiClient.post('/chat/auto-responses', data);
    return res.data;
  },

  updateAutoResponse: async (id: number, data: { trigger_keywords: string; question_pattern?: string; response_text: string; category?: string; priority?: number; is_active?: boolean }): Promise<ChatAutoResponseEntry> => {
    const res = await apiClient.put(`/chat/auto-responses/${id}`, data);
    return res.data;
  },

  deleteAutoResponse: async (id: number): Promise<{ ok: boolean }> => {
    const res = await apiClient.delete(`/chat/auto-responses/${id}`);
    return res.data;
  },
};
