import { useMemo, useState } from 'react';
import { Helmet } from 'react-helmet-async';
import { Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Award, BookOpen, Clock, Download, Loader2, LogOut, Search, Stethoscope, TrendingUp } from 'lucide-react';
import jsPDF from 'jspdf';
import { useAuth } from '../../contexts/useAuth';
import { apiClient } from '../../services/api';
import { useCPDCourses } from '../../services/apiHooks';

type Enrollment = {
  id: number; course_id: number; course_title: string; course_code: string; course_category: string;
  course_slug: string; course_credit_hours: number; progress_percentage: number; status: string; status_display: string;
  completed_at?: string | null; certificate_issued: boolean; enrolled_at: string;
};

const CPDLogin = () => {
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setIsLoading(true); setError('');
    try { await login(email, password); } catch (err: any) { setError(err?.response?.data?.detail || err?.response?.data?.message || 'Invalid credentials'); }
    finally { setIsLoading(false); }
  };
  return (
    <div className="min-h-screen bg-gradient-to-br from-ink-900 to-primary-600 pt-[180px] pb-12 px-4">
      <div className="max-w-md mx-auto bg-white overflow-hidden">
        <div className="bg-gradient-to-br from-ink-900 to-primary-600 p-8 text-center">
          <div className="w-16 h-16 bg-white/20 flex items-center justify-center mx-auto mb-4"><Stethoscope className="w-8 h-8 text-white" /></div>
          <h1 className="text-2xl font-bold text-white">CPD Platform</h1>
          <p className="text-white/80 mt-2">Sign in to manage your professional development</p>
        </div>
        <div className="p-8">
          {error && <div className="bg-red-50 text-red-700 p-3 text-sm mb-4">{error}</div>}
          <form onSubmit={submit} className="space-y-5">
            <div><label className="block text-sm font-medium text-gray-800 mb-2">Email</label><input type="email" value={email} onChange={e=>setEmail(e.target.value)} className="w-full px-4 py-3 border border-gray-200" required /></div>
            <div><label className="block text-sm font-medium text-gray-800 mb-2">Password</label><input type="password" value={password} onChange={e=>setPassword(e.target.value)} className="w-full px-4 py-3 border border-gray-200" required /></div>
            <button disabled={isLoading} className="w-full py-3 bg-ink-900 text-white font-semibold disabled:opacity-50">{isLoading ? 'Signing in...' : 'Sign In'}</button>
          </form>
          <div className="mt-6 text-center text-sm text-gray-800 space-y-2">
            <p><Link to="/portals/reset-password" className="hover:underline">Forgot password?</Link></p>
            <p><Link to="/portals" className="text-ink-900 font-semibold hover:underline">Back to portals</Link></p>
          </div>
        </div>
      </div>
    </div>
  );
};

const CPDDashboard = () => {
  const { user, logout } = useAuth();
  const qc = useQueryClient();
  const [tab, setTab] = useState<'overview'|'courses'|'certificates'>('overview');
  const [q, setQ] = useState('');
  const [category, setCategory] = useState('all');
  const { data: courses = [], isLoading: coursesLoading } = useCPDCourses();
  const enrollmentsQ = useQuery({ queryKey: ['cpd-enrollments'], queryFn: async () => (await apiClient.get('/auth/cpd/enrollments')).data as Enrollment[] });
  const enrollments = enrollmentsQ.data || [];
  const enroll = useMutation({
    mutationFn: async (course_id: number) => (await apiClient.post('/auth/cpd/enroll', { course_id })).data,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['cpd-enrollments'] }); },
  });
  const progress = useMutation({
    mutationFn: async ({ id, progress_percentage }: { id: number; progress_percentage: number }) => (await apiClient.put(`/auth/cpd/enrollments/${id}/progress`, { progress_percentage, status: progress_percentage >= 100 ? 'completed' : 'in_progress' })).data,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['cpd-enrollments'] }); },
  });
  const byCourse = new Set(enrollments.map(e => e.course_id));
  const totalHours = enrollments.reduce((s,e)=>s + (e.course_credit_hours || 0), 0);
  const completed = enrollments.filter(e => e.status === 'completed' || e.progress_percentage >= 100);
  const inProgress = enrollments.filter(e => e.status !== 'completed' && e.progress_percentage < 100);
  const filteredCourses = useMemo(() => courses.filter((c: any) => {
    if (category !== 'all' && c.category !== category) return false;
    const hay = `${c.title} ${c.code} ${c.description || ''}`.toLowerCase();
    return !q || hay.includes(q.toLowerCase());
  }), [courses, category, q]);

  const downloadCertificate = (e: Enrollment) => {
    const doc = new jsPDF({ orientation: 'landscape' });
    doc.setFontSize(22); doc.text('Bayelsa Medical University', 148, 30, { align: 'center' });
    doc.setFontSize(14); doc.text('Certificate of CPD Completion', 148, 45, { align: 'center' });
    doc.setFontSize(12); doc.text(`This certifies that ${user?.full_name || user?.email || 'Participant'}`, 148, 70, { align: 'center' });
    doc.text(`has completed: ${e.course_title}`, 148, 85, { align: 'center' });
    doc.text(`CPD Hours: ${e.course_credit_hours || 0}    Date: ${(e.completed_at || '').slice(0,10) || new Date().toISOString().slice(0,10)}`, 148, 100, { align: 'center' });
    doc.text(`Certificate ID: BMU-CPD-${e.id}`, 148, 115, { align: 'center' });
    doc.save(`bmu-cpd-certificate-${e.id}.pdf`);
  };

  return (
    <div className="min-h-screen bg-gray-50 pt-[180px]">
      <div className="bg-white border-b sticky top-0 z-40">
        <div className="container-custom py-4 flex items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 bg-ink-900 flex items-center justify-center"><Stethoscope className="w-6 h-6 text-white" /></div>
            <div><h1 className="text-xl font-bold text-gray-900">CPD Platform</h1><p className="text-sm text-gray-700">{user?.full_name || user?.email}</p></div>
          </div>
          <button onClick={logout} className="flex items-center gap-2 px-4 py-2 text-gray-800 hover:bg-gray-100"><LogOut className="w-5 h-5" /><span className="hidden sm:inline">Sign Out</span></button>
        </div>
      </div>
      <div className="bg-white border-b"><div className="container-custom flex gap-1">{(['overview','courses','certificates'] as const).map(t => (
        <button key={t} onClick={()=>setTab(t)} className={`px-6 py-4 text-sm font-medium capitalize border-b-2 ${tab===t?'border-ink-900 text-ink-900':'border-transparent text-gray-700'}`}>{t}</button>
      ))}</div></div>
      <div className="container-custom py-8 space-y-8">
        {tab === 'overview' && (<>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="bg-white p-6 shadow-sm"><div className="flex items-center justify-between mb-4"><div className="w-12 h-12 bg-blue-50 flex items-center justify-center"><Clock className="w-6 h-6 text-ink-900" /></div><span className="text-sm text-gray-700">CPD Hours</span></div><p className="text-3xl font-bold">{totalHours}</p><p className="text-sm text-gray-700">from completed/enrolled courses</p></div>
            <div className="bg-white p-6 shadow-sm"><div className="flex items-center justify-between mb-4"><div className="w-12 h-12 bg-purple-50 flex items-center justify-center"><BookOpen className="w-6 h-6 text-primary-600" /></div><span className="text-sm text-gray-700">Enrollments</span></div><p className="text-3xl font-bold">{enrollments.length}</p><p className="text-sm text-gray-700">{inProgress.length} in progress</p></div>
            <div className="bg-white p-6 shadow-sm"><div className="flex items-center justify-between mb-4"><div className="w-12 h-12 bg-green-50 flex items-center justify-center"><Award className="w-6 h-6 text-primary-600" /></div><span className="text-sm text-gray-700">Completed</span></div><p className="text-3xl font-bold">{completed.length}</p><p className="text-sm text-gray-700">Certificates available</p></div>
            <div className="bg-white p-6 shadow-sm"><div className="flex items-center justify-between mb-4"><div className="w-12 h-12 bg-amber-50 flex items-center justify-center"><TrendingUp className="w-6 h-6 text-amber-600" /></div><span className="text-sm text-gray-700">Progress</span></div><p className="text-3xl font-bold">{enrollments.length ? Math.round(enrollments.reduce((s,e)=>s+e.progress_percentage,0)/enrollments.length) : 0}%</p><p className="text-sm text-gray-700">average across enrollments</p></div>
          </div>
          <div className="bg-white shadow-sm overflow-hidden"><div className="p-6 border-b"><h2 className="text-xl font-bold">My Enrolled Courses</h2></div>
            <div className="divide-y">{enrollments.length === 0 ? <div className="p-6 text-gray-600">No enrollments yet. Open Courses to enroll.</div> : enrollments.map(e => (
              <div key={e.id} className="p-6 flex items-center gap-4"><div className="w-16 h-16 bg-gray-100 flex items-center justify-center"><BookOpen className="w-8 h-8 text-gray-400" /></div>
                <div className="flex-1"><h3 className="font-semibold">{e.course_title}</h3><p className="text-sm text-gray-700">{e.course_code} • {e.status_display}</p>
                  <div className="mt-2 flex items-center gap-2"><div className="flex-1 h-2 bg-gray-100 max-w-[220px]"><div className="h-full bg-ink-900" style={{width:`${e.progress_percentage}%`}} /></div><span className="text-sm text-gray-700">{e.progress_percentage}%</span></div></div>
                <div className="flex gap-2">
                  {e.progress_percentage < 100 && <button disabled={progress.isPending} onClick={()=>progress.mutate({id:e.id, progress_percentage: Math.min(100, e.progress_percentage + 25)})} className="px-4 py-2 bg-ink-900 text-white text-sm disabled:opacity-50">{e.progress_percentage===0?'Start':'Continue'}</button>}
                  {e.progress_percentage >= 100 && <button onClick={()=>downloadCertificate(e)} className="px-4 py-2 border border-gray-300 text-sm">Certificate</button>}
                </div>
              </div>
            ))}</div>
          </div>
        </>)}

        {tab === 'courses' && (<>
          <div className="bg-white p-4 shadow-sm flex flex-col md:flex-row gap-4">
            <div className="flex-1 relative"><Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" /><input value={q} onChange={e=>setQ(e.target.value)} placeholder="Search courses..." className="w-full pl-12 pr-4 py-3 border border-gray-300" /></div>
            <select value={category} onChange={e=>setCategory(e.target.value)} className="px-4 py-3 border border-gray-300"><option value="all">All Categories</option>{Array.from(new Set(courses.map((c:any)=>c.category))).map((c:any)=><option key={c} value={c}>{c}</option>)}</select>
          </div>
          {coursesLoading ? <div className="flex justify-center py-20"><Loader2 className="w-8 h-8 text-ink-900 animate-spin" /></div> : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">{filteredCourses.map((course:any) => {
              const enrolled = byCourse.has(course.id);
              return (
                <div key={course.id} className="bg-white shadow-sm overflow-hidden"><div className="h-40 bg-gradient-to-br from-ink-900 to-primary-600 flex items-center justify-center"><BookOpen className="w-16 h-16 text-white/50" /></div>
                  <div className="p-6"><div className="flex items-center justify-between mb-2"><span className="text-xs font-medium text-ink-900 bg-blue-50 px-2 py-1">{course.category_display || course.category}</span><span className="text-xs text-gray-700">{course.delivery_mode_display || course.delivery_mode}</span></div>
                    <h3 className="font-bold text-gray-900 mb-2">{course.title}</h3>
                    <p className="text-sm text-gray-700 mb-4 line-clamp-3">{course.description}</p>
                    <div className="flex items-center gap-4 text-sm text-gray-800 mb-4"><span className="flex items-center gap-1"><Clock className="w-4 h-4" />{course.duration_hours} hrs</span><span className="flex items-center gap-1"><Award className="w-4 h-4" />{course.credit_hours} credits</span></div>
                    <div className="flex items-center justify-between pt-4 border-t"><div className="text-xs text-gray-700">{course.instructor_name || 'BMU Faculty'}</div>
                      <button disabled={enrolled || enroll.isPending} onClick={()=>enroll.mutate(course.id)} className="px-4 py-2 bg-ink-900 text-white text-sm font-medium disabled:opacity-50">{enrolled ? 'Enrolled' : 'Enroll'}</button>
                    </div>
                  </div></div>
              );
            })}</div>
          )}
        </>)}

        {tab === 'certificates' && (
          <div className="bg-white shadow-sm p-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-2">Your Certificates</h2>
            <p className="text-gray-700 mb-8">Completed courses with issued certificates.</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {completed.length === 0 ? <p className="text-gray-600">No certificates yet.</p> : completed.map(e => (
                <div key={e.id} className="border p-6 flex items-center gap-4">
                  <div className="w-16 h-20 bg-gradient-to-br from-ink-900 to-primary-600 flex items-center justify-center"><Award className="w-8 h-8 text-white" /></div>
                  <div className="flex-1"><h3 className="font-semibold text-gray-900">{e.course_title}</h3><p className="text-sm text-gray-700">BMU-CPD-{e.id}</p><p className="text-sm text-gray-700">{(e.completed_at || '').slice(0,10) || 'Completed'}</p></div>
                  <button onClick={()=>downloadCertificate(e)} className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm"><Download className="w-4 h-4" />Download</button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export const CPDPlatform = () => {
  const { isAuthenticated } = useAuth();
  return (<><Helmet><title>CPD Platform | Bayelsa Medical University</title><meta name="description" content="Continuing Professional Development platform for healthcare professionals." /></Helmet>{isAuthenticated ? <CPDDashboard /> : <CPDLogin />}</>);
};
