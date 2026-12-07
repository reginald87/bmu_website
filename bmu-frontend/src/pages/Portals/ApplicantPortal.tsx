import React, { useState, useEffect } from 'react';
import { Helmet } from 'react-helmet-async';
import { motion, AnimatePresence } from 'framer-motion';
import {
  User,
  Lock,
  Eye,
  EyeOff,
  FileText,
  Clock,
  CheckCircle,
  AlertCircle,
  Upload,
  MessageSquare,
  Calendar,
  LogOut,
  Bell,
  Plus,
  Mail,
  Phone,
  GraduationCap,
  ArrowRight,
  Edit3,
  Save,
  X,
  Download,
  CreditCard,
  Loader2
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../contexts/useAuth';
import { apiClient, acceptProvisionalAdmission, downloadAdmissionDocument, startAcceptanceFeePayment, startAdmissionPayment, verifyAcceptanceFeePayment, verifyAdmissionPayment, type AdmissionDocumentKind } from '../../services/api';
import { validateJambRegistrationNumber } from '../../utils/validation';

interface ApplicationStep {
  name: string;
  name_display?: string;
  status: string;
  date?: string;
  completed_at?: string;
  decision?: string;
}

interface ApplicationDocument {
  id?: number;
  name: string;
  name_display?: string;
  status: string;
  uploadDate?: string;
  uploaded_at?: string;
  file?: string;
}

interface ApplicationMessage {
  id: number;
  type: string;
  from: string;
  from_name?: string;
  date: string;
  created_at?: string;
  text: string;
}

interface AcademicRecord {
  institution_name: string;
  type: string;
  year_of_completion: string;
  grade?: string;
  status?: string;
}

interface EditForm {
  firstName?: string;
  lastName?: string;
  email?: string;
  phone?: string;
  dateOfBirth?: string;
  address?: string;
  jambRegistrationNumber?: string;
}

interface Application {
  id: string;
  publicId?: string;
  program: string;
  programLevel: string;
  status: string;
  submittedDate: string;
  lastUpdated: string;
  progress: number;
  firstName: string;
  lastName: string;
  email: string;
  phone: string;
  dateOfBirth: string;
  gender: string;
  studentType: string;
  address: string;
  academicRecords: AcademicRecord[];
  steps: ApplicationStep[];
  documents: ApplicationDocument[];
  messages: ApplicationMessage[];
  paymentStatus: string;
  paymentStatusDisplay: string;
  paymentAmount?: number | null;
  paymentCurrency?: string | null;
  paymentMethod?: string | null;
  paymentReference?: string | null;
  paidAt?: string | null;
  isEditable?: boolean;
  revisionDueAt?: string | null;
  revisionNote?: string;
  jambRegistrationNumber?: string;
  provisionalAdmissionAccepted?: boolean;
  acceptanceFeeAmount?: number | null;
  acceptanceFeeAdminFee?: number | null;
  acceptanceFeeGatewayFee?: number | null;
  acceptanceFeeTotal?: number | null;
  acceptanceFeeCurrency?: string | null;
  acceptanceFeeStatus?: string | null;
  acceptanceFeeReference?: string | null;
  acceptanceFeeSession?: string | null;
  acceptanceFeePaidAt?: string | null;
}



const statusConfig: Record<string, { color: string; bg: string; label: string; icon: React.ComponentType<{ className?: string }> }> = {
  draft: { color: 'text-gray-600', bg: 'bg-gray-100', label: 'Draft', icon: FileText },
  submitted: { color: 'text-blue-600', bg: 'bg-blue-100', label: 'Submitted', icon: CheckCircle },
  under_review: { color: 'text-yellow-600', bg: 'bg-yellow-100', label: 'Under Review', icon: Clock },
  revision_requested: { color: 'text-red-600', bg: 'bg-red-100', label: 'Revision Requested', icon: AlertCircle },
  interview: { color: 'text-purple-600', bg: 'bg-purple-100', label: 'Interview Scheduled', icon: Calendar },
  accepted: { color: 'text-green-600', bg: 'bg-green-100', label: 'Accepted', icon: CheckCircle },
  rejected: { color: 'text-red-600', bg: 'bg-red-100', label: 'Not Admitted', icon: AlertCircle },
  waitlisted: { color: 'text-orange-600', bg: 'bg-orange-100', label: 'Waitlisted', icon: Clock }
};

const formatDate = (value?: string | null) => {
  if (!value) return '';
  const d = new Date(value);
  return isNaN(d.getTime()) ? '' : d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
};

const ADMISSIONS_EMAIL = 'admissions@bmu.edu.ng';

const ApplicantLogin = () => {
  const { login, register } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState<'login' | 'register'>('login');
  const [registerData, setRegisterData] = useState({ first_name: '', last_name: '', phone: '' });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');

    try {
      if (activeTab === 'login') {
        await login(email, password);
      } else {
        if (password !== confirmPassword) {
          setError('Passwords do not match.');
          return;
        }
        await register({
          email,
          password,
          confirm_password: confirmPassword,
          first_name: registerData.first_name,
          last_name: registerData.last_name,
          role: 'applicant',
        });
      }
    } catch (err: unknown) {
      const e = err as { response?: { data?: Record<string, unknown> } };
      const data = e?.response?.data;
      let message = 'Authentication failed. Please try again.';
      if (data) {
        if (typeof data.message === 'string') message = data.message;
        else if (typeof data.detail === 'string') message = data.detail;
        else {
          const first = Object.values(data).find(
            (v) => typeof v === 'string' || (Array.isArray(v) && typeof v[0] === 'string')
          );
          if (typeof first === 'string') message = first;
          else if (Array.isArray(first) && typeof first[0] === 'string') message = first[0];
        }
      }
      setError(message);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen pt-[180px] bg-gradient-to-br from-ink-900 to-primary-600 flex items-center justify-center p-4">
      <Helmet>
        <title>Applicant Login | Bayelsa Medical University</title>
      </Helmet>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white w-full max-w-md overflow-hidden"
      >
        {/* Header */}
        <div className="bg-gradient-to-r from-ink-900 to-primary-600 p-8 text-white text-center">
          <div className="w-16 h-16 bg-white/20 flex items-center justify-center mx-auto mb-4">
            <GraduationCap className="w-8 h-8" />
          </div>
          <h1 className="text-2xl font-bold text-white">Applicant Portal</h1>
          <p className="text-white/80 mt-2">Bayelsa Medical University</p>
        </div>

        {/* Tabs */}
        <div className="flex border-b">
          <button
            onClick={() => setActiveTab('login')}
            className={`flex-1 py-4 font-medium text-center transition ${ activeTab === 'login' ? 'text-ink-900 border-b-2 border-ink-900' : 'text-gray-700 hover:text-gray-900' }`}
          >
            Sign In
          </button>
          <button
            onClick={() => setActiveTab('register')}
            className={`flex-1 py-4 font-medium text-center transition ${ activeTab === 'register' ? 'text-ink-900 border-b-2 border-ink-900' : 'text-gray-700 hover:text-gray-900' }`}
          >
            Create Account
          </button>
        </div>

        {/* Form */}
        <div className="p-8">
          {activeTab === 'login' ? (
            <form onSubmit={handleSubmit} className="space-y-6">
              {error && (
                <div className="p-3 bg-red-50 text-red-600 text-sm">
                  {error}
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-800 mb-2">
                  Email Address
                </label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-600" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full pl-10 pr-4 py-3 border border-gray-200 focus:ring-2 focus:ring-ink-900 focus:border-transparent"
                    placeholder="your@email.com"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-800 mb-2">
                  Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-600" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full pl-10 pr-12 py-3 border border-gray-200 focus:ring-2 focus:ring-ink-900 focus:border-transparent"
                    placeholder="Enter your password"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between text-sm">
                <label className="flex items-center">
                  <input type="checkbox" className="border-gray-300 text-ink-900 focus:ring-ink-900" />
                  <span className="ml-2 text-gray-600">Remember me</span>
                </label>
                <Link to="/portals/reset-password" className="text-ink-900 hover:underline">
                  Forgot password?
                </Link>
              </div>

              <button
                type="submit"
                disabled={isLoading}
                className="w-full py-3 bg-ink-900 text-white font-semibold hover:bg-ink-900/90 transition flex items-center justify-center gap-2"
              >
                {isLoading ? (
                  <div className="w-5 h-5 border-2 border-white/30 border-t-white animate-spin" />
                ) : (
                  <>
                    Sign In <ArrowRight className="w-5 h-5" />
                  </>
                )}
              </button>
            </form>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    First Name
                  </label>
                  <input
                    type="text"
                    value={registerData.first_name}
                    onChange={(e) => setRegisterData(prev => ({ ...prev, first_name: e.target.value }))}
                    className="w-full px-4 py-3 border border-gray-200 focus:ring-2 focus:ring-ink-900 focus:border-transparent"
                    placeholder="John"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Last Name
                  </label>
                  <input
                    type="text"
                    value={registerData.last_name}
                    onChange={(e) => setRegisterData(prev => ({ ...prev, last_name: e.target.value }))}
                    className="w-full px-4 py-3 border border-gray-200 focus:ring-2 focus:ring-ink-900 focus:border-transparent"
                    placeholder="Doe"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Email Address
                </label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full pl-10 pr-4 py-3 border border-gray-200 focus:ring-2 focus:ring-ink-900 focus:border-transparent"
                    placeholder="your@email.com"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Phone Number
                </label>
                <div className="relative">
                  <Phone className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    type="tel"
                    value={registerData.phone}
                    onChange={(e) => setRegisterData(prev => ({ ...prev, phone: e.target.value }))}
                    className="w-full pl-10 pr-4 py-3 border border-gray-200 focus:ring-2 focus:ring-ink-900 focus:border-transparent"
                    placeholder="+234 801 234 5678"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full pl-10 pr-12 py-3 border border-gray-200 focus:ring-2 focus:ring-ink-900 focus:border-transparent"
                    placeholder="Create a strong password"
                    autoComplete="new-password"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
                <p className="text-xs text-gray-500 mt-1">
                  Must be at least 8 characters with letters and numbers
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Confirm Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    type={showConfirmPassword ? 'text' : 'password'}
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    className="w-full pl-10 pr-12 py-3 border border-gray-200 focus:ring-2 focus:ring-ink-900 focus:border-transparent"
                    placeholder="Re-enter your password"
                    autoComplete="new-password"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                    aria-label={showConfirmPassword ? 'Hide password' : 'Show password'}
                  >
                    {showConfirmPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
                {confirmPassword && confirmPassword !== password && (
                  <p className="text-xs text-red-600 mt-1">Passwords do not match</p>
                )}
              </div>

              <div className="flex items-start">
                <input type="checkbox" className="mt-1 border-gray-300 text-ink-900 focus:ring-ink-900" required />
                <span className="ml-2 text-sm text-gray-600">
                  I agree to the <a href="#" className="text-ink-900 hover:underline">Terms of Service</a> and{' '}
                  <a href="#" className="text-ink-900 hover:underline">Privacy Policy</a>
                </span>
              </div>

              <button
                type="submit"
                disabled={isLoading}
                className="w-full py-3 bg-ink-900 text-white font-semibold hover:bg-ink-900/90 transition flex items-center justify-center gap-2"
              >
                {isLoading ? (
                  <div className="w-5 h-5 border-2 border-white/30 border-t-white animate-spin" />
                ) : (
                  <>
                    Create Account <ArrowRight className="w-5 h-5" />
                  </>
                )}
              </button>
            </form>
          )}
        </div>

        {/* Footer */}
        <div className="bg-gray-50 p-4 text-center text-sm text-gray-600">
          Need help? <a href="mailto:admissions@bmu.edu.ng" className="text-ink-900 hover:underline">Contact Admissions</a>
        </div>
      </motion.div>
    </div>
  );
};

const ApplicantDashboard = () => {
  const { user, logout } = useAuth();
  const [selectedApplication, setSelectedApplication] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'overview' | 'documents' | 'messages'>('overview');
  const [applications, setApplications] = useState<Application[]>([]);
  const [hasPendingApp, setHasPendingApp] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editForm, setEditForm] = useState<EditForm>({});
  const [replacingDoc, setReplacingDoc] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);
  const [downloadingDoc, setDownloadingDoc] = useState<AdmissionDocumentKind | null>(null);
  const [documentError, setDocumentError] = useState('');
  const [isPaying, setIsPaying] = useState(false);
  const [payError, setPayError] = useState('');
  const [isAccepting, setIsAccepting] = useState(false);
  const [isPayingAcceptance, setIsPayingAcceptance] = useState(false);
  const [acceptanceError, setAcceptanceError] = useState('');
  const [editError, setEditError] = useState('');

  const application = selectedApplication
    ? applications.find(app => app.id === selectedApplication)
    : applications[0];

  const canEdit = application?.isEditable
    ?? (application?.status === 'draft' || application?.status === 'revision_requested');
  const isUndergraduate = application?.programLevel === 'undergraduate';

  const startEditing = () => {
    setEditError('');
    setEditForm({
      firstName: application?.firstName || '',
      lastName: application?.lastName || '',
      email: application?.email || '',
      phone: application?.phone || '',
      dateOfBirth: application?.dateOfBirth || '',
      address: application?.address || '',
      jambRegistrationNumber: application?.jambRegistrationNumber || '',
    });
    setIsEditing(true);
  };

  const cancelEditing = () => {
    setIsEditing(false);
    setEditForm({});
  };

  const handleDocumentDownload = async (kind: AdmissionDocumentKind) => {
    if (!application) return;
    setDocumentError('');
    setDownloadingDoc(kind);
    try {
      await downloadAdmissionDocument(application.id, kind);
    } catch (err) {
      setDocumentError(err instanceof Error ? err.message : 'Unable to download this document right now.');
    } finally {
      setDownloadingDoc(null);
    }
  };

  const handlePayNow = async () => {
    if (!application?.publicId) {
      setPayError('This application cannot be paid online. Please contact the admissions office.');
      return;
    }
    setPayError('');
    setIsPaying(true);
    try {
      const start = await startAdmissionPayment(application.publicId);
      if (!start.redirected) {
        await verifyAdmissionPayment(application.publicId, start.reference);
        window.location.reload();
        return;
      }
    } catch (err) {
      setPayError(err instanceof Error ? err.message : 'Unable to start the payment. Please try again.');
      setIsPaying(false);
    }
  };

  const handleAcceptOffer = async () => {
    if (!application) return;
    if (!window.confirm(
      'Accepting this offer confirms you wish to take up your place. '
      + 'You will then need to pay the acceptance fee to activate your student account.'
    )) return;

    setAcceptanceError('');
    setIsAccepting(true);
    try {
      const result = await acceptProvisionalAdmission(application.id);
      setApplications(prev => prev.map(a => (
        a.id === application.id
          ? {
              ...a,
              provisionalAdmissionAccepted: true,
              acceptanceFeeAmount: result.acceptance_fee_amount,
              acceptanceFeeAdminFee: result.acceptance_fee_admin_fee,
              acceptanceFeeGatewayFee: result.acceptance_fee_gateway_fee,
              acceptanceFeeTotal: result.acceptance_fee_total,
              acceptanceFeeCurrency: result.acceptance_fee_currency,
              acceptanceFeeSession: result.acceptance_fee_session,
              acceptanceFeeStatus: result.acceptance_fee_status,
            }
          : a
      )));
    } catch (err) {
      setAcceptanceError(err instanceof Error ? err.message : 'Unable to accept the offer. Please try again.');
    } finally {
      setIsAccepting(false);
    }
  };

  const handlePayAcceptanceFee = async () => {
    if (!application?.publicId) {
      setAcceptanceError('This application cannot be paid online. Please contact the admissions office.');
      return;
    }
    setAcceptanceError('');
    setIsPayingAcceptance(true);
    try {
      const start = await startAcceptanceFeePayment(application.publicId);
      if (!start.redirected) {
        const result = await verifyAcceptanceFeePayment(application.publicId, start.reference);
        if (result.status === 'success') {
          window.location.assign('/portals/student');
          return;
        }
        setAcceptanceError(result.message || 'We could not verify the payment. Please try again.');
        setIsPayingAcceptance(false);
        return;
      }
    } catch (err) {
      setAcceptanceError(err instanceof Error ? err.message : 'Unable to start the payment. Please try again.');
      setIsPayingAcceptance(false);
    }
  };

  const saveEditing = async () => {
    if (!application) return;
    setEditError('');

    const jamb = (editForm.jambRegistrationNumber || '').trim().toUpperCase();
    if (isUndergraduate && !jamb) {
      setEditError('A JAMB registration number is required for undergraduate applications.');
      return;
    }
    const jambError = jamb ? validateJambRegistrationNumber(jamb) : null;
    if (jambError) {
      setEditError(jambError);
      return;
    }

    setSaving(true);
    try {
      await apiClient.patch(`/v1/admissions/applications/${application.id}/update/`, {
        first_name: editForm.firstName,
        last_name: editForm.lastName,
        email: editForm.email,
        phone: editForm.phone,
        date_of_birth: editForm.dateOfBirth,
        address: editForm.address,
        jamb_registration_number: jamb || null,
      });
      setApplications(prev => prev.map(a => (
        a.id === application.id
          ? { ...a, ...editForm, jambRegistrationNumber: jamb }
          : a
      )));
      setIsEditing(false);
      setEditForm({});
    } catch (err) {
      setEditError(err instanceof Error ? err.message : 'Could not save your changes. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  const replaceDocument = async (docIndex: number, file: File) => {
    if (!application) return;
    const doc = application.documents[docIndex];
    if (!doc || !doc.id) return;
    setSaving(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await apiClient.patch(`/v1/admissions/applications/${application.id}/documents/${doc.id}/replace/`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      if (res.status === 200) {
        setApplications(prev => prev.map(a => {
          if (a.id !== application.id) return a;
          const newDocs = [...a.documents];
          newDocs[docIndex] = { ...newDocs[docIndex], status: 'pending', uploadDate: new Date().toISOString() };
          return { ...a, documents: newDocs };
        }));
        setReplacingDoc(null);
      }
    } catch (err) {
      console.error('Failed to replace document', err);
    } finally {
      setSaving(false);
    }
  };

  useEffect(() => {
    // Fetch both applications list and check for existing draft
    Promise.all([
      apiClient.get('/v1/admissions/applications/list'),
      apiClient.get('/v1/admissions/applications/user/pending')
    ])
      .then(([applicationsRes, pendingRes]) => {
        let apiApps = [];
        if (applicationsRes.data?.length) {
          // Convert API data to match frontend application structure
          apiApps = applicationsRes.data.map((app: Record<string, unknown>) => ({
            id: app.id as string,
            publicId: (app.public_id as string) || undefined,
            program: app.program_title as string || '',
            programLevel: (app.program_level as string) || '',
            status: app.status as string || 'draft',
            submittedDate: app.submitted_at as string || '',
            lastUpdated: app.updated_at as string || '',
            progress: app.progress_percentage as number || 0,
            firstName: app.first_name as string || '',
            lastName: app.last_name as string || '',
            email: app.email as string || '',
            phone: app.phone as string || '',
            dateOfBirth: app.date_of_birth as string || '',
            gender: app.gender_display as string || '',
            studentType: app.student_type_display as string || '',
            address: app.address as string || '',
            paymentStatus: app.payment_status as string || 'pending',
            paymentStatusDisplay: app.payment_status_display as string || 'Pending',
            paymentAmount: (app.payment_amount as number) ?? null,
            paymentCurrency: (app.payment_currency as string) || null,
            paymentMethod: (app.payment_method as string) || null,
            paymentReference: (app.payment_reference as string) || null,
            paidAt: (app.paid_at as string) || null,
            isEditable: (app.is_editable as boolean) ?? undefined,
            revisionDueAt: (app.revision_due_at as string) || null,
            revisionNote: (app.revision_note as string) || '',
            jambRegistrationNumber: (app.jamb_registration_number as string) || '',
            provisionalAdmissionAccepted: (app.provisional_admission_accepted as boolean) ?? false,
            acceptanceFeeAmount: (app.acceptance_fee_amount as number) ?? null,
            acceptanceFeeAdminFee: (app.acceptance_fee_admin_fee as number) ?? null,
            acceptanceFeeGatewayFee: (app.acceptance_fee_gateway_fee as number) ?? null,
            acceptanceFeeTotal: (app.acceptance_fee_total as number) ?? null,
            acceptanceFeeCurrency: (app.acceptance_fee_currency as string) || null,
            acceptanceFeeStatus: (app.acceptance_fee_status as string) || null,
            acceptanceFeeReference: (app.acceptance_fee_reference as string) || null,
            acceptanceFeeSession: (app.acceptance_fee_session as string) || null,
            acceptanceFeePaidAt: (app.acceptance_fee_paid_at as string) || null,
            academicRecords: (app.academic_records as AcademicRecord[]) || [],
            steps: ((app.steps || []) as ApplicationStep[]).map((s: ApplicationStep) => ({
              name: s.name_display || s.name,
              status: s.status,
              date: s.completed_at,
              decision: s.decision,
            })),
            documents: ((app.documents || []) as ApplicationDocument[]).map((d: ApplicationDocument) => ({
              id: d.id,
              name: d.name_display || d.name,
              status: d.status,
              uploadDate: d.uploaded_at,
              file: d.file,
            })),
            messages: ((app.messages || []) as ApplicationMessage[]).map((m: ApplicationMessage) => ({
              id: m.id,
              type: m.type,
              from: m.from_name,
              date: m.created_at,
              text: m.text,
            })),
          }));
          setApplications(apiApps);

          const reference = new URLSearchParams(window.location.search).get('acceptance_reference');
          if (reference) {
            const target = apiApps.find((a: Application) => a.acceptanceFeeReference === reference)
              ?? apiApps.find((a: Application) => a.status === 'accepted' && a.publicId);
            if (!target?.publicId) {
              setAcceptanceError('We could not match this payment to your application. Please contact the admissions office.');
            } else {
              verifyAcceptanceFeePayment(target.publicId, reference)
                .then((result) => {
                  if (result.status === 'success') {
                    window.location.assign('/portals/student');
                  } else {
                    setAcceptanceError(result.message || 'We could not verify the payment. Please try again.');
                  }
                })
                .catch((err) => {
                  setAcceptanceError(err instanceof Error ? err.message : 'Unable to verify the payment. Please try again.');
                });
            }
          }
        }
        
        // Check if user has a pending application (for "Resume" button)
        const hasPending = pendingRes.data && pendingRes.data.length > 0;
        if (hasPending) {
          setHasPendingApp(true);
        }
      })
      .catch((err) => console.error('Failed to load applications', err));
  }, []);

  return (
    <div className="min-h-screen pt-[180px] bg-gray-50">
      <Helmet>
        <title>Applicant Dashboard | Bayelsa Medical University</title>
      </Helmet>

      {/* Header */}
      <div className="bg-gradient-to-r from-ink-900 to-primary-600 text-white">
        <div className="container-custom py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 bg-white/20 flex items-center justify-center">
                <GraduationCap className="w-6 h-6" />
              </div>
              <div>
                <h1 className="font-bold text-lg">Applicant Portal</h1>
                  <p className="text-sm text-white/70">{user?.email || ''}</p>
              </div>
            </div>
            <div className="flex items-center gap-4">
              <button aria-label="Notifications" className="p-2 hover:bg-white/10 transition relative">
                <Bell className="w-5 h-5" />
                <span className="absolute top-1 right-1 w-2 h-2 bg-primary-600"></span>
              </button>
              <button
                onClick={logout}
                className="flex items-center gap-2 px-4 py-2 hover:bg-white/10 transition"
              >
                <LogOut className="w-5 h-5" />
                <span className="hidden md:inline">Sign Out</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="container-custom py-8">
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
          {/* Sidebar */}
          <div className="space-y-6">
            {/* Start New Application CTA */}
            <Link
              to="/apply/portal"
              className="block w-full p-4 bg-gradient-to-r from-ink-900 to-primary-600 text-white transition group"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-white/20 flex items-center justify-center group-hover:bg-white/30 transition">
                  <Plus className="w-5 h-5" />
                </div>
                <div>
                  <p className="font-bold">Start New Application</p>
                  <p className="text-sm text-white/80">Begin your BMU journey</p>
                </div>
              </div>
            </Link>

            {/* Profile Card */}
            <div className="bg-white shadow-sm border border-gray-100 p-6">
              <div className="flex items-center gap-4 mb-4">
                <div className="w-16 h-16 bg-ink-900/10 flex items-center justify-center">
                  <User className="w-8 h-8 text-ink-900" />
                </div>
                <div>
                  <h2 className="font-bold text-gray-900">{user?.full_name || `${user?.first_name || ''} ${user?.last_name || ''}`}</h2>
                  <p className="text-sm text-gray-500">Applicant</p>
                </div>
              </div>
              <div className="space-y-2 text-sm">
                <div className="flex items-center gap-2 text-gray-600">
                  <Mail className="w-4 h-4" />
                  <span>{user?.email || ''}</span>
                </div>
              </div>
            </div>

            {/* Applications List */}
            <div className="bg-white shadow-sm border border-gray-100 p-4">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-bold text-gray-900">My Applications</h3>
                <Link
                  to="/apply/portal"
                  className="flex items-center gap-1 text-sm text-ink-900 hover:underline"
                >
                  <Plus className="w-4 h-4" /> New
                </Link>
              </div>
              <div className="space-y-3">
                {applications.length === 0 ? (
                  <p className="text-sm text-gray-500 text-center py-4">No applications yet</p>
                ) : applications.map((app) => {
                  const config = statusConfig[app.status] || statusConfig.draft;
                  const Icon = config.icon;
                  return (
                    <button
                      key={app.id}
                      onClick={() => setSelectedApplication(app.id)}
                      className={`w-full text-left p-3 transition ${ selectedApplication === app.id || (!selectedApplication && app === applications[0]) ? 'bg-ink-900/10 border border-ink-900/20' : 'hover:bg-gray-50' }`}
                    >
                      <div className="flex items-start gap-3">
                        <div className={`w-8 h-8 flex items-center justify-center flex-shrink-0 ${config.bg}`}>
                          <Icon className={`w-4 h-4 ${config.color}`} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-gray-900 text-sm truncate">{app.program || 'Untitled'}</p>
                          <p className="text-xs text-gray-500">{app.id}</p>
                          <span className={`inline-block mt-1 text-xs px-2 py-0.5 ${config.bg} ${config.color}`}>
                            {config.label}
                          </span>
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Quick Links */}
            <div className="bg-white shadow-sm border border-gray-100 p-4">
              <h3 className="font-bold text-gray-900 mb-4">Quick Links</h3>
              <div className="space-y-2">
                <Link to="/apply/portal" className="flex items-center gap-3 p-3 hover:bg-gray-50 transition">
                  <Plus className="w-5 h-5 text-ink-900" />
                  <span className="text-sm">Start Application</span>
                </Link>
                {(applications.some(app => app.status === 'draft') || hasPendingApp) && (
                  <Link to="/apply/portal" className="flex items-center gap-3 p-3 hover:bg-gray-50 transition bg-primary-600/10">
                    <div className="w-5 h-5 rounded-full bg-primary-600 flex items-center justify-center">
                      <span className="text-white text-xs font-bold">!</span>
                    </div>
                    <span className="text-sm font-medium text-ink-900">Resume Application</span>
                  </Link>
                )}
                <Link to="/academics/admissions" className="flex items-center gap-3 p-3 hover:bg-gray-50 transition">
                  <FileText className="w-5 h-5 text-primary-600" />
                  <span className="text-sm">Requirements</span>
                </Link>
                <Link to="/academics/admissions" className="flex items-center gap-3 p-3 hover:bg-gray-50 transition">
                  <MessageSquare className="w-5 h-5 text-primary-600" />
                  <span className="text-sm">FAQs</span>
                </Link>
              </div>
            </div>
          </div>

          {/* Main Panel */}
          <div className="lg:col-span-3 space-y-6">
            {/* Application Header */}
            <div className="bg-white shadow-sm border border-gray-100 p-6">
              <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                <div>
                  <div className="flex items-center gap-3 mb-2">
                    <h2 className="text-xl font-bold text-gray-900">{application?.program}</h2>
                    <span className={`px-3 py-1 text-sm font-medium ${statusConfig[application?.status || 'draft'].bg} ${statusConfig[application?.status || 'draft'].color}`}>
                      {statusConfig[application?.status || 'draft'].label}
                    </span>
                  </div>
                  <p className="text-gray-600">Application ID: <span className="font-mono text-ink-900">{application?.id}</span></p>
                </div>
                <div className="flex items-center gap-4 text-sm text-gray-500">
                  <div>
                    <span className="block text-gray-400">Submitted</span>
                    <span className="font-medium text-gray-900">{application?.submittedDate}</span>
                  </div>
                  <div className="w-px h-8 bg-gray-200"></div>
                  <div>
                    <span className="block text-gray-400">Last Updated</span>
                    <span className="font-medium text-gray-900">{application?.lastUpdated}</span>
                  </div>
                </div>
                {canEdit && !isEditing && (
                  <button
                    onClick={startEditing}
                    className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white hover:bg-ink-900/90 transition"
                  >
                    <Edit3 className="w-4 h-4" />
                    Edit Application
                  </button>
                )}
              </div>
            </div>

            {/* Revision notice */}
            {application?.status === 'revision_requested' && (
              <div className="bg-red-50 border border-red-200 border-l-4 border-l-red-500 p-6">
                <div className="flex items-start gap-3">
                  <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
                  <div>
                    <h3 className="font-bold text-red-800">Action required: revision requested</h3>
                    {application.revisionNote && (
                      <p className="text-sm text-red-700 mt-1 whitespace-pre-line">{application.revisionNote}</p>
                    )}
                    {application.isEditable ? (
                      <p className="text-sm text-red-700 mt-2">
                        Please update your application
                        {application.revisionDueAt ? ` and re-submit before ${formatDate(application.revisionDueAt)}` : ' and re-submit'}.
                        Use the <strong>Edit Application</strong> button above.
                      </p>
                    ) : (
                      <p className="text-sm text-red-700 mt-2">
                        The revision window has closed. Please contact the admissions office to continue.
                      </p>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Read-only: request a change */}
            {application && !canEdit && ['submitted', 'under_review', 'interview', 'waitlisted'].includes(application.status) && (
              <div className="bg-white shadow-sm border border-gray-100 p-6">
                <h3 className="font-bold text-gray-900 mb-1">Need to change something?</h3>
                <p className="text-sm text-gray-600 mb-3">
                  Submitted applications are read-only while under review. To request a change, contact
                  the admissions office quoting your Application ID.
                </p>
                <a
                  href={`mailto:${ADMISSIONS_EMAIL}?subject=${encodeURIComponent(`Change request for ${application.id}`)}`}
                  className="inline-flex items-center gap-2 px-4 py-2 border border-ink-900 text-ink-900 font-medium hover:bg-ink-900 hover:text-white transition"
                >
                  <Mail className="w-4 h-4" />
                  Request a change
                </a>
              </div>
            )}

            {/* Offer acceptance and acceptance fee */}
            {application?.status === 'accepted' && (
              <div className="bg-white shadow-sm border border-gray-100 border-l-4 border-l-amber-500 p-6">
                <h3 className="font-bold text-gray-900 mb-2">
                  {application.provisionalAdmissionAccepted
                    ? 'Acceptance Fee'
                    : 'Accept your offer of admission'}
                </h3>

                {!application.provisionalAdmissionAccepted ? (
                  <>
                    <p className="text-sm text-gray-600 mb-4">
                      Your offer is provisional until you accept it and pay the acceptance fee.
                      Your applicant sign-in becomes your student sign-in — no new account is needed.
                    </p>
                    <button
                      onClick={handleAcceptOffer}
                      disabled={isAccepting}
                      className="flex items-center justify-center gap-2 px-4 py-2 bg-ink-900 text-white font-medium hover:bg-primary-600 disabled:opacity-60 transition"
                    >
                      {isAccepting ? <Clock className="w-4 h-4 animate-spin" /> : <CheckCircle className="w-4 h-4" />}
                      {isAccepting ? 'Accepting...' : 'Accept Offer of Admission'}
                    </button>
                  </>
                ) : application.acceptanceFeeStatus === 'completed' || application.acceptanceFeeStatus === 'waived' ? (
                  <>
                    <p className="text-sm text-gray-600 mb-4">
                      Your acceptance fee has been settled and your student account is active.
                      Sign in to the student portal to continue registration.
                    </p>
                    <button
                      onClick={() => window.location.assign('/portals/student')}
                      className="flex items-center justify-center gap-2 px-4 py-2 bg-ink-900 text-white font-medium hover:bg-primary-600 transition"
                    >
                      <ArrowRight className="w-4 h-4" />
                      Go to Student Portal
                    </button>
                  </>
                ) : (
                  <>
                    <p className="text-sm text-gray-600 mb-4">
                      Pay the acceptance fee for your admission session to activate your student account.
                    </p>
                    <div className="flex flex-wrap items-center gap-4 text-sm text-gray-600 mb-4">
                      {(application.acceptanceFeeTotal ?? application.acceptanceFeeAmount) != null && (
                        <div>
                          <span>
                            Amount:{' '}
                            <span className="font-semibold text-gray-900">
                              {application.acceptanceFeeCurrency === 'USD' ? '$' : '?'}
                              {Number(
                                application.acceptanceFeeTotal ?? application.acceptanceFeeAmount
                              ).toLocaleString()}
                            </span>
                          </span>
                          {((application.acceptanceFeeAdminFee ?? 0) > 0 ||
                            (application.acceptanceFeeGatewayFee ?? 0) > 0) && (
                            <p className="mt-1 text-xs text-gray-500">
                              Includes
                              {(application.acceptanceFeeAdminFee ?? 0) > 0 && (
                                <> {application.acceptanceFeeCurrency === 'USD' ? '$' : '?'}
                                  {Number(application.acceptanceFeeAdminFee).toLocaleString()} admin fee</>
                              )}
                              {(application.acceptanceFeeAdminFee ?? 0) > 0 &&
                                (application.acceptanceFeeGatewayFee ?? 0) > 0 && ' +'}
                              {(application.acceptanceFeeGatewayFee ?? 0) > 0 && (
                                <> {application.acceptanceFeeCurrency === 'USD' ? '$' : '?'}
                                  {Number(application.acceptanceFeeGatewayFee).toLocaleString()} gateway fee</>
                              )}
                            </p>
                          )}
                        </div>
                      )}
                      {application.acceptanceFeeSession && (
                        <span>
                          Session: <span className="font-semibold text-gray-900">{application.acceptanceFeeSession}</span>
                        </span>
                      )}
                      <span
                        className={`px-3 py-1 font-medium ${
                          application.acceptanceFeeStatus === 'failed'
                            ? 'bg-red-100 text-red-700'
                            : 'bg-yellow-100 text-yellow-700'
                        }`}
                      >
                        {application.acceptanceFeeStatus === 'failed' ? 'Payment Failed' : 'Pending Payment'}
                      </span>
                    </div>
                    <button
                      onClick={handlePayAcceptanceFee}
                      disabled={isPayingAcceptance}
                      className="flex items-center justify-center gap-2 px-4 py-2 bg-ink-900 text-white font-medium hover:bg-primary-600 disabled:opacity-60 transition"
                    >
                      {isPayingAcceptance ? <Clock className="w-4 h-4 animate-spin" /> : <CreditCard className="w-4 h-4" />}
                      {isPayingAcceptance ? 'Starting payment...' : 'Pay Acceptance Fee'}
                    </button>
                  </>
                )}

                {acceptanceError && (
                  <p className="mt-3 text-sm text-red-600">{acceptanceError}</p>
                )}
              </div>
            )}

            {/* Admission documents — only for accepted applications */}
            {application?.status === 'accepted' && (
              <div className="bg-white shadow-sm border border-gray-100 border-l-4 border-l-green-500 p-6">
                <h3 className="font-bold text-gray-900 mb-2">Congratulations on your Admission</h3>
                <p className="text-sm text-gray-600 mb-4">
                  Your screening success letter and the statutory declaration form are now available.
                  Download, print and present both at matriculation.
                </p>
                <div className="flex flex-col sm:flex-row gap-3">
                  <button
                    onClick={() => handleDocumentDownload('success-letter')}
                    disabled={downloadingDoc !== null}
                    className="flex items-center justify-center gap-2 px-4 py-2 bg-ink-900 text-white font-medium hover:bg-ink-900/90 disabled:opacity-60 transition"
                  >
                    {downloadingDoc === 'success-letter' ? <Clock className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
                    Screening Success Letter
                  </button>
                  <button
                    onClick={() => handleDocumentDownload('oath-form')}
                    disabled={downloadingDoc !== null}
                    className="flex items-center justify-center gap-2 px-4 py-2 border border-ink-900 text-ink-900 font-medium hover:bg-ink-900 hover:text-white disabled:opacity-60 transition"
                  >
                    {downloadingDoc === 'oath-form' ? <Clock className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
                    Statutory Declaration Form
                  </button>
                </div>
                {documentError && (
                  <p className="mt-3 text-sm text-red-600">{documentError}</p>
                )}
              </div>
            )}

            {/* Payment */}
            {application && (
              <div className="bg-white shadow-sm border border-gray-100 p-6">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <h3 className="font-bold text-gray-900">Application Fee</h3>
                    <span
                      className={`px-3 py-1 text-sm font-medium ${
                        application.paymentStatus === 'completed'
                          ? 'bg-green-100 text-green-700'
                          : 'bg-yellow-100 text-yellow-700'
                      }`}
                    >
                      {application.paymentStatusDisplay}
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-4 text-sm text-gray-600">
                    {application.paymentAmount != null && (
                      <span>
                        Amount:{' '}
                        <span className="font-semibold text-gray-900">
                          {application.paymentCurrency === 'USD' ? '$' : '₦'}
                          {Number(application.paymentAmount).toLocaleString()}
                        </span>
                      </span>
                    )}
                    {application.paymentReference && (
                      <span>
                        Ref: <span className="font-mono text-gray-900">{application.paymentReference}</span>
                      </span>
                    )}
                    {application.paymentStatus === 'completed' ? (
                      <button
                        onClick={() => handleDocumentDownload('receipt')}
                        disabled={downloadingDoc !== null}
                        className="flex items-center justify-center gap-2 px-4 py-2 border border-ink-900 text-ink-900 font-medium hover:bg-ink-900 hover:text-white disabled:opacity-60 transition"
                      >
                        {downloadingDoc === 'receipt' ? <Clock className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
                        Payment Receipt
                      </button>
                    ) : (
                      <button
                        onClick={handlePayNow}
                        disabled={isPaying}
                        className="flex items-center justify-center gap-2 px-4 py-2 bg-ink-900 text-white font-medium hover:bg-primary-600 disabled:opacity-60 transition"
                      >
                        {isPaying ? <Clock className="w-4 h-4 animate-spin" /> : <CreditCard className="w-4 h-4" />}
                        {isPaying ? 'Starting payment...' : 'Pay Application Fee'}
                      </button>
                    )}
                  </div>
                </div>
                {documentError && (
                  <p className="mt-3 text-sm text-red-600">{documentError}</p>
                )}
                {payError && (
                  <p className="mt-3 text-sm text-red-600">{payError}</p>
                )}
              </div>
            )}

            {/* Progress Bar */}
            <div className="bg-white shadow-sm border border-gray-100 p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-bold text-gray-900">Application Progress</h3>
                <span className="text-2xl font-bold text-ink-900">{application?.progress}%</span>
              </div>
              <div className="w-full h-3 bg-gray-100 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-ink-900 to-primary-600 transition-all duration-500"
                  style={{ width: `${application?.progress}%` }}
                />
              </div>
            </div>

            {/* Tabs */}
            <div className="bg-white shadow-sm border border-gray-100">
              <div className="flex border-b">
                <button
                  onClick={() => setActiveTab('overview')}
                  className={`flex-1 py-4 font-medium text-center transition ${ activeTab === 'overview' ? 'text-ink-900 border-b-2 border-ink-900' : 'text-gray-500 hover:text-gray-700' }`}
                >
                  Overview
                </button>
                <button
                  onClick={() => setActiveTab('documents')}
                  className={`flex-1 py-4 font-medium text-center transition ${ activeTab === 'documents' ? 'text-ink-900 border-b-2 border-ink-900' : 'text-gray-500 hover:text-gray-700' }`}
                >
                  Documents
                </button>
                <button
                  onClick={() => setActiveTab('messages')}
                  className={`flex-1 py-4 font-medium text-center transition ${ activeTab === 'messages' ? 'text-ink-900 border-b-2 border-ink-900' : 'text-gray-500 hover:text-gray-700' }`}
                >
                  Messages ({application?.messages.length})
                </button>
              </div>

              <div className="p-6">
                {activeTab === 'overview' && (
                  <div className="space-y-6">
                    {/* Personal Information */}
                    <div>
                      <div className="flex items-center justify-between mb-4">
                        <h4 className="font-semibold text-gray-900">Personal Information</h4>
                        {isEditing && (
                          <div className="flex items-center gap-2">
                            <button
                              onClick={saveEditing}
                              disabled={saving}
                              className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white hover:bg-green-700 transition text-sm"
                            >
                              <Save className="w-4 h-4" />
                              {saving ? 'Saving...' : 'Save Changes'}
                            </button>
                            <button
                              onClick={cancelEditing}
                              className="flex items-center gap-2 px-4 py-2 bg-gray-200 text-gray-700 hover:bg-gray-300 transition text-sm"
                            >
                              <X className="w-4 h-4" />
                              Cancel
                            </button>
                          </div>
                        )}
                      </div>
                      {isEditing && editError && (
                        <div className="mb-4 p-3 bg-red-50 border border-red-200 text-sm text-red-700">
                          {editError}
                        </div>
                      )}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div className="p-4 bg-gray-50">
                          <p className="text-sm text-gray-500">Full Name</p>
                          {isEditing ? (
                            <div className="flex gap-2">
                              <input
                                type="text"
                                value={editForm.firstName}
                                onChange={e => setEditForm({ ...editForm, firstName: e.target.value })}
                                className="flex-1 px-3 py-2 border border-gray-300 text-sm"
                                placeholder="First name"
                              />
                              <input
                                type="text"
                                value={editForm.lastName}
                                onChange={e => setEditForm({ ...editForm, lastName: e.target.value })}
                                className="flex-1 px-3 py-2 border border-gray-300 text-sm"
                                placeholder="Last name"
                              />
                            </div>
                          ) : (
                            <p className="font-medium text-gray-900">{application?.firstName} {application?.lastName}</p>
                          )}
                        </div>
                        <div className="p-4 bg-gray-50">
                          <p className="text-sm text-gray-500">Email</p>
                          {isEditing ? (
                            <input
                              type="email"
                              value={editForm.email}
                              onChange={e => setEditForm({ ...editForm, email: e.target.value })}
                              className="w-full px-3 py-2 border border-gray-300 text-sm"
                            />
                          ) : (
                            <p className="font-medium text-gray-900">{application?.email}</p>
                          )}
                        </div>
                        <div className="p-4 bg-gray-50">
                          <p className="text-sm text-gray-500">Phone</p>
                          {isEditing ? (
                            <input
                              type="tel"
                              value={editForm.phone}
                              onChange={e => setEditForm({ ...editForm, phone: e.target.value })}
                              className="w-full px-3 py-2 border border-gray-300 text-sm"
                            />
                          ) : (
                            <p className="font-medium text-gray-900">{application?.phone}</p>
                          )}
                        </div>
                        <div className="p-4 bg-gray-50">
                          <p className="text-sm text-gray-500">Date of Birth</p>
                          {isEditing ? (
                            <input
                              type="date"
                              value={editForm.dateOfBirth}
                              onChange={e => setEditForm({ ...editForm, dateOfBirth: e.target.value })}
                              className="w-full px-3 py-2 border border-gray-300 text-sm"
                            />
                          ) : (
                            <p className="font-medium text-gray-900">{application?.dateOfBirth}</p>
                          )}
                        </div>
                        <div className="p-4 bg-gray-50">
                          <p className="text-sm text-gray-500">Gender</p>
                          <p className="font-medium text-gray-900">{application?.gender}</p>
                        </div>
                        <div className="p-4 bg-gray-50">
                          <p className="text-sm text-gray-500">Student Type</p>
                          <p className="font-medium text-gray-900">{application?.studentType}</p>
                        </div>
                        {(isUndergraduate || application?.jambRegistrationNumber) && (
                          <div className="p-4 bg-gray-50">
                            <p className="text-sm text-gray-500">JAMB Registration Number</p>
                            {isEditing ? (
                              <input
                                type="text"
                                value={editForm.jambRegistrationNumber || ''}
                                onChange={e => setEditForm({ ...editForm, jambRegistrationNumber: e.target.value.toUpperCase() })}
                                className="w-full px-3 py-2 border border-gray-300 text-sm uppercase"
                                placeholder="e.g. 202660304236IE"
                                maxLength={14}
                              />
                            ) : (
                              <p className="font-medium text-gray-900">{application?.jambRegistrationNumber || '—'}</p>
                            )}
                          </div>
                        )}
                        <div className="p-4 bg-gray-50 md:col-span-2">
                          <p className="text-sm text-gray-500">Address</p>
                          {isEditing ? (
                            <input
                              type="text"
                              value={editForm.address}
                              onChange={e => setEditForm({ ...editForm, address: e.target.value })}
                              className="w-full px-3 py-2 border border-gray-300 text-sm"
                            />
                          ) : (
                            <p className="font-medium text-gray-900">{application?.address}</p>
                          )}
                        </div>
                      </div>
                    </div>

                    {/* Academic Records */}
                    {application?.academicRecords && application.academicRecords.length > 0 && (
                      <div>
                        <h4 className="font-semibold text-gray-900 mb-4">Academic Records</h4>
                        <div className="space-y-3">
                          {application.academicRecords.map((rec: AcademicRecord, i: number) => (
                            <div key={i} className="p-4 bg-gray-50 flex items-center justify-between">
                              <div>
                                <p className="font-medium text-gray-900">{rec.institution_name}</p>
                                <p className="text-sm text-gray-500">{rec.type} — {rec.year_of_completion}</p>
                              </div>
                              <span className="text-sm text-gray-600 capitalize">{rec.grade || rec.status}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Progress Steps */}
                    {application?.steps && application.steps.length > 0 && (
                      <div>
                        <h4 className="font-semibold text-gray-900 mb-4">Application Steps</h4>
                        <div className="space-y-4">
                          {application?.steps.map((step: ApplicationStep, index: number) => (
                            <div key={index} className="flex items-start gap-4">
                              <div className={`w-10 h-10 flex items-center justify-center flex-shrink-0 ${ step.status === 'completed' ? 'bg-green-100 text-green-600' : step.status === 'in_progress' ? 'bg-blue-100 text-blue-600' : 'bg-gray-100 text-gray-400' }`}>
                                {step.status === 'completed' ? <CheckCircle className="w-5 h-5" /> :
                                 step.status === 'in_progress' ? <Clock className="w-5 h-5" /> :
                                 <div className="w-5 h-5 border-2 border-current" />}
                              </div>
                              <div className="flex-1">
                                <p className={`font-medium ${ step.status === 'completed' || step.status === 'in_progress' ? 'text-gray-900' : 'text-gray-400' }`}>
                                  {step.name}
                                </p>
                                {step.date && (
                                  <p className="text-sm text-gray-500">Completed on {step.date}</p>
                                )}
                                {step.status === 'in_progress' && (
                                  <p className="text-sm text-blue-600">In Progress</p>
                                )}
                                {step.decision && (
                                  <p className={`text-sm font-medium ${ step.decision === 'Accepted' ? 'text-green-600' : 'text-red-600' }`}>
                                    Decision: {step.decision}
                                  </p>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {activeTab === 'documents' && (
                  <div>
                    <div className="flex items-center justify-between mb-4">
                      <h4 className="font-semibold text-gray-900">Required Documents</h4>
                      <button className="flex items-center gap-2 px-4 py-2 bg-ink-900 text-white hover:bg-ink-900/90 transition">
                        <Upload className="w-4 h-4" />
                        Upload Document
                      </button>
                    </div>
                    <div className="space-y-3">
                    {application?.documents.map((doc: ApplicationDocument, index: number) => (
                        <div key={index} className="flex items-center justify-between p-4 bg-gray-50">
                          <div className="flex items-center gap-3">
                            <div className={`w-10 h-10 flex items-center justify-center ${ doc.status === 'verified' ? 'bg-green-100' : doc.status === 'under_review' ? 'bg-yellow-100' : 'bg-gray-100' }`}>
                              <FileText className={`w-5 h-5 ${ doc.status === 'verified' ? 'text-green-600' : doc.status === 'under_review' ? 'text-yellow-600' : 'text-gray-600' }`} />
                            </div>
                            <div>
                              <p className="font-medium text-gray-900">{doc.name}</p>
                              <p className="text-sm text-gray-500">
                                Uploaded on {doc.uploadDate}
                              </p>
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            <span className={`px-3 py-1 text-xs font-medium ${ doc.status === 'verified' ? 'bg-green-100 text-green-600' : doc.status === 'under_review' ? 'bg-yellow-100 text-yellow-600' : 'bg-gray-100 text-gray-600' }`}>
                              {doc.status === 'verified' ? 'Verified' :
                               doc.status === 'under_review' ? 'Under Review' :
                               'Pending'}
                            </span>
                            {canEdit && (
                              <div>
                                {replacingDoc === index ? (
                                  <div className="flex items-center gap-2">
                                    <input
                                      type="file"
                                      className="text-xs w-32"
                                      onChange={e => {
                                        const file = e.target.files?.[0];
                                        if (file) replaceDocument(index, file);
                                      }}
                                    />
                                    <button onClick={() => setReplacingDoc(null)} className="text-gray-500 hover:text-gray-700">
                                      <X className="w-4 h-4" />
                                    </button>
                                  </div>
                                ) : (
                                  <button
                                    onClick={() => setReplacingDoc(index)}
                                    className="text-sm text-ink-900 hover:underline"
                                  >
                                    Replace
                                  </button>
                                )}
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {activeTab === 'messages' && (
                  <div className="space-y-4">
                    {application?.messages.map((message: ApplicationMessage) => (
                      <div key={message.id} className={`p-4 ${ message.type === 'success' ? 'bg-green-50 border border-green-200' : message.type === 'action' ? 'bg-yellow-50 border border-yellow-200' : 'bg-blue-50 border border-blue-200' }`}>
                        <div className="flex items-start gap-3">
                          <div className={`w-8 h-8 flex items-center justify-center flex-shrink-0 ${ message.type === 'success' ? 'bg-green-100 text-green-600' : message.type === 'action' ? 'bg-yellow-100 text-yellow-600' : 'bg-blue-100 text-blue-600' }`}>
                            {message.type === 'success' ? <CheckCircle className="w-4 h-4" /> :
                             message.type === 'action' ? <AlertCircle className="w-4 h-4" /> :
                             <MessageSquare className="w-4 h-4" />}
                          </div>
                          <div className="flex-1">
                            <div className="flex items-center justify-between mb-1">
                              <p className="font-medium text-gray-900">{message.from}</p>
                              <p className="text-sm text-gray-500">{message.date}</p>
                            </div>
                            <p className="text-gray-700">{message.text}</p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Support */}
            <div className="bg-gradient-to-r from-ink-900 to-primary-600 p-6 text-white">
              <h3 className="font-bold text-lg mb-2">Need Assistance?</h3>
              <p className="text-white/80 mb-4">Our admissions team is here to help you with your application.</p>
              <div className="flex flex-wrap gap-4">
                <a href="mailto:admissions@bmu.edu.ng" className="flex items-center gap-2 px-4 py-2 bg-white/20 hover:bg-white/30 transition">
                  <Mail className="w-4 h-4" />
                  <span>admissions@bmu.edu.ng</span>
                </a>
                <a href="tel:+2348031110020" className="flex items-center gap-2 px-4 py-2 bg-white/20 hover:bg-white/30 transition">
                  <Phone className="w-4 h-4" />
                  <span>+234 803 111 0020</span>
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export const ApplicantPortal = () => {
  const { isAuthenticated, user, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-ink-900" />
      </div>
    );
  }

  const canAccess = isAuthenticated && !!user && ['applicant', 'student'].includes(user.role);

  return (
    <AnimatePresence mode="wait">
      {!canAccess ? (
        <ApplicantLogin key="login" />
      ) : (
        <ApplicantDashboard key="dashboard" />
      )}
    </AnimatePresence>
  );
};

