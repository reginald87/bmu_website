import { useEffect, useMemo, useState } from 'react';
import { Helmet } from 'react-helmet-async';
import { Link, useSearchParams } from 'react-router-dom';
import { Loader2, Printer, ArrowLeft } from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { resultApi } from '../../services/api';

interface ClearanceItem { title: string; status: 'complete' | 'pending'; detail: string; }
interface ClearanceSignoff { office: string; office_label: string; status: string; notes: string; reviewed_by?: string; reviewed_at?: string; }
interface ClearanceRequest { id: number; request_type: string; session: string; semester: string; status: string; student_note: string; admin_notes: string; requested_at: string; signoffs?: ClearanceSignoff[]; }
interface StudentInfo { name: string; email: string; matric_number: string; program: string; department: string; faculty: string; level?: number | null; }
interface ClearanceData { academic_year: string; semester: string; items: ClearanceItem[]; requests: ClearanceRequest[]; student?: StudentInfo; }

const officeNote = (office: string) => {
  switch (office) {
    case 'department': return 'Confirm departmental obligations, project/records, and unit compliance.';
    case 'bursary': return 'Confirm no outstanding fees/charges for the session.';
    case 'library': return 'Confirm no outstanding books/fines.';
    case 'hostel': return 'Confirm hostel dues/keys/property return (if applicable).';
    case 'registry': return 'Final registry confirmation and clearance issuance.';
    default: return 'Confirm clearance requirements.';
  }
};

export const StudentClearancePrint = () => {
  const { user } = useAuth();
  const [params] = useSearchParams();
  const [data, setData] = useState<ClearanceData | null>(null);
  const [loading, setLoading] = useState(true);
  const requestId = Number(params.get('request') || 0);
  const office = (params.get('office') || '').toLowerCase();

  useEffect(() => {
    if (user?.role !== 'student') return;
    (async () => { setLoading(true); try { setData(await resultApi.getStudentClearance()); } finally { setLoading(false); } })();
  }, [user]);

  const request = useMemo(() => {
    const reqs = data?.requests || [];
    return reqs.find(r => r.id === requestId) || reqs[0] || null;
  }, [data, requestId]);

  const signoffs = useMemo(() => {
    const list = request?.signoffs || [];
    return office ? list.filter(s => s.office === office) : list;
  }, [request, office]);

  if (loading) return <div className="flex items-center justify-center py-20"><Loader2 className="w-8 h-8 text-primary-600 animate-spin" /></div>;
  if (!data || !request) return <div className="bg-white p-8 border border-gray-100"><p className="text-gray-700">No clearance request found to print.</p><Link to="/portals/student/clearance" className="text-primary-600 text-sm mt-3 inline-block">Back to clearance</Link></div>;

  const student = data.student;
  const title = office ? `${(signoffs[0]?.office_label || office).toUpperCase()} CLEARANCE FORM` : 'STUDENT CLEARANCE FORM';

  return (
    <>
      <Helmet><title>Printable Clearance Form | BMU</title></Helmet>
      <div className="mb-4 flex items-center justify-between gap-3 print:hidden">
        <div>
          <Link to="/portals/student/clearance" className="inline-flex items-center gap-1 text-sm text-gray-600 hover:text-gray-900"><ArrowLeft className="w-4 h-4" />Back to clearance</Link>
          <p className="text-xs text-gray-500 mt-1">Printable template for manual office signoff (NYSC/signoff remains manual).</p>
        </div>
        <button onClick={() => window.print()} className="inline-flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm"><Printer className="w-4 h-4" />Print</button>
      </div>

      <div className="bg-white border border-gray-300 p-6 md:p-8 print:border-0 print:p-0 print:shadow-none text-gray-900">
        <div className="text-center border-b-2 border-gray-800 pb-4 mb-5">
          <div className="text-sm font-semibold tracking-wide">BAYELSA MEDICAL UNIVERSITY, YENAGOA</div>
          <div className="text-xs text-gray-600 mt-1">Office of the Registrar / Student Clearance Workflow</div>
          <h1 className="text-xl font-bold mt-3">{title}</h1>
          <p className="text-xs text-gray-600 mt-1 capitalize">{request.request_type.replace('_',' ')} clearance • {request.session} • {request.semester} semester</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-x-8 gap-y-2 text-sm mb-5">
          <div><span className="text-gray-500">Student Name:</span> <span className="font-semibold">{student?.name || user?.full_name || ''}</span></div>
          <div><span className="text-gray-500">Matric Number:</span> <span className="font-semibold">{student?.matric_number || '________________'}</span></div>
          <div><span className="text-gray-500">Programme:</span> <span className="font-semibold">{student?.program || '________________'}</span></div>
          <div><span className="text-gray-500">Department:</span> <span className="font-semibold">{student?.department || '________________'}</span></div>
          <div><span className="text-gray-500">Faculty:</span> <span className="font-semibold">{student?.faculty || '________________'}</span></div>
          <div><span className="text-gray-500">Level:</span> <span className="font-semibold">{student?.level ?? '____'}</span></div>
          <div><span className="text-gray-500">Request ID:</span> <span className="font-semibold">CLR-{request.id}</span></div>
          <div><span className="text-gray-500">Request Date:</span> <span className="font-semibold">{new Date(request.requested_at).toLocaleDateString()}</span></div>
        </div>

        <div className="mb-5">
          <h2 className="text-sm font-bold uppercase tracking-wide mb-2">Checklist (System Record)</h2>
          <table className="w-full text-sm border border-gray-300 border-collapse">
            <thead><tr className="bg-gray-50"><th className="border border-gray-300 px-2 py-1 text-left">Requirement</th><th className="border border-gray-300 px-2 py-1 text-left">Status</th><th className="border border-gray-300 px-2 py-1 text-left">Detail</th></tr></thead>
            <tbody>{data.items.map(item => (
              <tr key={item.title}>
                <td className="border border-gray-300 px-2 py-1">{item.title}</td>
                <td className="border border-gray-300 px-2 py-1">{item.status === 'complete' ? 'Cleared' : 'Pending'}</td>
                <td className="border border-gray-300 px-2 py-1">{item.detail}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>

        <div className="mb-5">
          <h2 className="text-sm font-bold uppercase tracking-wide mb-2">{office ? 'Office Signoff' : 'Office Signoffs'}</h2>
          <table className="w-full text-sm border border-gray-300 border-collapse">
            <thead><tr className="bg-gray-50"><th className="border border-gray-300 px-2 py-1 text-left">Office</th><th className="border border-gray-300 px-2 py-1 text-left">System Status</th><th className="border border-gray-300 px-2 py-1 text-left">Manual Decision</th><th className="border border-gray-300 px-2 py-1 text-left">Officer Name / Signature / Date</th></tr></thead>
            <tbody>{(signoffs.length ? signoffs : (request.signoffs || [])).map(s => (
              <tr key={s.office}>
                <td className="border border-gray-300 px-2 py-2 align-top"><div className="font-medium">{s.office_label}</div><div className="text-[11px] text-gray-600 mt-1">{officeNote(s.office)}</div></td>
                <td className="border border-gray-300 px-2 py-2 align-top capitalize">{s.status.replace('_',' ')}</td>
                <td className="border border-gray-300 px-2 py-2 align-top">[ ] Cleared &nbsp;&nbsp; [ ] Not Cleared</td>
                <td className="border border-gray-300 px-2 py-2 align-top"><div className="h-10"></div><div className="border-t border-gray-400 pt-1 text-[11px] text-gray-500">Name / Signature / Date / Stamp</div></td>
              </tr>
            ))}</tbody>
          </table>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm mt-8">
          <div>
            <div className="border-t border-gray-500 pt-2 mt-10">Student Signature / Date</div>
          </div>
          <div>
            <div className="border-t border-gray-500 pt-2 mt-10">Registry Officer (Final) / Date / Stamp</div>
          </div>
        </div>

        <p className="text-[11px] text-gray-500 mt-6">Note: This printed form supports manual office processing. System signoff status may be updated separately by authorized officers.</p>
      </div>
    </>
  );
};
