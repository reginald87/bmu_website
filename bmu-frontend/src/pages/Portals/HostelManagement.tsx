import { useState, useEffect, useCallback } from 'react';
import type { ElementType } from 'react';
import { Helmet } from 'react-helmet-async';
import {
  Building2, BedDouble, Users, Shield, Plus, Loader2, AlertCircle,
  CheckCircle2, Trash2, RefreshCw, Eye, UserPlus, Ban,
} from 'lucide-react';
import { useAuth } from '../../contexts/useAuth';
import { apiClient } from '../../services/api';

interface HostelRoom {
  id: number;
  room_number: string;
  capacity: number;
  available: number;
  allocated: number;
  is_reserved: boolean;
}

interface HostelInfo {
  id: number;
  name: string;
  campus: string;
  gender: string;
  condition_notes: string;
  total_spaces: number;
  available: number;
  allocated: number;
  reserved_spaces: number;
  rooms: HostelRoom[];
}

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
  student_id?: number;
  student_name?: string;
  student_email?: string;
  matric_number?: string;
}

interface Reservation {
  id: number;
  room_id: number;
  room_number: string;
  hostel_name: string;
  campus: string;
  reserved_for: string;
  purpose: string;
  session: string;
  is_active: boolean;
  notes: string;
  created_at: string;
}

interface HostelRule {
  id: number;
  title: string;
  description: string;
  penalty: string;
  category: string;
  display_order: number;
}

type Tab = 'overview' | 'allocations' | 'reservations' | 'rules' | 'setup';

export const HostelManagement = () => {
  const { user } = useAuth();
  const [hostels, setHostels] = useState<HostelInfo[]>([]);
  const [allocations, setAllocations] = useState<Allocation[]>([]);
  const [reservations, setReservations] = useState<Reservation[]>([]);
  const [rules, setRules] = useState<HostelRule[]>([]);
  const [activeTab, setActiveTab] = useState<Tab>('overview');
  const [isLoading, setIsLoading] = useState(true);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [allocationQuery, setAllocationQuery] = useState('');
  const [allocationStatus, setAllocationStatus] = useState('all');

  // Forms
  const [showRoomForm, setShowRoomForm] = useState<number | null>(null);
  const [showReservationForm, setShowReservationForm] = useState(false);
  const [showRuleForm, setShowRuleForm] = useState(false);

  const [hostelForm, setHostelForm] = useState({ name: '', campus: '', gender: 'mixed', condition_notes: '' });
  const [roomForm, setRoomForm] = useState({ room_number: '', beds_count: 4 });
  const [reservationForm, setReservationForm] = useState({ room_id: 0, reserved_for: '', purpose: '', notes: '' });
  const [ruleForm, setRuleForm] = useState({ title: '', description: '', penalty: '', category: 'general', display_order: 0 });
  const [manualAllocForm, setManualAllocForm] = useState({ student_id: '', bed_space_id: '', session: '' });

  const isAdmin = user?.role === 'admin';
  const canManage = ['admin', 'staff', 'dean'].includes(user?.role || '');

  const loadHostels = useCallback(() => {
    if (!canManage) return;
    apiClient.get('/auth/admin/hostels')
      .then(res => setHostels(res.data || []))
      .catch(() => {})
      .finally(() => setIsLoading(false));
  }, [canManage]);

  const loadAllocations = useCallback(() => {
    if (!canManage) return;
    apiClient.get('/auth/admin/hostel/allocations')
      .then(res => setAllocations(res.data || []))
      .catch(() => {});
  }, [canManage]);

  const filteredAllocations = allocations.filter(a => {
    const q = allocationQuery.trim().toLowerCase();
    const matchesQuery = !q || [a.student_name, a.matric_number, a.student_email, a.hostel_name, a.room_number, a.bed_space]
      .some(v => String(v || '').toLowerCase().includes(q));
    const matchesStatus = allocationStatus === 'all' || a.status === allocationStatus || (allocationStatus === 'unpaid' && a.payment_status !== 'paid') || (allocationStatus === 'paid' && a.payment_status === 'paid');
    return matchesQuery && matchesStatus;
  });
  const pendingCount = allocations.filter(a => a.status === 'pending' || a.status === 'offered' || a.status === 'accepted').length;
  const unpaidCount = allocations.filter(a => a.payment_status !== 'paid' && ['offered','accepted','allocated'].includes(a.status)).length;

  const loadReservations = useCallback(() => {
    if (!canManage) return;
    apiClient.get('/auth/admin/hostel/reservations')
      .then(res => setReservations(res.data || []))
      .catch(() => {});
  }, [canManage]);

  const loadRules = useCallback(() => {
    apiClient.get('/auth/admin/hostel/rules')
      .then(res => setRules(res.data || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    loadHostels();
    loadRules();
  }, [loadHostels, loadRules]);

  useEffect(() => {
    if (activeTab === 'allocations') loadAllocations();
    if (activeTab === 'reservations') loadReservations();
  }, [activeTab, loadAllocations, loadReservations]);

  const showMsg = (type: 'success' | 'error', text: string) => {
    setMessage({ type, text });
    setTimeout(() => setMessage(null), 5000);
  };

  const handleCreateHostel = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionLoading(true);
    try {
      const res = await apiClient.post('/auth/admin/hostels', hostelForm);
      if (res.data?.error) {
        showMsg('error', res.data.error);
      } else {
        showMsg('success', 'Hostel created successfully');
        
        setHostelForm({ name: '', campus: '', gender: 'mixed', condition_notes: '' });
        loadHostels();
      }
    } catch {
      showMsg('error', 'Failed to create hostel');
    } finally {
      setActionLoading(false);
    }
  };

  const handleCreateRoom = async (hostelId: number, e: React.FormEvent) => {
    e.preventDefault();
    setActionLoading(true);
    try {
      const res = await apiClient.post('/auth/admin/hostels/rooms', {
        hostel_id: hostelId,
        room_number: roomForm.room_number,
        beds_count: roomForm.beds_count,
      });
      if (res.data?.error) {
        showMsg('error', res.data.error);
      } else {
        showMsg('success', res.data?.message || 'Room created');
        setShowRoomForm(null);
        setRoomForm({ room_number: '', beds_count: 4 });
        loadHostels();
      }
    } catch {
      showMsg('error', 'Failed to create room');
    } finally {
      setActionLoading(false);
    }
  };

  const handleCreateReservation = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionLoading(true);
    try {
      const res = await apiClient.post('/auth/admin/hostel/reservations', reservationForm);
      if (res.data?.error) {
        showMsg('error', res.data.error);
      } else {
        showMsg('success', 'Room reserved successfully');
        setShowReservationForm(false);
        setReservationForm({ room_id: 0, reserved_for: '', purpose: '', notes: '' });
        loadReservations();
        loadHostels();
      }
    } catch {
      showMsg('error', 'Failed to create reservation');
    } finally {
      setActionLoading(false);
    }
  };

  const handleDeleteReservation = async (id: number) => {
    if (!confirm('Remove this reservation? The room will return to the general pool.')) return;
    setActionLoading(true);
    try {
      const res = await apiClient.delete(`/auth/admin/hostel/reservations/${id}`);
      if (res.data?.error) {
        showMsg('error', res.data.error);
      } else {
        showMsg('success', 'Reservation removed');
        loadReservations();
        loadHostels();
      }
    } catch {
      showMsg('error', 'Failed to remove reservation');
    } finally {
      setActionLoading(false);
    }
  };

  const handleCreateRule = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionLoading(true);
    try {
      const res = await apiClient.post('/auth/admin/hostel/rules', ruleForm);
      if (res.data?.error) {
        showMsg('error', res.data.error);
      } else {
        showMsg('success', 'Rule created');
        setShowRuleForm(false);
        setRuleForm({ title: '', description: '', penalty: '', category: 'general', display_order: 0 });
        loadRules();
      }
    } catch {
      showMsg('error', 'Failed to create rule');
    } finally {
      setActionLoading(false);
    }
  };

  const handleAutoAllocate = async () => {
    setActionLoading(true);
    try {
      const res = await apiClient.post('/auth/admin/hostel/auto-allocate');
      showMsg('success', res.data?.message || 'Auto-allocation complete');
      loadAllocations();
      loadHostels();
    } catch {
      showMsg('error', 'Auto-allocation failed');
    } finally {
      setActionLoading(false);
    }
  };

  const handleExpireUnpaid = async () => {
    setActionLoading(true);
    try {
      const res = await apiClient.post('/auth/admin/hostel/expire-unpaid');
      showMsg('success', res.data?.message || 'Expired unpaid allocations');
      loadAllocations();
      loadHostels();
    } catch {
      showMsg('error', 'Failed to expire unpaid allocations');
    } finally {
      setActionLoading(false);
    }
  };

  const handleManualAllocate = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionLoading(true);
    try {
      const res = await apiClient.post('/auth/admin/hostel/manual-allocate', {
        student_id: parseInt(manualAllocForm.student_id),
        bed_space_id: parseInt(manualAllocForm.bed_space_id),
        session: manualAllocForm.session || '',
      });
      if (res.data?.error) {
        showMsg('error', res.data.error);
      } else {
        showMsg('success', 'Student allocated successfully');
        
        setManualAllocForm({ student_id: '', bed_space_id: '', session: '' });
        loadAllocations();
        loadHostels();
      }
    } catch {
      showMsg('error', 'Manual allocation failed');
    } finally {
      setActionLoading(false);
    }
  };

  const totalSpaces = hostels.reduce((s, h) => s + h.total_spaces, 0);
  const totalAvailable = hostels.reduce((s, h) => s + h.available, 0);
  const totalAllocated = hostels.reduce((s, h) => s + h.allocated, 0);
  const totalReserved = hostels.reduce((s, h) => s + h.reserved_spaces, 0);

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

  if (!canManage) {
    return (
      <div className="p-8 text-center">
        <AlertCircle className="w-12 h-12 text-red-400 mx-auto mb-4" />
        <h2 className="text-xl font-bold text-gray-900">Access Denied</h2>
        <p className="text-gray-500 mt-2">You do not have permission to manage hostels.</p>
      </div>
    );
  }

  return (
    <>
      <Helmet>
        <title>Hostel Management | Admin - BMU</title>
      </Helmet>

      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Hostel Management</h1>
        <p className="text-sm text-gray-500 mt-1">Manage hostel buildings, allocations, reservations, and rules</p>
      </div>

      {message && (
        <div className={`mb-6 p-4 flex items-center gap-2 text-sm ${message.type === 'success' ? 'bg-green-50 text-green-800 border border-green-200' : 'bg-red-50 text-red-700 border border-red-200'}`}>
          {message.type === 'success' ? <CheckCircle2 className="w-5 h-5" /> : <AlertCircle className="w-5 h-5" />}
          {message.text}
        </div>
      )}

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <div className="bg-white p-4 shadow-sm border border-gray-100 rounded">
          <div className="flex items-center gap-3">
            <Building2 className="w-8 h-8 text-primary-600" />
            <div>
              <p className="text-2xl font-bold text-gray-900">{hostels.length}</p>
              <p className="text-xs text-gray-500">Hostels</p>
            </div>
          </div>
        </div>
        <div className="bg-white p-4 shadow-sm border border-gray-100 rounded">
          <div className="flex items-center gap-3">
            <BedDouble className="w-8 h-8 text-blue-600" />
            <div>
              <p className="text-2xl font-bold text-gray-900">{totalAvailable}</p>
              <p className="text-xs text-gray-500">Available Spaces</p>
            </div>
          </div>
        </div>
        <div className="bg-white p-4 shadow-sm border border-gray-100 rounded">
          <div className="flex items-center gap-3">
            <Users className="w-8 h-8 text-green-600" />
            <div>
              <p className="text-2xl font-bold text-gray-900">{totalAllocated}</p>
              <p className="text-xs text-gray-500">Allocated</p>
            </div>
          </div>
        </div>
        <div className="bg-white p-4 shadow-sm border border-gray-100 rounded">
          <div className="flex items-center gap-3">
            <Shield className="w-8 h-8 text-amber-600" />
            <div>
              <p className="text-2xl font-bold text-gray-900">{totalReserved}</p>
              <p className="text-xs text-gray-500">Reserved</p>
            </div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 mb-6 border-b border-gray-200 overflow-x-auto">
        {([
          { key: 'overview', label: 'Overview', icon: Building2 },
          { key: 'allocations', label: 'Allocations', icon: Users },
          { key: 'reservations', label: 'Reservations', icon: Shield },
          { key: 'rules', label: 'Rules', icon: Ban },
          { key: 'setup', label: 'Setup', icon: Plus },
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
          {/* ── Overview Tab ── */}
          {activeTab === 'overview' && (
            <div className="space-y-4">
              <div className="flex gap-3 mb-4">
                {isAdmin && (
                  <>
                    <button
                      onClick={handleAutoAllocate}
                      disabled={actionLoading}
                      className="px-4 py-2 bg-primary-600 text-white text-sm font-medium hover:bg-primary-700 transition inline-flex items-center gap-2 disabled:opacity-50"
                    >
                      {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <UserPlus className="w-4 h-4" />}
                      Auto-Allocate 100 Level
                    </button>
                    <button
                      onClick={handleExpireUnpaid}
                      disabled={actionLoading}
                      className="px-4 py-2 border border-gray-300 text-gray-700 text-sm font-medium hover:bg-gray-50 transition inline-flex items-center gap-2 disabled:opacity-50"
                    >
                      <RefreshCw className="w-4 h-4" />
                      Expire Unpaid
                    </button>
                  </>
                )}
              </div>

              {hostels.map(hostel => (
                <div key={hostel.id} className="bg-white border border-gray-100 shadow-sm rounded overflow-hidden">
                  <div className="p-5 border-b border-gray-100">
                    <div className="flex items-start justify-between">
                      <div>
                        <h3 className="font-bold text-gray-900">{hostel.name}</h3>
                        <p className="text-xs text-gray-500 mt-0.5">
                          {hostel.campus} Campus · {hostel.gender === 'mixed' ? 'Mixed' : hostel.gender === 'male' ? 'Male' : 'Female'}
                        </p>
                        {hostel.condition_notes && (
                          <p className="text-xs text-gray-400 mt-1">{hostel.condition_notes}</p>
                        )}
                      </div>
                      <div className="text-right text-sm">
                        <span className="text-green-600 font-semibold">{hostel.available} available</span>
                        <span className="text-gray-400 mx-1">/</span>
                        <span className="text-gray-600">{hostel.total_spaces} total</span>
                        {hostel.reserved_spaces > 0 && (
                          <span className="block text-xs text-amber-600 mt-1">{hostel.reserved_spaces} reserved</span>
                        )}
                      </div>
                    </div>
                  </div>
                  <div className="p-5">
                    <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-5 gap-2">
                      {hostel.rooms.map(room => (
                        <div
                          key={room.id}
                          className={`p-3 border text-center ${
                            room.is_reserved
                              ? 'bg-amber-50 border-amber-200'
                              : room.available === 0
                                ? 'bg-red-50 border-red-200'
                                : 'bg-green-50 border-green-200'
                          }`}
                        >
                          <p className="font-semibold text-sm text-gray-900">Room {room.room_number}</p>
                          <p className="text-xs text-gray-500 mt-1">
                            {room.is_reserved ? 'Reserved' : `${room.available}/${room.capacity} free`}
                          </p>
                          {room.is_reserved && (
                            <p className="text-xs text-amber-600 mt-0.5">Stakeholder</p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ))}

              {hostels.length === 0 && (
                <div className="bg-white p-12 shadow-sm border border-gray-100 rounded text-center">
                  <Building2 className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                  <h3 className="text-lg font-bold text-gray-900 mb-2">No Hostels Configured</h3>
                  <p className="text-gray-500 text-sm mb-4">Create hostel buildings and rooms to start accepting applications.</p>
                  <button
                    onClick={() => setActiveTab('setup')}
                    className="px-4 py-2 bg-primary-600 text-white text-sm font-medium hover:bg-primary-700 transition"
                  >
                    Go to Setup
                  </button>
                </div>
              )}
            </div>
          )}

          {/* ── Allocations Tab ── */}
          {activeTab === 'allocations' && (
            <div className="bg-white border border-gray-100 shadow-sm rounded overflow-hidden">
              <div className="p-4 border-b border-gray-100 space-y-3">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <h3 className="font-bold text-gray-900">Allocations (Transparent View)</h3>
                    <p className="text-xs text-gray-500">Track who is assigned, payment state, and pending actions. {pendingCount} pending/offered • {unpaidCount} unpaid.</p>
                  </div>
                  <button onClick={loadAllocations} className="text-sm text-primary-600 hover:underline flex items-center gap-1">
                    <RefreshCw className="w-3 h-3" /> Refresh
                  </button>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                  <input value={allocationQuery} onChange={e => setAllocationQuery(e.target.value)} placeholder="Search student, matric, room..." className="px-3 py-2 border border-gray-200 text-sm outline-none focus:ring-2 focus:ring-primary-600" />
                  <select value={allocationStatus} onChange={e => setAllocationStatus(e.target.value)} className="px-3 py-2 border border-gray-200 text-sm bg-white">
                    <option value="all">All statuses</option>
                    <option value="pending">Pending</option>
                    <option value="offered">Offered</option>
                    <option value="accepted">Accepted</option>
                    <option value="allocated">Allocated</option>
                    <option value="unpaid">Unpaid</option>
                    <option value="paid">Paid</option>
                    <option value="rejected">Rejected</option>
                    <option value="expired">Expired</option>
                  </select>
                  <div className="text-xs text-gray-500 flex items-center">Showing {filteredAllocations.length} of {allocations.length}</div>
                </div>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 border-b">
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Student</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Hostel</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Room/Bed</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Type</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Status</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Payment</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredAllocations.map(a => (
                      <tr key={a.id} className="border-b hover:bg-gray-50">
                        <td className="px-4 py-3">
                          <div className="font-medium text-gray-900">{a.student_name || `Student #${a.student_id}`}</div>
                          <div className="text-xs text-gray-500">{a.matric_number || a.student_email || ''}</div>
                        </td>
                        <td className="px-4 py-3 text-gray-700">{a.hostel_name}</td>
                        <td className="px-4 py-3 text-gray-700">{a.room_number} · {a.bed_space}</td>
                        <td className="px-4 py-3 text-gray-600 text-xs">{a.allocation_type_display}</td>
                        <td className="px-4 py-3">
                          <span className={`text-xs font-semibold px-2 py-1 ${statusColor(a.status)}`}>
                            {a.status_display}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          <span className={`text-xs ${a.payment_status === 'paid' ? 'text-green-600' : 'text-amber-600'}`}>
                            {a.payment_status === 'paid' ? 'Paid' : 'Unpaid'}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          {a.status === 'pending' && (
                            <span className="text-xs text-gray-400">Auto-assigned</span>
                          )}
                        </td>
                      </tr>
                    ))}
                    {filteredAllocations.length === 0 && (
                      <tr>
                        <td colSpan={7} className="px-4 py-10 text-center text-gray-400">
                          No allocations match the current filters.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* ── Reservations Tab ── */}
          {activeTab === 'reservations' && (
            <div>
              <div className="flex justify-between items-center mb-4">
                <p className="text-sm text-gray-500">Reserved rooms are excluded from the general pool and not counted in available spaces.</p>
                {isAdmin && (
                  <button
                    onClick={() => setShowReservationForm(true)}
                    className="px-4 py-2 bg-primary-600 text-white text-sm font-medium hover:bg-primary-700 transition inline-flex items-center gap-2"
                  >
                    <Plus className="w-4 h-4" /> New Reservation
                  </button>
                )}
              </div>

              {showReservationForm && (
                <div className="bg-white border border-gray-100 shadow-sm rounded p-5 mb-4">
                  <h4 className="font-bold text-gray-900 mb-4">Reserve a Room</h4>
                  <form onSubmit={handleCreateReservation} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Room</label>
                      <select
                        value={reservationForm.room_id}
                        onChange={e => setReservationForm({ ...reservationForm, room_id: parseInt(e.target.value) })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        required
                      >
                        <option value={0}>Select a room...</option>
                        {hostels.flatMap(h => h.rooms.map(r => (
                          <option key={r.id} value={r.id}>
                            {h.name} - Room {r.room_number} ({h.campus})
                          </option>
                        )))}
                      </select>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Reserved For (Stakeholder)</label>
                      <input
                        type="text"
                        value={reservationForm.reserved_for}
                        onChange={e => setReservationForm({ ...reservationForm, reserved_for: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        placeholder="e.g., VC Guest House, Staff Quarters"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Purpose</label>
                      <textarea
                        value={reservationForm.purpose}
                        onChange={e => setReservationForm({ ...reservationForm, purpose: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        rows={2}
                        placeholder="Purpose of reservation"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Notes</label>
                      <input
                        type="text"
                        value={reservationForm.notes}
                        onChange={e => setReservationForm({ ...reservationForm, notes: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        placeholder="Additional notes"
                      />
                    </div>
                    <div className="flex gap-3">
                      <button
                        type="submit"
                        disabled={actionLoading}
                        className="px-4 py-2 bg-primary-600 text-white text-sm font-medium hover:bg-primary-700 transition disabled:opacity-50"
                      >
                        {actionLoading ? 'Creating...' : 'Create Reservation'}
                      </button>
                      <button
                        type="button"
                        onClick={() => setShowReservationForm(false)}
                        className="px-4 py-2 border border-gray-300 text-gray-700 text-sm font-medium hover:bg-gray-50 transition"
                      >
                        Cancel
                      </button>
                    </div>
                  </form>
                </div>
              )}

              <div className="bg-white border border-gray-100 shadow-sm rounded overflow-hidden">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 border-b">
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Hostel</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Room</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Reserved For</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Purpose</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Session</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {reservations.map(r => (
                      <tr key={r.id} className="border-b hover:bg-gray-50">
                        <td className="px-4 py-3">
                          <div className="font-medium text-gray-900">{r.hostel_name}</div>
                          <div className="text-xs text-gray-500">{r.campus}</div>
                        </td>
                        <td className="px-4 py-3 font-medium">{r.room_number}</td>
                        <td className="px-4 py-3 text-gray-700">{r.reserved_for}</td>
                        <td className="px-4 py-3 text-gray-600 text-xs">{r.purpose || '—'}</td>
                        <td className="px-4 py-3 text-gray-600">{r.session}</td>
                        <td className="px-4 py-3">
                          {isAdmin && r.is_active && (
                            <button
                              onClick={() => handleDeleteReservation(r.id)}
                              disabled={actionLoading}
                              className="text-xs px-2 py-1 bg-red-600 text-white hover:bg-red-700 transition disabled:opacity-50 inline-flex items-center gap-1"
                            >
                              <Trash2 className="w-3 h-3" /> Remove
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                    {reservations.length === 0 && (
                      <tr>
                        <td colSpan={6} className="px-4 py-10 text-center text-gray-400">
                          No reservations found.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* ── Rules Tab ── */}
          {activeTab === 'rules' && (
            <div>
              <div className="flex justify-between items-center mb-4">
                <p className="text-sm text-gray-500">Rules and penalties shown to students in the hostel portal.</p>
                {isAdmin && (
                  <button
                    onClick={() => setShowRuleForm(true)}
                    className="px-4 py-2 bg-primary-600 text-white text-sm font-medium hover:bg-primary-700 transition inline-flex items-center gap-2"
                  >
                    <Plus className="w-4 h-4" /> New Rule
                  </button>
                )}
              </div>

              {showRuleForm && (
                <div className="bg-white border border-gray-100 shadow-sm rounded p-5 mb-4">
                  <h4 className="font-bold text-gray-900 mb-4">Create Hostel Rule</h4>
                  <form onSubmit={handleCreateRule} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Title</label>
                      <input
                        type="text"
                        value={ruleForm.title}
                        onChange={e => setRuleForm({ ...ruleForm, title: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                      <textarea
                        value={ruleForm.description}
                        onChange={e => setRuleForm({ ...ruleForm, description: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        rows={3}
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Penalty</label>
                      <input
                        type="text"
                        value={ruleForm.penalty}
                        onChange={e => setRuleForm({ ...ruleForm, penalty: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        placeholder="Consequences for violation"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
                        <select
                          value={ruleForm.category}
                          onChange={e => setRuleForm({ ...ruleForm, category: e.target.value })}
                          className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        >
                          <option value="general">General</option>
                          <option value="conduct">Conduct</option>
                          <option value="visitors">Visitors</option>
                          <option value="cleanliness">Cleanliness</option>
                          <option value="safety">Safety</option>
                          <option value="property">Property</option>
                          <option value="security">Security</option>
                          <option value="payment">Payment</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Display Order</label>
                        <input
                          type="number"
                          value={ruleForm.display_order}
                          onChange={e => setRuleForm({ ...ruleForm, display_order: parseInt(e.target.value) || 0 })}
                          className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        />
                      </div>
                    </div>
                    <div className="flex gap-3">
                      <button
                        type="submit"
                        disabled={actionLoading}
                        className="px-4 py-2 bg-primary-600 text-white text-sm font-medium hover:bg-primary-700 transition disabled:opacity-50"
                      >
                        {actionLoading ? 'Creating...' : 'Create Rule'}
                      </button>
                      <button
                        type="button"
                        onClick={() => setShowRuleForm(false)}
                        className="px-4 py-2 border border-gray-300 text-gray-700 text-sm font-medium hover:bg-gray-50 transition"
                      >
                        Cancel
                      </button>
                    </div>
                  </form>
                </div>
              )}

              <div className="bg-white border border-gray-100 shadow-sm rounded divide-y divide-gray-100">
                {rules.map(rule => (
                  <div key={rule.id} className="p-5">
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <h4 className="font-semibold text-gray-900 text-sm">{rule.title}</h4>
                          <span className="text-xs px-2 py-0.5 bg-gray-100 text-gray-500 capitalize">{rule.category}</span>
                        </div>
                        <p className="text-sm text-gray-600 mb-2">{rule.description}</p>
                        {rule.penalty && (
                          <p className="text-xs text-red-600"><strong>Penalty:</strong> {rule.penalty}</p>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
                {rules.length === 0 && (
                  <div className="p-10 text-center text-gray-400">
                    <Ban className="w-10 h-10 mx-auto mb-3 opacity-30" />
                    <p className="text-sm">No rules configured yet.</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ── Setup Tab ── */}
          {activeTab === 'setup' && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Create Hostel */}
              <div className="bg-white border border-gray-100 shadow-sm rounded p-5">
                <h3 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                  <Building2 className="w-5 h-5 text-primary-600" />
                  Create Hostel Building
                </h3>
                {isAdmin ? (
                  <form onSubmit={handleCreateHostel} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Name</label>
                      <input
                        type="text"
                        value={hostelForm.name}
                        onChange={e => setHostelForm({ ...hostelForm, name: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        placeholder="e.g., Male Hostel A"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Campus</label>
                      <input
                        type="text"
                        value={hostelForm.campus}
                        onChange={e => setHostelForm({ ...hostelForm, campus: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        placeholder="e.g., Yenagoa"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Gender</label>
                      <select
                        value={hostelForm.gender}
                        onChange={e => setHostelForm({ ...hostelForm, gender: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                      >
                        <option value="male">Male</option>
                        <option value="female">Female</option>
                        <option value="mixed">Mixed</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Condition Notes</label>
                      <textarea
                        value={hostelForm.condition_notes}
                        onChange={e => setHostelForm({ ...hostelForm, condition_notes: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        rows={2}
                        placeholder="Public condition/amenities info"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={actionLoading}
                      className="w-full py-2.5 bg-primary-600 text-white text-sm font-medium hover:bg-primary-700 transition disabled:opacity-50"
                    >
                      {actionLoading ? 'Creating...' : 'Create Hostel'}
                    </button>
                  </form>
                ) : (
                  <p className="text-sm text-gray-500">Only admins can create hostels.</p>
                )}
              </div>

              {/* Add Room to Hostel */}
              <div className="bg-white border border-gray-100 shadow-sm rounded p-5">
                <h3 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                  <BedDouble className="w-5 h-5 text-primary-600" />
                  Add Room to Hostel
                </h3>
                <div className="space-y-3">
                  {hostels.map(hostel => (
                    <div key={hostel.id} className="border border-gray-100 rounded p-3">
                      <div className="flex items-center justify-between mb-2">
                        <span className="font-medium text-sm text-gray-900">{hostel.name}</span>
                        <span className="text-xs text-gray-500">{hostel.rooms.length} rooms</span>
                      </div>
                      {showRoomForm === hostel.id ? (
                        <form onSubmit={(e) => handleCreateRoom(hostel.id, e)} className="space-y-2">
                          <input
                            type="text"
                            value={roomForm.room_number}
                            onChange={e => setRoomForm({ ...roomForm, room_number: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                            placeholder="Room number (e.g., A101)"
                            required
                          />
                          <div className="flex gap-2">
                            <input
                              type="number"
                              value={roomForm.beds_count}
                              onChange={e => setRoomForm({ ...roomForm, beds_count: parseInt(e.target.value) || 4 })}
                              className="w-20 px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                              min={1}
                              max={8}
                            />
                            <span className="text-xs text-gray-500 self-center">bunk beds</span>
                          </div>
                          <div className="flex gap-2">
                            <button
                              type="submit"
                              disabled={actionLoading}
                              className="px-3 py-1.5 bg-primary-600 text-white text-xs font-medium hover:bg-primary-700 transition disabled:opacity-50"
                            >
                              {actionLoading ? 'Adding...' : 'Add Room'}
                            </button>
                            <button
                              type="button"
                              onClick={() => setShowRoomForm(null)}
                              className="px-3 py-1.5 border border-gray-300 text-gray-700 text-xs font-medium hover:bg-gray-50 transition"
                            >
                              Cancel
                            </button>
                          </div>
                        </form>
                      ) : (
                        <button
                          onClick={() => setShowRoomForm(hostel.id)}
                          className="text-xs text-primary-600 hover:underline flex items-center gap-1"
                        >
                          <Plus className="w-3 h-3" /> Add Room
                        </button>
                      )}
                    </div>
                  ))}
                  {hostels.length === 0 && (
                    <p className="text-sm text-gray-400 text-center py-4">Create a hostel first.</p>
                  )}
                </div>
              </div>

              {/* Manual Allocation */}
              <div className="bg-white border border-gray-100 shadow-sm rounded p-5">
                <h3 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                  <UserPlus className="w-5 h-5 text-primary-600" />
                  Manual Allocation
                </h3>
                <p className="text-xs text-gray-500 mb-4">
                  Manually assign a student to a bed space (e.g., for reserved rooms or special directives). Use Student ID from Admin Users and Bed Space ID from room setup records.
                </p>
                {isAdmin ? (
                  <form onSubmit={handleManualAllocate} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Student ID</label>
                      <input
                        type="number"
                        value={manualAllocForm.student_id}
                        onChange={e => setManualAllocForm({ ...manualAllocForm, student_id: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        placeholder="Student user ID"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Bed Space ID</label>
                      <input
                        type="number"
                        value={manualAllocForm.bed_space_id}
                        onChange={e => setManualAllocForm({ ...manualAllocForm, bed_space_id: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        placeholder="Bed space ID"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">Session (optional)</label>
                      <input
                        type="text"
                        value={manualAllocForm.session}
                        onChange={e => setManualAllocForm({ ...manualAllocForm, session: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-200 text-sm focus:ring-2 focus:ring-primary-600 focus:border-transparent outline-none"
                        placeholder="e.g., 2025/2026 (auto-detected if empty)"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={actionLoading}
                      className="w-full py-2.5 bg-ink-900 text-white text-sm font-medium hover:bg-ink-900/90 transition disabled:opacity-50"
                    >
                      {actionLoading ? 'Allocating...' : 'Allocate Student'}
                    </button>
                  </form>
                ) : (
                  <p className="text-sm text-gray-500">Only admins can perform manual allocations.</p>
                )}
              </div>

              {/* Quick Stats */}
              <div className="bg-white border border-gray-100 shadow-sm rounded p-5">
                <h3 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                  <Eye className="w-5 h-5 text-primary-600" />
                  System Overview
                </h3>
                <div className="space-y-3 text-sm">
                  <div className="flex justify-between py-2 border-b border-gray-50">
                    <span className="text-gray-500">Total Hostels</span>
                    <span className="font-semibold">{hostels.length}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-50">
                    <span className="text-gray-500">Total Rooms</span>
                    <span className="font-semibold">{hostels.reduce((s, h) => s + h.rooms.length, 0)}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-50">
                    <span className="text-gray-500">Total Bed Spaces</span>
                    <span className="font-semibold">{totalSpaces}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-50">
                    <span className="text-gray-500">Available</span>
                    <span className="font-semibold text-green-600">{totalAvailable}</span>
                  </div>
                  <div className="flex justify-between py-2 border-b border-gray-50">
                    <span className="text-gray-500">Allocated</span>
                    <span className="font-semibold text-blue-600">{totalAllocated}</span>
                  </div>
                  <div className="flex justify-between py-2">
                    <span className="text-gray-500">Reserved</span>
                    <span className="font-semibold text-amber-600">{totalReserved}</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </>
  );
};
