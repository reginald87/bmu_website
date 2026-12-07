import { useState, useEffect, useCallback } from 'react';
import type { ElementType } from 'react';
import { Helmet } from 'react-helmet-async';
import {
  Home, BedDouble, Loader2, AlertCircle, CheckCircle2,
  XCircle, CreditCard, FileText, Users, Shield,
  Clock, CheckCheck, Ban,
} from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { apiClient } from '../../services/api';

interface Allocation {
  id: number;
  hostel_name: string;
  room_number: string;
  bed_space: string;
  status: string;
  status_display: string;
  allocation_type: string;
  allocation_type_display: string;
  payment_status: string;
  payment_amount: number;
  payment_deadline: string | null;
  paid_at: string | null;
  requested_at: string;
  allocated_at: string | null;
  responded_at: string | null;
}

interface Eligibility {
  eligible: boolean;
  gender: string | null;
  level: number;
  fee_clear: boolean;
  has_existing: boolean;
  existing_status: string | null;
  reason: string | null;
}

interface HostelData {
  session: string;
  allocation: Allocation | null;
  eligibility: Eligibility;
  fee_amount: number;
  payment_days: number;
}

interface HostelRule {
  id: number;
  title: string;
  description: string;
  penalty: string;
  category: string;
  display_order: number;
}

interface CardData {
  student_name: string;
  matric_number: string;
  photo_url: string;
  department: string;
  faculty: string;
  session: string;
  hostel_name: string;
  campus: string;
  room_number: string;
  bed_space: string;
  allocation_id: number;
  allocated_at: string;
}

type Tab = 'allocation' | 'rules' | 'card';

export const StudentHostel = () => {
  const { user } = useAuth();
  const [data, setData] = useState<HostelData | null>(null);
  const [rules, setRules] = useState<HostelRule[]>([]);
  const [cardData, setCardData] = useState<CardData | null>(null);
  const [activeTab, setActiveTab] = useState<Tab>('allocation');
  const [isLoading, setIsLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const load = useCallback(() => {
    if (user?.role !== 'student') return;
    apiClient.get('/auth/student/hostel')
      .then((res) => setData(res.data))
      .catch(() => {})
      .finally(() => setIsLoading(false));
  }, [user]);

  const loadRules = useCallback(() => {
    apiClient.get('/auth/student/hostel/rules')
      .then((res) => setRules(res.data?.rules || []))
      .catch(() => {});
  }, []);

  const loadCard = useCallback(() => {
    apiClient.get('/auth/student/hostel/card')
      .then((res) => { if (!res.data?.error) setCardData(res.data); })
      .catch(() => {});
  }, []);

  useEffect(() => {
    load();
    loadRules();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  useEffect(() => {
    if (activeTab === 'card') loadCard();
  }, [activeTab, loadCard]);

  const handleApply = async () => {
    setSubmitting(true);
    setMessage(null);
    try {
      const res = await apiClient.post('/auth/student/hostel/apply', {});
      if (res.data?.error) {
        setMessage({ type: 'error', text: res.data.error });
      } else {
        setMessage({ type: 'success', text: res.data?.message || 'Application submitted successfully' });
        load();
      }
    } catch (err: unknown) {
      const e = err as { response?: { data?: { error?: string; detail?: string } } };
      setMessage({ type: 'error', text: e?.response?.data?.error || e?.response?.data?.detail || 'Failed to submit application' });
    } finally {
      setSubmitting(false);
    }
  };

  const handleAccept = async () => {
    if (!data?.allocation) return;
    setSubmitting(true);
    setMessage(null);
    try {
      const res = await apiClient.post(`/auth/student/hostel/${data.allocation.id}/accept`);
      if (res.data?.error) {
        setMessage({ type: 'error', text: res.data.error });
      } else {
        setMessage({ type: 'success', text: res.data?.message || 'Allocation accepted' });
        load();
      }
    } catch {
      setMessage({ type: 'error', text: 'Failed to accept allocation' });
    } finally {
      setSubmitting(false);
    }
  };

  const handleReject = async () => {
    if (!data?.allocation) return;
    setSubmitting(true);
    setMessage(null);
    try {
      const res = await apiClient.post(`/auth/student/hostel/${data.allocation.id}/reject`);
      if (res.data?.error) {
        setMessage({ type: 'error', text: res.data.error });
      } else {
        setMessage({ type: 'success', text: res.data?.message || 'Allocation rejected' });
        load();
      }
    } catch {
      setMessage({ type: 'error', text: 'Failed to reject allocation' });
    } finally {
      setSubmitting(false);
    }
  };

  const handlePay = async () => {
    if (!data?.allocation) return;
    setSubmitting(true);
    setMessage(null);
    try {
      const res = await apiClient.post('/auth/student/payment/initialize', {
        session: data.session,
        semester: '',
        installment: 'full',
        gateway: 'paystack',
      });
      if (res.data?.authorization_url) {
        window.location.href = res.data.authorization_url;
      } else {
        setMessage({ type: 'error', text: 'Payment initialization failed' });
      }
    } catch {
      setMessage({ type: 'error', text: 'Failed to initialize payment' });
    } finally {
      setSubmitting(false);
    }
  };

  const allocation = data?.allocation;
  const eligibility = data?.eligibility;
  const canApply = eligibility?.eligible && !allocation;

  const statusColor = (status: string) => {
    switch (status) {
      case 'allocated': return 'bg-green-50 text-green-700';
      case 'accepted': return 'bg-blue-50 text-blue-700';
      case 'offered': return 'bg-amber-50 text-amber-700';
      case 'pending': return 'bg-gray-100 text-gray-600';
      case 'rejected': case 'expired': return 'bg-red-50 text-red-600';
      case 'cancelled': return 'bg-gray-100 text-gray-400';
      default: return 'bg-gray-100 text-gray-600';
    }
  };

  return (
    <>
      <Helmet>
        <title>Hostel | Student Portal - BMU</title>
      </Helmet>

      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Hostel Accommodation</h1>
        <p className="text-sm text-gray-500 mt-1">
          {data ? `Session: ${data.session}` : 'Loading...'}
          {eligibility?.gender && ` · ${eligibility.gender === 'male' ? 'Male' : 'Female'} hostel`}
        </p>
      </div>

      {message && (
        <div className={`mb-6 p-4 flex items-center gap-2 text-sm ${message.type === 'success' ? 'bg-green-50 text-green-800 border border-green-200' : 'bg-red-50 text-red-700 border border-red-200'}`}>
          {message.type === 'success' ? <CheckCircle2 className="w-5 h-5" /> : <AlertCircle className="w-5 h-5" />}
          {message.text}
        </div>
      )}

      {eligibility && !eligibility.eligible && !allocation && (
        <div className="mb-6 p-4 bg-amber-50 border border-amber-200 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-sm font-medium text-amber-800">Not eligible for hostel application</p>
            <p className="text-xs text-amber-700 mt-1">{eligibility.reason}</p>
          </div>
        </div>
      )}

      <div className="flex gap-1 mb-6 border-b border-gray-200 overflow-x-auto">
        {([
          { key: 'allocation', label: 'My Allocation', icon: Home },
          { key: 'rules', label: 'Rules & Penalties', icon: Shield },
          { key: 'card', label: 'Allocation Card', icon: FileText },
        ] as { key: Tab; label: string; icon: ElementType }[]).map(tab => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition whitespace-nowrap ${
              activeTab === tab.key
                ? 'border-primary-600 text-primary-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center py-20">
          <Loader2 className="w-8 h-8 text-primary-600 animate-spin" />
        </div>
      ) : (
        <>
          {activeTab === 'allocation' && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white p-6 shadow-sm border border-gray-100 rounded">
                <div className="flex items-center gap-3 mb-6">
                  <Home className="w-6 h-6 text-primary-600" />
                  <h3 className="font-bold text-gray-900">My Allocation</h3>
                </div>
                {allocation ? (
                  <div className="space-y-4">
                    <div className="p-4 border border-gray-100">
                      <div className="flex items-start gap-3">
                        <BedDouble className="w-6 h-6 text-gray-400 flex-shrink-0" />
                        <div className="flex-1">
                          <div className="font-semibold text-gray-900">{allocation.hostel_name}</div>
                          <div className="text-sm text-gray-500 mt-1">
                            Room {allocation.room_number || '—'} · {allocation.bed_space || '—'}
                          </div>
                          <div className="text-xs text-gray-400 mt-1">
                            {allocation.allocation_type_display}
                          </div>
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center justify-between p-4 bg-gray-50">
                      <span className="text-sm text-gray-600">Status</span>
                      <span className={`text-sm font-semibold px-3 py-1 ${statusColor(allocation.status)}`}>
                        {allocation.status_display}
                      </span>
                    </div>

                    <div className="grid grid-cols-2 gap-3 text-sm">
                      <div className="p-3 border border-gray-100"><div className="text-xs text-gray-500">Payment</div><div className={`font-medium ${allocation.payment_status === 'paid' ? 'text-green-700' : 'text-amber-700'}`}>{allocation.payment_status === 'paid' ? 'Paid' : 'Unpaid'}</div></div>
                      <div className="p-3 border border-gray-100"><div className="text-xs text-gray-500">Requested</div><div className="font-medium text-gray-800">{allocation.requested_at ? new Date(allocation.requested_at).toLocaleDateString('en-NG') : '-'}</div></div>
                      <div className="p-3 border border-gray-100"><div className="text-xs text-gray-500">Allocated</div><div className="font-medium text-gray-800">{allocation.allocated_at ? new Date(allocation.allocated_at).toLocaleDateString('en-NG') : 'Not yet'}</div></div>
                      <div className="p-3 border border-gray-100"><div className="text-xs text-gray-500">Next Step</div><div className="font-medium text-gray-800">{allocation.status === 'pending' ? 'Wait for assignment/approval' : allocation.status === 'offered' ? 'Accept or reject offer' : allocation.status === 'accepted' && allocation.payment_status !== 'paid' ? 'Pay hostel fee' : allocation.status === 'allocated' ? 'Report to warden/check-in' : 'No action required'}</div></div>
                    </div>

                    {['accepted', 'offered'].includes(allocation.status) && (
                      <div className="p-4 bg-amber-50 border border-amber-200">
                        <div className="flex items-center gap-2 mb-2">
                          <CreditCard className="w-4 h-4 text-amber-600" />
                          <span className="text-sm font-semibold text-amber-800">Payment Required</span>
                        </div>
                        <p className="text-sm text-amber-700">
                          Hostel fee: <strong>₦{allocation.payment_amount.toLocaleString()}</strong>
                        </p>
                        {allocation.payment_deadline && (
                          <p className="text-xs text-amber-600 mt-1 flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            Pay by: {new Date(allocation.payment_deadline).toLocaleDateString('en-NG', { day: 'numeric', month: 'short', year: 'numeric' })}
                          </p>
                        )}
                        {allocation.status === 'accepted' && (
                          <button
                            onClick={handlePay}
                            disabled={submitting}
                            className="mt-3 w-full py-2.5 bg-amber-600 text-white text-sm font-semibold hover:bg-amber-700 transition inline-flex items-center justify-center gap-2 disabled:opacity-50"
                          >
                            {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <CreditCard className="w-4 h-4" />}
                            Pay ₦{allocation.payment_amount.toLocaleString()}
                          </button>
                        )}
                      </div>
                    )}

                    {allocation.status === 'allocated' && allocation.payment_status === 'paid' && (
                      <div className="p-4 bg-green-50 border border-green-200">
                        <div className="flex items-center gap-2">
                          <CheckCheck className="w-4 h-4 text-green-600" />
                          <span className="text-sm font-semibold text-green-800">Payment Confirmed</span>
                        </div>
                        {allocation.paid_at && (
                          <p className="text-xs text-green-600 mt-1">
                            Paid on {new Date(allocation.paid_at).toLocaleDateString('en-NG')}
                          </p>
                        )}
                      </div>
                    )}

                    {allocation.status === 'offered' && (
                      <div className="flex gap-3">
                        <button
                          onClick={handleAccept}
                          disabled={submitting}
                          className="flex-1 py-2.5 bg-green-600 text-white text-sm font-semibold hover:bg-green-700 transition inline-flex items-center justify-center gap-2 disabled:opacity-50"
                        >
                          {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
                          Accept
                        </button>
                        <button
                          onClick={handleReject}
                          disabled={submitting}
                          className="flex-1 py-2.5 border border-red-300 text-red-600 text-sm font-semibold hover:bg-red-50 transition inline-flex items-center justify-center gap-2 disabled:opacity-50"
                        >
                          <XCircle className="w-4 h-4" />
                          Reject
                        </button>
                      </div>
                    )}

                    {allocation.status === 'pending' && (
                      <div className="p-3 bg-gray-50 border border-gray-200 text-sm text-gray-600 text-center">
                        Application under review — you will be notified once a space is assigned.
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="py-10 text-center">
                    <BedDouble className="w-12 h-12 text-primary-600/40 mx-auto mb-4" />
                    <p className="text-gray-600 mb-1">No hostel allocation for this session.</p>
                    {canApply ? (
                      <p className="text-xs text-gray-400 mb-4">Apply for hostel accommodation — a space will be assigned to you automatically.</p>
                    ) : eligibility?.reason ? (
                      <p className="text-xs text-amber-600">{eligibility.reason}</p>
                    ) : null}
                    {canApply && (
                      <button
                        onClick={handleApply}
                        disabled={submitting}
                        className="mt-4 px-6 py-2.5 bg-primary-600 text-white text-sm font-semibold hover:bg-primary-700 transition inline-flex items-center gap-2 disabled:opacity-50"
                      >
                        {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <BedDouble className="w-4 h-4" />}
                        Apply for Hostel
                      </button>
                    )}
                  </div>
                )}
              </div>

              <div className="space-y-4">
                <div className="bg-white p-6 shadow-sm border border-gray-100 rounded">
                  <h3 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                    <Shield className="w-5 h-5 text-primary-600" />
                    Hostel Information
                  </h3>
                  <div className="space-y-3 text-sm">
                    <div className="flex justify-between py-2 border-b border-gray-50">
                      <span className="text-gray-500">Accommodation Fee</span>
                      <span className="font-semibold">₦{(data?.fee_amount || 100000).toLocaleString()}</span>
                    </div>
                    <div className="flex justify-between py-2 border-b border-gray-50">
                      <span className="text-gray-500">Payment Deadline</span>
                      <span className="font-semibold">{data?.payment_days || 4} days after acceptance</span>
                    </div>
                    <div className="flex justify-between py-2 border-b border-gray-50">
                      <span className="text-gray-500">Your Gender</span>
                      <span className="font-semibold capitalize">{eligibility?.gender || 'Not set'}</span>
                    </div>
                    <div className="flex justify-between py-2">
                      <span className="text-gray-500">Level</span>
                      <span className="font-semibold">{eligibility?.level || '—'}</span>
                    </div>
                  </div>
                </div>

                <div className="bg-white p-6 shadow-sm border border-gray-100 rounded">
                  <h3 className="font-bold text-gray-900 mb-3">How It Works</h3>
                  <ol className="space-y-2 text-sm text-gray-600">
                    <li className="flex gap-2"><span className="font-bold text-primary-600">1.</span> Click "Apply for Hostel" — no selection needed</li>
                    <li className="flex gap-2"><span className="font-bold text-primary-600">2.</span> The system automatically assigns you an available bed space</li>
                    <li className="flex gap-2"><span className="font-bold text-primary-600">3.</span> Wait for approval from hostel management</li>
                    <li className="flex gap-2"><span className="font-bold text-primary-600">4.</span> Accept the offer and pay ₦{(data?.fee_amount || 100000).toLocaleString()} within {data?.payment_days || 4} days</li>
                    <li className="flex gap-2"><span className="font-bold text-primary-600">5.</span> Collect your allocation card from the warden</li>
                  </ol>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'rules' && (
            <div className="bg-white border border-gray-100 shadow-sm rounded">
              <div className="p-5 border-b border-gray-100">
                <h3 className="font-bold text-gray-900 flex items-center gap-2">
                  <Shield className="w-5 h-5 text-primary-600" />
                  Hostel Rules & Penalties
                </h3>
                <p className="text-xs text-gray-500 mt-1">
                  All hostel residents must adhere to these rules. Violations may result in fines, suspension, or eviction.
                </p>
              </div>
              <div className="divide-y divide-gray-100">
                {rules.map(rule => (
                  <div key={rule.id} className="p-5">
                    <div className="flex items-start gap-3">
                      <div className="flex-shrink-0 w-8 h-8 bg-primary-50 rounded flex items-center justify-center">
                        <Shield className="w-4 h-4 text-primary-600" />
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <h4 className="font-semibold text-gray-900 text-sm">{rule.title}</h4>
                          <span className="text-xs px-2 py-0.5 bg-gray-100 text-gray-500 capitalize">{rule.category}</span>
                        </div>
                        <p className="text-sm text-gray-600 mb-2">{rule.description}</p>
                        {rule.penalty && (
                          <div className="flex items-start gap-2 p-2.5 bg-red-50 border border-red-100">
                            <Ban className="w-4 h-4 text-red-500 flex-shrink-0 mt-0.5" />
                            <div>
                              <span className="text-xs font-semibold text-red-700">Penalty: </span>
                              <span className="text-xs text-red-600">{rule.penalty}</span>
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
                {rules.length === 0 && (
                  <div className="p-10 text-center text-gray-400">
                    <Shield className="w-10 h-10 mx-auto mb-3 opacity-30" />
                    <p className="text-sm">No rules published yet.</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {activeTab === 'card' && (
            <div>
              {cardData ? (
                <div className="max-w-md mx-auto">
                  <div className="bg-white border-2 border-gray-200 rounded-lg overflow-hidden shadow-lg">
                    <div className="bg-ink-900 text-white p-4 text-center">
                      <h2 className="text-lg font-bold">BAYELSA MEDICAL UNIVERSITY</h2>
                      <p className="text-xs text-gray-300 mt-0.5">Hostel Allocation Card</p>
                    </div>

                    <div className="p-5">
                      <div className="flex gap-4 mb-4">
                        {cardData.photo_url ? (
                          <img
                            src={cardData.photo_url}
                            alt="Student"
                            className="w-20 h-24 object-cover border border-gray-200 rounded"
                          />
                        ) : (
                          <div className="w-20 h-24 bg-gray-100 border border-gray-200 rounded flex items-center justify-center">
                            <Users className="w-8 h-8 text-gray-300" />
                          </div>
                        )}
                        <div className="flex-1 space-y-1.5 text-sm">
                          <div>
                            <span className="text-xs text-gray-500">Name:</span>
                            <p className="font-semibold text-gray-900">{cardData.student_name}</p>
                          </div>
                          <div>
                            <span className="text-xs text-gray-500">Matric No:</span>
                            <p className="font-semibold text-gray-900">{cardData.matric_number}</p>
                          </div>
                          <div>
                            <span className="text-xs text-gray-500">Department:</span>
                            <p className="font-semibold text-gray-900">{cardData.department || '—'}</p>
                          </div>
                        </div>
                      </div>

                      <div className="border-t border-gray-200 pt-4 space-y-2 text-sm">
                        <div className="flex justify-between">
                          <span className="text-gray-500">Hostel</span>
                          <span className="font-semibold">{cardData.hostel_name}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-500">Campus</span>
                          <span className="font-semibold">{cardData.campus}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-500">Room</span>
                          <span className="font-semibold">{cardData.room_number || '—'}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-500">Bed Space</span>
                          <span className="font-semibold">{cardData.bed_space || '—'}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-500">Session</span>
                          <span className="font-semibold">{cardData.session}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-500">Allocated On</span>
                          <span className="font-semibold">
                            {cardData.allocated_at ? new Date(cardData.allocated_at).toLocaleDateString('en-NG') : '—'}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="bg-gray-50 p-4 border-t border-gray-200">
                      <p className="text-xs text-gray-500 text-center">
                        This card is valid for the {cardData.session} academic session only.
                        Report to the hostel warden for check-in.
                      </p>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="bg-white p-12 shadow-sm border border-gray-100 rounded text-center">
                  <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                  <h3 className="text-lg font-bold text-gray-900 mb-2">No Allocation Card</h3>
                  <p className="text-gray-500 text-sm">
                    Your allocation card will be available once your hostel application is approved and payment is confirmed.
                  </p>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </>
  );
};
