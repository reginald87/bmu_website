import { useState, useEffect } from 'react';
import { Helmet } from 'react-helmet-async';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import {
  Users, TrendingUp, Award, AlertTriangle, BookOpen,
  ChevronDown, ChevronUp, Printer
} from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { resultApi, type ResultSummary } from '../../services/api';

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

export const ResultSummaryPage = () => {
  const { isAuthenticated, user } = useAuth();
  const navigate = useNavigate();
  const [summary, setSummary] = useState<ResultSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [session] = useState('2024/2025');
  const [semester] = useState('First');
  const [expandedSection, setExpandedSection] = useState<string | null>(null);

  useEffect(() => {
    if (!isAuthenticated || !['hod', 'dean', 'admin', 'staff', 'faculty'].includes(user?.role || '')) {
      navigate('/portals/student', { replace: true });
      return;
    }
    const fetchSummary = user?.role === 'dean' || user?.role === 'faculty'
      ? resultApi.getDeanSummary(session, semester)
      : resultApi.getHodSummary(session, semester);
    fetchSummary
      .then(setSummary)
      .catch(() => setSummary(null))
      .finally(() => setLoading(false));
  }, [isAuthenticated, user, navigate, session, semester]);

  if (!isAuthenticated || !['hod', 'dean', 'admin', 'staff', 'faculty'].includes(user?.role || '')) return null;

  const toggleSection = (section: string) => {
    setExpandedSection(expandedSection === section ? null : section);
  };

  return (
    <>
      <Helmet>
        <title>Result Summary | Bayelsa Medical University</title>
      </Helmet>

      <div>
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Result Summary</h1>
          <p className="text-sm text-gray-500 mt-1">
            {summary?.department || summary?.faculty || 'Department'} - {session} {semester} Semester
          </p>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="w-8 h-8 border-4 border-ink-900 border-t-transparent rounded-full animate-spin"></div>
          </div>
        ) : !summary ? (
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
            className="bg-white p-12 text-center border border-gray-100">
            <AlertTriangle className="w-16 h-16 mx-auto text-gray-300 mb-4" />
            <h2 className="text-xl font-bold text-gray-900 mb-2">No Results Available</h2>
            <p className="text-gray-500">Results have not been published for this session/semester.</p>
          </motion.div>
        ) : (
          <div className="space-y-6">
            {/* Summary Stats */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
                className="bg-white p-4 shadow-sm border border-gray-100">
                <div className="flex items-center gap-3 mb-2">
                  <Users className="w-5 h-5 text-primary-600" />
                </div>
                <div className="text-2xl font-bold text-gray-900">{summary.total_students}</div>
                <div className="text-xs text-gray-500">Total Students</div>
              </motion.div>
              <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 }}
                className="bg-white p-4 shadow-sm border border-gray-100">
                <div className="flex items-center gap-3 mb-2">
                  <TrendingUp className="w-5 h-5 text-ink-900" />
                </div>
                <div className="text-2xl font-bold text-gray-900">{summary.average_gpa.toFixed(2)}</div>
                <div className="text-xs text-gray-500">Average GPA</div>
              </motion.div>
              <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}
                className="bg-white p-4 shadow-sm border border-gray-100">
                <div className="flex items-center gap-3 mb-2">
                  <Award className="w-5 h-5 text-[#4A90D9]" />
                </div>
                <div className="text-2xl font-bold text-gray-900">{summary.average_cgpa.toFixed(2)}</div>
                <div className="text-xs text-gray-500">Average CGPA</div>
              </motion.div>
              <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }}
                className="bg-white p-4 shadow-sm border border-gray-100">
                <div className="flex items-center gap-3 mb-2">
                  <BookOpen className="w-5 h-5 text-[#50C878]" />
                </div>
                <div className="text-2xl font-bold text-gray-900">
                  {summary.classification_distribution.find(c => c.degree_classification === 'first_class')?.count || 0}
                </div>
                <div className="text-xs text-gray-500">First Class</div>
              </motion.div>
            </div>

            {/* Classification Distribution */}
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}
              className="bg-white border border-gray-100 shadow-sm">
              <button onClick={() => toggleSection('classification')}
                className="w-full flex items-center justify-between p-4 hover:bg-gray-50 transition">
                <h3 className="font-bold text-gray-900">Degree Classification Distribution</h3>
                {expandedSection === 'classification' ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
              </button>
              {expandedSection === 'classification' && (
                <div className="border-t border-gray-100 p-4">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {summary.classification_distribution.map((item) => (
                      <div key={item.degree_classification} className="text-center">
                        <div className={`inline-block px-3 py-1 text-xs font-semibold mb-2 ${CLASSIFICATION_COLORS[item.degree_classification] || 'bg-gray-100 text-gray-700'}`}>
                          {CLASSIFICATION_LABELS[item.degree_classification] || item.degree_classification}
                        </div>
                        <div className="text-xl font-bold text-gray-900">{item.count}</div>
                        <div className="text-xs text-gray-500">students</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </motion.div>

            {/* Top Performers */}
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.25 }}
              className="bg-white border border-gray-100 shadow-sm">
              <button onClick={() => toggleSection('top')}
                className="w-full flex items-center justify-between p-4 hover:bg-gray-50 transition">
                <h3 className="font-bold text-gray-900">Top Performers</h3>
                {expandedSection === 'top' ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
              </button>
              {expandedSection === 'top' && (
                <div className="border-t border-gray-100">
                  <table className="w-full text-sm">
                    <thead className="bg-gray-50 border-b">
                      <tr>
                        <th className="text-left px-4 py-3 font-semibold text-gray-700">Rank</th>
                        <th className="text-left px-4 py-3 font-semibold text-gray-700">Student</th>
                        <th className="text-left px-4 py-3 font-semibold text-gray-700">Matric No</th>
                        {summary.department_breakdown && <th className="text-left px-4 py-3 font-semibold text-gray-700">Department</th>}
                        <th className="text-center px-4 py-3 font-semibold text-gray-700">GPA</th>
                        <th className="text-center px-4 py-3 font-semibold text-gray-700">CGPA</th>
                        <th className="text-center px-4 py-3 font-semibold text-gray-700">Classification</th>
                      </tr>
                    </thead>
                    <tbody>
                      {summary.top_performers.map((student, idx) => (
                        <tr key={student.student_id} className="border-b hover:bg-gray-50">
                          <td className="px-4 py-3 font-bold text-ink-900">{idx + 1}</td>
                          <td className="px-4 py-3 font-medium text-gray-900">{student.student_name}</td>
                          <td className="px-4 py-3 text-gray-600">{student.matric_number}</td>
                          {summary.department_breakdown && <td className="px-4 py-3 text-gray-600">{student.department || '-'}</td>}
                          <td className="px-4 py-3 text-center font-medium">{student.gpa.toFixed(2)}</td>
                          <td className="px-4 py-3 text-center font-medium">{student.cgpa.toFixed(2)}</td>
                          <td className="px-4 py-3 text-center">
                            <span className={`inline-block px-2 py-0.5 text-xs font-semibold ${CLASSIFICATION_COLORS[student.degree_classification] || 'bg-gray-100 text-gray-700'}`}>
                              {CLASSIFICATION_LABELS[student.degree_classification] || student.degree_classification}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </motion.div>

            {/* At-Risk Students */}
            {summary.at_risk_students.length > 0 && (
              <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}
                className="bg-white border border-gray-100 shadow-sm">
                <button onClick={() => toggleSection('risk')}
                  className="w-full flex items-center justify-between p-4 hover:bg-gray-50 transition">
                  <h3 className="font-bold text-gray-900 flex items-center gap-2">
                    <AlertTriangle className="w-5 h-5 text-red-500" />
                    Students Needing Attention ({summary.at_risk_students.length})
                  </h3>
                  {expandedSection === 'risk' ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
                </button>
                {expandedSection === 'risk' && (
                  <div className="border-t border-gray-100">
                    <table className="w-full text-sm">
                      <thead className="bg-gray-50 border-b">
                        <tr>
                          <th className="text-left px-4 py-3 font-semibold text-gray-700">Student</th>
                          <th className="text-left px-4 py-3 font-semibold text-gray-700">Matric No</th>
                          {summary.department_breakdown && <th className="text-left px-4 py-3 font-semibold text-gray-700">Department</th>}
                          <th className="text-center px-4 py-3 font-semibold text-gray-700">GPA</th>
                          <th className="text-center px-4 py-3 font-semibold text-gray-700">CGPA</th>
                          <th className="text-center px-4 py-3 font-semibold text-gray-700">Status</th>
                        </tr>
                      </thead>
                      <tbody>
                        {summary.at_risk_students.map((student) => (
                          <tr key={student.student_id} className="border-b hover:bg-gray-50">
                            <td className="px-4 py-3 font-medium text-gray-900">{student.student_name}</td>
                            <td className="px-4 py-3 text-gray-600">{student.matric_number}</td>
                            {summary.department_breakdown && <td className="px-4 py-3 text-gray-600">{student.department || '-'}</td>}
                            <td className="px-4 py-3 text-center font-medium">{student.gpa.toFixed(2)}</td>
                            <td className="px-4 py-3 text-center font-medium">{student.cgpa.toFixed(2)}</td>
                            <td className="px-4 py-3 text-center">
                              <span className="inline-block px-2 py-0.5 text-xs font-semibold bg-red-100 text-red-800">
                                {student.academic_status}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </motion.div>
            )}

            {/* Print Button */}
            <div className="flex justify-end">
              <button
                onClick={() => window.print()}
                className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition"
              >
                <Printer className="w-4 h-4" /> Print Summary
              </button>
            </div>
          </div>
        )}
      </div>
    </>
  );
};
