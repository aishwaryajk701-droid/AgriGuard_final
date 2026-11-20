import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import {
  ShieldAlert,
  ShieldCheck,
  Users,
  CheckCircle2,
  Clock,
  RefreshCw,
  Search,
  FileText,
  AlertTriangle,
  Building,
  Mail,
  Send,
  Eye,
  Check,
  X,
  Layers,
  MapPin,
  ExternalLink,
  ChevronRight,
  Info
} from 'lucide-react';

export default function AdminPortalView({ onNavigate }) {
  const { user } = useAuth();
  const { t } = useLanguage();

  // Tab State
  const [activeAdminTab, setActiveAdminTab] = useState('monitoring'); // 'monitoring' | 'farmers' | 'alerts' | 'schemes'

  // Data States
  const [farmersList, setFarmersList] = useState([]);
  const [fieldsMonitoring, setFieldsMonitoring] = useState([]);
  const [alertLogs, setAlertLogs] = useState([]);
  const [schemeApplications, setSchemeApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  // Action / Modal States
  const [sendingAlertField, setSendingAlertField] = useState(null);
  const [alertActionLoading, setAlertActionLoading] = useState(false);
  const [reviewingApp, setReviewingApp] = useState(null);
  const [reviewStatus, setReviewStatus] = useState('APPROVED');
  const [reviewNotes, setReviewNotes] = useState('');
  const [reviewActionLoading, setReviewActionLoading] = useState(false);

  const loadAllAdminData = async () => {
    setLoading(true);
    setError('');
    try {
      const [farmers, monitoring, alerts, apps] = await Promise.all([
        api.getAdminFarmers(),
        api.getAdminFieldsMonitoring(),
        api.getAdminAlertLogs(),
        api.getAdminSchemeApplications()
      ]);
      setFarmersList(farmers || []);
      setFieldsMonitoring(monitoring || []);
      setAlertLogs(alerts || []);
      setSchemeApplications(apps || []);
    } catch (err) {
      setError(err.message || 'Failed to retrieve administrative records.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAllAdminData();
  }, []);

  // Filtered Lists
  const filteredFarmers = farmersList.filter((f) =>
    f.full_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    f.email?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    f.masked_aadhaar?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const filteredMonitoring = fieldsMonitoring.filter((item) =>
    item.field_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    item.location_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    item.farmer?.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    item.farmer?.email?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    item.disaster_assessment?.risk_level?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const filteredAlerts = alertLogs.filter((a) =>
    a.recipient_email?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    a.field_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    a.farmer_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    a.disaster_type?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const filteredApps = schemeApplications.filter((app) =>
    app.application_reference?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    app.applicant_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    app.applicant_email?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    app.scheme_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
    app.status?.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Send Email Alert
  const handleDispatchAlert = async (fieldItem) => {
    setAlertActionLoading(true);
    setError('');
    setSuccessMsg('');
    try {
      const da = fieldItem.disaster_assessment;
      const res = await api.sendAdminDisasterAlert({
        field_id: fieldItem.field_id,
        disaster_type: da.disaster_type,
        risk_level: da.risk_level,
        affected_pct: da.affected_percentage,
        affected_area_ha: da.affected_area_ha,
        source: da.data_source,
        analysis_time: da.analysis_timestamp,
        confidence_level: da.confidence_level
      });
      setSuccessMsg(res.message || 'Advisory email sent successfully.');
      setSendingAlertField(null);
      // Refresh alert logs
      const freshLogs = await api.getAdminAlertLogs();
      setAlertLogs(freshLogs);
    } catch (err) {
      setError(err.message || 'Failed to dispatch email alert.');
    } finally {
      setAlertActionLoading(false);
    }
  };

  // Resend Email Verification to Farmer
  const handleSendFarmerVerification = async (farmerId, farmerEmail) => {
    setError('');
    setSuccessMsg('');
    try {
      const res = await api.sendFarmerEmailVerification(farmerId);
      setSuccessMsg(res.message || `Verification code sent to ${farmerEmail}`);
    } catch (err) {
      setError(err.message || 'Failed to send verification email.');
    }
  };

  // Review Scheme Application
  const handleSubmitAppReview = async (e) => {
    e.preventDefault();
    if (!reviewingApp) return;
    setReviewActionLoading(true);
    setError('');
    setSuccessMsg('');
    try {
      const res = await api.reviewAdminSchemeApplication(reviewingApp.id, {
        status: reviewStatus,
        admin_notes: reviewNotes.trim()
      });
      setSuccessMsg(res.message || `Application ${reviewingApp.application_reference} updated.`);
      setReviewingApp(null);
      setReviewNotes('');
      // Reload applications
      const freshApps = await api.getAdminSchemeApplications();
      setSchemeApplications(freshApps);
    } catch (err) {
      setError(err.message || 'Failed to submit application decision.');
    } finally {
      setReviewActionLoading(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-900 to-amber-950/40 border border-slate-800 rounded-3xl p-6 sm:p-8 relative overflow-hidden shadow-2xl">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div>
            <div className="flex items-center space-x-2 mb-2">
              <span className="p-1.5 rounded-lg bg-amber-500/20 text-amber-400 text-xs font-black uppercase tracking-wider flex items-center space-x-1">
                <ShieldAlert className="w-4 h-4 text-amber-400" />
                <span>Agricultural Administration Portal</span>
              </span>
              <span className="text-slate-600">•</span>
              <span className="text-xs font-mono text-slate-400">Government Role: {user?.full_name || 'Officer'}</span>
            </div>
            <h1 className="text-3xl font-black text-white tracking-tight">
              Disaster Monitoring & Farmer Support Control
            </h1>
            <p className="text-xs sm:text-sm text-slate-300 mt-2 max-w-3xl leading-relaxed">
              Administrative oversight for verified agricultural landholders, multi-hazard satellite damage assessments, automated email advisories, and government relief scheme review.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={loadAllAdminData}
              disabled={loading}
              className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold text-xs transition-colors flex items-center space-x-1.5"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              <span>Refresh Telemetry</span>
            </button>
          </div>
        </div>
      </div>

      {/* KPI Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 space-y-1">
          <span className="text-xs text-slate-400 flex items-center space-x-1.5">
            <Users className="w-4 h-4 text-emerald-400" />
            <span>Registered Farmers</span>
          </span>
          <span className="text-2xl font-black text-white font-mono block">
            {farmersList.length}
          </span>
          <span className="text-[10px] text-slate-500">
            {farmersList.filter(f => f.email_verified).length} Email Verified
          </span>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 space-y-1">
          <span className="text-xs text-slate-400 flex items-center space-x-1.5">
            <Layers className="w-4 h-4 text-cyan-400" />
            <span>Monitored Land Plots</span>
          </span>
          <span className="text-2xl font-black text-cyan-400 font-mono block">
            {fieldsMonitoring.length}
          </span>
          <span className="text-[10px] text-slate-500">Sentinel-2 STAC Tracked</span>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 space-y-1">
          <span className="text-xs text-slate-400 flex items-center space-x-1.5">
            <Mail className="w-4 h-4 text-amber-400" />
            <span>Dispatched Advisories</span>
          </span>
          <span className="text-2xl font-black text-amber-400 font-mono block">
            {alertLogs.filter(a => a.status === 'SENT').length}
          </span>
          <span className="text-[10px] text-slate-500">{alertLogs.length} Total Audit Records</span>
        </div>

        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 space-y-1">
          <span className="text-xs text-slate-400 flex items-center space-x-1.5">
            <Building className="w-4 h-4 text-purple-400" />
            <span>Scheme Applications</span>
          </span>
          <span className="text-2xl font-black text-purple-400 font-mono block">
            {schemeApplications.length}
          </span>
          <span className="text-[10px] text-purple-400">
            {schemeApplications.filter(a => a.status === 'SUBMITTED' || a.status === 'UNDER_REVIEW').length} Pending Review
          </span>
        </div>
      </div>

      {/* Global Alerts & Notifications */}
      {error && (
        <div className="p-3.5 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <AlertTriangle className="w-4 h-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
          <button onClick={() => setError('')} className="text-rose-400 hover:text-white text-xs">✕</button>
        </div>
      )}
      {successMsg && (
        <div className="p-3.5 rounded-2xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400" />
            <span>{successMsg}</span>
          </div>
          <button onClick={() => setSuccessMsg('')} className="text-emerald-400 hover:text-white text-xs">✕</button>
        </div>
      )}

      {/* Admin Module Navigation Tabs */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-3">
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => { setActiveAdminTab('monitoring'); setSearchQuery(''); }}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center space-x-2 ${
              activeAdminTab === 'monitoring'
                ? 'bg-amber-500 text-slate-950 shadow-md font-black'
                : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            <Layers className="w-4 h-4" />
            <span>Satellite Field Monitoring ({fieldsMonitoring.length})</span>
          </button>

          <button
            onClick={() => { setActiveAdminTab('farmers'); setSearchQuery(''); }}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center space-x-2 ${
              activeAdminTab === 'farmers'
                ? 'bg-amber-500 text-slate-950 shadow-md font-black'
                : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            <Users className="w-4 h-4" />
            <span>Farmers & Accounts ({farmersList.length})</span>
          </button>

          <button
            onClick={() => { setActiveAdminTab('schemes'); setSearchQuery(''); }}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center space-x-2 ${
              activeAdminTab === 'schemes'
                ? 'bg-amber-500 text-slate-950 shadow-md font-black'
                : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            <Building className="w-4 h-4" />
            <span>Scheme Applications ({schemeApplications.length})</span>
          </button>

          <button
            onClick={() => { setActiveAdminTab('alerts'); setSearchQuery(''); }}
            className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center space-x-2 ${
              activeAdminTab === 'alerts'
                ? 'bg-amber-500 text-slate-950 shadow-md font-black'
                : 'bg-slate-900 text-slate-400 hover:text-white border border-slate-800'
            }`}
          >
            <Mail className="w-4 h-4" />
            <span>Email Alert Audit Log ({alertLogs.length})</span>
          </button>
        </div>

        {/* Global Search Bar */}
        <div className="relative min-w-[260px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search records, fields, farmers..."
            className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-amber-400"
          />
        </div>
      </div>

      {/* ============================================================== */}
      {/* TAB 1: SATELLITE FIELD MONITORING & DISASTER PERCENTAGE */}
      {/* ============================================================== */}
      {activeAdminTab === 'monitoring' && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 space-y-5">
          <div>
            <h2 className="text-lg font-black text-white">Disaster Monitoring & Affected Area Assessment</h2>
            <p className="text-xs text-slate-400">
              Real-time calculations for registered field boundaries using verified European Space Agency (ESA) & Open-Meteo telemetry.
            </p>
          </div>

          {loading ? (
            <div className="py-12 text-center text-xs text-slate-400">
              <RefreshCw className="w-6 h-6 animate-spin text-amber-400 mx-auto mb-2" />
              <span>Analyzing registered field boundaries across satellite orbits...</span>
            </div>
          ) : filteredMonitoring.length === 0 ? (
            <div className="py-12 text-center text-slate-500 text-xs">
              No field monitoring records match your search query.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 text-slate-400 uppercase text-[10px] font-bold tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Field & Location</th>
                    <th className="py-3 px-4">Farmer / Landholder</th>
                    <th className="py-3 px-4">Total Area</th>
                    <th className="py-3 px-4">Hazard Risk Level</th>
                    <th className="py-3 px-4">Calculated Impact</th>
                    <th className="py-3 px-4">Telemetry Source & Timestamp</th>
                    <th className="py-3 px-4 text-right">Advisory Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/80">
                  {filteredMonitoring.map((item) => {
                    const da = item.disaster_assessment;
                    const isCritical = da.risk_level.includes('CRITICAL') || da.risk_level.includes('SEVERE') || da.risk_level.includes('HIGH');

                    return (
                      <tr key={item.field_id} className="hover:bg-slate-800/40 transition-colors">
                        <td className="py-3.5 px-4">
                          <strong className="text-white block font-bold">{item.field_name}</strong>
                          <span className="text-[11px] text-slate-400 flex items-center space-x-1 mt-0.5">
                            <MapPin className="w-3 h-3 text-amber-400 shrink-0" />
                            <span>{item.location_name}</span>
                          </span>
                          <span className="text-[10px] text-slate-500 font-mono">
                            {item.coordinates.lat.toFixed(4)}°N, {item.coordinates.lon.toFixed(4)}°E
                          </span>
                        </td>

                        <td className="py-3.5 px-4">
                          <span className="text-white font-medium block">{item.farmer?.name}</span>
                          <span className="text-[11px] text-slate-400 font-mono">{item.farmer?.email}</span>
                          {item.farmer?.email_verified ? (
                            <span className="text-[10px] text-emerald-400 flex items-center space-x-1 mt-0.5">
                              <CheckCircle2 className="w-2.5 h-2.5" />
                              <span>Verified Email</span>
                            </span>
                          ) : (
                            <span className="text-[10px] text-amber-400 flex items-center space-x-1 mt-0.5">
                              <Clock className="w-2.5 h-2.5" />
                              <span>Email Unverified</span>
                            </span>
                          )}
                        </td>

                        <td className="py-3.5 px-4 font-mono text-slate-300 font-bold">
                          {item.total_area_hectares.toFixed(2)} ha
                        </td>

                        <td className="py-3.5 px-4">
                          <span className={`px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider inline-flex items-center space-x-1 border ${
                            isCritical
                              ? 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                              : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                          }`}>
                            <span>{da.risk_level}</span>
                          </span>
                          <span className="block text-[10px] text-slate-400 mt-1">{da.disaster_type}</span>
                        </td>

                        <td className="py-3.5 px-4">
                          <div className="space-y-1">
                            <div className="flex items-center justify-between text-[11px]">
                              <span className="text-slate-400">Affected %:</span>
                              <strong className={`font-mono font-bold ${da.affected_percentage > 10 ? 'text-amber-400' : 'text-emerald-400'}`}>
                                {da.affected_percentage.toFixed(1)}%
                              </strong>
                            </div>
                            <div className="w-24 bg-slate-950 rounded-full h-1.5 overflow-hidden border border-slate-800">
                              <div
                                className={`h-full rounded-full ${da.affected_percentage > 20 ? 'bg-rose-500' : 'bg-emerald-500'}`}
                                style={{ width: `${Math.min(100, Math.max(5, da.affected_percentage))}%` }}
                              />
                            </div>
                            <span className="text-[10px] text-slate-400 block font-mono">
                              Est. {da.affected_area_ha.toFixed(2)} ha damaged
                            </span>
                          </div>
                        </td>

                        <td className="py-3.5 px-4">
                          <span className="text-[11px] text-slate-300 font-mono block max-w-xs truncate" title={da.data_source}>
                            {da.data_source}
                          </span>
                          <span className="text-[10px] text-slate-400 block">{da.analysis_timestamp || 'Live Stream'}</span>
                          <span className="text-[10px] text-emerald-400/80 block">{da.validation_status}</span>
                        </td>

                        <td className="py-3.5 px-4 text-right">
                          <button
                            onClick={() => setSendingAlertField(item)}
                            className="px-3 py-1.5 rounded-xl bg-amber-500/15 hover:bg-amber-500/25 text-amber-300 border border-amber-500/30 font-bold text-xs transition-all inline-flex items-center space-x-1.5"
                          >
                            <Mail className="w-3.5 h-3.5" />
                            <span>Send Email Alert</span>
                          </button>
                          {item.last_alert && (
                            <span className="block text-[9px] text-slate-500 font-mono mt-1">
                              Last: {item.last_alert.status} ({new Date(item.last_alert.sent_at).toLocaleDateString()})
                            </span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* ============================================================== */}
      {/* TAB 2: FARMERS & KYC ACCOUNTS */}
      {/* ============================================================== */}
      {activeAdminTab === 'farmers' && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 space-y-5">
          <div>
            <h2 className="text-lg font-black text-white">Registered Farmers & Identity Verification Status</h2>
            <p className="text-xs text-slate-400">
              Audit log of farmer accounts, email activation status, and Aadhaar one-time identity verification.
            </p>
          </div>

          {loading ? (
            <div className="py-12 text-center text-xs text-slate-400">Loading farmer records...</div>
          ) : filteredFarmers.length === 0 ? (
            <div className="py-12 text-center text-slate-500 text-xs">No matching farmers found.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 text-slate-400 uppercase text-[10px] font-bold tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Farmer Name & Email</th>
                    <th className="py-3 px-4">Email Verification</th>
                    <th className="py-3 px-4">Aadhaar e-KYC</th>
                    <th className="py-3 px-4">Masked Aadhaar</th>
                    <th className="py-3 px-4">Registered Plots</th>
                    <th className="py-3 px-4">Account Created</th>
                    <th className="py-3 px-4 text-right">Admin Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/80">
                  {filteredFarmers.map((f) => (
                    <tr key={f.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3.5 px-4">
                        <strong className="text-white block font-bold">{f.full_name}</strong>
                        <span className="text-[11px] text-slate-400 font-mono">{f.email}</span>
                      </td>

                      <td className="py-3.5 px-4">
                        {f.email_verified ? (
                          <span className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 font-bold text-[10px]">
                            <CheckCircle2 className="w-3 h-3" />
                            <span>Verified</span>
                          </span>
                        ) : (
                          <span className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/30 font-bold text-[10px]">
                            <Clock className="w-3 h-3" />
                            <span>Pending OTP</span>
                          </span>
                        )}
                      </td>

                      <td className="py-3.5 px-4">
                        {(f.identity_verification_status === 'VERIFIED' || f.identity_verification_status === 'TEST_VERIFIED') ? (
                          <span className="inline-flex items-center space-x-1 text-emerald-400 font-bold text-[10px]">
                            <CheckCircle2 className="w-3 h-3" />
                            <span>e-KYC Complete</span>
                          </span>
                        ) : (
                          <span className="inline-flex items-center space-x-1 text-slate-500 text-[10px]">
                            <Clock className="w-3 h-3" />
                            <span>Not Verified</span>
                          </span>
                        )}
                      </td>

                      <td className="py-3.5 px-4 font-mono text-slate-300">
                        {f.masked_aadhaar || '—'}
                      </td>

                      <td className="py-3.5 px-4 font-mono text-cyan-400 font-bold">
                        {f.registered_fields_count} field(s)
                      </td>

                      <td className="py-3.5 px-4 text-slate-400 font-mono text-[11px]">
                        {f.created_at ? new Date(f.created_at).toLocaleDateString() : 'Recent'}
                      </td>

                      <td className="py-3.5 px-4 text-right">
                        {!f.email_verified && (
                          <button
                            onClick={() => handleSendFarmerVerification(f.id, f.email)}
                            className="px-2.5 py-1 rounded-lg bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-300 border border-emerald-500/30 font-bold text-[11px] transition-colors"
                          >
                            Send Verification
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* ============================================================== */}
      {/* TAB 3: GOVERNMENT SCHEME APPLICATIONS REVIEW */}
      {/* ============================================================== */}
      {activeAdminTab === 'schemes' && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-black text-white">Farmer Scheme Applications</h2>
              <p className="text-xs text-slate-400">
                Review submitted claims for PMFBY, SDRF, and input assistance. Update decisions and notify farmers via email.
              </p>
            </div>
          </div>

          {loading ? (
            <div className="py-12 text-center text-xs text-slate-400">Loading scheme applications...</div>
          ) : filteredApps.length === 0 ? (
            <div className="py-12 text-center text-slate-500 text-xs">
              No government scheme applications submitted yet.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 text-slate-400 uppercase text-[10px] font-bold tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Reference & Scheme</th>
                    <th className="py-3 px-4">Applicant Farmer</th>
                    <th className="py-3 px-4">Affected Plot</th>
                    <th className="py-3 px-4">Claimed Damage</th>
                    <th className="py-3 px-4">Review Status</th>
                    <th className="py-3 px-4">Submitted Date</th>
                    <th className="py-3 px-4 text-right">Decision</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/80">
                  {filteredApps.map((app) => (
                    <tr key={app.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3.5 px-4">
                        <strong className="text-white block font-mono text-[11px] text-amber-400">
                          {app.application_reference}
                        </strong>
                        <span className="text-xs text-slate-300 font-semibold">{app.scheme_name}</span>
                        <span className="text-[10px] text-slate-500 block">{app.scheme_code}</span>
                      </td>

                      <td className="py-3.5 px-4">
                        <strong className="text-white block">{app.applicant_name}</strong>
                        <span className="text-[11px] text-slate-400 font-mono">{app.applicant_email}</span>
                        <span className="text-[10px] text-emerald-400 block">
                          KYC: {app.farmer?.identity_verification_status || 'NOT_STARTED'}
                        </span>
                      </td>

                      <td className="py-3.5 px-4">
                        <span className="text-white font-medium block">
                          {app.field?.name || 'General Holding'}
                        </span>
                        <span className="text-[10px] text-slate-400 block">
                          {app.field?.area_hectares ? `${app.field.area_hectares} ha` : '—'}
                        </span>
                      </td>

                      <td className="py-3.5 px-4">
                        <span className="text-slate-300 font-bold block">{app.disaster_type || 'Disaster Event'}</span>
                        <span className="text-[11px] text-slate-400 line-clamp-1 max-w-xs">{app.description}</span>
                        {app.claim_amount_inr > 0 && (
                          <span className="text-[10px] text-emerald-400 font-mono font-bold block">
                            ₹{app.claim_amount_inr.toLocaleString()}
                          </span>
                        )}
                      </td>

                      <td className="py-3.5 px-4">
                        <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider inline-flex items-center space-x-1 border ${
                          app.status === 'APPROVED'
                            ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                            : app.status === 'REJECTED'
                            ? 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                            : app.status === 'DOCUMENTS_REQUESTED'
                            ? 'bg-purple-500/15 text-purple-300 border-purple-500/30'
                            : 'bg-amber-500/15 text-amber-300 border-amber-500/30'
                        }`}>
                          <span>{app.status}</span>
                        </span>
                        {app.reviewer_name && (
                          <span className="block text-[9px] text-slate-500 mt-1">By {app.reviewer_name}</span>
                        )}
                      </td>

                      <td className="py-3.5 px-4 text-slate-400 font-mono text-[11px]">
                        {app.created_at ? new Date(app.created_at).toLocaleDateString() : 'Recent'}
                      </td>

                      <td className="py-3.5 px-4 text-right">
                        <button
                          onClick={() => {
                            setReviewingApp(app);
                            setReviewStatus(app.status || 'APPROVED');
                            setReviewNotes(app.admin_notes || '');
                          }}
                          className="px-3 py-1.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold text-xs transition-all inline-flex items-center space-x-1"
                        >
                          <span>Review</span>
                          <ChevronRight className="w-3.5 h-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* ============================================================== */}
      {/* TAB 4: EMAIL ALERTS AUDIT LOG */}
      {/* ============================================================== */}
      {activeAdminTab === 'alerts' && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-3xl p-6 space-y-5">
          <div>
            <h2 className="text-lg font-black text-white">Disaster Email Alert Audit History</h2>
            <p className="text-xs text-slate-400">
              Live audit log of all automated and administrator-triggered early warning notices sent through Gmail SMTP.
            </p>
          </div>

          {loading ? (
            <div className="py-12 text-center text-xs text-slate-400">Loading alert logs...</div>
          ) : filteredAlerts.length === 0 ? (
            <div className="py-12 text-center text-slate-500 text-xs">
              No disaster alert emails have been dispatched yet.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 text-slate-400 uppercase text-[10px] font-bold tracking-wider border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Recipient Farmer</th>
                    <th className="py-3 px-4">Field Name</th>
                    <th className="py-3 px-4">Disaster & Risk</th>
                    <th className="py-3 px-4">Affected Area %</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4">Triggered By</th>
                    <th className="py-3 px-4">Timestamp</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/80">
                  {filteredAlerts.map((log) => (
                    <tr key={log.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3.5 px-4">
                        <strong className="text-white block">{log.farmer_name}</strong>
                        <span className="text-[11px] text-slate-400 font-mono">{log.recipient_email}</span>
                      </td>

                      <td className="py-3.5 px-4 font-bold text-slate-200">
                        {log.field_name}
                      </td>

                      <td className="py-3.5 px-4">
                        <span className="text-amber-400 font-bold block">{log.disaster_type}</span>
                        <span className="text-[10px] text-slate-400">{log.risk_level}</span>
                      </td>

                      <td className="py-3.5 px-4 font-mono font-bold text-slate-300">
                        {log.affected_percentage != null ? `${log.affected_percentage.toFixed(1)}%` : '—'}
                      </td>

                      <td className="py-3.5 px-4">
                        {log.status === 'SENT' ? (
                          <span className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 font-bold text-[10px]">
                            <CheckCircle2 className="w-3 h-3" />
                            <span>Delivered via SMTP</span>
                          </span>
                        ) : (
                          <span className="inline-flex items-center space-x-1 px-2.5 py-1 rounded-full bg-rose-500/10 text-rose-400 border border-rose-500/30 font-bold text-[10px]" title={log.error_message}>
                            <AlertTriangle className="w-3 h-3" />
                            <span>Failed Delivery</span>
                          </span>
                        )}
                        {log.error_message && (
                          <span className="text-[9px] text-rose-400 block mt-1 line-clamp-1 max-w-xs">{log.error_message}</span>
                        )}
                      </td>

                      <td className="py-3.5 px-4 font-mono text-[10px] text-slate-400">
                        {log.triggered_by}
                      </td>

                      <td className="py-3.5 px-4 font-mono text-[11px] text-slate-400">
                        {log.created_at ? new Date(log.created_at).toLocaleString() : 'Recent'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* ============================================================== */}
      {/* MODAL 1: DISPATCH EMAIL ALERT CONFIRMATION */}
      {/* ============================================================== */}
      {sendingAlertField && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-lg w-full p-6 space-y-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center space-x-2">
                <span className="p-2 rounded-xl bg-amber-500/20 text-amber-400">
                  <Mail className="w-5 h-5" />
                </span>
                <div>
                  <h3 className="text-base font-bold text-white">Send Disaster Warning Email</h3>
                  <span className="text-xs text-slate-400">Official Early Warning Advisory</span>
                </div>
              </div>
              <button
                onClick={() => setSendingAlertField(null)}
                className="text-slate-500 hover:text-white"
              >
                ✕
              </button>
            </div>

            <div className="space-y-3 text-xs text-slate-300">
              <div className="p-3 bg-slate-950 rounded-xl border border-slate-800 space-y-1.5">
                <div className="flex justify-between">
                  <span className="text-slate-400">Recipient Farmer:</span>
                  <strong className="text-white">{sendingAlertField.farmer?.name}</strong>
                </div>
                <div className="flex justify-between font-mono">
                  <span className="text-slate-400">Verified Email:</span>
                  <span className="text-amber-400">{sendingAlertField.farmer?.email}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Target Field:</span>
                  <span className="text-white">{sendingAlertField.field_name} ({sendingAlertField.location_name})</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Hazard / Risk:</span>
                  <span className="text-rose-400 font-bold">{sendingAlertField.disaster_assessment?.risk_level}</span>
                </div>
                <div className="flex justify-between font-mono">
                  <span className="text-slate-400">Affected Area:</span>
                  <span>{sendingAlertField.disaster_assessment?.affected_percentage.toFixed(1)}% ({sendingAlertField.disaster_assessment?.affected_area_ha.toFixed(2)} ha)</span>
                </div>
              </div>

              <p className="text-[11px] text-slate-400 leading-relaxed">
                The advisory will be dispatched via Gmail SMTP to the landholder's registered email with mandatory statutory advisory disclaimers and recommended drainage/precautionary actions.
              </p>
            </div>

            <div className="pt-2 flex justify-end space-x-2 border-t border-slate-800">
              <button
                type="button"
                onClick={() => setSendingAlertField(null)}
                className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 text-xs font-bold hover:bg-slate-700"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={alertActionLoading}
                onClick={() => handleDispatchAlert(sendingAlertField)}
                className="px-5 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-black text-xs transition-all flex items-center space-x-1.5 disabled:opacity-50"
              >
                {alertActionLoading ? (
                  <>
                    <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                    <span>Sending Advisory...</span>
                  </>
                ) : (
                  <>
                    <Send className="w-3.5 h-3.5" />
                    <span>Confirm & Dispatch Email</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ============================================================== */}
      {/* MODAL 2: SCHEME APPLICATION DECISION & REVIEW */}
      {/* ============================================================== */}
      {reviewingApp && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-lg w-full p-6 space-y-5 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div className="flex items-center space-x-2">
                <span className="p-2 rounded-xl bg-purple-500/20 text-purple-400">
                  <Building className="w-5 h-5" />
                </span>
                <div>
                  <h3 className="text-base font-bold text-white">Review Scheme Application</h3>
                  <span className="text-xs text-slate-400 font-mono">{reviewingApp.application_reference}</span>
                </div>
              </div>
              <button
                onClick={() => setReviewingApp(null)}
                className="text-slate-500 hover:text-white"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleSubmitAppReview} className="space-y-4 text-xs">
              <div className="p-3 bg-slate-950 rounded-xl border border-slate-800 space-y-1">
                <div className="flex justify-between">
                  <span className="text-slate-400">Scheme Name:</span>
                  <strong className="text-white">{reviewingApp.scheme_name}</strong>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Applicant Farmer:</span>
                  <span className="text-white">{reviewingApp.applicant_name} ({reviewingApp.applicant_email})</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Affected Plot:</span>
                  <span className="text-white">{reviewingApp.field?.name || 'General Plot'}</span>
                </div>
                {reviewingApp.claim_amount_inr > 0 && (
                  <div className="flex justify-between font-mono">
                    <span className="text-slate-400">Claim Amount:</span>
                    <span className="text-emerald-400 font-bold">₹{reviewingApp.claim_amount_inr.toLocaleString()}</span>
                  </div>
                )}
              </div>

              <div>
                <label className="block text-slate-300 font-bold mb-1.5">Decision Status:</label>
                <select
                  value={reviewStatus}
                  onChange={(e) => setReviewStatus(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-white font-bold focus:outline-none focus:border-amber-400"
                >
                  <option value="APPROVED">APPROVED (Satisfies Guidelines)</option>
                  <option value="UNDER_REVIEW">UNDER REVIEW (Pending Assessment)</option>
                  <option value="DOCUMENTS_REQUESTED">DOCUMENTS REQUESTED (Missing Evidence)</option>
                  <option value="REJECTED">REJECTED (Ineligible)</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-300 font-bold mb-1.5">Administrator Review Notes:</label>
                <textarea
                  rows={3}
                  required
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  placeholder="State the rationale for approval, additional documents required, or rejection grounds..."
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white placeholder-slate-500 focus:outline-none focus:border-amber-400"
                />
              </div>

              <p className="text-[11px] text-slate-400">
                Saving this decision will immediately update the farmer's portal and dispatch an official status email to <strong>{reviewingApp.applicant_email}</strong>.
              </p>

              <div className="pt-2 flex justify-end space-x-2 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setReviewingApp(null)}
                  className="px-4 py-2 rounded-xl bg-slate-800 text-slate-300 font-bold hover:bg-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={reviewActionLoading}
                  className="px-5 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 font-black transition-all flex items-center space-x-1.5 disabled:opacity-50"
                >
                  {reviewActionLoading ? (
                    <>
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      <span>Saving Decision...</span>
                    </>
                  ) : (
                    <>
                      <Check className="w-3.5 h-3.5" />
                      <span>Save Decision & Notify Farmer</span>
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
