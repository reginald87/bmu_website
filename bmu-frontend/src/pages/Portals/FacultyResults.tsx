import { useState, useEffect } from 'react';
import { Helmet } from 'react-helmet-async';
import { useNavigate } from 'react-router-dom';
import {
  Search, Filter, X, Loader2, Eye
} from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { resultApi, type StudentResultSummary } from '../../services/api';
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

export const FacultyResults = () => {
  const { isAuthenticated, user } = useAuth();
  const navigate = useNavigate();
  const [results, setResults] = useState<StudentResultSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [session, setSession] = useState('');
  const [semester, setSemester] = useState('');
  const [level, setLevel] = useState(0);

  useEffect(() => {
    if (!isAuthenticated || !['dean', 'faculty', 'staff', 'admin'].includes(user?.role || '')) {
      navigate('/portals/student', { replace: true });
      return;
    }
    loadResults();
  }, [isAuthenticated, user, navigate]);

  const loadResults = async () => {
    setLoading(true);
    try {
      const data = await resultApi.getDeanStudentsResults({
        session: session || undefined,
        semester: semester || undefined,
        level: level || undefined,
      });
      setResults(data);
    } catch {
      toast.error('Failed to load faculty results');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = () => {
    loadResults();
  };

  const handleViewTranscript = (studentId: number) => {
    navigate(`/portals/dean/student-transcript/${studentId}`);
  };

  const filteredResults = results.filter(r =>
    !search ||
    r.student_name.toLowerCase().includes(search.toLowerCase()) ||
    r.matric_number.toLowerCase().includes(search.toLowerCase()) ||
    r.department.toLowerCase().includes(search.toLowerCase())
  );

  if (!isAuthenticated || !['dean', 'faculty', 'staff', 'admin'].includes(user?.role || '')) return null;

  return (
    <>
      <Helmet>
        <title>Faculty Results | Bayelsa Medical University</title>
      </Helmet>

      <div>
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Faculty Results</h1>
          <p className="text-sm text-gray-500 mt-1">View all student results in your faculty</p>
        </div>

        {/* Filters */}
        <div className="bg-white p-4 border border-gray-100 shadow-sm mb-6">
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Search</label>
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Name, Matric No, or Department..."
                  className="w-full pl-9 pr-4 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Session</label>
              <select
                value={session}
                onChange={(e) => setSession(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
              >
                <option value="">All Sessions</option>
                <option value="2024/2025">2024/2025</option>
                <option value="2023/2024">2023/2024</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Semester</label>
              <select
                value={semester}
                onChange={(e) => setSemester(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
              >
                <option value="">All Semesters</option>
                <option value="First">First</option>
                <option value="Second">Second</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Level</label>
              <select
                value={level}
                onChange={(e) => setLevel(Number(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
              >
                <option value={0}>All Levels</option>
                <option value={100}>100 Level</option>
                <option value={200}>200 Level</option>
                <option value={300}>300 Level</option>
                <option value={400}>400 Level</option>
                <option value={500}>500 Level</option>
                <option value={600}>600 Level</option>
              </select>
            </div>
            <div className="flex items-end gap-2">
              <button
                onClick={() => {
                  setSearch('');
                  setSession('');
                  setSemester('');
                  setLevel(0);
                  loadResults();
                }}
                className="flex items-center gap-2 px-4 py-2 border border-gray-300 text-sm hover:bg-gray-50 transition"
              >
                <X className="w-4 h-4" /> Clear
              </button>
              <button
                onClick={handleSearch}
                className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition"
              >
                <Filter className="w-4 h-4" /> Apply
              </button>
            </div>
          </div>
        </div>

        {/* Results Table - Transposed Format */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
          </div>
        ) : (
          <div className="bg-white border border-gray-100 shadow-sm overflow-x-auto">
            <table className="w-full text-[10px]">
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th className="text-left px-2 py-1.5 font-semibold text-gray-700 sticky left-0 bg-gray-50 min-w-[120px]">Student</th>
                  <th className="text-left px-2 py-1.5 font-semibold text-gray-700 min-w-[80px]">Matric No</th>
                  <th className="text-left px-2 py-1.5 font-semibold text-gray-700 min-w-[100px]">Department</th>
                  <th className="text-left px-2 py-1.5 font-semibold text-gray-700 min-w-[60px]">Program</th>
                  {/* Course codes as columns - no titles */}
                  {Array.from(new Set(filteredResults.flatMap(r => r.courses?.map(c => c.course_code) || []))).map(code => (
                    <th key={code} className="text-center px-1 py-1.5 font-semibold text-gray-700 min-w-[45px]">
                      {code}
                    </th>
                  ))}
                  <th className="text-center px-2 py-1.5 font-semibold text-gray-700 min-w-[40px]">GPA</th>
                  <th className="text-center px-2 py-1.5 font-semibold text-gray-700 min-w-[40px]">CGPA</th>
                  <th className="text-center px-2 py-1.5 font-semibold text-gray-700 min-w-[80px]">Classification</th>
                  <th className="text-right px-2 py-1.5 font-semibold text-gray-700 min-w-[60px]">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredResults.map((result) => (
                  <tr key={result.id} className="border-b hover:bg-gray-50">
                    <td className="px-2 py-1.5 font-medium text-gray-900 sticky left-0 bg-white">{result.student_name}</td>
                    <td className="px-2 py-1.5 text-gray-600">{result.matric_number}</td>
                    <td className="px-2 py-1.5 text-gray-600">{result.department}</td>
                    <td className="px-2 py-1.5 text-gray-600">{result.program}</td>
                    {/* Course grades as cells - compact */}
                    {Array.from(new Set(filteredResults.flatMap(r => r.courses?.map(c => c.course_code) || []))).map(code => {
                      const course = result.courses?.find(c => c.course_code === code);
                      return (
                        <td key={code} className="px-1 py-1.5 text-center">
                          {course ? (
                            <div>
                              <div className="font-semibold text-[9px]">{course.grade}</div>
                              <div className="text-[8px] text-gray-500">{course.total_score?.toFixed(0)}</div>
                            </div>
                          ) : (
                            <span className="text-gray-300">-</span>
                          )}
                        </td>
                      );
                    })}
                    <td className="px-2 py-1.5 text-center font-medium">{result.gpa.toFixed(2)}</td>
                    <td className="px-2 py-1.5 text-center font-medium">{result.cgpa.toFixed(2)}</td>
                    <td className="px-2 py-1.5 text-center">
                      <span className={`inline-block px-1.5 py-0.5 text-[9px] font-semibold ${CLASSIFICATION_COLORS[result.degree_classification] || 'bg-gray-100 text-gray-700'}`}>
                        {CLASSIFICATION_LABELS[result.degree_classification] || result.degree_classification}
                      </span>
                    </td>
                    <td className="px-2 py-1.5 text-right">
                      <button
                        onClick={() => handleViewTranscript(result.student_id)}
                        className="flex items-center gap-1 px-2 py-0.5 bg-ink-900 text-white text-[9px] font-medium hover:bg-ink-900/90 transition"
                      >
                        <Eye className="w-2.5 h-2.5" /> View
                      </button>
                    </td>
                  </tr>
                ))}
                {filteredResults.length === 0 && (
                  <tr>
                    <td colSpan={11} className="px-4 py-12 text-center text-gray-400">
                      No results found matching your criteria
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
            
            {/* Course Legend */}
            {filteredResults.length > 0 && (
              <div className="mt-4 pt-3 border-t border-gray-200">
                <p className="text-[10px] font-semibold text-gray-700 mb-2">Course Legend:</p>
                <div className="flex flex-wrap gap-x-4 gap-y-1">
                  {Array.from(new Set(filteredResults.flatMap(r => r.courses?.map(c => c.course_code) || []))).map(code => {
                    const course = filteredResults[0]?.courses?.find(c => c.course_code === code);
                    return course ? (
                      <span key={code} className="text-[9px] text-gray-600">
                        <strong>{code}</strong> - {course.course_title}
                      </span>
                    ) : null;
                  })}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </>
  );
};
