import { useState, useEffect } from 'react';
import { Helmet } from 'react-helmet-async';
import { motion } from 'framer-motion';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Printer, Download, Award, GraduationCap,
  ChevronDown, ChevronUp, Loader2, Send, FileText
} from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { resultApi, type TranscriptData, type TranscriptRequestRecord } from '../../services/api';
import { toast } from 'react-toastify';

const CLASSIFICATION_LABELS: Record<string, string> = {
  first_class: 'First Class',
  second_class_upper: 'Second Class Upper',
  second_class_lower: 'Second Class Lower',
  third_class: 'Third Class',
  pass: 'Pass',
  clear_stand: 'Clear Stand',
  probation: 'Probation',
};

const CLASSIFICATION_COLORS: Record<string, string> = {
  first_class: 'bg-green-100 text-green-800',
  second_class_upper: 'bg-blue-100 text-blue-800',
  second_class_lower: 'bg-indigo-100 text-indigo-800',
  third_class: 'bg-yellow-100 text-yellow-800',
  pass: 'bg-orange-100 text-orange-800',
  clear_stand: 'bg-gray-100 text-gray-800',
  probation: 'bg-red-100 text-red-800',
};

const GRADE_COLORS: Record<string, string> = {
  A: 'text-green-600 bg-green-50',
  'B+': 'text-blue-600 bg-blue-50',
  B: 'text-indigo-600 bg-indigo-50',
  'C+': 'text-yellow-600 bg-yellow-50',
  C: 'text-orange-600 bg-orange-50',
  D: 'text-red-500 bg-red-50',
  E: 'text-red-600 bg-red-50',
  F: 'text-red-700 bg-red-100',
};

interface TranscriptViewProps {
  studentId?: number;
  role?: 'student' | 'hod' | 'dean';
}

export const TranscriptView = ({ studentId, role = 'student' }: TranscriptViewProps) => {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const params = useParams();
  const actualStudentId = studentId || (params.studentId ? parseInt(params.studentId) : undefined);
  const [transcript, setTranscript] = useState<TranscriptData | null>(null);
  const [loading, setLoading] = useState(true);
  const [expandedSemester, setExpandedSemester] = useState<string | null>(null);
  const [requests, setRequests] = useState<TranscriptRequestRecord[]>([]);
  const [requestsLoading, setRequestsLoading] = useState(false);
  const [requestSubmitting, setRequestSubmitting] = useState(false);
  const [uploadingId, setUploadingId] = useState<number | null>(null);
  const [payingId, setPayingId] = useState<number | null>(null);
  const [requestForm, setRequestForm] = useState({
    purpose: '',
    delivery_method: 'pickup',
    destination_email: '',
    destination_address: '',
    copies: 1,
    notes: '',
    payment_reference: '',
  });

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/portals/student', { replace: true });
      return;
    }

    const loadTranscript = async () => {
      try {
        let data: TranscriptData;
        if (role === 'student') {
          data = await resultApi.getStudentTranscript();
        } else if (role === 'hod' && actualStudentId) {
          data = await resultApi.getHodStudentTranscript(actualStudentId);
        } else if (role === 'dean' && actualStudentId) {
          data = await resultApi.getDeanStudentTranscript(actualStudentId);
        } else {
          return;
        }
        setTranscript(data);
      } catch {
        toast.error('Failed to load transcript');
      } finally {
        setLoading(false);
      }
    };

    loadTranscript();
  }, [isAuthenticated, role, actualStudentId, navigate]);

  const loadRequests = async () => {
    if (role !== 'student') return;
    setRequestsLoading(true);
    try {
      const rows = await resultApi.getTranscriptRequests();
      setRequests(Array.isArray(rows) ? rows : []);
    } catch {
      // keep transcript usable even if requests fail
    } finally {
      setRequestsLoading(false);
    }
  };

  useEffect(() => {
    if (isAuthenticated && role === 'student') {
      loadRequests();
    }
  }, [isAuthenticated, role]);

  useEffect(() => {
    if (!isAuthenticated || role !== 'student') return;
    const params = new URLSearchParams(window.location.search);
    const ref = params.get('tr_reference') || params.get('reference');
    const reqId = params.get('tr_request');
    if (!ref || !reqId) return;
    (async () => {
      try {
        const res = await resultApi.verifyTranscriptPayment(Number(reqId), { reference: ref, gateway: 'paystack' });
        if (res?.status === 'paid') toast.success(res?.message || 'Transcript payment verified');
        else if (res?.error) toast.error(res.error);
      } catch (e: any) {
        toast.error(e?.response?.data?.error || 'Failed to verify transcript payment');
      } finally {
        const url = new URL(window.location.href);
        ['tr_reference','tr_request','reference'].forEach(k => url.searchParams.delete(k));
        window.history.replaceState({}, '', url.toString());
        await loadRequests();
      }
    })();
  }, [isAuthenticated, role]);

  const handleRequestSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!requestForm.purpose.trim()) { toast.error('Purpose is required'); return; }
    if (requestForm.delivery_method === 'email' && !requestForm.destination_email.trim()) { toast.error('Destination email is required for email delivery'); return; }
    if (requestForm.delivery_method === 'courier' && !requestForm.destination_address.trim()) { toast.error('Destination address is required for courier delivery'); return; }
    setRequestSubmitting(true);
    try {
      const res = await resultApi.createTranscriptRequest({ ...requestForm, copies: Math.max(1, Math.min(10, Number(requestForm.copies) || 1)) });
      if (res?.error) { toast.error(res.error); return; }
      toast.success(res?.message || 'Transcript request submitted');
      setRequestForm({ purpose: '', delivery_method: 'pickup', destination_email: '', destination_address: '', copies: 1, notes: '', payment_reference: '' });
      await loadRequests();
    } catch (err: any) {
      toast.error(err?.response?.data?.error || 'Failed to submit transcript request');
    } finally {
      setRequestSubmitting(false);
    }
  };

  const handleAttachmentUpload = async (id: number, file?: File) => {
    if (!file) return;
    setUploadingId(id);
    try {
      const res = await resultApi.uploadTranscriptRequestAttachment(id, file);
      if (res?.error) { toast.error(res.error); return; }
      toast.success(res?.message || 'Attachment uploaded');
      await loadRequests();
    } catch (err: any) {
      toast.error(err?.response?.data?.error || 'Failed to upload attachment');
    } finally {
      setUploadingId(null);
    }
  };

  const handlePayTranscript = async (id: number) => {
    setPayingId(id);
    try {
      const redirectUrl = `${window.location.origin}/portals/student/transcript?tr_request=${id}`;
      const res = await resultApi.initializeTranscriptPayment(id, { gateway: 'paystack', redirect_url: redirectUrl });
      if (res?.error) { toast.error(res.error); return; }
      if (res?.authorization_url) {
        window.location.href = res.authorization_url;
        return;
      }
      if (res?.reference) {
        const verify = await resultApi.verifyTranscriptPayment(id, { reference: res.reference, gateway: 'paystack' });
        if (verify?.status === 'paid') toast.success(verify?.message || 'Transcript payment completed');
        else if (verify?.error) toast.error(verify.error);
        await loadRequests();
      }
    } catch (err: any) {
      toast.error(err?.response?.data?.error || 'Failed to initialize transcript payment');
    } finally {
      setPayingId(null);
    }
  };

  const handleCancelRequest = async (id: number) => {
    if (!window.confirm('Cancel this transcript request?')) return;
    try {
      const res = await resultApi.cancelTranscriptRequest(id);
      if (res?.error) { toast.error(res.error); return; }
      toast.success(res?.message || 'Transcript request cancelled');
      await loadRequests();
    } catch (err: any) {
      toast.error(err?.response?.data?.error || 'Failed to cancel transcript request');
    }
  };

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadPDF = async () => {
    try {
      // For students, use the existing PDF endpoint
      if (role === 'student') {
        const response = await fetch('/api/auth/student/transcript', {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
          },
        });
        if (response.ok) {
          const blob = await response.blob();
          const url = window.URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = `transcript_${transcript?.student.name.replace(' ', '_')}.pdf`;
          document.body.appendChild(a);
          a.click();
          window.URL.revokeObjectURL(url);
          document.body.removeChild(a);
        } else {
          toast.error('Failed to download transcript');
        }
      } else {
        // For HOD/Dean, use print view
        handlePrint();
      }
    } catch {
      toast.error('Failed to download transcript');
    }
  };

  if (!isAuthenticated) return null;

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
      </div>
    );
  }

  if (!transcript || transcript.semesters.length === 0) {
    return (
      <div className="bg-white p-12 text-center border border-gray-100">
        <GraduationCap className="w-16 h-16 mx-auto text-gray-300 mb-4" />
        <h2 className="text-xl font-bold text-gray-900 mb-2">No Transcript Available</h2>
        <p className="text-gray-500">No published results found for this student.</p>
      </div>
    );
  }

  const semesterKey = (sem: TranscriptData['semesters'][0]) => `${sem.session}|${sem.semester}`;

  return (
    <>
      <Helmet>
        <title>Academic Transcript | Bayelsa Medical University</title>
        <style>{`
          @media print {
            @page {
              size: A4 landscape;
              margin: 12mm;
            }
            body {
              font-size: 9pt;
            }
            .print-header img {
              max-width: 120px !important;
              max-height: 120px !important;
              height: auto !important;
            }
            .print-header h1 {
              font-size: 12pt !important;
            }
            .print-header h2 {
              font-size: 9pt !important;
            }
            .print-header p {
              font-size: 7pt !important;
            }
            table {
              font-size: 7pt !important;
            }
            th, td {
              padding: 3px 2px !important;
            }
          }
        `}</style>
      </Helmet>

      <div className="print:shadow-none">
        {/* Header */}
        <div className="bg-white border border-gray-100 shadow-sm p-6 mb-6 print:shadow-none print:border-none print-header">
          <div className="flex items-start justify-between">
            <div>
              <img src="/logo.png" alt="BMU Logo" className="h-20 w-auto mb-2" />
              <h1 className="text-2xl font-bold text-gray-900">Academic Transcript</h1>
              <h2 className="text-lg text-red-700 font-normal">Bayelsa Medical University</h2>
              <p className="text-sm text-gray-500">Office of the Registrar | Yenagoa, Bayelsa State, Nigeria</p>
            </div>
            <div className="flex items-center gap-2 print:hidden">
              <button
                onClick={handlePrint}
                className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition"
              >
                <Printer className="w-4 h-4" /> Print
              </button>
              <button
                onClick={handleDownloadPDF}
                className="flex items-center gap-2 px-4 py-2 border border-gray-300 text-sm font-medium hover:bg-gray-50 transition"
              >
                <Download className="w-4 h-4" /> Download PDF
              </button>
            </div>
          </div>
        </div>

        {/* Student Info */}
        <div className="bg-white border border-gray-100 shadow-sm p-6 mb-6 print:shadow-none print:border-none">
          <h2 className="text-lg font-bold text-gray-900 mb-4">Student Information</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <span className="text-sm text-gray-500">Name:</span>
              <span className="ml-2 font-medium text-gray-900">{transcript.student.name}</span>
            </div>
            <div>
              <span className="text-sm text-gray-500">Matric Number:</span>
              <span className="ml-2 font-medium text-gray-900">{transcript.student.matric_number}</span>
            </div>
            <div>
              <span className="text-sm text-gray-500">Program:</span>
              <span className="ml-2 font-medium text-gray-900">{transcript.student.program}</span>
            </div>
            <div>
              <span className="text-sm text-gray-500">Department:</span>
              <span className="ml-2 font-medium text-gray-900">{transcript.student.department}</span>
            </div>
          </div>
        </div>

        {role === 'student' && (
          <div className="bg-white border border-gray-100 shadow-sm p-6 mb-6 print:hidden">
            <div className="flex items-center gap-2 mb-4">
              <FileText className="w-5 h-5 text-gray-700" />
              <h2 className="text-lg font-bold text-gray-900">Official Transcript Request</h2>
            </div>
            <p className="text-sm text-gray-500 mb-4">Request an official transcript for admissions, scholarship, NYSC, or employment processing.</p>
            <form onSubmit={handleRequestSubmit} className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Purpose *</label>
                <input value={requestForm.purpose} onChange={(e) => setRequestForm(p => ({...p, purpose: e.target.value}))} className="w-full px-3 py-2 border border-gray-200 text-sm" placeholder="e.g. Postgraduate application" />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Delivery Method</label>
                <select value={requestForm.delivery_method} onChange={(e) => setRequestForm(p => ({...p, delivery_method: e.target.value}))} className="w-full px-3 py-2 border border-gray-200 text-sm bg-white">
                  <option value="pickup">Pickup</option>
                  <option value="email">Email</option>
                  <option value="courier">Courier</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Copies</label>
                <input type="number" min={1} max={10} value={requestForm.copies} onChange={(e) => setRequestForm(p => ({...p, copies: Number(e.target.value)}))} className="w-full px-3 py-2 border border-gray-200 text-sm" />
              </div>
              {requestForm.delivery_method === 'email' && (
                <div className="md:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Destination Email *</label>
                  <input type="email" value={requestForm.destination_email} onChange={(e) => setRequestForm(p => ({...p, destination_email: e.target.value}))} className="w-full px-3 py-2 border border-gray-200 text-sm" />
                </div>
              )}
              {requestForm.delivery_method === 'courier' && (
                <div className="md:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Destination Address *</label>
                  <textarea value={requestForm.destination_address} onChange={(e) => setRequestForm(p => ({...p, destination_address: e.target.value}))} className="w-full px-3 py-2 border border-gray-200 text-sm" rows={3} />
                </div>
              )}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Payment Reference (optional)</label>
                <input value={requestForm.payment_reference} onChange={(e) => setRequestForm(p => ({...p, payment_reference: e.target.value}))} className="w-full px-3 py-2 border border-gray-200 text-sm" placeholder="e.g. RRR/Paystack ref" />
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Notes (optional)</label>
                <textarea value={requestForm.notes} onChange={(e) => setRequestForm(p => ({...p, notes: e.target.value}))} className="w-full px-3 py-2 border border-gray-200 text-sm" rows={2} />
                <p className="text-xs text-gray-500 mt-1">After submitting, you can upload a payment/ID supporting document to the request.</p>
              </div>
              <div className="md:col-span-2 flex justify-end">
                <button type="submit" disabled={requestSubmitting} className="inline-flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition disabled:opacity-60">
                  {requestSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />} Submit Request
                </button>
              </div>
            </form>

            <div className="mt-6 border-t pt-4">
              <h3 className="text-sm font-bold text-gray-900 mb-3">My Requests</h3>
              {requestsLoading ? (
                <div className="text-sm text-gray-500 flex items-center gap-2"><Loader2 className="w-4 h-4 animate-spin" /> Loading requests...</div>
              ) : requests.length === 0 ? (
                <p className="text-sm text-gray-500">No transcript requests yet.</p>
              ) : (
                <div className="space-y-2">
                  {requests.map((r) => (
                    <div key={r.id} className="border border-gray-100 p-3 flex flex-col md:flex-row md:items-center md:justify-between gap-2">
                      <div>
                        <div className="text-sm font-medium text-gray-900">{r.purpose} <span className="text-gray-400 font-normal">({r.copies} cop{r.copies === 1 ? 'y' : 'ies'})</span></div>
                        <div className="text-xs text-gray-500">{r.delivery_method} • {new Date(r.requested_at).toLocaleString()}</div>
                        {r.admin_notes && <div className="text-xs text-gray-600 mt-1">Admin note: {r.admin_notes}</div>}
                      </div>
                      <div className="flex items-center gap-2 flex-wrap justify-end">
                        <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded ${r.status === 'ready' || r.status === 'delivered' ? 'bg-green-100 text-green-700' : r.status === 'rejected' || r.status === 'cancelled' ? 'bg-red-100 text-red-700' : r.status === 'processing' ? 'bg-blue-100 text-blue-700' : 'bg-amber-100 text-amber-700'}`}>{r.status}</span>
                        <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded ${(r.payment_status === 'paid' || r.payment_status === 'waived') ? 'bg-green-100 text-green-700' : r.payment_status === 'pending' ? 'bg-amber-100 text-amber-700' : 'bg-gray-100 text-gray-700'}`}>pay: {r.payment_status || 'unpaid'}</span>
                        {r.attachment_url && <a href={r.attachment_url} target="_blank" rel="noreferrer" className="px-2 py-1 text-xs border border-gray-200 text-gray-700 hover:bg-gray-50">Attachment</a>}
                        {(r.payment_status !== 'paid' && r.payment_status !== 'waived') && (
                          <button disabled={payingId===r.id} onClick={() => handlePayTranscript(r.id)} className="px-2 py-1 text-xs border border-ink-900 text-ink-900 hover:bg-ink-900 hover:text-white disabled:opacity-60">{payingId===r.id ? 'Processing...' : 'Pay Now'}</button>
                        )}
                        {(r.status === 'pending' || r.status === 'processing') && (
                          <label className="px-2 py-1 text-xs border border-ink-900/20 text-ink-900 hover:bg-gray-50 cursor-pointer">
                            {uploadingId === r.id ? 'Uploading...' : 'Upload Doc'}
                            <input type="file" className="hidden" accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => { const f = e.target.files?.[0]; e.currentTarget.value=''; handleAttachmentUpload(r.id, f); }} />
                          </label>
                        )}
                        {r.status === 'pending' && (
                          <button onClick={() => handleCancelRequest(r.id)} className="px-2 py-1 text-xs border border-red-200 text-red-700 hover:bg-red-50">Cancel</button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Semesters */}
        <div className="space-y-4 print:space-y-2">
          {transcript.semesters.map((semester, idx) => {
            const key = semesterKey(semester);
            const isExpanded = expandedSemester === key;
            return (
              <motion.div
                key={key}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.05 }}
                className="bg-white border border-gray-100 shadow-sm print:shadow-none print:border print:mb-4"
              >
                <button
                  onClick={() => setExpandedSemester(isExpanded ? null : key)}
                  className="w-full flex items-center justify-between p-4 hover:bg-gray-50 transition print:hover:bg-transparent"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 bg-ink-900/5 flex items-center justify-center print:bg-gray-100">
                      <Award className="w-5 h-5 text-ink-900" />
                    </div>
                    <div className="text-left">
                      <h3 className="font-bold text-gray-900">{semester.session} - {semester.semester} Semester</h3>
                      <p className="text-sm text-gray-500">Level {semester.level} • {semester.courses.length} Course{semester.courses.length !== 1 ? 's' : ''}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="text-right">
                      <div className="text-xs text-gray-500">GPA</div>
                      <div className="font-bold text-ink-900">{semester.gpa.toFixed(2)}</div>
                    </div>
                    <div className="text-right">
                      <div className="text-xs text-gray-500">CGPA</div>
                      <div className="font-bold text-ink-900">{semester.cgpa.toFixed(2)}</div>
                    </div>
                    {semester.degree_classification && (
                      <span className={`px-2 py-1 text-xs font-semibold ${CLASSIFICATION_COLORS[semester.degree_classification] || 'bg-gray-100 text-gray-700'} print:bg-gray-100 print:text-gray-800`}>
                        {CLASSIFICATION_LABELS[semester.degree_classification] || semester.degree_classification}
                      </span>
                    )}
                    {isExpanded ? <ChevronUp className="w-5 h-5 text-gray-400 print:hidden" /> : <ChevronDown className="w-5 h-5 text-gray-400 print:hidden" />}
                  </div>
                </button>

                {(isExpanded || true) && (
                  <div className="border-t border-gray-100 print:border-gray-300">
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm print:text-xs">
                        <thead>
                          <tr className="bg-gray-50 border-b print:bg-gray-100">
                            <th className="text-left px-4 py-2 font-semibold text-gray-700 print:px-2 print:py-1">S/N</th>
                            <th className="text-left px-4 py-2 font-semibold text-gray-700 print:px-2 print:py-1">Code</th>
                            <th className="text-left px-4 py-2 font-semibold text-gray-700 print:px-2 print:py-1">Course Title</th>
                            <th className="text-center px-3 py-2 font-semibold text-gray-700 print:px-2 print:py-1">Units</th>
                            <th className="text-center px-3 py-2 font-semibold text-gray-700 print:px-2 print:py-1">CA</th>
                            <th className="text-center px-3 py-2 font-semibold text-gray-700 print:px-2 print:py-1">Exam</th>
                            <th className="text-center px-3 py-2 font-semibold text-gray-700 print:px-2 print:py-1">Total</th>
                            <th className="text-center px-3 py-2 font-semibold text-gray-700 print:px-2 print:py-1">Grade</th>
                            <th className="text-center px-3 py-2 font-semibold text-gray-700 print:px-2 print:py-1">GP</th>
                          </tr>
                        </thead>
                        <tbody>
                          {semester.courses.map((course, ci) => (
                            <tr key={course.id} className="border-b hover:bg-gray-50 print:hover:bg-transparent">
                              <td className="px-4 py-2 text-gray-500 print:px-2 print:py-1">{ci + 1}</td>
                              <td className="px-4 py-2 font-medium text-gray-900 print:px-2 print:py-1">{course.course_code}</td>
                              <td className="px-4 py-2 text-gray-700 print:px-2 print:py-1">{course.course_title}</td>
                              <td className="px-3 py-2 text-center print:px-2 print:py-1">{course.credit_units}</td>
                              <td className="px-3 py-2 text-center print:px-2 print:py-1">{course.assignment_score?.toFixed(1) ?? '-'}</td>
                              <td className="px-3 py-2 text-center print:px-2 print:py-1">{course.exam_score?.toFixed(1) ?? '-'}</td>
                              <td className="px-3 py-2 text-center font-medium print:px-2 print:py-1">{course.total_score?.toFixed(1) ?? '-'}</td>
                              <td className="px-3 py-2 text-center print:px-2 print:py-1">
                                <span className={`inline-block px-2 py-0.5 text-xs font-bold ${GRADE_COLORS[course.grade] || 'bg-gray-100 text-gray-600'} print:bg-gray-100 print:text-gray-800`}>
                                  {course.grade || '-'}
                                </span>
                              </td>
                              <td className="px-3 py-2 text-center font-medium print:px-2 print:py-1">{course.grade_point?.toFixed(2) ?? '-'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    <div className="px-4 py-3 bg-gray-50 border-t flex items-center justify-between text-sm print:bg-gray-100 print:px-2 print:py-1">
                      <div className="text-gray-600">
                        <span className="font-semibold">Total Credit Units:</span> {semester.courses.reduce((s, c) => s + c.credit_units, 0)}
                      </div>
                      <div className="flex items-center gap-4">
                        <div><span className="text-gray-500">GPA:</span> <span className="font-bold text-ink-900">{semester.gpa.toFixed(2)}</span></div>
                        <div><span className="text-gray-500">CGPA:</span> <span className="font-bold text-ink-900">{semester.cgpa.toFixed(2)}</span></div>
                      </div>
                    </div>
                  </div>
                )}
              </motion.div>
            );
          })}
        </div>

        {/* Summary */}
        <div className="bg-white border border-gray-100 shadow-sm p-6 mt-6 print:shadow-none print:border print:mt-4">
          <h2 className="text-lg font-bold text-gray-900 mb-4">Summary</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-gray-50 p-4 rounded">
              <div className="text-sm text-gray-500">Cumulative GPA (CGPA)</div>
              <div className="text-2xl font-bold text-ink-900">{transcript.cgpa.toFixed(2)}</div>
            </div>
            <div className="bg-gray-50 p-4 rounded">
              <div className="text-sm text-gray-500">Total Semesters</div>
              <div className="text-2xl font-bold text-ink-900">{transcript.total_semesters}</div>
            </div>
            <div className="bg-gray-50 p-4 rounded">
              <div className="text-sm text-gray-500">Total Courses</div>
              <div className="text-2xl font-bold text-ink-900">
                {transcript.semesters.reduce((sum, sem) => sum + sem.courses.length, 0)}
              </div>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="mt-8 text-center text-sm text-gray-500 print:mt-4">
          <p>This transcript is computer-generated and valid without signature.</p>
          <p className="mt-1">Bayelsa Medical University, Yenagoa | www.bmu.edu.ng</p>
        </div>
      </div>
    </>
  );
};

// Role-specific wrapper components for routing
export const StudentTranscript = () => <TranscriptView role="student" />;
export const HodTranscript = () => <TranscriptView role="hod" />;
export const DeanTranscript = () => <TranscriptView role="dean" />;
