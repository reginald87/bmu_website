import { useState, useEffect, useCallback } from 'react';
import { Helmet } from 'react-helmet-async';
import { motion } from 'framer-motion';
import {
  ArrowRightLeft, Loader2, Search, X, Check, AlertTriangle,
  ChevronDown, UserCheck, GraduationCap, Building2,
} from 'lucide-react';
import { toast } from 'react-toastify';
import { transferApi, academicApi, studentApi } from '../../services/api';
import type {
  DepartmentTransfer, TransferStudentCourse, TransferCurriculumCourse,
  ManagedDepartment, ManagedProgram, PickerStudent, TransferSuggestions,
} from '../../services/api';
import { useAuth } from '../../contexts/useAuth';

const STATUS_COLORS: Record<string, string> = {
  pending_source_hod: 'bg-orange-100 text-orange-700',
  pending_source_dean: 'bg-amber-100 text-amber-700',
  pending_target_hod: 'bg-blue-100 text-blue-700',
  pending_target_dean: 'bg-purple-100 text-purple-700',
  approved: 'bg-green-100 text-green-700',
  rejected: 'bg-red-100 text-red-700',
  cancelled: 'bg-gray-100 text-gray-500',
};

interface MappingRow {
  source_course_id: number;
  source_code: string;
  source_title: string;
  target_curriculum_course_id: number | null;
}

export const Transfers = () => {
  const { user } = useAuth();
  const [transfers, setTransfers] = useState<DepartmentTransfer[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');
  const [selected, setSelected] = useState<DepartmentTransfer | null>(null);
  const [detail, setDetail] = useState<DepartmentTransfer | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // Initiate form
  const [showInitiate, setShowInitiate] = useState(false);
  const [students, setStudents] = useState<PickerStudent[]>([]);
  const [studentSearch, setStudentSearch] = useState('');
  const [departments, setDepartments] = useState<ManagedDepartment[]>([]);
  const [programs, setPrograms] = useState<ManagedProgram[]>([]);
  const [suggestions, setSuggestions] = useState<TransferSuggestions | null>(null);
  const [suggestionsLoading, setSuggestionsLoading] = useState(false);
  const [windowStatus, setWindowStatus] = useState<{ transfer_window_open: boolean; transfer_window_reason: string | null } | null>(null);
  const [initForm, setInitForm] = useState({
    student_id: 0, to_department_id: 0, to_program_id: 0,
    reason: '', level_entered: 200, effective_session: '', effective_semester: '',
  });

  // Review form (target HOD)
  const [, setStudentCourses] = useState<TransferStudentCourse[]>([]);
  const [targetCurriculum, setTargetCurriculum] = useState<TransferCurriculumCourse[]>([]);
  const [mappingRows, setMappingRows] = useState<MappingRow[]>([]);
  const [reviewNotes, setReviewNotes] = useState('');
  const [reviewLoading, setReviewLoading] = useState(false);

  const isStudent = user?.role === 'student';
  const canInitiate = ['admin', 'staff', 'hod', 'student'].includes(user?.role || '');
  const canDecide = ['admin', 'staff', 'dean', 'hod'].includes(user?.role || '');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setTransfers(await transferApi.list(statusFilter || undefined));
    } catch {
      toast.error('Failed to load transfers');
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => { load(); }, [load]);

  const openDetail = async (t: DepartmentTransfer) => {
    setSelected(t);
    setDetailLoading(true);
    try {
      setDetail(await transferApi.get(t.id));
    } catch {
      toast.error('Failed to load transfer detail');
    } finally {
      setDetailLoading(false);
    }
  };

  // ── Initiate ────────────────────────────────────────────────
  const openInitiate = async () => {
    setShowInitiate(true);
    setInitForm({ student_id: 0, to_department_id: 0, to_program_id: 0, reason: '', level_entered: 200, effective_session: '', effective_semester: '' });
    setSuggestions(null);
    setWindowStatus(null);
    try {
      if (isStudent) {
        // Student picks from CGPA-based suggestions
        setSuggestionsLoading(true);
        const [sugg, status] = await Promise.all([
          transferApi.suggestions(),
          transferApi.windowStatus(),
        ]);
        setSuggestions(sugg);
        setWindowStatus(status);
        setDepartments([]);
        setPrograms([]);
        setStudents([]);
      } else {
        const [depts, progs, studs] = await Promise.all([
          academicApi.listDepartments(),
          academicApi.listPrograms(true),
          studentApi.list(),
        ]);
        setDepartments(depts);
        setPrograms(progs);
        setStudents(studs);
      }
    } catch {
      toast.error('Failed to load form data');
    } finally {
      setSuggestionsLoading(false);
    }
  };

  const filteredStudents = studentSearch
    ? students.filter((s) =>
        s.name.toLowerCase().includes(studentSearch.toLowerCase()) ||
        s.matric_number.toLowerCase().includes(studentSearch.toLowerCase()) ||
        s.email.toLowerCase().includes(studentSearch.toLowerCase()))
    : students;

  const targetPrograms = programs.filter((p) => p.department_id === initForm.to_department_id && p.is_active);

  const handleInitiate = async () => {
    if (!initForm.to_department_id || !initForm.to_program_id || (!isStudent && !initForm.student_id)) {
      toast.error('Target department and program are required');
      return;
    }
    try {
      const payload: Parameters<typeof transferApi.initiate>[0] = {
        to_department_id: initForm.to_department_id,
        to_program_id: initForm.to_program_id,
        reason: initForm.reason,
        level_entered: initForm.level_entered,
        effective_session: initForm.effective_session,
        effective_semester: initForm.effective_semester,
      };
      if (!isStudent) payload.student_id = initForm.student_id;
      await transferApi.initiate(payload);
      toast.success('Transfer request submitted — awaiting source HOD approval');
      setShowInitiate(false);
      load();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: string } } })?.response?.data?.error;
      toast.error(msg || 'Failed to initiate transfer');
    }
  };

  // ── Decisions ───────────────────────────────────────────────
  const handleSourceHod = async (approve: boolean) => {
    if (!selected) return;
    const reason = approve ? '' : window.prompt('Reason for rejection (optional):') || '';
    try {
      await transferApi.sourceHodDecision(selected.id, approve, reason);
      toast.success(approve ? 'Request approved — sent to source dean' : 'Transfer request rejected');
      openDetail(selected);
      load();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: string } } })?.response?.data?.error;
      toast.error(msg || 'Action failed');
    }
  };

  const handleSourceDean = async (approve: boolean) => {
    if (!selected) return;
    const reason = approve ? '' : window.prompt('Reason for rejection (optional):') || '';
    try {
      await transferApi.sourceDeanDecision(selected.id, approve, reason);
      toast.success(approve ? 'Transfer approved — sent to target HOD' : 'Transfer rejected');
      openDetail(selected);
      load();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: string } } })?.response?.data?.error;
      toast.error(msg || 'Action failed');
    }
  };

  const handleTargetDean = async (approve: boolean) => {
    if (!selected) return;
    const reason = approve ? '' : window.prompt('Reason for rejection (optional):') || '';
    try {
      await transferApi.targetDeanDecision(selected.id, approve, reason);
      toast.success(approve ? 'Transfer approved — student moved to new department' : 'Transfer rejected');
      openDetail(selected);
      load();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: string } } })?.response?.data?.error;
      toast.error(msg || 'Action failed');
    }
  };

  // ── Target HOD review ───────────────────────────────────────
  const loadReviewData = async (t: DepartmentTransfer) => {
    setReviewLoading(true);
    try {
      const [courses, curriculum] = await Promise.all([
        transferApi.studentCourses(t.id),
        transferApi.targetCurriculum(t.id),
      ]);
      setStudentCourses(courses);
      setTargetCurriculum(curriculum);
      setMappingRows(courses.map((c) => ({
        source_course_id: c.course_id,
        source_code: c.course_code,
        source_title: c.course_title,
        target_curriculum_course_id: null,
      })));
    } catch {
      toast.error('Failed to load review data');
    } finally {
      setReviewLoading(false);
    }
  };

  useEffect(() => {
    if (selected?.status === 'pending_target_hod') loadReviewData(selected);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected?.id, selected?.status]);

  const setMapping = (courseId: number, ccId: number | null) => {
    setMappingRows((rows) => rows.map((r) =>
      r.source_course_id === courseId ? { ...r, target_curriculum_course_id: ccId } : r));
  };

  const handleTargetReview = async () => {
    if (!selected) return;
    const mappings = mappingRows
      .filter((r) => r.target_curriculum_course_id)
      .map((r) => ({
        source_course_id: r.source_course_id,
        target_curriculum_course_id: r.target_curriculum_course_id!,
      }));
    try {
      await transferApi.targetReview(selected.id, mappings, reviewNotes);
      toast.success('Review submitted — awaiting target dean approval');
      openDetail(selected);
      load();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: string } } })?.response?.data?.error;
      toast.error(msg || 'Failed to submit review');
    }
  };

  const statusBadge = (s: string) => (
    <span className={`px-2 py-0.5 text-xs font-medium ${STATUS_COLORS[s] || 'bg-gray-100 text-gray-600'}`}>
      {s.replace(/_/g, ' ')}
    </span>
  );

  return (
    <>
      <Helmet><title>Department Transfers | BMU Portal</title></Helmet>
      <div>
        <div className="mb-6 flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
              <ArrowRightLeft className="w-6 h-6" /> Department Transfers
            </h1>
            <p className="text-sm text-gray-500 mt-1">
              Inter-departmental student transfers with course equivalence mapping
            </p>
          </div>
          {canInitiate && (
            <button onClick={openInitiate} className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition">
              <UserCheck className="w-4 h-4" /> Initiate Transfer
            </button>
          )}
        </div>

        {/* Filters */}
        <div className="flex gap-2 mb-4 flex-wrap">
          {['', 'pending_source_hod', 'pending_source_dean', 'pending_target_hod', 'pending_target_dean', 'approved', 'rejected'].map((s) => (
            <button key={s} onClick={() => setStatusFilter(s)}
              className={`px-3 py-1.5 text-xs font-medium border transition ${statusFilter === s ? 'bg-ink-900 text-white border-ink-900' : 'border-gray-300 text-gray-600 hover:bg-gray-50'}`}>
              {s ? s.replace(/_/g, ' ') : 'All'}
            </button>
          ))}
        </div>

        {/* List */}
        {loading ? (
          <div className="flex justify-center py-16"><Loader2 className="w-8 h-8 animate-spin text-gray-400" /></div>
        ) : (
          <div className="bg-white border border-gray-200 overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th className="px-4 py-3 text-left font-medium text-gray-600">Student</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-600">From → To</th>
                  <th className="px-4 py-3 text-center font-medium text-gray-600">Level</th>
                  <th className="px-4 py-3 text-center font-medium text-gray-600">Status</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-600">Date</th>
                  <th className="px-4 py-3 text-right font-medium text-gray-600"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {transfers.map((t) => (
                  <tr key={t.id} className="hover:bg-gray-50 cursor-pointer" onClick={() => openDetail(t)}>
                    <td className="px-4 py-3">
                      <p className="font-medium text-gray-900">{t.student_name}</p>
                      <p className="text-xs text-gray-500">{t.student_matric}</p>
                    </td>
                    <td className="px-4 py-3 text-gray-700 text-xs">
                      {t.from_department} → {t.to_department}
                    </td>
                    <td className="px-4 py-3 text-center text-gray-700">{t.level_entered}</td>
                    <td className="px-4 py-3 text-center">{statusBadge(t.status)}</td>
                    <td className="px-4 py-3 text-gray-500 text-xs">
                      {t.created_at ? new Date(t.created_at).toLocaleDateString() : '—'}
                    </td>
                    <td className="px-4 py-3 text-right text-gray-400"><ChevronDown className="w-4 h-4 inline" /></td>
                  </tr>
                ))}
                {transfers.length === 0 && (
                  <tr><td colSpan={6} className="px-4 py-12 text-center text-gray-400">No transfers found</td></tr>
                )}
              </tbody>
            </table>
          </div>
        )}

        {/* ── Detail panel ─────────────────────────────────────── */}
        {selected && (
          <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4" onClick={() => setSelected(null)}>
            <motion.div initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }}
              className="bg-white w-full max-w-3xl max-h-[90vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
              <div className="px-5 py-4 border-b flex items-center justify-between sticky top-0 bg-white z-10">
                <div>
                  <h2 className="font-bold text-gray-900">{selected.student_name}</h2>
                  <p className="text-xs text-gray-500">{selected.student_matric}</p>
                </div>
                <div className="flex items-center gap-3">
                  {statusBadge(selected.status)}
                  <button onClick={() => setSelected(null)} className="p-1 hover:bg-gray-100 transition"><X className="w-5 h-5" /></button>
                </div>
              </div>

              <div className="p-5 space-y-5">
                {detailLoading ? (
                  <div className="flex justify-center py-8"><Loader2 className="w-6 h-6 animate-spin text-gray-400" /></div>
                ) : detail ? (
                  <>
                    {/* Route */}
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div className="border border-gray-200 p-3">
                        <p className="text-xs text-gray-500 mb-1 flex items-center gap-1"><Building2 className="w-3.5 h-3.5" /> From</p>
                        <p className="font-medium text-gray-900">{detail.from_department}</p>
                        <p className="text-xs text-gray-600">{detail.from_program}</p>
                      </div>
                      <div className="border border-gray-200 p-3">
                        <p className="text-xs text-gray-500 mb-1 flex items-center gap-1"><Building2 className="w-3.5 h-3.5" /> To</p>
                        <p className="font-medium text-gray-900">{detail.to_department}</p>
                        <p className="text-xs text-gray-600">{detail.to_program}</p>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
                      <div><p className="text-xs text-gray-500">Level entering</p><p className="font-medium">{detail.level_entered} Level</p></div>
                      <div><p className="text-xs text-gray-500">Session</p><p className="font-medium">{detail.effective_session || '—'}</p></div>
                      <div><p className="text-xs text-gray-500">Semester</p><p className="font-medium capitalize">{detail.effective_semester || '—'}</p></div>
                      <div><p className="text-xs text-gray-500">Initiated</p><p className="font-medium">{detail.created_at ? new Date(detail.created_at).toLocaleDateString() : '—'}</p></div>
                    </div>

                    {detail.reason && (
                      <div>
                        <p className="text-xs font-medium text-gray-600 mb-1">Reason</p>
                        <p className="text-sm text-gray-700 bg-gray-50 p-3">{detail.reason}</p>
                      </div>
                    )}

                    {/* Workflow timeline */}
                    <div>
                      <p className="text-xs font-medium text-gray-600 mb-2">Approval progress</p>
                      <div className="space-y-1.5 text-xs">
                        {[
                          { label: 'Request submitted', at: detail.created_at },
                          { label: 'Source HOD', at: detail.source_hod_at },
                          { label: 'Source Dean', at: detail.source_dean_at },
                          { label: 'Target HOD review', at: detail.target_hod_at },
                          { label: 'Target Dean', at: detail.target_dean_at },
                        ].map((s) => (
                          <div key={s.label} className="flex items-center gap-2">
                            {s.at ? <Check className="w-3.5 h-3.5 text-green-600" /> : <div className="w-3.5 h-3.5 rounded-full border border-gray-300" />}
                            <span className={s.at ? 'text-gray-900' : 'text-gray-400'}>{s.label}</span>
                            {s.at && <span className="text-gray-400">{new Date(s.at).toLocaleString()}</span>}
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Mappings (once reviewed) */}
                    {detail.mappings && detail.mappings.length > 0 && (
                      <div>
                        <p className="text-xs font-medium text-gray-600 mb-2">Course equivalences ({detail.mappings.length})</p>
                        <div className="border border-gray-200 divide-y divide-gray-100">
                          {detail.mappings.map((m) => (
                            <div key={m.id} className="px-3 py-2 flex items-center gap-2 text-xs">
                              <span className="font-mono font-medium">{m.source_course_code}</span>
                              <span className="text-gray-500 truncate max-w-[140px]">{m.source_course_title}</span>
                              <ArrowRightLeft className="w-3 h-3 text-gray-400 shrink-0" />
                              <span className="font-medium text-gray-900">{m.target_name}</span>
                              {m.target_course_code && <span className="font-mono text-gray-500">({m.target_course_code})</span>}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Credit awards (approved) */}
                    {detail.credit_awards && detail.credit_awards.length > 0 && (
                      <div>
                        <p className="text-xs font-medium text-gray-600 mb-2">Credits awarded ({detail.credit_awards.length})</p>
                        <div className="border border-gray-200 divide-y divide-gray-100">
                          {detail.credit_awards.map((ca) => (
                            <div key={ca.id} className="px-3 py-2 flex items-center gap-2 text-xs">
                              <span className="font-mono font-medium">{ca.source_course_code}</span>
                              <ArrowRightLeft className="w-3 h-3 text-gray-400" />
                              <span>{ca.target_name}</span>
                              <span className="ml-auto text-gray-500">{ca.credit_units} CU · Grade {ca.grade || '—'}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {detail.rejection_reason && (
                      <div className="bg-red-50 border border-red-200 p-3 text-sm text-red-700">
                        <AlertTriangle className="w-4 h-4 inline mr-1" /> Rejected: {detail.rejection_reason}
                      </div>
                    )}

                    {/* ── Actions ─────────────────────────────────── */}
                    {detail.status === 'pending_source_hod' && canDecide && (
                      <div className="border-t pt-4 flex gap-2">
                        <button onClick={() => handleSourceHod(true)} className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white text-sm font-medium hover:bg-green-700 transition">
                          <Check className="w-4 h-4" /> Approve (Source HOD)
                        </button>
                        <button onClick={() => handleSourceHod(false)} className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white text-sm font-medium hover:bg-red-700 transition">
                          <X className="w-4 h-4" /> Reject
                        </button>
                      </div>
                    )}

                    {detail.status === 'pending_source_dean' && canDecide && (
                      <div className="border-t pt-4 flex gap-2">
                        <button onClick={() => handleSourceDean(true)} className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white text-sm font-medium hover:bg-green-700 transition">
                          <Check className="w-4 h-4" /> Approve (Source Dean)
                        </button>
                        <button onClick={() => handleSourceDean(false)} className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white text-sm font-medium hover:bg-red-700 transition">
                          <X className="w-4 h-4" /> Reject
                        </button>
                      </div>
                    )}

                    {detail.status === 'pending_target_dean' && canDecide && (
                      <div className="border-t pt-4 flex gap-2">
                        <button onClick={() => handleTargetDean(true)} className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white text-sm font-medium hover:bg-green-700 transition">
                          <Check className="w-4 h-4" /> Approve (Target Dean)
                        </button>
                        <button onClick={() => handleTargetDean(false)} className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white text-sm font-medium hover:bg-red-700 transition">
                          <X className="w-4 h-4" /> Reject
                        </button>
                      </div>
                    )}

                    {/* ── Target HOD equivalence review ────────────── */}
                    {detail.status === 'pending_target_hod' && canDecide && (
                      <div className="border-t pt-4">
                        <p className="text-sm font-semibold text-gray-900 mb-1 flex items-center gap-2">
                          <GraduationCap className="w-4 h-4" /> Course equivalence review
                        </p>
                        <p className="text-xs text-gray-500 mb-3">
                          Map the student's passed courses (left) to requirements in the target program (right). Unmapped courses stay on their transcript but don't satisfy new-dept requirements.
                        </p>
                        {reviewLoading ? (
                          <div className="flex justify-center py-6"><Loader2 className="w-6 h-6 animate-spin text-gray-400" /></div>
                        ) : (
                          <>
                            <div className="space-y-2 max-h-72 overflow-y-auto border border-gray-200 p-2">
                              {mappingRows.map((row) => (
                                <div key={row.source_course_id} className="flex items-center gap-2 text-xs">
                                  <div className="w-40 shrink-0">
                                    <span className="font-mono font-medium">{row.source_code}</span>
                                    <span className="text-gray-500 ml-1 truncate">{row.source_title}</span>
                                  </div>
                                  <ArrowRightLeft className="w-3 h-3 text-gray-400 shrink-0" />
                                  <select
                                    value={row.target_curriculum_course_id ?? ''}
                                    onChange={(e) => setMapping(row.source_course_id, e.target.value ? Number(e.target.value) : null)}
                                    className="flex-1 px-2 py-1.5 border border-gray-300 text-xs focus:outline-none focus:border-ink-900"
                                  >
                                    <option value="">— No equivalence —</option>
                                    {targetCurriculum.map((cc) => (
                                      <option key={cc.id} value={cc.id}>
                                        {cc.year_label}: {cc.name}{cc.course_code ? ` (${cc.course_code})` : ''}
                                      </option>
                                    ))}
                                  </select>
                                </div>
                              ))}
                              {mappingRows.length === 0 && (
                                <p className="text-xs text-gray-400 py-4 text-center">No passed courses found in the source department</p>
                              )}
                            </div>
                            <textarea
                              value={reviewNotes}
                              onChange={(e) => setReviewNotes(e.target.value)}
                              placeholder="Notes for the target dean (optional)"
                              rows={2}
                              className="w-full mt-3 px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
                            />
                            <button onClick={handleTargetReview} className="mt-3 flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition">
                              <Check className="w-4 h-4" /> Submit review to Target Dean
                            </button>
                          </>
                        )}
                      </div>
                    )}
                  </>
                ) : null}
              </div>
            </motion.div>
          </div>
        )}

        {/* ── Initiate modal ───────────────────────────────────── */}
        {showInitiate && (
          <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4" onClick={() => setShowInitiate(false)}>
            <motion.div initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }}
              className="bg-white w-full max-w-lg max-h-[90vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
              <div className="px-5 py-4 border-b flex items-center justify-between">
                <h2 className="font-bold text-gray-900">Initiate Department Transfer</h2>
                <button onClick={() => setShowInitiate(false)} className="p-1 hover:bg-gray-100 transition"><X className="w-5 h-5" /></button>
              </div>
              <div className="p-5 space-y-4">
                {isStudent ? (
                  <div>
                    {windowStatus && !windowStatus.transfer_window_open && (
                      <div className="mb-3 p-3 bg-amber-50 border border-amber-200 text-sm text-amber-800">
                        <AlertTriangle className="w-4 h-4 inline mr-1" />
                        {windowStatus.transfer_window_reason || 'Transfer window is currently closed.'}
                      </div>
                    )}
                    <div className="flex items-center justify-between mb-2">
                      <label className="block text-xs font-medium text-gray-600">Suggested departments (by your CGPA)</label>
                      {suggestions && (
                        <span className="text-xs font-medium text-ink-900">CGPA: {suggestions.cgpa.toFixed(2)}</span>
                      )}
                    </div>
                    {suggestionsLoading ? (
                      <div className="flex justify-center py-6"><Loader2 className="w-5 h-5 animate-spin text-gray-400" /></div>
                    ) : suggestions && suggestions.suggestions.length > 0 ? (
                      <div className="max-h-56 overflow-y-auto border border-gray-200 divide-y divide-gray-100">
                        {suggestions.suggestions.map((s) => {
                          const selected = initForm.to_program_id === s.program_id;
                          return (
                            <button
                              key={s.program_id}
                              type="button"
                              disabled={!s.eligible}
                              onClick={() => setInitForm({
                                ...initForm,
                                to_department_id: s.department_id,
                                to_program_id: s.program_id,
                              })}
                              className={`w-full text-left px-3 py-2.5 flex items-center justify-between gap-2 transition ${
                                selected ? 'bg-ink-900/5 border-l-2 border-ink-900' : 'hover:bg-gray-50'
                              } ${!s.eligible ? 'opacity-50 cursor-not-allowed' : ''}`}
                            >
                              <div>
                                <p className="text-sm font-medium text-gray-900">{s.department_name}</p>
                                <p className="text-xs text-gray-500">{s.program_title}</p>
                              </div>
                              <div className="text-right shrink-0">
                                {s.min_cgpa != null && (
                                  <p className="text-[10px] text-gray-400">min CGPA {s.min_cgpa.toFixed(2)}</p>
                                )}
                                {s.eligible
                                  ? <span className="text-[10px] font-medium text-green-600">Eligible</span>
                                  : <span className="text-[10px] font-medium text-red-500">CGPA too low</span>}
                              </div>
                            </button>
                          );
                        })}
                      </div>
                    ) : (
                      <p className="text-xs text-gray-400 py-4 text-center">No other departments with active programs found</p>
                    )}
                    {initForm.to_program_id > 0 && (
                      <p className="text-xs text-gray-500 mt-2">
                        Selected: <span className="font-medium text-gray-900">
                          {suggestions?.suggestions.find((s) => s.program_id === initForm.to_program_id)?.department_name}
                        </span>
                      </p>
                    )}
                  </div>
                ) : (
                <>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Student *</label>
                  <div className="relative mb-2">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                    <input value={studentSearch} onChange={(e) => setStudentSearch(e.target.value)}
                      placeholder="Search by name, matric or email..."
                      className="w-full pl-9 pr-4 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" />
                  </div>
                  <select value={initForm.student_id} onChange={(e) => setInitForm({ ...initForm, student_id: Number(e.target.value) })}
                    className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900">
                    <option value={0}>Select student...</option>
                    {filteredStudents.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name} {s.matric_number ? `(${s.matric_number})` : ''} — {s.department}
                      </option>
                    ))}
                  </select>
                </div>
                {!isStudent && (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-gray-600 mb-1">Target Department *</label>
                    <select value={initForm.to_department_id} onChange={(e) => setInitForm({ ...initForm, to_department_id: Number(e.target.value), to_program_id: 0 })}
                      className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900">
                      <option value={0}>Select...</option>
                      {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-600 mb-1">Target Program *</label>
                    <select value={initForm.to_program_id} onChange={(e) => setInitForm({ ...initForm, to_program_id: Number(e.target.value) })}
                      disabled={!initForm.to_department_id}
                      className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900 disabled:bg-gray-50">
                      <option value={0}>Select...</option>
                      {targetPrograms.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
                    </select>
                  </div>
                </div>
                )}
                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-gray-600 mb-1">Level entering</label>
                    <select value={initForm.level_entered} onChange={(e) => setInitForm({ ...initForm, level_entered: Number(e.target.value) })}
                      className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900">
                      {[200, 300, 400, 500, 600].map((l) => <option key={l} value={l}>{l} Level</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-600 mb-1">Session</label>
                    <input value={initForm.effective_session} onChange={(e) => setInitForm({ ...initForm, effective_session: e.target.value })}
                      placeholder="2025/2026" className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-gray-600 mb-1">Semester</label>
                    <select value={initForm.effective_semester} onChange={(e) => setInitForm({ ...initForm, effective_semester: e.target.value })}
                      className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900">
                      <option value="">—</option>
                      <option value="first">First</option>
                      <option value="second">Second</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Reason</label>
                  <textarea value={initForm.reason} onChange={(e) => setInitForm({ ...initForm, reason: e.target.value })}
                    rows={3} placeholder="Academic circumstances for the transfer..."
                    className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900" />
                </div>
                </>
                )}
              </div>
              <div className="px-5 py-4 border-t bg-gray-50 flex justify-end gap-2">
                <button onClick={() => setShowInitiate(false)} className="px-4 py-2 border border-gray-300 text-sm hover:bg-gray-50 transition">Cancel</button>
                <button
                  onClick={handleInitiate}
                  disabled={Boolean(isStudent && windowStatus && !windowStatus.transfer_window_open)}
                  className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <Check className="w-4 h-4" /> Initiate
                </button>
              </div>
            </motion.div>
          </div>
        )}
      </div>
    </>
  );
};
