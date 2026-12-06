import { useState, useEffect } from 'react';
import { Helmet } from 'react-helmet-async';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import {
  Search, Printer, Filter, X, Loader2
} from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { resultApi, type ResultArchiveItem, type ResultPrintData } from '../../services/api';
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

export const ResultArchive = () => {
  const { isAuthenticated, user } = useAuth();
  const navigate = useNavigate();
  const [results, setResults] = useState<ResultArchiveItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [session, setSession] = useState('');
  const [semester, setSemester] = useState('');
  const [classification, setClassification] = useState('');
  const [level, setLevel] = useState(0);
  const [selectedResult, setSelectedResult] = useState<ResultPrintData | null>(null);
  const [printLoading, setPrintLoading] = useState(false);

  useEffect(() => {
    if (!isAuthenticated || !['admin', 'staff', 'hod', 'dean', 'faculty'].includes(user?.role || '')) {
      navigate('/portals/student', { replace: true });
      return;
    }
    loadResults();
  }, [isAuthenticated, user, navigate]);

  const loadResults = async () => {
    setLoading(true);
    try {
      const data = await resultApi.getArchive({
        session: session || undefined,
        semester: semester || undefined,
        classification: classification || undefined,
        level: level || undefined,
        search: search || undefined,
      });
      setResults(data);
    } catch {
      toast.error('Failed to load results archive');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = () => {
    loadResults();
  };

  const handlePrint = async (resultId: number) => {
    setPrintLoading(true);
    try {
      const data = await resultApi.getPrintData(resultId);
      setSelectedResult(data);
    } catch {
      toast.error('Failed to load result for printing');
    } finally {
      setPrintLoading(false);
    }
  };

  const handlePrintWindow = () => {
    window.print();
  };

  if (!isAuthenticated || !['admin', 'staff', 'hod', 'dean', 'faculty'].includes(user?.role || '')) return null;

  return (
    <>
      <Helmet>
        <title>Result Archive | Bayelsa Medical University</title>
      </Helmet>

      <div>
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Result Archive</h1>
          <p className="text-sm text-gray-500 mt-1">Search and view published academic results</p>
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
                  placeholder="Name or Matric No..."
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
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Classification</label>
              <select
                value={classification}
                onChange={(e) => setClassification(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 text-sm focus:outline-none focus:border-ink-900"
              >
                <option value="">All Classifications</option>
                <option value="first_class">First Class</option>
                <option value="second_class_upper">Second Class Upper</option>
                <option value="second_class_lower">Second Class Lower</option>
                <option value="third_class">Third Class</option>
                <option value="pass">Pass</option>
                <option value="clear_stand">Clear Stand</option>
                <option value="probation">Probation</option>
              </select>
            </div>
          </div>
          <div className="mt-4 flex justify-end gap-2">
            <button
              onClick={() => {
                setSearch('');
                setSession('');
                setSemester('');
                setClassification('');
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
              <Filter className="w-4 h-4" /> Apply Filters
            </button>
          </div>
        </div>

        {/* Results Table */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
          </div>
        ) : (
          <div className="bg-white border border-gray-100 shadow-sm overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Student</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Matric No</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Department</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Session</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Semester</th>
                  <th className="text-center px-4 py-3 font-semibold text-gray-700">Level</th>
                  <th className="text-center px-4 py-3 font-semibold text-gray-700">GPA</th>
                  <th className="text-center px-4 py-3 font-semibold text-gray-700">CGPA</th>
                  <th className="text-center px-4 py-3 font-semibold text-gray-700">Classification</th>
                  <th className="text-right px-4 py-3 font-semibold text-gray-700">Actions</th>
                </tr>
              </thead>
              <tbody>
                {results.map((result) => (
                  <tr key={result.id} className="border-b hover:bg-gray-50">
                    <td className="px-4 py-3 font-medium text-gray-900">{result.student_name}</td>
                    <td className="px-4 py-3 text-gray-600">{result.matric_number}</td>
                    <td className="px-4 py-3 text-gray-600">{result.department}</td>
                    <td className="px-4 py-3 text-gray-600">{result.session}</td>
                    <td className="px-4 py-3 text-gray-600">{result.semester}</td>
                    <td className="px-4 py-3 text-center">{result.level}</td>
                    <td className="px-4 py-3 text-center font-medium">{result.gpa.toFixed(2)}</td>
                    <td className="px-4 py-3 text-center font-medium">{result.cgpa.toFixed(2)}</td>
                    <td className="px-4 py-3 text-center">
                      <span className={`inline-block px-2 py-0.5 text-xs font-semibold ${CLASSIFICATION_COLORS[result.degree_classification] || 'bg-gray-100 text-gray-700'}`}>
                        {CLASSIFICATION_LABELS[result.degree_classification] || result.degree_classification}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => handlePrint(result.id)}
                        disabled={printLoading}
                        className="flex items-center gap-1 px-3 py-1 bg-ink-900 text-white text-xs font-medium hover:bg-ink-900/90 transition disabled:opacity-50"
                      >
                        {printLoading ? <Loader2 className="w-3 h-3 animate-spin" /> : <Printer className="w-3 h-3" />}
                        Print
                      </button>
                    </td>
                  </tr>
                ))}
                {results.length === 0 && (
                  <tr>
                    <td colSpan={10} className="px-4 py-12 text-center text-gray-400">
                      No results found matching your criteria
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}

        {/* Print Modal */}
        {selectedResult && (
          <div className="fixed inset-0 bg-black/50 z-50 flex items-center justify-center p-4" onClick={() => setSelectedResult(null)}>
            <motion.div
              initial={{ opacity: 0, scale: 0.97 }}
              animate={{ opacity: 1, scale: 1 }}
              className="bg-white w-full max-w-4xl max-h-[90vh] overflow-y-auto"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="px-5 py-4 border-b flex items-center justify-between sticky top-0 bg-white z-10">
                <h2 className="font-bold text-gray-900">Result Print View</h2>
                <div className="flex items-center gap-2">
                  <button
                    onClick={handlePrintWindow}
                    className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition"
                  >
                    <Printer className="w-4 h-4" /> Print
                  </button>
                  <button
                    onClick={() => setSelectedResult(null)}
                    className="p-1 hover:bg-gray-100 transition"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>
              </div>

              <div className="p-6">
                {/* Student Info */}
                <div className="mb-6 pb-6 border-b">
                  <h3 className="text-lg font-bold text-gray-900 mb-2">{selectedResult.student.name}</h3>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                      <span className="text-gray-500">Matric No:</span>
                      <span className="ml-2 font-medium">{selectedResult.student.matric_number}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Department:</span>
                      <span className="ml-2 font-medium">{selectedResult.student.department}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Program:</span>
                      <span className="ml-2 font-medium">{selectedResult.student.program}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Level:</span>
                      <span className="ml-2 font-medium">{selectedResult.student.level}</span>
                    </div>
                  </div>
                </div>

                {/* Result Summary */}
                <div className="mb-6 pb-6 border-b">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                      <span className="text-gray-500">Session:</span>
                      <span className="ml-2 font-medium">{selectedResult.result.session}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Semester:</span>
                      <span className="ml-2 font-medium">{selectedResult.result.semester}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">GPA:</span>
                      <span className="ml-2 font-medium">{selectedResult.result.gpa.toFixed(2)}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">CGPA:</span>
                      <span className="ml-2 font-medium">{selectedResult.result.cgpa.toFixed(2)}</span>
                    </div>
                  </div>
                  <div className="mt-4">
                    <span className="text-gray-500">Classification:</span>
                    <span className={`ml-2 inline-block px-3 py-1 text-xs font-semibold ${CLASSIFICATION_COLORS[selectedResult.result.degree_classification] || 'bg-gray-100 text-gray-700'}`}>
                      {CLASSIFICATION_LABELS[selectedResult.result.degree_classification] || selectedResult.result.degree_classification}
                    </span>
                  </div>
                </div>

                {/* Courses Table */}
                <div className="mb-6">
                  <h4 className="font-semibold text-gray-900 mb-3">Course Results</h4>
                  <table className="w-full text-sm border border-gray-200">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="text-left px-3 py-2 border-b">Code</th>
                        <th className="text-left px-3 py-2 border-b">Course Title</th>
                        <th className="text-center px-3 py-2 border-b">Units</th>
                        <th className="text-center px-3 py-2 border-b">CA</th>
                        <th className="text-center px-3 py-2 border-b">Exam</th>
                        <th className="text-center px-3 py-2 border-b">Total</th>
                        <th className="text-center px-3 py-2 border-b">Grade</th>
                        <th className="text-center px-3 py-2 border-b">GP</th>
                        <th className="text-center px-3 py-2 border-b">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {selectedResult.courses.map((course) => (
                        <tr key={course.id} className="border-b">
                          <td className="px-3 py-2 font-medium">{course.course_code}</td>
                          <td className="px-3 py-2">{course.course_title}</td>
                          <td className="px-3 py-2 text-center">{course.credit_units}</td>
                          <td className="px-3 py-2 text-center">{course.assignment_score?.toFixed(1) ?? '-'}</td>
                          <td className="px-3 py-2 text-center">{course.exam_score?.toFixed(1) ?? '-'}</td>
                          <td className="px-3 py-2 text-center font-medium">{course.total_score?.toFixed(1) ?? '-'}</td>
                          <td className="px-3 py-2 text-center">
                            <span className={`inline-block px-2 py-0.5 text-xs font-bold ${
                              course.grade === 'A' ? 'text-green-600 bg-green-50' :
                              course.grade === 'F' ? 'text-red-600 bg-red-50' :
                              'text-blue-600 bg-blue-50'
                            }`}>
                              {course.grade || '-'}
                            </span>
                          </td>
                          <td className="px-3 py-2 text-center">{course.grade_point?.toFixed(2) ?? '-'}</td>
                          <td className="px-3 py-2 text-center">
                            {course.passed ? (
                              <span className="text-green-600">✓</span>
                            ) : (
                              <span className="text-red-600">✗</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Summary */}
                <div className="bg-gray-50 p-4 rounded">
                  <h4 className="font-semibold text-gray-900 mb-2">Summary</h4>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                      <span className="text-gray-500">Total Courses:</span>
                      <span className="ml-2 font-medium">{selectedResult.summary.total_courses}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Passed:</span>
                      <span className="ml-2 font-medium text-green-600">{selectedResult.summary.passed_courses}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Failed:</span>
                      <span className="ml-2 font-medium text-red-600">{selectedResult.summary.failed_courses}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Total Units:</span>
                      <span className="ml-2 font-medium">{selectedResult.summary.total_credit_units}</span>
                    </div>
                  </div>
                  {selectedResult.summary.carryover_units > 0 && (
                    <div className="mt-2 text-sm">
                      <span className="text-gray-500">Carryover Units:</span>
                      <span className="ml-2 font-medium text-red-600">{selectedResult.summary.carryover_units}</span>
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          </div>
        )}
      </div>
    </>
  );
};
