import { useState, useEffect, type ComponentType } from 'react';
import { Helmet } from 'react-helmet-async';
import { motion } from 'framer-motion';
import {
  GraduationCap,
  Users,
  Briefcase,
  Heart,
  Calendar,
  FileText,
  Bell,
  User,
  LogOut,
  MapPin,
  Mail,
  Phone,
  Globe,
  Award,
  Lock,
  AlertCircle,
  X,
  CheckCircle2,
} from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { apiClient } from '../../services/api';

interface AlumniDashboardData {
  profile: { grad_year: string; program: string; current_role: string; organization: string; location: string; bio: string; phone: string };
  updates: Array<{ title: string; date: string; type: string }>;
  events: Array<{ title: string; date: string; location: string; type: string }>;
  featured: Array<{ name: string; role: string; organization: string; year: string }>;
  sections: Array<{ title: string; description: string; count: string | null; icon: ComponentType<{ className?: string }> }>;
}

const SECTION_ICONS: Record<string, ComponentType<{ className?: string }>> = {
  'Alumni Directory': Users,
  'Job Board': Briefcase,
  Mentorship: Heart,
  Events: Calendar,
  Transcripts: FileText,
  'Give Back': Award,
};

export const AlumniPortal = () => {
  const { isAuthenticated, user, login, logout } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [loginError, setLoginError] = useState('');
  const [dashboard, setDashboard] = useState<AlumniDashboardData | null>(null);
  const [showDonate, setShowDonate] = useState(false);
  const [donationAmount, setDonationAmount] = useState('');
  const [donationPurpose, setDonationPurpose] = useState('General Fund');
  const [isDonating, setIsDonating] = useState(false);
  const [donationMsg, setDonationMsg] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  useEffect(() => {
    if (isAuthenticated && user?.role === 'alumni') {
      apiClient.get('/auth/alumni/dashboard')
        .then((res) => setDashboard(res.data))
        .catch(() => setDashboard(null));
    }
  }, [isAuthenticated, user]);

  useEffect(() => {
    if (!isAuthenticated || user?.role !== 'alumni') return;
    const params = new URLSearchParams(window.location.search);
    const ref = params.get('reference') || params.get('trxref');
    if (!ref) return;
    apiClient.post('/auth/alumni/donate/verify', { reference: ref })
      .then((res) => {
        if (res.data?.error) setDonationMsg({ type: 'error', text: res.data.error });
        else setDonationMsg({ type: 'success', text: `Donation verified. Reference: ${ref}` });
      })
      .catch((err: unknown) => {
        const e = err as { response?: { data?: { error?: string; detail?: string } } };
        setDonationMsg({ type: 'error', text: e?.response?.data?.error || e?.response?.data?.detail || 'Donation verification failed' });
      })
      .finally(() => {
        const clean = new URL(window.location.href);
        clean.searchParams.delete('reference');
        clean.searchParams.delete('trxref');
        window.history.replaceState({}, '', clean.toString());
      });
  }, [isAuthenticated, user?.role]);

  const handleDonate = async (e: React.FormEvent) => {
    e.preventDefault();
    setDonationMsg(null);
    setIsDonating(true);
    try {
      const res = await apiClient.post('/auth/alumni/donate/initialize', {
        amount: Number(donationAmount),
        purpose: donationPurpose,
        is_anonymous: false,
        redirect_url: window.location.href,
      });
      if (res.data?.error) {
        setDonationMsg({ type: 'error', text: res.data.error });
        return;
      }
      if (res.data?.authorization_url && !res.data?.mock) {
        window.location.href = res.data.authorization_url;
        return;
      }
      const verify = await apiClient.post('/auth/alumni/donate/verify', { reference: res.data.reference });
      if (verify.data?.error) {
        setDonationMsg({ type: 'error', text: verify.data.error });
      } else {
        setDonationMsg({ type: 'success', text: `Thank you for your donation! Reference: ${res.data.reference}` });
        setDonationAmount('');
      }
    } catch (err: unknown) {
      const e = err as { response?: { data?: { error?: string; detail?: string } } };
      setDonationMsg({ type: 'error', text: e?.response?.data?.error || e?.response?.data?.detail || 'Unable to process donation' });
    } finally {
      setIsDonating(false);
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginError('');
    setIsLoading(true);
    try {
      await login(email, password);
    } catch (err: unknown) {
      const e = err as { response?: { data?: { message?: string; detail?: string } } };
      setLoginError(e?.response?.data?.message || e?.response?.data?.detail || 'Invalid email or password');
    } finally {
      setIsLoading(false);
    }
  };

  if (!isAuthenticated || user?.role !== 'alumni') {
    return (
      <>
        <Helmet>
          <title>Alumni Login | Bayelsa Medical University</title>
          <meta name="description" content="Login to BMU Alumni Portal to connect with fellow graduates and access alumni resources." />
        </Helmet>

        <div className="min-h-screen bg-gradient-to-br from-ink-900 to-primary-600 pt-[180px] pb-12 px-4">
          <div className="max-w-md mx-auto">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="bg-white overflow-hidden"
            >
              {/* Header */}
              <div className="bg-gradient-to-br from-ink-900 to-primary-600 p-8 text-center">
                <div className="w-16 h-16 bg-white/20 flex items-center justify-center mx-auto mb-4">
                  <GraduationCap className="w-8 h-8 text-white" />
                </div>
                <h1 className="text-2xl font-bold text-white">Alumni Portal</h1>
                <p className="text-white/80 mt-2">Sign in to connect with your alma mater</p>
              </div>

              {/* Form */}
              <div className="p-8">
                {loginError && (
                  <div className="mb-6 p-3 bg-red-50 border border-red-200 flex items-center gap-2 text-red-700 text-sm">
                    <AlertCircle className="w-4 h-4 flex-shrink-0" />
                    {loginError}
                  </div>
                )}
                <form onSubmit={handleLogin} className="space-y-5">
                  <div>
                    <label className="block text-sm font-medium text-gray-800 mb-2">Email Address</label>
                    <div className="relative">
                      <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-600" />
                      <input
                        type="email"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        className="w-full pl-10 pr-4 py-3 border border-gray-200 focus:ring-2 focus:ring-ink-900 focus:border-transparent outline-none transition"
                        placeholder="alumni@bmu.edu.ng"
                        required
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-800 mb-2">Password</label>
                    <div className="relative">
                      <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-600" />
                      <input
                        type="password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        className="w-full pl-10 pr-4 py-3 border border-gray-200 focus:ring-2 focus:ring-ink-900 focus:border-transparent outline-none transition"
                        placeholder="Enter your password"
                        required
                      />
                    </div>
                  </div>

                  <button
                    type="submit"
                    disabled={isLoading}
                    className="w-full py-3 bg-gradient-to-r from-ink-900 to-primary-600 text-white font-semibold hover:opacity-90 transition disabled:opacity-50"
                  >
                    {isLoading ? 'Signing in...' : 'Sign In'}
                  </button>
                </form>

                <div className="mt-6 text-center space-y-3">
                  <a href="#" className="text-sm text-ink-900 hover:underline block">Forgot password?</a>
                  <p className="text-sm text-gray-800">
                    Need help? Contact <a href="mailto:alumni@bmu.edu.ng" className="text-ink-900 hover:underline">alumni@bmu.edu.ng</a>
                  </p>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </>
    );
  }

  return (
    <>
      <Helmet>
        <title>Alumni Portal | Bayelsa Medical University</title>
        <meta name="description" content="BMU Alumni Portal - Connect with fellow graduates, access career resources, and stay involved with your alma mater." />
      </Helmet>

      <div className="min-h-screen bg-gray-50">
        {/* Header */}
        <div className="bg-gradient-to-r from-ink-900 to-primary-600 text-white">
          <div className="container-custom py-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className="w-14 h-14 bg-white/20 flex items-center justify-center">
                  <GraduationCap className="w-7 h-7" />
                </div>
                <div>
                  <h1 className="font-bold text-xl">Alumni Portal</h1>
                  <p className="text-sm text-white/70">Class of {dashboard?.profile?.grad_year || '2019'}</p>
                </div>
              </div>
              <div className="flex items-center gap-4">
                <button aria-label="Notifications" className="p-2 hover:bg-white/10 transition relative">
                  <Bell className="w-5 h-5" />
                  <span className="absolute top-1 right-1 w-2 h-2 bg-primary-600"></span>
                </button>
                <button className="flex items-center gap-2 px-4 py-2 hover:bg-white/10 transition">
                  <User className="w-5 h-5" />
                  <span className="hidden md:inline">{user?.full_name || user?.first_name}</span>
                </button>
                <button onClick={logout} className="p-2 hover:bg-white/10 transition" aria-label="Log out">
                  <LogOut className="w-5 h-5" />
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Main Content */}
        <div className="container-custom py-8">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Left Column - Profile & Quick Links */}
            <div className="space-y-6">
              {/* Profile Card */}
              <div className="bg-white shadow-sm border border-gray-100 p-6">
                <div className="flex items-center gap-4 mb-4">
                  <div className="w-20 h-20 bg-ink-900/10 flex items-center justify-center text-2xl">
                    👩‍⚕️
                  </div>
                  <div>
                    <h2 className="font-bold text-lg text-gray-900">{user?.full_name || 'Dr. Sarah Johnson'}</h2>
                    <p className="text-sm text-primary-600">{dashboard?.profile?.program || 'MBBS (Medicine & Surgery)'}</p>
                    <p className="text-xs text-gray-500">Class of {dashboard?.profile?.grad_year || '2019'}</p>
                  </div>
                </div>
                <div className="space-y-2 text-sm">
                  <div className="flex items-center gap-2 text-gray-600">
                    <Briefcase className="w-4 h-4" />
                    <span>{dashboard?.profile?.current_role || 'Medical Officer'}</span>
                  </div>
                  <div className="flex items-center gap-2 text-gray-600">
                    <MapPin className="w-4 h-4" />
                    <span>{dashboard?.profile?.location || 'Bayelsa, Nigeria'}</span>
                  </div>
                  <div className="flex items-center gap-2 text-gray-600">
                    <Mail className="w-4 h-4" />
                    <span>{user?.email || 'alumni@bmu.edu.ng'}</span>
                  </div>
                </div>
                <button className="w-full mt-4 py-2 border border-ink-900 text-ink-900 font-medium hover:bg-ink-900 hover:text-white transition">
                  Edit Profile
                </button>
              </div>

              {/* Portal Sections */}
              <div className="bg-white shadow-sm border border-gray-100 p-4">
                <h3 className="font-bold text-gray-900 mb-4">Portal Sections</h3>
                <div className="space-y-2">
                  {(dashboard?.sections || [
                    { title: 'Alumni Directory', description: 'Connect with fellow graduates', count: '2,500+', icon: Users },
                    { title: 'Job Board', description: 'Career opportunities', count: '150', icon: Briefcase },
                    { title: 'Mentorship', description: 'Give back to students', count: '85', icon: Heart },
                    { title: 'Events', description: 'Reunions & networking', count: '12', icon: Calendar },
                    { title: 'Transcripts', description: 'Request documents', count: null, icon: FileText },
                    { title: 'Give Back', description: 'Support your alma mater', count: null, icon: Award }
                  ]).map((section) => {
                    const Icon = SECTION_ICONS[section.title] || Users;
                    return (
                    <button
                      key={section.title}
                      className="w-full flex items-center gap-3 p-3 hover:bg-gray-50 transition text-left group"
                    >
                      <div className="w-10 h-10 bg-ink-900/10 flex items-center justify-center group-hover:bg-ink-900/20 transition">
                        <Icon className="w-5 h-5 text-ink-900" />
                      </div>
                      <div className="flex-1">
                        <div className="font-medium text-gray-900">{section.title}</div>
                        <div className="text-xs text-gray-500">{section.description}</div>
                      </div>
                      {section.count && (
                        <span className="text-xs bg-primary-600/20 text-ink-900 px-2 py-1 font-medium">
                          {section.count}
                        </span>
                      )}
                    </button>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Middle Column - Updates & Events */}
            <div className="space-y-6">
              {/* Welcome Message */}
              <div className="bg-white shadow-sm border border-gray-100 p-6">
                <h2 className="text-xl font-bold text-gray-900 mb-2">Welcome back, {user?.first_name || 'Dr. Sarah'}!</h2>
                <p className="text-gray-600">Stay connected with your alma mater and fellow alumni. There are new updates since your last visit.</p>
              </div>

              {/* Recent Updates */}
              <div className="bg-white shadow-sm border border-gray-100 p-6">
                <h3 className="font-bold text-gray-900 mb-4">Recent Updates</h3>
                <div className="space-y-4">
                  {(dashboard?.updates || [
                    { title: '2024 Alumni Reunion Announced', date: '3 days ago', type: 'event' },
                    { title: 'New Job: Chief Medical Officer at LUTH', date: '1 week ago', type: 'job' },
                    { title: 'Mentorship Program Registration Open', date: '2 weeks ago', type: 'mentorship' }
                  ]).map((update, index) => (
                    <div key={index} className="flex items-start gap-3 pb-4 border-b last:border-0 last:pb-0">
                      <div className={`w-8 h-8 flex items-center justify-center flex-shrink-0 ${ update.type === 'event' ? 'bg-purple-100' : update.type === 'job' ? 'bg-blue-100' : 'bg-green-100' }`}>
                        {update.type === 'event' ? <Calendar className="w-4 h-4 text-purple-600" /> :
                         update.type === 'job' ? <Briefcase className="w-4 h-4 text-blue-600" /> :
                         <Heart className="w-4 h-4 text-green-600" />}
                      </div>
                      <div className="flex-1">
                        <p className="font-medium text-gray-900">{update.title}</p>
                        <p className="text-xs text-gray-500">{update.date}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Upcoming Events */}
              <div className="bg-white shadow-sm border border-gray-100 p-6">
                <h3 className="font-bold text-gray-900 mb-4">Upcoming Events</h3>
                <div className="space-y-4">
                  {(dashboard?.events || [
                    { title: 'Class of 2019 Reunion', date: 'December 15, 2024', location: 'BMU Campus', type: 'Reunion' },
                    { title: 'Healthcare Leaders Networking', date: 'November 20, 2024', location: 'Lagos', type: 'Networking' },
                    { title: 'Alumni Homecoming 2024', date: 'February 14, 2025', location: 'BMU Campus', type: 'Homecoming' }
                  ]).map((event, index) => (
                    <div key={index} className="flex items-center gap-4 p-3 bg-gray-50">
                      <div className="w-12 h-12 bg-primary-600/10 flex items-center justify-center flex-shrink-0">
                        <Calendar className="w-6 h-6 text-primary-600" />
                      </div>
                      <div className="flex-1">
                        <p className="font-medium text-gray-900">{event.title}</p>
                        <p className="text-sm text-gray-500">{event.location}</p>
                      </div>
                      <div className="text-right">
                        <span className="inline-block px-2 py-1 bg-ink-900/10 text-ink-900 text-xs font-medium mb-1">
                          {event.type}
                        </span>
                        <p className="text-xs text-gray-500">{event.date}</p>
                      </div>
                    </div>
                  ))}
                </div>
                <button className="w-full mt-4 py-2 text-ink-900 font-medium hover:underline">
                  View All Events
                </button>
              </div>
            </div>

            {/* Right Column - Featured & Networking */}
            <div className="space-y-6">
              {/* Featured Alumni */}
              <div className="bg-white shadow-sm border border-gray-100 p-6">
                <h3 className="font-bold text-gray-900 mb-4">Featured Alumni</h3>
                <div className="space-y-4">
                  {(dashboard?.featured || [
                    { name: 'Dr. Michael Brown', role: 'Surgeon', organization: 'Johns Hopkins', year: '2015' },
                    { name: 'Dr. Chioma Nwosu', role: 'Public Health Director', organization: 'WHO Nigeria', year: '2017' },
                    { name: 'Dr. James Peters', role: 'Medical Researcher', organization: 'NIH', year: '2016' }
                  ]).map((alumnus, index) => (
                    <div key={index} className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-gray-100 flex items-center justify-center">
                        👨‍⚕️
                      </div>
                      <div className="flex-1">
                        <p className="font-medium text-gray-900 text-sm">{alumnus.name}</p>
                        <p className="text-xs text-gray-500">{alumnus.role}</p>
                        <p className="text-xs text-primary-600">{alumnus.organization}</p>
                      </div>
                      <span className="text-xs text-gray-400">'{alumnus.year}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Give Back CTA */}
              <div className="bg-gradient-to-br from-ink-900 to-primary-600 p-6 text-white">
                <Award className="w-8 h-8 mb-3" />
                <h3 className="font-bold text-lg mb-2">Give Back to BMU</h3>
                <p className="text-sm text-white/80 mb-4">Support the next generation of healthcare professionals through mentorship, donations, or career opportunities.</p>
                <button
                  onClick={() => setShowDonate(true)}
                  className="w-full py-2 bg-primary-600 text-white font-bold hover:bg-white hover:text-ink-900 transition"
                >
                  Get Involved
                </button>
              </div>

              {/* Stay Connected */}
              <div className="bg-white shadow-sm border border-gray-100 p-6">
                <h3 className="font-bold text-gray-900 mb-4">Stay Connected</h3>
                <div className="space-y-3">
                  <a href="#" className="flex items-center gap-3 p-3 hover:bg-gray-50 transition">
                    <Globe className="w-5 h-5 text-ink-900" />
                    <span className="text-sm">Alumni Website</span>
                  </a>
                  <a href="#" className="flex items-center gap-3 p-3 hover:bg-gray-50 transition">
                    <Users className="w-5 h-5 text-primary-600" />
                    <span className="text-sm">LinkedIn Group</span>
                  </a>
                  <a href="#" className="flex items-center gap-3 p-3 hover:bg-gray-50 transition">
                    <Mail className="w-5 h-5 text-primary-600" />
                    <span className="text-sm">Alumni Newsletter</span>
                  </a>
                </div>
              </div>

              {/* Contact */}
              <div className="bg-gray-50 p-4">
                <h3 className="font-bold text-gray-900 mb-3">Alumni Office</h3>
                <div className="space-y-2 text-sm">
                  <a href="tel:+2348031110020" className="flex items-center gap-2 text-gray-600 hover:text-ink-900 transition">
                    <Phone className="w-4 h-4" />
                    +234 803 111 0020
                  </a>
                  <a href="mailto:alumni@bmu.edu.ng" className="flex items-center gap-2 text-gray-600 hover:text-ink-900 transition">
                    <Mail className="w-4 h-4" />
                    alumni@bmu.edu.ng
                  </a>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Donation Modal */}
      {showDonate && (
        <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4" onClick={() => setShowDonate(false)}>
          <div className="bg-white w-full max-w-md" onClick={(e) => e.stopPropagation()}>
            <div className="bg-gradient-to-r from-ink-900 to-primary-600 p-6 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Award className="w-6 h-6 text-white" />
                <h3 className="font-bold text-white">Give Back to BMU</h3>
              </div>
              <button onClick={() => setShowDonate(false)} className="p-1 hover:bg-white/10 transition text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleDonate} className="p-6 space-y-5">
              {donationMsg && (
                <div className={`p-3 flex items-start gap-2 text-sm ${donationMsg.type === 'success' ? 'bg-green-50 text-green-800 border border-green-200' : 'bg-red-50 text-red-700 border border-red-200'}`}>
                  {donationMsg.type === 'success' ? <CheckCircle2 className="w-4 h-4 flex-shrink-0 mt-0.5" /> : <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />}
                  {donationMsg.text}
                </div>
              )}
              <div>
                <label className="block text-sm font-medium text-gray-800 mb-2">Donation Amount (₦)</label>
                <input
                  type="number"
                  min="1000"
                  step="100"
                  required
                  value={donationAmount}
                  onChange={(e) => setDonationAmount(e.target.value)}
                  placeholder="e.g. 50000"
                  className="w-full px-4 py-3 border border-gray-200 focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none transition"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-800 mb-2">Purpose</label>
                <select
                  value={donationPurpose}
                  onChange={(e) => setDonationPurpose(e.target.value)}
                  className="w-full px-4 py-3 border border-gray-200 focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none transition"
                >
                  <option>General Fund</option>
                  <option>ASAA Endowment Fund</option>
                  <option>Scholarship Fund</option>
                  <option>Library Development</option>
                  <option>Research Support</option>
                </select>
              </div>
              <button
                type="submit"
                disabled={isDonating}
                className="w-full py-3 bg-gradient-to-r from-ink-900 to-primary-600 text-white font-semibold hover:opacity-90 transition disabled:opacity-50"
              >
                {isDonating ? 'Processing...' : 'Donate'}
              </button>
              <p className="text-xs text-gray-500 text-center">Secure payment. A payment reference will be issued on completion.</p>
            </form>
          </div>
        </div>
      )}
    </>
  );
};

