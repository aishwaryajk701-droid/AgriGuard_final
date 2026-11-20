import React, { useState, useEffect } from 'react';
import { useAuth } from './context/AuthContext';
import SplashScreen from './components/SplashScreen';
import Navbar from './components/Navbar';
import AuthModal from './components/AuthModal';
import OneTimeAadhaarAuthPage from './components/OneTimeAadhaarAuthPage';
import DashboardView from './components/DashboardView';
import MyFieldView from './components/MyFieldView';
import CropSoilView from './components/CropSoilView';
import SeedAIView from './components/SeedAIView';
import GovernmentSupportView from './components/GovernmentSupportView';
import HistoryView from './components/HistoryView';

// Dedicated Disaster Management Modules
import DisasterManagementDashboard from './components/DisasterManagementDashboard';
import EarthquakeMapPage from './components/EarthquakeMapPage';
import FloodMapPage from './components/FloodMapPage';
import VolcanoMapPage from './components/VolcanoMapPage';
import LandslideMapPage from './components/LandslideMapPage';
import DroughtMapPage from './components/DroughtMapPage';
import RainfallMapPage from './components/RainfallMapPage';

// Admin Portal Module
import AdminPortalView from './components/AdminPortalView';

export default function App() {
  const { user, loading } = useAuth();
  const [showSplash, setShowSplash] = useState(true);

  // Determine initial tab from URL path or hash
  const getInitialTab = () => {
    const path = window.location.pathname.replace(/^\//, '').toLowerCase();
    const hash = window.location.hash.replace(/^#\/?/, '').toLowerCase();
    const target = path || hash;

    if (user?.role === 'admin') {
      return 'admin-portal';
    }

    // Farmer routes: prevent farmer from accessing admin-portal
    if (target.includes('admin-portal') || target.includes('admin')) {
      return 'dashboard';
    }
    if (target.includes('earthquake-map') || target.includes('earthquake')) return 'earthquake-map';
    if (target.includes('flood-map') || target.includes('flood')) return 'flood-map';
    if (target.includes('volcano-map') || target.includes('volcano')) return 'volcano-map';
    if (target.includes('landslide-map') || target.includes('landslide')) return 'landslide-map';
    if (target.includes('drought-map') || target.includes('drought')) return 'drought-map';
    if (target.includes('rainfall-map') || target.includes('rainfall') || target.includes('heavy-rain')) return 'rainfall-map';
    if (target.includes('disasters') || target.includes('disaster')) return 'disasters';
    if (target.includes('fields')) return 'fields';
    if (target.includes('crop-soil')) return 'crop-soil';
    if (target.includes('seeds')) return 'seeds';
    if (target.includes('gov-support')) return 'gov-support';
    if (target.includes('history')) return 'history';
    return 'dashboard';
  };

  const [activeTab, setActiveTab] = useState(getInitialTab());
  const [showKycBanner, setShowKycBanner] = useState(true);
  const [navParams, setNavParams] = useState({});

  // Sync tab if user changes
  useEffect(() => {
    if (user?.role === 'admin') {
      setActiveTab('admin-portal');
    } else if (activeTab === 'admin-portal') {
      setActiveTab('dashboard');
    }
  }, [user]);

  // Listen to browser popstate (back/forward button)
  useEffect(() => {
    const handlePopState = () => {
      setActiveTab(getInitialTab());
      setNavParams({});
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, [user]);

  // Custom navigation wrapper that updates browser URL
  const handleNavigate = (tab, params = {}) => {
    // Role protection: block non-admin from navigating to admin-portal
    if (tab === 'admin-portal' && user?.role !== 'admin') {
      setActiveTab('dashboard');
      return;
    }
    // Block admin from farmer-specific internal tools if admin interface is active
    if (user?.role === 'admin' && tab !== 'admin-portal') {
      setActiveTab('admin-portal');
      return;
    }

    setActiveTab(tab);
    setNavParams(params);
    const routeMap = {
      'aadhaar-auth': '/aadhaar-auth',
      'dashboard': '/',
      'admin-portal': '/admin-portal',
      'disasters': '/disasters',
      'earthquake-map': '/earthquake-map',
      'flood-map': '/flood-map',
      'volcano-map': '/volcano-map',
      'landslide-map': '/landslide-map',
      'drought-map': '/drought-map',
      'rainfall-map': '/rainfall-map',
      'fields': '/fields',
      'crop-soil': '/crop-soil',
      'seeds': '/seeds',
      'gov-support': '/gov-support',
      'history': '/history'
    };
    const newPath = routeMap[tab] || `/${tab}`;
    try {
      window.history.pushState(null, '', newPath);
    } catch (e) {
      window.location.hash = tab;
    }
  };

  if (showSplash) {
    return <SplashScreen onFinish={() => setShowSplash(false)} />;
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center text-white">
        <div className="w-8 h-8 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  // 1. If user is not authenticated, show Login / Register
  if (!user) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 flex flex-col justify-center">
        <AuthModal
          onComplete={(loggedUser) => {
            if (loggedUser?.role === 'admin') {
              handleNavigate('admin-portal');
            } else {
              handleNavigate('dashboard');
            }
          }}
        />
      </div>
    );
  }

  // 2. ADMIN INTERFACE: Opens dedicated administrative command center
  if (user.role === 'admin') {
    return (
      <div className="min-h-screen bg-slate-950 flex flex-col text-slate-100">
        <Navbar activeTab="admin-portal" setActiveTab={handleNavigate} />
        <main className="flex-1 pb-20 md:pb-12">
          <AdminPortalView onNavigate={handleNavigate} />
        </main>
      </div>
    );
  }

  // 3. FARMER INTERFACE:
  const isVerified = user.identity_verification_status === 'VERIFIED' || user.identity_verification_status === 'TEST_VERIFIED';

  // Farmer is authenticated -> Directly enter AgriGuard Farmer Platform!
  return (
    <div className="min-h-screen bg-slate-950 flex flex-col text-slate-100">
      {/* Top Header Navigation */}
      <Navbar activeTab={activeTab} setActiveTab={handleNavigate} />

      {/* Non-blocking e-KYC status alert banner for unverified farmers */}
      {!isVerified && showKycBanner && activeTab !== 'aadhaar-auth' && (
        <div className="bg-gradient-to-r from-amber-950/80 via-amber-900/40 to-slate-900 border-b border-amber-600/40 px-4 py-2.5 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs">
          <div className="flex items-center space-x-2 text-amber-200">
            <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse shrink-0" />
            <span>
              <strong>Aadhaar e-KYC Pending:</strong> Complete your one-time verification to activate official PMFBY crop insurance claims and Government scheme subsidies.
            </span>
          </div>
          <div className="flex items-center space-x-2 shrink-0">
            <button
              onClick={() => handleNavigate('aadhaar-auth')}
              className="px-3 py-1 bg-amber-500 hover:bg-amber-400 text-slate-950 font-bold rounded-lg transition-colors text-[11px] cursor-pointer"
            >
              Complete e-KYC Now
            </button>
            <button
              onClick={() => setShowKycBanner(false)}
              className="px-2 py-1 text-slate-400 hover:text-white text-[11px] cursor-pointer"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <main className="flex-1 pb-20 md:pb-12">
        {activeTab === 'aadhaar-auth' && <OneTimeAadhaarAuthPage onVerificationComplete={() => handleNavigate('dashboard')} />}
        {activeTab === 'dashboard' && <DashboardView onNavigate={handleNavigate} />}
        {activeTab === 'disasters' && <DisasterManagementDashboard onNavigate={handleNavigate} />}
        {activeTab === 'earthquake-map' && <EarthquakeMapPage onNavigate={handleNavigate} />}
        {activeTab === 'flood-map' && <FloodMapPage onNavigate={handleNavigate} />}
        {activeTab === 'volcano-map' && <VolcanoMapPage onNavigate={handleNavigate} />}
        {activeTab === 'landslide-map' && <LandslideMapPage onNavigate={handleNavigate} />}
        {activeTab === 'drought-map' && <DroughtMapPage onNavigate={handleNavigate} />}
        {activeTab === 'rainfall-map' && <RainfallMapPage onNavigate={handleNavigate} />}
        {activeTab === 'fields' && <MyFieldView onNavigate={handleNavigate} />}
        {activeTab === 'crop-soil' && <CropSoilView onNavigate={handleNavigate} />}
        {activeTab === 'seeds' && <SeedAIView />}
        {activeTab === 'gov-support' && <GovernmentSupportView initialFilters={navParams} />}
        {activeTab === 'history' && <HistoryView />}
      </main>
    </div>
  );
}
