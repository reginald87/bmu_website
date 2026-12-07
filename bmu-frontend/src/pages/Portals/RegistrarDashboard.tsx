import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Link, Navigate } from 'react-router-dom';
import { Users, ChevronRight, BarChart3, Award, Calendar, ClipboardList, FileText, Loader2 } from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { apiClient, resultApi } from '../../services/api';
import { DashboardLayout } from '../../components/dashboard/DashboardLayout';

export const RegistrarDashboard = () => {
  const { isAuthenticated, user } = useAuth();
  const [data, setData] = useState<any>(null);
  const [transcriptRequests, setTranscriptRequests] = useState<any[]>([]);
  const [clearanceRequests, setClearanceRequests] = useState<any[]>([]);
  const [gradApps, setGradApps] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [d, t, c, g] = await Promise.all([
        apiClient.get('/auth/registrar/dashboard').then(r=>r.data).catch(()=>null),
        resultApi.getAdminTranscriptRequests().catch(()=>[]),
        resultApi.getAdminClearanceRequests().catch(()=>[]),
        resultApi.getAdminGraduationApplications().catch(()=>[]),
      ]);
      setData(d); setTranscriptRequests(t as any[]); setClearanceRequests(c as any[]); setGradApps(g as any[]);
    } finally { setLoading(false); }
  };
  useEffect(() => { if (isAuthenticated) loadAll(); }, [isAuthenticated]);

  if (!isAuthenticated || !['admin','staff','registrar','hod','bursary','dean','faculty'].includes(user?.role || '')) return <Navigate to="/portals/login" replace />;
  const role = user?.role || '';
  const allowedOffices = role === 'bursary' ? ['bursary'] : role === 'hod' ? ['department'] : role === 'dean' ? ['department','hostel'] : role === 'faculty' ? ['department'] : ['department','bursary','library','hostel','registry'];
  const act = async (key:string, fn:()=>Promise<any>) => { setBusy(key); try { await fn(); await loadAll(); } finally { setBusy(null); } };
  const stats = [
    { label: 'Enrolled Students', value: data?.enrolled_students?.toLocaleString() ?? 0, icon: Users, color: 'var(--color-primary-600)' },
    { label: 'Active Sessions', value: data?.active_sessions ?? 0, icon: Calendar, color: 'var(--color-ink-900)' },
    { label: 'Pending Registrations', value: data?.pending_registrations ?? 0, icon: ClipboardList, color: 'var(--color-primary-600)' },
    { label: 'Completed Registrations', value: data?.completed_registrations ?? 0, icon: FileText, color: 'var(--color-ink-900)' },
  ];

  return (
    <DashboardLayout title="Registrar Dashboard" subtitle="Office of the Registrar | Bayelsa Medical University" icon={ClipboardList} stats={stats}
      notifications={[{ title: 'Pending Registrations', desc: `${data?.pending_registrations || 0} students awaiting registration approval`, time: 'Today', type: 'warning' }, { title: 'Completed Registrations', desc: `${data?.completed_registrations || 0} registrations fully processed`, time: 'Current', type: 'success' }]}
      importantDates={[{ label: 'Registration Deadline', date: 'Feb 28' }, { label: 'Late Registration Closes', date: 'Mar 10' }, { label: 'Transcript Processing', date: '5-7 days' }]}>
      <div>
        <h2 className="text-xl font-bold text-gray-900 mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[
            { title: 'Analytics Dashboard', desc: 'Academic analytics overview', link: '/portals/admin/analytics', icon: BarChart3 },
            { title: 'Batch Publish', desc: 'Publish approved results', link: '/portals/admin/batch-publish', icon: Award },
            { title: 'Defaulter Report', desc: 'Fee defaulters report', link: '/portals/admin/defaulter-report', icon: FileText },
            { title: 'Graduation List', desc: 'Review eligible graduates', link: '#', icon: Award },
          ].map((item, i) => (
            <motion.div key={item.title} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}>
              <Link to={item.link} className="flex items-start gap-4 p-4 bg-white shadow-sm border border-gray-100 hover:border-ink-900 transition group">
                <div className="w-12 h-12 bg-ink-900/10 flex items-center justify-center flex-shrink-0 group-hover:bg-ink-900/20 transition"><item.icon className="w-6 h-6 text-ink-900" /></div>
                <div className="flex-1"><h3 className="font-semibold text-gray-900 group-hover:text-ink-900 transition">{item.title}</h3><p className="text-sm text-gray-500">{item.desc}</p></div>
                <ChevronRight className="w-5 h-5 text-gray-400 group-hover:text-ink-900 transition" />
              </Link>
            </motion.div>
          ))}
        </div>
      </div>

      <div>
        <h2 className="text-xl font-bold text-gray-900 mb-4">Transcript Requests</h2>
        <div className="bg-white shadow-sm border border-gray-100">
          {loading ? <div className="p-6 text-sm text-gray-500 flex items-center gap-2"><Loader2 className="w-4 h-4 animate-spin"/>Loading...</div> : transcriptRequests.length === 0 ? <div className="p-6 text-sm text-gray-500">No transcript requests.</div> : transcriptRequests.slice(0,8).map((r:any,i:number)=>(
            <div key={r.id} className={`p-4 ${i!==Math.min(transcriptRequests.length,8)-1?'border-b':''}`}>
              <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-3">
                <div><h3 className="font-semibold text-gray-900 text-sm">{r.student_name||'Student'} {r.student_matric? <span className="text-gray-400 font-normal">({r.student_matric})</span>:null}</h3><p className="text-xs text-gray-500">{r.purpose}  {r.copies} cop{r.copies===1?'y':'ies'}  {r.delivery_method}</p><p className="text-xs text-gray-400 mt-1">{new Date(r.requested_at).toLocaleString()} {r.payment_reference ? `  Ref: ${r.payment_reference}` : ''}</p>{r.attachment_url && <a className="text-xs text-ink-900 underline" href={r.attachment_url} target="_blank" rel="noreferrer">View attachment</a>}</div>
                <div className="flex items-center gap-2 flex-wrap"><span className="inline-block px-2 py-1 text-xs font-medium bg-gray-100 text-gray-700">{r.status}</span><span className="inline-block px-2 py-1 text-xs font-medium bg-gray-100 text-gray-700">pay: {r.payment_status || 'unpaid'}</span>
                  <button disabled={busy===`t-${r.id}-pp`} onClick={()=>act(`t-${r.id}-pp`,()=>resultApi.updateTranscriptRequestStatus(r.id,{status:r.status, payment_status:'paid'}))} className="px-2 py-1 text-xs border border-green-300 text-green-700">Mark Paid</button>
                  <button disabled={busy===`t-${r.id}-p`} onClick={()=>act(`t-${r.id}-p`,()=>resultApi.updateTranscriptRequestStatus(r.id,{status:'processing'}))} className="px-2 py-1 text-xs border border-gray-300">Processing</button>
                  <button disabled={busy===`t-${r.id}-r`} onClick={()=>act(`t-${r.id}-r`,()=>resultApi.updateTranscriptRequestStatus(r.id,{status:'ready'}))} className="px-2 py-1 text-xs border border-green-300 text-green-700">Ready</button>
                  <button disabled={busy===`t-${r.id}-d`} onClick={()=>act(`t-${r.id}-d`,()=>resultApi.updateTranscriptRequestStatus(r.id,{status:'delivered'}))} className="px-2 py-1 text-xs border border-ink-900/30">Delivered</button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div>
          <h2 className="text-xl font-bold text-gray-900 mb-4">Clearance Requests</h2>
          <div className="bg-white shadow-sm border border-gray-100">
            {clearanceRequests.length===0 ? <div className="p-6 text-sm text-gray-500">No clearance requests.</div> : clearanceRequests.slice(0,8).map((r:any,i:number)=>(
              <div key={r.id} className={`p-4 ${i!==Math.min(clearanceRequests.length,8)-1?'border-b':''}`}>
                <div className="flex items-start justify-between gap-3"><div><div className="font-semibold text-sm text-gray-900">{r.student_name} <span className="text-gray-400 font-normal">({r.student_matric||'-'})</span></div><div className="text-xs text-gray-500 capitalize">{String(r.request_type).replace('_',' ')}  {r.session} {r.semester}</div></div><span className="text-xs px-2 py-1 bg-gray-100">{r.status}</span></div>
                <div className="flex gap-2 mt-2 flex-wrap">
                  {allowedOffices.map((office) => {
                    const s = (r.signoffs || []).find((x:any)=>x.office===office);
                    const label = s?.office_label || office;
                    const st = s?.status || 'pending';
                    return <button key={office} disabled={busy===`c-${r.id}-${office}`} onClick={()=>act(`c-${r.id}-${office}`,()=>resultApi.updateClearanceSignoff(r.id,{office,status: st==='approved' ? 'pending' : 'approved'}))} className={`px-2 py-1 text-xs border ${st==='approved'?'border-green-300 text-green-700 bg-green-50':st==='rejected'?'border-red-300 text-red-700':'border-gray-200 text-gray-700'}`}>{label}: {st}</button>;
                  })}
                </div>
                <div className="flex gap-2 mt-2 flex-wrap">
                  {allowedOffices.map((office) => (
                    <button key={`${office}-rej`} disabled={busy===`c-${r.id}-${office}-rej`} onClick={()=>act(`c-${r.id}-${office}-rej`,()=>resultApi.updateClearanceSignoff(r.id,{office,status:'rejected',notes:`Rejected by ${role || 'reviewer'}`}))} className="px-2 py-1 text-xs border border-red-300 text-red-700">Reject {office}</button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
        <div>
          <h2 className="text-xl font-bold text-gray-900 mb-4">Graduation Applications</h2>
          <div className="bg-white shadow-sm border border-gray-100">
            {gradApps.length===0 ? <div className="p-6 text-sm text-gray-500">No graduation applications.</div> : gradApps.slice(0,8).map((r:any,i:number)=>(
              <div key={r.id} className={`p-4 ${i!==Math.min(gradApps.length,8)-1?'border-b':''}`}>
                <div className="flex items-start justify-between gap-3"><div><div className="font-semibold text-sm text-gray-900">{r.student_name} <span className="text-gray-400 font-normal">({r.student_matric||'-'})</span></div><div className="text-xs text-gray-500">{r.session} • CGPA {Number(r.cgpa||0).toFixed(2)} • Carryovers {r.carryovers}</div></div><span className={`text-xs px-2 py-1 ${r.is_eligible?'bg-green-100 text-green-700':'bg-amber-100 text-amber-700'}`}>{r.is_eligible?'Eligible':'Not eligible'}</span></div>
                <div className="flex gap-2 mt-2 flex-wrap items-center"><span className="text-xs px-2 py-1 bg-gray-100">{r.status}</span>
                  <button disabled={busy===`g-${r.id}-a`} onClick={()=>act(`g-${r.id}-a`,()=>resultApi.updateGraduationApplicationStatus(r.id,{status:'approved'}))} className="px-2 py-1 text-xs border border-green-300 text-green-700">Approve</button>
                  <button disabled={busy===`g-${r.id}-r`} onClick={()=>act(`g-${r.id}-r`,()=>resultApi.updateGraduationApplicationStatus(r.id,{status:'rejected'}))} className="px-2 py-1 text-xs border border-red-300 text-red-700">Reject</button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
