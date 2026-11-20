import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import {
  LayoutDashboard,
  MapPin,
  Sprout,
  History,
  LogOut,
  User as UserIcon,
  ShieldCheck,
  ChevronDown,
  AlertTriangle,
  Building,
  Globe,
  Layers,
  ShieldAlert,
  CheckCircle2
} from 'lucide-react';

export default function Navbar({ activeTab, setActiveTab }) {
  const { user, logout } = useAuth();
  const { currentLang, setLanguage, t, languages } = useLanguage();
  const [isLangMenuOpen, setIsLangMenuOpen] = useState(false);
  const [isDisasterMenuOpen, setIsDisasterMenuOpen] = useState(false);

  const isDisasterActive = [
    'disasters',
    'earthquake-map',
    'flood-map',
    'volcano-map',
    'landslide-map',
    'drought-map',
    'rainfall-map'
  ].includes(activeTab);

  const farmerNavItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'disasters', label: '🚨 Disaster Maps', icon: AlertTriangle, isDisasterGroup: true },
    { id: 'fields', label: 'My Field', icon: MapPin },
    { id: 'crop-soil', label: '🌱 Crop & Soil', icon: Sprout },
    { id: 'seeds', label: 'Seed AI', icon: Sprout },
    { id: 'gov-support', label: '🏛 Gov Support', icon: Building },
    { id: 'history', label: 'History', icon: History },
  ];

  const adminNavItems = [
    { id: 'admin-portal', label: '🛡️ Admin Command Portal', icon: ShieldAlert }
  ];

  const navItems = user?.role === 'admin' ? adminNavItems : farmerNavItems;

  const disasterDropdownOptions = [
    { id: 'disasters', label: 'Disaster Hub Overview', icon: '🚨' },
    { id: 'earthquake-map', label: 'Earthquake Map', icon: '🌍' },
    { id: 'flood-map', label: 'Flood Map', icon: '🌊' },
    { id: 'volcano-map', label: 'Volcano Map', icon: '🌋' },
    { id: 'landslide-map', label: 'Landslide Map', icon: '⛰️' },
    { id: 'drought-map', label: 'Drought Map', icon: '☀️' },
    { id: 'rainfall-map', label: 'Rainfall Map', icon: '🌧️' },
  ];

  return (
    <header className="sticky top-0 z-50 w-full bg-slate-900/95 border-b border-slate-800 backdrop-blur-md overflow-visible">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo & Brand */}
          <div
            onClick={() => setActiveTab('dashboard')}
            className="flex items-center space-x-3 cursor-pointer group shrink-0"
          >
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 via-teal-500 to-rose-500 p-0.5 shadow-md shadow-emerald-500/20 flex items-center justify-center">
              <div className="w-full h-full bg-slate-950 rounded-[10px] flex items-center justify-center">
                <ShieldCheck className="w-5 h-5 text-emerald-400 group-hover:scale-110 transition-transform" />
              </div>
            </div>
            <div>
              <span className="text-lg font-black text-white tracking-tight flex items-center">
                Agri<span className="text-emerald-400">Guard</span>
              </span>
              <span className="block text-[9px] font-bold text-slate-400 tracking-wider uppercase">
                {t('Multi-Hazard Intelligence')}
              </span>
            </div>
          </div>

          {/* Navigation Links (Desktop) */}
          <nav className="hidden lg:flex items-center space-x-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = item.isDisasterGroup ? isDisasterActive : activeTab === item.id;

              if (item.isDisasterGroup) {
                return (
                  <div key={item.id} className="relative">
                    <button
                      onClick={() => {
                        setActiveTab('disasters');
                        setIsDisasterMenuOpen(!isDisasterMenuOpen);
                      }}
                      onMouseEnter={() => setIsDisasterMenuOpen(true)}
                      className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                        isActive
                          ? 'bg-rose-500/10 text-rose-400 border border-rose-500/30'
                          : 'text-slate-300 hover:text-white hover:bg-slate-800/60'
                      }`}
                    >
                      <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-rose-400' : 'text-slate-400'}`} />
                      <span>{t(item.label)}</span>
                      <ChevronDown className="w-3 h-3 text-slate-400" />
                    </button>

                    {isDisasterMenuOpen && (
                      <div
                        onMouseLeave={() => setIsDisasterMenuOpen(false)}
                        className="absolute left-0 mt-1 w-52 bg-slate-900 border border-slate-800 rounded-xl shadow-2xl py-1 z-[999] text-xs animate-in fade-in duration-200"
                      >
                        <div className="px-3 py-1.5 border-b border-slate-800/80 text-[10px] font-bold uppercase tracking-wider text-slate-400">
                          Dedicated Disaster Maps
                        </div>
                        {disasterDropdownOptions.map((opt) => (
                          <button
                            key={opt.id}
                            onClick={() => {
                              setActiveTab(opt.id);
                              setIsDisasterMenuOpen(false);
                            }}
                            className={`w-full text-left px-3 py-2 hover:bg-slate-800 transition-colors flex items-center space-x-2 ${
                              activeTab === opt.id ? 'text-emerald-400 font-bold bg-emerald-500/10' : 'text-slate-300'
                            }`}
                          >
                            <span>{opt.icon}</span>
                            <span>{t(opt.label)}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                );
              }

              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                    isActive
                      ? item.id === 'admin-portal'
                        ? 'bg-amber-500/15 text-amber-400 border border-amber-500/30'
                        : 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                      : 'text-slate-300 hover:text-white hover:bg-slate-800/60'
                  }`}
                >
                  <Icon className={`w-3.5 h-3.5 ${isActive ? item.id === 'admin-portal' ? 'text-amber-400' : 'text-emerald-400' : 'text-slate-400'}`} />
                  <span>{t(item.label)}</span>
                </button>
              );
            })}
          </nav>

          {/* Right Area: Language Switcher, Profile & Logout */}
          <div className="flex items-center space-x-2 sm:space-x-3 shrink-0">
            {/* Language Selector */}
            <div className="relative">
              <button
                onClick={() => setIsLangMenuOpen(!isLangMenuOpen)}
                className="flex items-center space-x-1 px-2.5 py-1.5 rounded-xl bg-slate-800/80 hover:bg-slate-800 text-slate-300 text-xs font-semibold border border-slate-700/60 transition-colors"
              >
                <Globe className="w-3.5 h-3.5 text-emerald-400" />
                <span className="hidden sm:inline">{currentLang.split(' ')[0]}</span>
                <ChevronDown className="w-3 h-3 text-slate-400" />
              </button>

              {isLangMenuOpen && (
                <div className="absolute right-0 mt-2 w-48 bg-slate-900 border border-slate-800 rounded-xl shadow-2xl py-1 z-[999] text-xs">
                  {languages.map((lang) => (
                    <button
                      key={lang}
                      onClick={() => {
                        setLanguage(lang);
                        setIsLangMenuOpen(false);
                      }}
                      className={`w-full text-left px-3 py-2 hover:bg-slate-800 transition-colors ${
                        currentLang === lang ? 'text-emerald-400 font-bold bg-emerald-500/10' : 'text-slate-300'
                      }`}
                    >
                      {lang}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* User Profile Pill with Aadhaar Badge & Logout */}
            {user && (
              <div className="flex items-center space-x-2 pl-2 sm:pl-3 border-l border-slate-800">
                <div className="flex items-center space-x-1.5 bg-slate-800/80 border border-slate-700/60 rounded-full py-1 px-2.5">
                  <div className={`w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-bold ${
                    user.role === 'admin'
                      ? 'bg-amber-500/20 text-amber-400'
                      : 'bg-emerald-500/20 text-emerald-400'
                  }`}>
                    {user.full_name ? user.full_name.charAt(0).toUpperCase() : 'U'}
                  </div>
                  <span className="text-xs font-medium text-slate-200 hidden md:inline max-w-[100px] truncate">
                    {user.full_name}
                  </span>

                  {/* Aadhaar Verified Badge */}
                  {(user.identity_verification_status === 'VERIFIED' || user.identity_verification_status === 'TEST_VERIFIED') ? (
                    <span
                      title="Aadhaar e-KYC Verified (Biometrics Authenticated)"
                      className="hidden sm:inline-flex items-center space-x-1 px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-400 text-[10px] font-mono font-bold border border-emerald-500/30"
                    >
                      <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                      <span>e-KYC Verified</span>
                    </span>
                  ) : user.role !== 'admin' && (
                    <button
                      onClick={() => setActiveTab('aadhaar-auth')}
                      title="Click to complete one-time Aadhaar e-KYC verification"
                      className="hidden sm:inline-flex items-center space-x-1 px-2 py-0.5 rounded-full bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 text-[10px] font-mono font-bold border border-amber-500/40 transition-colors cursor-pointer"
                    >
                      <ShieldCheck className="w-3 h-3 text-amber-400" />
                      <span>e-KYC Pending</span>
                    </button>
                  )}

                  {/* Admin Pill */}
                  {user.role === 'admin' && (
                    <span className="hidden sm:inline px-1.5 py-0.2 rounded bg-amber-500/20 text-amber-300 text-[9px] font-mono font-bold uppercase">
                      Admin
                    </span>
                  )}
                </div>

                <button
                  onClick={() => {
                    logout();
                    window.location.href = '/?first=true';
                  }}
                  title="Return to First Page (Sign In / Register & Authentication)"
                  className="hidden md:flex items-center space-x-1 px-2 py-1 rounded-lg text-[11px] font-bold text-emerald-300 bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-500/30 transition-colors"
                >
                  <span>First Page</span>
                </button>

                <button
                  onClick={logout}
                  title={t("Sign out")}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                </button>

              </div>
            )}
          </div>
        </div>
      </div>

      {/* Tablet & Mobile Sub-Navigation Bar */}
      <div className="lg:hidden bg-slate-950/90 border-t border-slate-800 px-3 py-1.5 overflow-x-auto">
        <div className="flex items-center space-x-1.5 min-w-max">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = item.isDisasterGroup ? isDisasterActive : activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`px-3 py-1 rounded-lg text-xs font-semibold whitespace-nowrap transition-all flex items-center space-x-1.5 ${
                  isActive
                    ? item.id === 'admin-portal'
                      ? 'bg-amber-500 text-slate-950 shadow-sm font-bold'
                      : 'bg-emerald-500 text-white shadow-sm'
                    : 'text-slate-400 hover:text-slate-200 bg-slate-900 border border-slate-800'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{t(item.label)}</span>
              </button>
            );
          })}
        </div>
      </div>
    </header>
  );
}
