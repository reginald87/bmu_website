import { useState, useEffect } from 'react';
import { Helmet } from 'react-helmet-async';
import { ShieldCheck, CheckCircle2, XCircle, Loader2, Send, Printer } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../contexts/useAuth';
import { resultApi } from '../../services/api';
import { toast } from 'react-toastify';

interface ClearanceItem { title: string; status: 'complete' | 'pending'; detail: string; }
interface ClearanceSignoff { office: string; office_label: string; status: string; notes: string; reviewed_by?: string; reviewed_at?: string; }
interface ClearanceRequest { id: number; request_type: string; session: string; semester: string; status: string; student_note: string; admin_notes: string; requested_at: string; signoffs?: ClearanceSignoff[]; }
interface ClearanceData { academic_year: string; semester: string; completed: number; total: number; items: ClearanceItem[]; eligible: boolean; requests: ClearanceRequest[]; }

export const StudentClearance = () => {
  const { user } = useAuth();
  const [data, setData] = useState<ClearanceData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [submitting, setSubmitting] = useState<'semester'|'final'|null>(null);

  const load = async () => {
    setIsLoading(true);
    try { setData(await resultApi.getStudentClearance()); } catch {} finally { setIsLoading(false); }
  };
  useEffect(() => { if (user?.role === 'student') load(); }, [user]);

  const submit = async (request_type: 'semester'|'final') => {
    setSubmitting(request_type);
    try {
      const res = await resultApi.createClearanceRequest({ request_type });
      if (res?.error) { toast.error(res.error); return; }
      toast.success(res?.message || 'Clearance request submitted');
      await load();
    } catch (e:any) { toast.error(e?.response?.data?.error || 'Failed to submit request'); }
    finally { setSubmitting(null); }
  };

  const percentage = data && data.total > 0 ? Math.round((data.completed / data.total) * 100) : 0;
  const hasActive = (type:string) => (data?.requests || []).some(r => r.request_type===type && ['pending','in_review','approved'].includes(r.status) && r.session===data?.academic_year && r.semester===data?.semester);

  return (
    <>
      <Helmet><title>Clearance | Student Portal - BMU</title></Helmet>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Semester / Exit Clearance</h1>
        <p className="text-sm text-gray-500 mt-1">{data ? `${data.academic_year} - ${data.semester} semester` : 'Loading...'}</p>
      </div>
      {isLoading ? <div className="flex items-center justify-center py-20"><Loader2 className="w-8 h-8 text-primary-600 animate-spin" /></div>
      : !data ? <div className="bg-white p-10 text-center shadow-sm border border-gray-100 rounded"><ShieldCheck className="w-12 h-12 text-primary-600/40 mx-auto mb-4" /><p className="text-gray-600">Unable to load clearance status.</p></div>
      : <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="space-y-6">
            <div className="bg-white p-6 shadow-sm border border-gray-100 rounded">
              <h3 className="font-bold text-gray-900 mb-4">Overall Progress</h3>
              <div className="flex items-center justify-center py-6"><div className="relative w-36 h-36">
                <svg className="w-36 h-36 -rotate-90" viewBox="0 0 36 36"><circle cx="18" cy="18" r="15.9" fill="none" stroke="#f1f0f2" strokeWidth="3" /><circle cx="18" cy="18" r="15.9" fill="none" stroke="#A51C30" strokeWidth="3" strokeDasharray={`${percentage}, 100`} strokeLinecap="round" /></svg>
                <div className="absolute inset-0 flex items-center justify-center"><div className="text-center"><div className="text-3xl font-bold text-gray-900">{percentage}%</div><div className="text-xs text-gray-500">{data.completed} of {data.total} cleared</div></div></div>
              </div></div>
            </div>
            <div className="bg-white p-6 shadow-sm border border-gray-100 rounded">
              <h3 className="font-bold text-gray-900 mb-2">Request Clearance</h3>
              <p className="text-xs text-gray-500 mb-4">Submit after all checklist items are complete. Admin/Registry reviews the request.</p>
              <div className="space-y-2">
                <button disabled={!data.eligible || !!hasActive('semester') || submitting!==null} onClick={() => submit('semester')} className="w-full inline-flex items-center justify-center gap-2 px-3 py-2 bg-ink-900 text-white text-sm disabled:opacity-50">{submitting==='semester'?<Loader2 className="w-4 h-4 animate-spin"/>:<Send className="w-4 h-4"/>}Request Semester Clearance</button>
                <button disabled={!data.eligible || !!hasActive('final') || submitting!==null} onClick={() => submit('final')} className="w-full inline-flex items-center justify-center gap-2 px-3 py-2 border border-ink-900 text-ink-900 text-sm disabled:opacity-50">{submitting==='final'?<Loader2 className="w-4 h-4 animate-spin"/>:<Send className="w-4 h-4"/>}Request Final/Exit Clearance</button>
              </div>
              {!data.eligible && <p className="text-xs text-amber-700 mt-3">Complete all checklist requirements before requesting clearance.</p>}
            </div>
          </div>
          <div className="lg:col-span-2 space-y-6">
            <div className="bg-white p-6 shadow-sm border border-gray-100 rounded">
              <h3 className="font-bold text-gray-900 mb-4">Clearance Checklist</h3>
              <div className="space-y-3">{data.items.map((item) => (
                <div key={item.title} className="flex items-start gap-3 p-4 border border-gray-100">
                  {item.status === 'complete' ? <CheckCircle2 className="w-6 h-6 text-green-600 flex-shrink-0" /> : <XCircle className="w-6 h-6 text-gray-300 flex-shrink-0" />}
                  <div><div className="font-semibold text-gray-900 text-sm">{item.title}</div><div className="text-xs text-gray-500">{item.detail}</div></div>
                  <span className={`ml-auto text-xs font-medium px-2 py-1 ${item.status === 'complete' ? 'bg-green-50 text-green-700' : 'bg-gray-100 text-gray-500'}`}>{item.status === 'complete' ? 'Cleared' : 'Pending'}</span>
                </div>))}
              </div>
            </div>
            <div className="bg-white p-6 shadow-sm border border-gray-100 rounded">
              <h3 className="font-bold text-gray-900 mb-4">My Clearance Requests</h3>
              {data.requests?.length ? <div className="space-y-3">{data.requests.map(r => (
                <div key={r.id} className="border border-gray-100 p-3">
                  <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-2">
                    <div><div className="text-sm font-medium text-gray-900 capitalize">{r.request_type.replace('_',' ')} clearance</div><div className="text-xs text-gray-500">{r.session} {r.semester}  {new Date(r.requested_at).toLocaleString()}</div>{r.admin_notes && <div className="text-xs text-gray-600 mt-1">Admin note: {r.admin_notes}</div>}</div>
                    <span className={`inline-flex px-2 py-1 text-xs font-semibold rounded ${r.status==='approved'?'bg-green-100 text-green-700':r.status==='rejected'||r.status==='cancelled'?'bg-red-100 text-red-700':r.status==='in_review'?'bg-blue-100 text-blue-700':'bg-amber-100 text-amber-700'}`}>{r.status.replace('_',' ')}</span>
                  </div>
                  {r.signoffs?.length ? <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2">{r.signoffs.map(s => (
                    <div key={s.office} className="text-xs border border-gray-100 p-2 flex items-center justify-between gap-2"><span className="text-gray-700">{s.office_label}</span><div className="flex items-center gap-2"><span className={`px-2 py-0.5 rounded ${s.status==='approved'?'bg-green-100 text-green-700':s.status==='rejected'?'bg-red-100 text-red-700':'bg-amber-100 text-amber-700'}`}>{s.status}</span><Link to={`/portals/student/clearance/print?request=${r.id}&office=${s.office}`} className="text-ink-900 underline">Print</Link></div></div>
                  ))}</div> : null}
                  <div className="mt-3"><Link to={`/portals/student/clearance/print?request=${r.id}`} className="inline-flex items-center gap-1 text-xs text-primary-700 hover:underline"><Printer className="w-3 h-3" />Print full clearance form</Link></div>
                </div>
              ))}</div> : <p className="text-sm text-gray-500">No clearance requests yet.</p>}
            </div>
          </div>
        </div>}
    </>
  );
};
