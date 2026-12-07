import { useEffect, useState } from 'react';
import { Helmet } from 'react-helmet-async';
import { GraduationCap, Loader2, Send, CheckCircle2, AlertCircle } from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { resultApi } from '../../services/api';
import { toast } from 'react-toastify';
import { Link } from 'react-router-dom';

export const StudentGraduation = () => {
  const { user } = useAuth();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [note, setNote] = useState('');

  const load = async () => { setLoading(true); try { setData(await resultApi.getStudentGraduation()); } catch {} finally { setLoading(false); } };
  useEffect(() => { if (user?.role === 'student') load(); }, [user]);

  const apply = async () => {
    setSubmitting(true);
    try {
      const res = await resultApi.applyStudentGraduation({ student_note: note });
      if (res?.error) { toast.error(res.error); return; }
      toast.success(res?.message || 'Graduation application submitted');
      setNote(''); await load();
    } catch (e:any) { toast.error(e?.response?.data?.error || 'Failed to apply'); } finally { setSubmitting(false); }
  };

  const app = data?.application;
  return (
    <>
      <Helmet><title>Graduation | Student Portal - BMU</title></Helmet>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Graduation & Exit</h1>
        <p className="text-sm text-gray-500 mt-1">Check eligibility, apply for graduation, and track your exit workflow.</p>
      </div>
      {loading ? <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 text-primary-600 animate-spin" /></div> : !data ? <div className="bg-white p-8 border border-gray-100 text-sm text-gray-500">Unable to load graduation status.</div> : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-white p-6 shadow-sm border border-gray-100 rounded">
            <div className="flex items-center gap-3 mb-4"><div className="w-12 h-12 bg-ink-900/10 flex items-center justify-center"><GraduationCap className="w-6 h-6 text-ink-900" /></div><div><h2 className="font-bold text-gray-900">Eligibility Snapshot</h2><p className="text-xs text-gray-500">Session {data.session}</p></div></div>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between"><span className="text-gray-500">CGPA</span><span className="font-semibold">{Number(data.cgpa || 0).toFixed(2)}</span></div>
              <div className="flex justify-between"><span className="text-gray-500">Carryovers</span><span className="font-semibold">{data.carryovers ?? 0}</span></div>
              <div className="flex justify-between"><span className="text-gray-500">Published courses</span><span className="font-semibold">{data.total_courses ?? 0}</span></div>
              <div className="flex justify-between items-center"><span className="text-gray-500">Eligible</span><span className={`px-2 py-1 text-xs font-semibold ${data.is_eligible ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700'}`}>{data.is_eligible ? 'Eligible' : 'Not yet eligible'}</span></div>
            </div>
            <div className="mt-5 p-3 bg-gray-50 text-xs text-gray-600">Eligibility is based on published results: CGPA &ge; 1.00 and no outstanding carryovers (F/E). Final approval is by Registry/Senate.</div>
          </div>
          <div className="lg:col-span-2 space-y-6">
            <div className="bg-white p-6 shadow-sm border border-gray-100 rounded">
              <h3 className="font-bold text-gray-900 mb-3">Graduation Application</h3>
              {app ? (
                <div className="space-y-3">
                  <div className="flex items-center gap-2">{app.status === 'approved' ? <CheckCircle2 className="w-5 h-5 text-green-600" /> : app.status === 'rejected' ? <AlertCircle className="w-5 h-5 text-red-600" /> : <Loader2 className="w-5 h-5 text-amber-600" />}<span className="text-sm font-medium text-gray-900 capitalize">Status: {String(app.status).replace('_',' ')}</span></div>
                  <p className="text-sm text-gray-500">Submitted {app.requested_at ? new Date(app.requested_at).toLocaleString() : ''}</p>
                  {app.student_note && <p className="text-sm text-gray-700"><span className="font-medium">Your note:</span> {app.student_note}</p>}
                  {app.admin_notes && <p className="text-sm text-gray-700"><span className="font-medium">Registry note:</span> {app.admin_notes}</p>}
                  {app.status === 'approved' && <div className="p-3 bg-green-50 border border-green-200 text-sm text-green-800">Graduation approved. Complete final/exit clearance and transcript request, then proceed to alumni services.</div>}
                </div>
              ) : (
                <div className="space-y-3">
                  <p className="text-sm text-gray-500">No graduation application submitted for {data.session}.</p>
                  <textarea value={note} onChange={(e)=>setNote(e.target.value)} rows={3} placeholder="Optional note to Registry (e.g. name confirmation)" className="w-full px-3 py-2 border border-gray-200 text-sm" />
                  <button onClick={apply} disabled={submitting} className="inline-flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium disabled:opacity-50">{submitting ? <Loader2 className="w-4 h-4 animate-spin"/> : <Send className="w-4 h-4"/>}Apply for Graduation</button>
                  {!data.is_eligible && <p className="text-xs text-amber-700">You can still submit an application, but Registry will verify eligibility before approval.</p>}
                </div>
              )}
            </div>
            <div className="bg-white p-6 shadow-sm border border-gray-100 rounded">
              <h3 className="font-bold text-gray-900 mb-3">Exit Checklist</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
                <Link to="/portals/student/clearance" className="p-3 border border-gray-100 hover:border-ink-900 transition"><div className="font-medium text-gray-900">Final/Exit Clearance</div><div className="text-xs text-gray-500">Request and track departmental/registry clearance.</div></Link>
                <Link to="/portals/student/transcript" className="p-3 border border-gray-100 hover:border-ink-900 transition"><div className="font-medium text-gray-900">Transcript Request</div><div className="text-xs text-gray-500">Request official transcript for NYSC/employment.</div></Link>
                <Link to="/portals/student/results" className="p-3 border border-gray-100 hover:border-ink-900 transition"><div className="font-medium text-gray-900">Results & CGPA</div><div className="text-xs text-gray-500">Confirm published results and carryovers.</div></Link>
                <Link to="/portals/alumni" className="p-3 border border-gray-100 hover:border-ink-900 transition"><div className="font-medium text-gray-900">Alumni Services</div><div className="text-xs text-gray-500">After approval, transition to alumni records/services.</div></Link>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
