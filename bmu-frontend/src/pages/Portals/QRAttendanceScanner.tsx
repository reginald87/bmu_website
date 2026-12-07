import { useState, useEffect, useRef } from 'react';
import { Helmet } from 'react-helmet-async';
import { Navigate } from 'react-router-dom';
import { Camera, X, CheckCircle, AlertCircle, BarChart3, Loader2 } from 'lucide-react';
import { Html5Qrcode } from 'html5-qrcode';
import { useAuth } from '../../contexts/useAuth';
import { apiClient } from '../../services/api';

interface AttendanceStat {
  course_id: number;
  course_code: string;
  course_title: string;
  total_sessions: number;
  attended: number;
  percentage: number;
}

export const QRAttendanceScanner = () => {
  const { isAuthenticated, user } = useAuth();
  const [scanning, setScanning] = useState(false);
  const [result, setResult] = useState<{ success: boolean; message: string } | null>(null);
  const [stats, setStats] = useState<AttendanceStat[]>([]);
  const [statsLoading, setStatsLoading] = useState(false);
  const [session, setSession] = useState('');
  const [semester, setSemester] = useState('');
  const scannerRef = useRef<Html5Qrcode | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const loadStats = async (s = session, sem = semester) => {
    setStatsLoading(true);
    try {
      const params: Record<string, string> = {};
      if (s.trim()) params.session = s.trim();
      if (sem) params.semester = sem;
      const res = await apiClient.get('/auth/student/attendance', { params });
      setStats(Array.isArray(res.data) ? res.data : []);
    } catch {
      setStats([]);
    } finally {
      setStatsLoading(false);
    }
  };

  useEffect(() => {
    loadStats('', '');
    return () => {
      if (scannerRef.current) {
        scannerRef.current.stop().catch(() => {});
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const startScanning = async () => {
    setResult(null);
    setScanning(true);
    try {
      const scanner = new Html5Qrcode('qr-reader');
      scannerRef.current = scanner;
      await scanner.start(
        { facingMode: 'environment' },
        { fps: 10, qrbox: { width: 250, height: 250 } },
        async (decodedText) => {
          await scanner.stop();
          setScanning(false);
          const token = decodedText.split('/').pop() || decodedText;
          try {
            const res = await apiClient.post(`/auth/attendance/scan/${token}`);
            setResult({ success: true, message: res.data.message || 'Attendance recorded successfully!' });
            loadStats();
          } catch (err) {
            const e = err as { response?: { data?: { error?: string; detail?: string } } };
            setResult({ success: false, message: e.response?.data?.error || e.response?.data?.detail || 'Failed to record attendance' });
          }
        },
        () => {}
      );
    } catch {
      setScanning(false);
      setResult({ success: false, message: 'Camera access denied or not available' });
    }
  };

  const stopScanning = async () => {
    if (scannerRef.current) {
      await scannerRef.current.stop().catch(() => {});
      scannerRef.current = null;
    }
    setScanning(false);
  };

  if (!isAuthenticated || user?.role !== 'student') {
    return <Navigate to="/portals" replace />;
  }

  return (
    <>
      <Helmet><title>QR Attendance | Bayelsa Medical University</title></Helmet>
      <div>
          <div className="max-w-md mx-auto">
            <div className="bg-white p-6 shadow-sm border border-gray-100 text-center">
              <div ref={containerRef}>
                <div id="qr-reader" className="mx-auto" style={{ maxWidth: 300 }} />
              </div>

              {!scanning && !result && (
                <button onClick={startScanning} className="mt-4 px-6 py-3 bg-ink-900 text-white font-medium hover:bg-ink-900/90 transition flex items-center gap-2 mx-auto">
                  <Camera className="w-5 h-5" /> Start Scanning
                </button>
              )}

              {scanning && (
                <button onClick={stopScanning} className="mt-4 px-6 py-3 bg-red-600 text-white font-medium hover:bg-red-700 transition flex items-center gap-2 mx-auto">
                  <X className="w-5 h-5" /> Stop Scanner
                </button>
              )}

              {result && (
                <div className={`mt-6 p-4 ${result.success ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'} border`}>
                  <div className="flex items-center gap-2 mb-1">
                    {result.success ? <CheckCircle className="w-5 h-5 text-green-600" /> : <AlertCircle className="w-5 h-5 text-red-600" />}
                    <span className={`font-medium ${result.success ? 'text-green-800' : 'text-red-800'}`}>
                      {result.success ? 'Success' : 'Error'}
                    </span>
                  </div>
                  <p className={`text-sm ${result.success ? 'text-green-700' : 'text-red-700'}`}>{result.message}</p>
                  <button onClick={() => setResult(null)} className="mt-3 text-sm text-ink-900 underline">
                    Scan Again
                  </button>
                </div>
              )}
            </div>

            <div className="mt-6 bg-white p-4 shadow-sm border border-gray-100">
              <h3 className="font-bold text-gray-900 text-sm mb-2">Instructions</h3>
              <ul className="text-xs text-gray-500 space-y-1">
                <li>• Click "Start Scanning" to activate your camera</li>
                <li>• Point the camera at the QR code displayed by your lecturer</li>
                <li>• Wait for confirmation that attendance has been recorded</li>
                <li>• You can scan multiple sessions in a day</li>
              </ul>
            </div>
          </div>

          <div className="max-w-3xl mx-auto mt-6">
            <div className="bg-white p-6 shadow-sm border border-gray-100">
              <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-3 mb-4">
                <div className="flex items-center gap-2">
                  <BarChart3 className="w-5 h-5 text-gray-700" />
                  <h2 className="text-lg font-bold text-gray-900">My Attendance</h2>
                </div>
                <div className="flex flex-wrap gap-2">
                  <input value={session} onChange={(e) => setSession(e.target.value)} placeholder="Session e.g. 2025/2026" className="px-3 py-2 border border-gray-200 text-sm w-44" />
                  <select value={semester} onChange={(e) => setSemester(e.target.value)} className="px-3 py-2 border border-gray-200 text-sm bg-white">
                    <option value="">Current semester</option>
                    <option value="first">First</option>
                    <option value="second">Second</option>
                  </select>
                  <button onClick={() => loadStats()} className="px-3 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90">Load</button>
                </div>
              </div>
              {statsLoading ? (
                <div className="text-sm text-gray-500 flex items-center gap-2"><Loader2 className="w-4 h-4 animate-spin" /> Loading attendance...</div>
              ) : stats.length === 0 ? (
                <p className="text-sm text-gray-500">No attendance records found for the selected session/semester.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b text-left text-gray-500">
                        <th className="py-2 pr-3 font-medium">Course</th>
                        <th className="py-2 pr-3 font-medium">Attended</th>
                        <th className="py-2 pr-3 font-medium">Sessions</th>
                        <th className="py-2 font-medium">%</th>
                      </tr>
                    </thead>
                    <tbody>
                      {stats.map((s) => (
                        <tr key={s.course_id} className="border-b last:border-0">
                          <td className="py-2 pr-3"><div className="font-medium text-gray-900">{s.course_code}</div><div className="text-xs text-gray-500">{s.course_title}</div></td>
                          <td className="py-2 pr-3 text-gray-700">{s.attended}</td>
                          <td className="py-2 pr-3 text-gray-700">{s.total_sessions}</td>
                          <td className="py-2"><span className={`inline-block px-2 py-0.5 text-xs font-semibold ${s.percentage >= 75 ? 'bg-green-100 text-green-700' : s.percentage >= 50 ? 'bg-yellow-100 text-yellow-700' : 'bg-red-100 text-red-700'}`}>{s.percentage}%</span></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
      </div>
    </>
  );
};
