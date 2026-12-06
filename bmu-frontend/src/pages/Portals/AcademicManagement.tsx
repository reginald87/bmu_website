import { useState, useEffect, useCallback } from 'react';
import { Helmet } from 'react-helmet-async';
import { motion } from 'framer-motion';
import {
  BookOpen, GraduationCap, Plus, Search, Loader2, Trash2,
  Edit3, X, Check, AlertTriangle, Layers, BookMarked, Building2,
} from 'lucide-react';
import { toast } from 'react-toastify';
import { academicApi } from '../../services/api';
import type { ManagedCourse, ManagedProgram, CurriculumYearEntry, CurriculumCheck, ManagedDepartment } from '../../services/api';
import { useAuth } from '../../contexts/useAuth';

type Tab = 'courses' | 'programs' | 'curriculum' | 'departments';

const COURSE_TYPES = ['core', 'elective', 'prerequisite', 'general'];
const SEMESTERS = ['first', 'second', 'both'];
const LEVELS = [100, 200, 300, 400, 500, 600];

const emptyCourseForm = {
  code: '', title: '', description: '', credit_units: 3,
  lecture_hours: 0, lab_hours: 0, tutorial_hours: 0, capacity: 0,
  course_type: 'core', is_gst: false, level: 100, semester: 'first',
  department_id: 0 as number, pass_mark: '' as string | number,
};

export const AcademicManagement = () => {
  const { user } = useAuth();
  const [tab, setTab] = useState<Tab>('courses');
  const [loading, setLoading] = useState(true);

  // Courses state
  const [courses, setCourses] = useState<ManagedCourse[]>([]);
  const [courseSearch, setCourseSearch] = useState('');
  const [showCourseForm, setShowCourseForm] = useState(false);
  const [editingCourse, setEditingCourse] = useState<ManagedCourse | null>(null);
  const [courseForm, setCourseForm] = useState({ ...emptyCourseForm });
  const [saving, setSaving] = useState(false);

  // Programs state
  const [programs, setPrograms] = useState<ManagedProgram[]>([]);
  const [editingProgram, setEditingProgram] = useState<ManagedProgram | null>(null);
  const [programForm, setProgramForm] = useState({ curriculum_framework: 'ccmas', min_credit_units: 0, max_credit_units: 0 });

  // Curriculum state
  const [selectedProgram, setSelectedProgram] = useState<ManagedProgram | null>(null);
  const [curriculum, setCurriculum] = useState<CurriculumYearEntry[]>([]);
  const [curriculumCheck, setCurriculumCheck] = useState<CurriculumCheck | null>(null);
  const [showYearForm, setShowYearForm] = useState(false);
  const [yearForm, setYearForm] = useState({ year_label: '', year_number: 1, description: '' });
  const [showCoursePicker, setShowCoursePicker] = useState<number | null>(null); // year_id
  const [coursePickerId, setCoursePickerId] = useState<number | null>(null);
  const [coursePickerName, setCoursePickerName] = useState('');
  const [coursePickerCore, setCoursePickerCore] = useState(true);

  // Departments state
  const [departments, setDepartments] = useState<ManagedDepartment[]>([]);
  const [editingPassMark, setEditingPassMark] = useState<number | null>(null);
  const [passMarkValue, setPassMarkValue] = useState('');

  const isAdmin = user?.role === 'admin' || user?.role === 'staff';

  const loadCourses = useCallback(async () => {
    setLoading(true);
    try {
      const data = await academicApi.listCourses({
        search: courseSearch || undefined,
        include_inactive: true,
      });
      setCourses(data);
    } catch {
      toast.error('Failed to load courses');
    } finally {
      setLoading(false);
    }
  }, [courseSearch]);

  const loadPrograms = useCallback(async () => {
    try {
      const data = await academicApi.listPrograms(true);
      setPrograms(data);
    } catch {
      toast.error('Failed to load programs');
    }
  }, []);

  const loadCurriculum = useCallback(async (programId: number) => {
    try {
      const [years, check] = await Promise.all([
        academicApi.getCurriculum(programId),
        academicApi.checkCurriculum(programId),
      ]);
      setCurriculum(years);
      setCurriculumCheck(check);
    } catch {
      toast.error('Failed to load curriculum');
    }
  }, []);

  const loadDepartments = useCallback(async () => {
    try {
      const data = await academicApi.listDepartments();
      setDepartments(data);
    } catch {
      toast.error('Failed to load departments');
    }
  }, []);

  useEffect(() => {
    loadCourses();
    loadPrograms();
    loadDepartments();
  }, [loadCourses, loadPrograms, loadDepartments]);

  useEffect(() => {
    if (selectedProgram) loadCurriculum(selectedProgram.id);
  }, [selectedProgram, loadCurriculum]);

  // ── Course handlers ──────────────────────────────────────────
  const openNewCourse = () => {
    setEditingCourse(null);
    setCourseForm({ ...emptyCourseForm });
    setShowCourseForm(true);
  };

  const openEditCourse = (c: ManagedCourse) => {
    setEditingCourse(c);
    setCourseForm({
      code: c.code, title: c.title, description: c.description,
      credit_units: c.credit_units, lecture_hours: c.lecture_hours,
      lab_hours: c.lab_hours, tutorial_hours: c.tutorial_hours,
      capacity: c.capacity, course_type: c.course_type, is_gst: c.is_gst,
      level: c.level, semester: c.semester, department_id: c.department_id ?? 0,
      pass_mark: c.pass_mark ?? '',
    });
    setShowCourseForm(true);
  };

  const handleSaveCourse = async () => {
    if (!courseForm.code || !courseForm.title || !courseForm.department_id) {
      toast.error('Code, title and department are required');
      return;
    }
    setSaving(true);
    try {
      const payload = {
        ...courseForm,
        pass_mark: courseForm.pass_mark === '' ? null : Number(courseForm.pass_mark),
      };
      if (editingCourse) {
        await academicApi.updateCourse(editingCourse.id, payload);
        toast.success('Course updated');
      } else {
        await academicApi.createCourse(payload);
        toast.success('Course created');
      }
      setShowCourseForm(false);
      loadCourses();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: string } } })?.response?.data?.error;
      toast.error(msg || 'Failed to save course');
    } finally {
      setSaving(false);
    }
  };

  const handleDeactivateCourse = async (c: ManagedCourse) => {
    if (!window.confirm(`Deactivate ${c.code}?`)) return;
    try {
      await academicApi.deleteCourse(c.id);
      toast.success(`${c.code} deactivated`);
      loadCourses();
    } catch {
      toast.error('Failed to deactivate course');
    }
  };

  // ── Program handlers ─────────────────────────────────────────
  const openEditProgram = (p: ManagedProgram) => {
    setEditingProgram(p);
    setProgramForm({
      curriculum_framework: p.curriculum_framework,
      min_credit_units: p.min_credit_units,
      max_credit_units: p.max_credit_units,
    });
  };

  const handleSaveProgram = async () => {
    if (!editingProgram) return;
    setSaving(true);
    try {
      await academicApi.updateProgram(editingProgram.id, programForm);
      toast.success('Program updated');
      setEditingProgram(null);
      loadPrograms();
    } catch {
      toast.error('Failed to update program');
    } finally {
      setSaving(false);
    }
  };

  // ── Curriculum handlers ──────────────────────────────────────
  const handleAddYear = async () => {
    if (!selectedProgram || !yearForm.year_label) {
      toast.error('Year label is required');
      return;
    }
    try {
      await academicApi.createCurriculumYear(selectedProgram.id, yearForm);
      toast.success('Curriculum year added');
      setShowYearForm(false);
      setYearForm({ year_label: '', year_number: 1, description: '' });
      loadCurriculum(selectedProgram.id);
    } catch {
      toast.error('Failed to add year');
    }
  };

  const handleDeleteYear = async (yearId: number) => {
    if (!window.confirm('Delete this curriculum year and all its courses?')) return;
    try {
      await academicApi.deleteCurriculumYear(yearId);
      toast.success('Year deleted');
      if (selectedProgram) loadCurriculum(selectedProgram.id);
    } catch {
      toast.error('Failed to delete year');
    }
  };

  const handleAddCurriculumCourse = async (yearId: number) => {
    if (!coursePickerName) {
      toast.error('Course name is required');
      return;
    }
    try {
      await academicApi.addCurriculumCourse(yearId, {
        name: coursePickerName,
        course_id: coursePickerId,
        is_core: coursePickerCore,
      });
      toast.success('Course added to curriculum');
      setShowCoursePicker(null);
      setCoursePickerId(null);
      setCoursePickerName('');
      setCoursePickerCore(true);
      if (selectedProgram) loadCurriculum(selectedProgram.id);
    } catch {
      toast.error('Failed to add course');
    }
  };

  const handleToggleCore = async (ccId: number, isCore: boolean) => {
    try {
      await academicApi.updateCurriculumCourse(ccId, { is_core: isCore });
      if (selectedProgram) loadCurriculum(selectedProgram.id);
    } catch {
      toast.error('Failed to update');
    }
  };

  const handleDeleteCurriculumCourse = async (ccId: number) => {
    try {
      await academicApi.deleteCurriculumCourse(ccId);
      if (selectedProgram) loadCurriculum(selectedProgram.id);
    } catch {
      toast.error('Failed to remove course');
    }
  };

  // ── Department pass mark handlers ────────────────────────────
  const startEditPassMark = (d: ManagedDepartment) => {
    setEditingPassMark(d.id);
    setPassMarkValue(String(d.pass_mark));
  };

  const handleSavePassMark = async (d: ManagedDepartment) => {
    const val = parseFloat(passMarkValue);
    if (isNaN(val) || val < 0 || val > 100) {
      toast.error('Pass mark must be between 0 and 100');
      return;
    }
    setSaving(true);
    try {
      await academicApi.updateDepartmentPassMark(d.id, val);
      toast.success(`${d.name} pass mark updated to ${val}%`);
      setEditingPassMark(null);
      loadDepartments();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: string } } })?.response?.data?.error;
      toast.error(msg || 'Failed to update pass mark');
    } finally {
      setSaving(false);
    }
  };

  const tabs: { key: Tab; label: string; icon: typeof BookOpen }[] = [
    { key: 'courses', label: 'Courses', icon: BookOpen },
    { key: 'programs', label: 'Programs', icon: GraduationCap },
    { key: 'curriculum', label: 'Curriculum', icon: Layers },
    { key: 'departments', label: 'Departments', icon: Building2 },
  ];

  return (
    <>
      <Helmet><title>Academic Management | BMU Portal</title></Helmet>
      <div>
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Academic Management</h1>
          <p className="text-sm text-gray-500 mt-1">
            Manage courses, programs, and NUC curriculum (BMAS/CCMAS) for {isAdmin ? 'all departments' : 'your department'}
          </p>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 mb-6 border-b border-gray-200">
          {tabs.map((t) => (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition ${
                tab === t.key
                  ? 'border-ink-900 text-ink-900'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              <t.icon className="w-4 h-4" />
              {t.label}
            </button>
          ))}
        </div>

        {/* ── Courses Tab ─────────────────────────────────────── */}
        {tab === 'courses' && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <div className="flex flex-col sm:flex-row gap-3 mb-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                <input
                  value={courseSearch}
                  onChange={(e) => setCourseSearch(e.target.value)}
                  placeholder="Search by code or title..."
                  className="w-full pl-9 pr-4 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
                />
              </div>
              <button
                onClick={openNewCourse}
                className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition"
              >
                <Plus className="w-4 h-4" /> New Course
              </button>
            </div>

            {loading ? (
              <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-gray-400" /></div>
            ) : (
              <div className="bg-white border border-gray-200 overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50 border-b">
                    <tr>
                      <th className="px-4 py-3 text-left font-medium text-gray-600">Code</th>
                      <th className="px-4 py-3 text-left font-medium text-gray-600">Title</th>
                      <th className="px-4 py-3 text-center font-medium text-gray-600">CU</th>
                      <th className="px-4 py-3 text-center font-medium text-gray-600">Level</th>
                      <th className="px-4 py-3 text-center font-medium text-gray-600">Semester</th>
                      <th className="px-4 py-3 text-center font-medium text-gray-600">Type</th>
                      <th className="px-4 py-3 text-center font-medium text-gray-600">GST</th>
                      <th className="px-4 py-3 text-center font-medium text-gray-600">Status</th>
                      <th className="px-4 py-3 text-right font-medium text-gray-600">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {courses.map((c) => (
                      <tr key={c.id} className={!c.is_active ? 'opacity-50' : ''}>
                        <td className="px-4 py-3 font-mono font-medium text-gray-900">{c.code}</td>
                        <td className="px-4 py-3 text-gray-700 max-w-xs truncate">{c.title}</td>
                        <td className="px-4 py-3 text-center text-gray-700">{c.credit_units}</td>
                        <td className="px-4 py-3 text-center text-gray-700">{c.level}</td>
                        <td className="px-4 py-3 text-center text-gray-700 capitalize">{c.semester}</td>
                        <td className="px-4 py-3 text-center text-gray-700 capitalize">{c.course_type}</td>
                        <td className="px-4 py-3 text-center">
                          {c.is_gst && <span className="px-1.5 py-0.5 text-[10px] font-semibold bg-purple-100 text-purple-700">GST</span>}
                        </td>
                        <td className="px-4 py-3 text-center">
                          <span className={`px-2 py-0.5 text-xs font-medium ${c.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                            {c.is_active ? 'Active' : 'Inactive'}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="flex items-center justify-end gap-1">
                            <button onClick={() => openEditCourse(c)} className="p-1.5 text-gray-500 hover:bg-gray-100 transition" title="Edit">
                              <Edit3 className="w-4 h-4" />
                            </button>
                            {c.is_active && (
                              <button onClick={() => handleDeactivateCourse(c)} className="p-1.5 text-red-500 hover:bg-red-50 transition" title="Deactivate">
                                <Trash2 className="w-4 h-4" />
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                    {courses.length === 0 && (
                      <tr><td colSpan={9} className="px-4 py-12 text-center text-gray-400">No courses found</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            )}
          </motion.div>
        )}

        {/* ── Programs Tab ────────────────────────────────────── */}
        {tab === 'programs' && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <div className="bg-white border border-gray-200 overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-gray-50 border-b">
                  <tr>
                    <th className="px-4 py-3 text-left font-medium text-gray-600">Program</th>
                    <th className="px-4 py-3 text-left font-medium text-gray-600">Department</th>
                    <th className="px-4 py-3 text-center font-medium text-gray-600">Framework</th>
                    <th className="px-4 py-3 text-center font-medium text-gray-600">Credit Load</th>
                    <th className="px-4 py-3 text-center font-medium text-gray-600">Status</th>
                    <th className="px-4 py-3 text-right font-medium text-gray-600">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {programs.map((p) => (
                    <tr key={p.id}>
                      <td className="px-4 py-3">
                        <p className="font-medium text-gray-900">{p.title}</p>
                        <p className="text-xs text-gray-500">{p.degree} · {p.level}</p>
                      </td>
                      <td className="px-4 py-3 text-gray-600 text-xs">{p.department_name || '—'}</td>
                      <td className="px-4 py-3 text-center">
                        <span className={`px-2 py-0.5 text-xs font-semibold ${p.curriculum_framework === 'ccmas' ? 'bg-blue-100 text-blue-700' : 'bg-amber-100 text-amber-700'}`}>
                          {p.curriculum_framework.toUpperCase()}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-center text-gray-700 text-xs">
                        {p.min_credit_units || '—'}–{p.max_credit_units || '24'} CU
                      </td>
                      <td className="px-4 py-3 text-center">
                        <span className={`px-2 py-0.5 text-xs font-medium ${p.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                          {p.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button onClick={() => openEditProgram(p)} className="p-1.5 text-gray-500 hover:bg-gray-100 transition" title="Edit">
                          <Edit3 className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                  {programs.length === 0 && (
                    <tr><td colSpan={6} className="px-4 py-12 text-center text-gray-400">No programs found</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </motion.div>
        )}

        {/* ── Curriculum Tab ──────────────────────────────────── */}
        {tab === 'curriculum' && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">Select Program</label>
              <select
                value={selectedProgram?.id ?? ''}
                onChange={(e) => {
                  const p = programs.find((x) => x.id === Number(e.target.value)) || null;
                  setSelectedProgram(p);
                }}
                className="w-full max-w-md px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
              >
                <option value="">— Choose a program —</option>
                {programs.map((p) => (
                  <option key={p.id} value={p.id}>{p.title} ({p.curriculum_framework.toUpperCase()})</option>
                ))}
              </select>
            </div>

            {selectedProgram && curriculumCheck && (
              <div className="mb-4 bg-white border border-gray-200 p-4">
                <div className="flex flex-wrap items-center gap-6 text-sm">
                  <div>
                    <span className="text-gray-500">Framework:</span>{' '}
                    <span className="font-semibold">{curriculumCheck.framework.toUpperCase()}</span>
                  </div>
                  <div>
                    <span className="text-gray-500">Core:</span>{' '}
                    <span className="font-semibold">{curriculumCheck.core_units} CU ({curriculumCheck.core_pct}%)</span>
                  </div>
                  <div>
                    <span className="text-gray-500">Elective:</span>{' '}
                    <span className="font-semibold">{curriculumCheck.elective_units} CU ({curriculumCheck.elective_pct}%)</span>
                  </div>
                  <div>
                    <span className="text-gray-500">Total:</span>{' '}
                    <span className="font-semibold">{curriculumCheck.total_units} CU</span>
                  </div>
                </div>
                {curriculumCheck.warnings.length > 0 && (
                  <div className="mt-3 space-y-1">
                    {curriculumCheck.warnings.map((w, i) => (
                      <p key={i} className="flex items-center gap-2 text-xs text-amber-700">
                        <AlertTriangle className="w-3.5 h-3.5" /> {w}
                      </p>
                    ))}
                  </div>
                )}
              </div>
            )}

            {selectedProgram && (
              <>
                <div className="flex justify-end mb-3">
                  <button
                    onClick={() => setShowYearForm(!showYearForm)}
                    className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition"
                  >
                    <Plus className="w-4 h-4" /> Add Year
                  </button>
                </div>

                {showYearForm && (
                  <div className="bg-white border border-gray-200 p-4 mb-4">
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <input
                        value={yearForm.year_label}
                        onChange={(e) => setYearForm({ ...yearForm, year_label: e.target.value })}
                        placeholder="e.g., Year 1 (100 Level)"
                        className="px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
                      />
                      <input
                        type="number"
                        value={yearForm.year_number}
                        onChange={(e) => setYearForm({ ...yearForm, year_number: Number(e.target.value) })}
                        placeholder="Year number"
                        className="px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
                      />
                      <input
                        value={yearForm.description}
                        onChange={(e) => setYearForm({ ...yearForm, description: e.target.value })}
                        placeholder="Description (optional)"
                        className="px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
                      />
                    </div>
                    <div className="flex gap-2 mt-3">
                      <button onClick={handleAddYear} className="px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition">Save</button>
                      <button onClick={() => setShowYearForm(false)} className="px-4 py-2 border border-gray-300 text-sm hover:bg-gray-50 transition">Cancel</button>
                    </div>
                  </div>
                )}

                <div className="space-y-4">
                  {curriculum.map((year) => (
                    <div key={year.id} className="bg-white border border-gray-200">
                      <div className="px-4 py-3 border-b bg-gray-50 flex items-center justify-between">
                        <div>
                          <h3 className="font-semibold text-gray-900">{year.year_label}</h3>
                          <p className="text-xs text-gray-500">Year {year.year_number} · {year.courses.length} courses</p>
                        </div>
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => { setShowCoursePicker(showCoursePicker === year.id ? null : year.id); setCoursePickerId(null); setCoursePickerName(''); setCoursePickerCore(true); }}
                            className="flex items-center gap-1 px-3 py-1.5 text-xs font-medium bg-ink-900 text-white hover:bg-ink-900/90 transition"
                          >
                            <Plus className="w-3.5 h-3.5" /> Add Course
                          </button>
                          <button onClick={() => handleDeleteYear(year.id)} className="p-1.5 text-red-500 hover:bg-red-50 transition" title="Delete year">
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </div>

                      {showCoursePicker === year.id && (
                        <div className="px-4 py-3 border-b bg-blue-50">
                          <div className="grid grid-cols-1 sm:grid-cols-4 gap-2">
                            <select
                              value={coursePickerId ?? ''}
                              onChange={(e) => setCoursePickerId(e.target.value ? Number(e.target.value) : null)}
                              className="px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
                            >
                              <option value="">— Link existing course (optional) —</option>
                              {courses.filter((c) => c.is_active).map((c) => (
                                <option key={c.id} value={c.id}>{c.code} — {c.title}</option>
                              ))}
                            </select>
                            <input
                              value={coursePickerName}
                              onChange={(e) => setCoursePickerName(e.target.value)}
                              placeholder="Course name"
                              className="px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
                            />
                            <label className="flex items-center gap-2 text-sm text-gray-700 px-2">
                              <input type="checkbox" checked={coursePickerCore} onChange={(e) => setCoursePickerCore(e.target.checked)} className="rounded" />
                              Core (NUC)
                            </label>
                            <button onClick={() => handleAddCurriculumCourse(year.id)} className="px-3 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition">Add</button>
                          </div>
                        </div>
                      )}

                      <div className="divide-y divide-gray-100">
                        {year.courses.length === 0 ? (
                          <p className="px-4 py-6 text-center text-sm text-gray-400">No courses in this year yet</p>
                        ) : year.courses.map((cc) => (
                          <div key={cc.id} className="px-4 py-2.5 flex items-center justify-between gap-3">
                            <div className="flex items-center gap-3 min-w-0">
                              <BookMarked className="w-4 h-4 text-gray-400 flex-shrink-0" />
                              <div className="min-w-0">
                                <p className="text-sm font-medium text-gray-900 truncate">
                                  {cc.course_code ? `${cc.course_code} — ` : ''}{cc.name || cc.course_title}
                                </p>
                                <p className="text-xs text-gray-500">
                                  {cc.credit_units > 0 ? `${cc.credit_units} CU` : 'No linked course'}
                                </p>
                              </div>
                            </div>
                            <div className="flex items-center gap-2 flex-shrink-0">
                              <button
                                onClick={() => handleToggleCore(cc.id, !cc.is_core)}
                                className={`px-2 py-1 text-[10px] font-semibold transition ${cc.is_core ? 'bg-blue-100 text-blue-700 hover:bg-blue-200' : 'bg-gray-100 text-gray-500 hover:bg-gray-200'}`}
                                title={cc.is_core ? 'NUC core — click to mark elective' : 'Elective — click to mark core'}
                              >
                                {cc.is_core ? 'CORE' : 'ELECTIVE'}
                              </button>
                              <button onClick={() => handleDeleteCurriculumCourse(cc.id)} className="p-1 text-red-400 hover:text-red-600 transition" title="Remove">
                                <X className="w-4 h-4" />
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                  {curriculum.length === 0 && (
                    <div className="bg-white border border-gray-200 py-16 text-center">
                      <Layers className="w-10 h-10 text-gray-300 mx-auto mb-3" />
                      <p className="text-gray-500 text-sm">No curriculum years defined for this program yet</p>
                      <p className="text-gray-400 text-xs mt-1">Click "Add Year" to start building the curriculum</p>
                    </div>
                  )}
                </div>
              </>
            )}
          </motion.div>
        )}

        {/* ── Course Form Modal ───────────────────────────────── */}
        {showCourseForm && (
          <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4 overflow-y-auto">
            <div className="bg-white w-full max-w-2xl my-8">
              <div className="px-5 py-4 border-b flex items-center justify-between">
                <h2 className="font-bold text-gray-900">{editingCourse ? 'Edit Course' : 'New Course'}</h2>
                <button onClick={() => setShowCourseForm(false)} className="p-1 hover:bg-gray-100 transition"><X className="w-5 h-5" /></button>
              </div>
              <div className="p-5 grid grid-cols-1 sm:grid-cols-2 gap-4 max-h-[60vh] overflow-y-auto">
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Course Code *</label>
                  <input value={courseForm.code} onChange={(e) => setCourseForm({ ...courseForm, code: e.target.value })} disabled={!!editingCourse} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900 disabled:bg-gray-50" placeholder="e.g., GST101" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Title *</label>
                  <input value={courseForm.title} onChange={(e) => setCourseForm({ ...courseForm, title: e.target.value })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" placeholder="Course title" />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-medium text-gray-600 mb-1">Description</label>
                  <textarea value={courseForm.description} onChange={(e) => setCourseForm({ ...courseForm, description: e.target.value })} rows={2} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Credit Units</label>
                  <input type="number" value={courseForm.credit_units} onChange={(e) => setCourseForm({ ...courseForm, credit_units: Number(e.target.value) })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Level</label>
                  <select value={courseForm.level} onChange={(e) => setCourseForm({ ...courseForm, level: Number(e.target.value) })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900">
                    {LEVELS.map((l) => <option key={l} value={l}>{l} Level</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Semester</label>
                  <select value={courseForm.semester} onChange={(e) => setCourseForm({ ...courseForm, semester: e.target.value })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900">
                    {SEMESTERS.map((s) => <option key={s} value={s} className="capitalize">{s}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Course Type</label>
                  <select value={courseForm.course_type} onChange={(e) => setCourseForm({ ...courseForm, course_type: e.target.value })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900">
                    {COURSE_TYPES.map((t) => <option key={t} value={t} className="capitalize">{t}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Capacity (0 = unlimited)</label>
                  <input type="number" value={courseForm.capacity} onChange={(e) => setCourseForm({ ...courseForm, capacity: Number(e.target.value) })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Lecture Hours</label>
                  <input type="number" value={courseForm.lecture_hours} onChange={(e) => setCourseForm({ ...courseForm, lecture_hours: Number(e.target.value) })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Lab Hours</label>
                  <input type="number" value={courseForm.lab_hours} onChange={(e) => setCourseForm({ ...courseForm, lab_hours: Number(e.target.value) })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Tutorial Hours</label>
                  <input type="number" value={courseForm.tutorial_hours} onChange={(e) => setCourseForm({ ...courseForm, tutorial_hours: Number(e.target.value) })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Department ID *</label>
                  <input type="number" value={courseForm.department_id || ''} onChange={(e) => setCourseForm({ ...courseForm, department_id: Number(e.target.value) })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" placeholder="Department ID" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Pass Mark % (blank = dept default)</label>
                  <input type="number" min="0" max="100" step="0.5" value={courseForm.pass_mark} onChange={(e) => setCourseForm({ ...courseForm, pass_mark: e.target.value })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" placeholder="e.g., 50" />
                </div>
                <div className="flex items-end">
                  <label className="flex items-center gap-2 text-sm text-gray-700">
                    <input type="checkbox" checked={courseForm.is_gst} onChange={(e) => setCourseForm({ ...courseForm, is_gst: e.target.checked })} className="rounded" />
                    General Studies (GST) course
                  </label>
                </div>
              </div>
              <div className="px-5 py-4 border-t bg-gray-50 flex justify-end gap-2">
                <button onClick={() => setShowCourseForm(false)} className="px-4 py-2 border border-gray-300 text-sm hover:bg-gray-50 transition">Cancel</button>
                <button onClick={handleSaveCourse} disabled={saving} className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition disabled:opacity-50">
                  {saving && <Loader2 className="w-4 h-4 animate-spin" />}
                  {editingCourse ? 'Update' : 'Create'}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ── Program Edit Modal ──────────────────────────────── */}
        {editingProgram && (
          <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4">
            <div className="bg-white w-full max-w-md">
              <div className="px-5 py-4 border-b flex items-center justify-between">
                <h2 className="font-bold text-gray-900">Edit Program</h2>
                <button onClick={() => setEditingProgram(null)} className="p-1 hover:bg-gray-100 transition"><X className="w-5 h-5" /></button>
              </div>
              <div className="p-5 space-y-4">
                <p className="text-sm text-gray-600">{editingProgram.title}</p>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Curriculum Framework</label>
                  <select value={programForm.curriculum_framework} onChange={(e) => setProgramForm({ ...programForm, curriculum_framework: e.target.value })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900">
                    <option value="ccmas">CCMAS (Core Curriculum & Minimum Academic Standards)</option>
                    <option value="bmas">BMAS (Benchmark Minimum Academic Standards)</option>
                  </select>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-gray-600 mb-1">Min Credit Units</label>
                    <input type="number" value={programForm.min_credit_units} onChange={(e) => setProgramForm({ ...programForm, min_credit_units: Number(e.target.value) })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-600 mb-1">Max Credit Units</label>
                    <input type="number" value={programForm.max_credit_units} onChange={(e) => setProgramForm({ ...programForm, max_credit_units: Number(e.target.value) })} className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" placeholder="0 = default 24" />
                  </div>
                </div>
                {programForm.curriculum_framework === 'ccmas' && (
                  <p className="text-xs text-gray-500 bg-blue-50 p-3">
                    CCMAS: 70% NUC core / 30% institutional elective. GST: 12 credit units across 6 courses.
                  </p>
                )}
              </div>
              <div className="px-5 py-4 border-t bg-gray-50 flex justify-end gap-2">
                <button onClick={() => setEditingProgram(null)} className="px-4 py-2 border border-gray-300 text-sm hover:bg-gray-50 transition">Cancel</button>
                <button onClick={handleSaveProgram} disabled={saving} className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition disabled:opacity-50">
                  {saving && <Loader2 className="w-4 h-4 animate-spin" />}
                  <Check className="w-4 h-4" /> Save
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </>
  );
};
            <div className="bg-white border border-gray-200 overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-gray-50 border-b">
                  <tr>
                    <th className="px-4 py-3 text-left font-medium text-gray-600">Department</th>
                    <th className="px-4 py-3 text-left font-medium text-gray-600">Faculty / College</th>
                    <th className="px-4 py-3 text-left font-medium text-gray-600">HOD</th>
                    <th className="px-4 py-3 text-center font-medium text-gray-600">Students</th>
                    <th className="px-4 py-3 text-center font-medium text-gray-600">Pass Mark</th>
                    <th className="px-4 py-3 text-right font-medium text-gray-600">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {departments.map((d) => (
                    <tr key={d.id}>
                      <td className="px-4 py-3">
                        <p className="font-medium text-gray-900">{d.name}</p>
                        <p className="text-xs text-gray-500 font-mono">{d.code}</p>
                      </td>
                      <td className="px-4 py-3 text-gray-600 text-xs">{d.faculty_name || '—'}</td>
                      <td className="px-4 py-3 text-gray-600 text-xs">{d.hod_name || '—'}</td>
                      <td className="px-4 py-3 text-center text-gray-700">{d.student_count}</td>
                      <td className="px-4 py-3 text-center">
                        {editingPassMark === d.id ? (
                          <div className="flex items-center justify-center gap-1">
                            <input
                              type="number"
                              min="0"
                              max="100"
                              step="0.5"
                              value={passMarkValue}
                              onChange={(e) => setPassMarkValue(e.target.value)}
                              className="w-16 px-2 py-1 border border-gray-300 text-sm text-center focus:outline-none focus:border-ink-900"
                              autoFocus
                            />
                            <span className="text-xs text-gray-500">%</span>
                            <button onClick={() => handleSavePassMark(d)} disabled={saving} className="p-1 text-green-600 hover:bg-green-50 transition" title="Save">
                              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
                            </button>
                            <button onClick={() => setEditingPassMark(null)} className="p-1 text-gray-400 hover:bg-gray-100 transition" title="Cancel">
                              <X className="w-4 h-4" />
                            </button>
                          </div>
                        ) : (
                          <span className={`px-2 py-0.5 text-xs font-semibold ${d.pass_mark > 40 ? 'bg-amber-100 text-amber-700' : 'bg-green-100 text-green-700'}`}>
                            {d.pass_mark}%
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-right">
                        {editingPassMark !== d.id && (
                          <button onClick={() => startEditPassMark(d)} className="p-1.5 text-gray-500 hover:bg-gray-100 transition" title="Edit pass mark">
                            <Edit3 className="w-4 h-4" />
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                  {departments.length === 0 && (
                    <tr><td colSpan={6} className="px-4 py-12 text-center text-gray-400">No departments in your scope</td></tr>
                  )}
                </tbody>
              </table>
            </div>
            <p className="text-xs text-gray-500 mt-3 flex items-center gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5" />
              Pass mark = minimum total score (%) to pass a course in that department. Scores below it are treated as fail/carryover and excluded from GPA, regardless of grade letter.
            </p>
          </motion.div>
        )}
      </div>
    </>
  );
};
