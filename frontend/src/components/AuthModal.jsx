import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import {
  ShieldCheck,
  Lock,
  Mail,
  User,
  Eye,
  EyeOff,
  AlertCircle,
  CheckCircle2,
  ShieldAlert,
  Sprout,
  ArrowRight,
  RefreshCw,
  Sparkles
} from 'lucide-react';

export default function AuthModal({ initialMode = 'login', onComplete }) {
  const { t, currentLang, setLanguage, languages } = useLanguage();
  const [isLangMenuOpen, setIsLangMenuOpen] = useState(false);
  const [userRole, setUserRole] = useState('user'); // 'user' (Farmer) | 'admin' (Administrator)
  const [mode, setMode] = useState(initialMode); // 'login' or 'register'
  
  // Form fields
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  
  // OTP Verification Step
  const [isOtpStep, setIsOtpStep] = useState(false);
  const [otpCode, setOtpCode] = useState('');
  const [otpNotice, setOtpNotice] = useState('');
  const [resendCooldown, setResendCooldown] = useState(0);
  const [resending, setResending] = useState(false);

  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const { login, register, verifyEmailOtp, resendEmailOtp } = useAuth();

  // Cooldown timer effect
  useEffect(() => {
    let timer;
    if (resendCooldown > 0) {
      timer = setInterval(() => {
        setResendCooldown((prev) => Math.max(0, prev - 1));
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [resendCooldown]);

  // Password complexity rules
  const rules = {
    length: password.length >= 8,
    upper: /[A-Z]/.test(password),
    lower: /[a-z]/.test(password),
    number: /[0-9]/.test(password),
    special: /[!@#$%^&*(),.?":{}|<>_\-+=[\]\\/`~]/.test(password),
    match: mode === 'register' ? (password && password === confirmPassword) : true,
  };

  const isPasswordValid = rules.length && rules.upper && rules.lower && rules.number && rules.special;

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!fullName.trim()) {
      setError('Full Name is required');
      return;
    }
    if (!isPasswordValid) {
      setError('Please satisfy all password complexity criteria.');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    setLoading(true);
    try {
      const res = await register({
        full_name: fullName.trim(),
        email: email.trim().toLowerCase(),
        password,
        confirm_password: confirmPassword,
        role: userRole === 'admin' ? 'admin' : 'farmer'
      });

      setIsOtpStep(true);
      setOtpNotice(res.message || `A 6-digit verification code has been dispatched to ${email}.`);
      setResendCooldown(60);
    } catch (err) {
      setError(err.message || 'Registration failed. Please check your details.');
    } finally {
      setLoading(false);
    }
  };

  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const loggedUser = await login(email.trim().toLowerCase(), password, userRole);
      if (onComplete) onComplete(loggedUser);
    } catch (err) {
      const errMsg = err.message || '';
      if (errMsg.includes('EMAIL_NOT_VERIFIED')) {
        setIsOtpStep(true);
        setOtpNotice(`Please enter the 6-digit OTP code sent to ${email} to verify your account.`);
        setResendCooldown(60);
      } else {
        setError(errMsg || 'Authentication failed. Please verify your credentials.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOtpSubmit = async (e) => {
    e.preventDefault();
    setError('');

    const cleanOtp = otpCode.trim();
    if (!cleanOtp || cleanOtp.length !== 6) {
      setError('Please enter the 6-digit verification code sent to your email.');
      return;
    }

    setLoading(true);
    try {
      const verifiedUser = await verifyEmailOtp(email.trim().toLowerCase(), cleanOtp);
      if (onComplete) onComplete(verifiedUser);
    } catch (err) {
      setError(err.message || 'Verification failed. Please check your code.');
    } finally {
      setLoading(false);
    }
  };

  const handleResendOtp = async () => {
    if (resendCooldown > 0 || resending) return;
    setError('');
    setResending(true);
    try {
      await resendEmailOtp(email.trim().toLowerCase());
      setOtpNotice(`A fresh verification code has been sent to ${email}.`);
      setResendCooldown(60);
    } catch (err) {
      setError(err.message || 'Failed to resend verification code.');
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="min-h-[85vh] flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-slate-900/95 border border-slate-800 rounded-3xl shadow-2xl p-6 sm:p-8 backdrop-blur-xl relative overflow-hidden">
        {/* Top Role Indicator Bar */}
        <div
          className={`absolute top-0 left-0 right-0 h-1.5 transition-all ${
            userRole === 'admin'
              ? 'bg-gradient-to-r from-amber-500 via-rose-500 to-amber-500'
              : 'bg-gradient-to-r from-emerald-500 via-teal-400 to-blue-500'
          }`}
        />

        {/* Language Pill (Top Right) */}
        <div className="absolute top-4 right-4 z-50">
          <button
            type="button"
            onClick={() => setIsLangMenuOpen(!isLangMenuOpen)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-full bg-slate-950 border border-slate-800 text-xs font-bold text-slate-300 hover:text-white transition-all"
          >
            <span>{currentLang.split(' ')[0]}</span>
          </button>
          {isLangMenuOpen && (
            <div className="absolute right-0 mt-2 w-36 bg-slate-900 border border-slate-800 rounded-xl shadow-2xl overflow-hidden py-1">
              {languages.map((lang) => (
                <button
                  key={lang}
                  onClick={() => {
                    setLanguage(lang);
                    setIsLangMenuOpen(false);
                  }}
                  className={`block w-full text-left px-4 py-2 text-xs transition-colors ${
                    currentLang === lang ? 'text-emerald-400 font-bold bg-emerald-500/10' : 'text-slate-300 hover:bg-slate-800'
                  }`}
                >
                  {lang}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Role Selector: Farmer vs Admin (Only when not in OTP step) */}
        {!isOtpStep && (
          <div className="mb-6">
            <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-400 text-center mb-2">
              Select Interface Portal:
            </label>
            <div className="grid grid-cols-2 gap-2 bg-slate-950 p-1.5 rounded-2xl border border-slate-800">
              <button
                type="button"
                onClick={() => {
                  setUserRole('user');
                  setError('');
                }}
                className={`py-2 px-3 rounded-xl text-xs font-bold transition-all flex items-center justify-center space-x-1.5 ${
                  userRole === 'user'
                    ? 'bg-emerald-500 text-white shadow-md shadow-emerald-500/20'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <Sprout className="w-3.5 h-3.5" />
                <span>🌾 Farmer Portal</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  setUserRole('admin');
                  setError('');
                }}
                className={`py-2 px-3 rounded-xl text-xs font-bold transition-all flex items-center justify-center space-x-1.5 ${
                  userRole === 'admin'
                    ? 'bg-gradient-to-r from-amber-500 to-rose-600 text-slate-950 shadow-md shadow-amber-500/20 font-black'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                <ShieldAlert className="w-3.5 h-3.5" />
                <span>🛡️ Admin Portal</span>
              </button>
            </div>
          </div>
        )}

        {/* Heading & Badge */}
        <div className="flex flex-col items-center text-center mb-6">
          <div
            className={`w-14 h-14 rounded-2xl p-0.5 shadow-lg mb-3 flex items-center justify-center ${
              userRole === 'admin'
                ? 'bg-gradient-to-tr from-amber-500 to-rose-500 shadow-amber-500/20'
                : 'bg-gradient-to-tr from-emerald-600 to-teal-400 shadow-emerald-500/20'
            }`}
          >
            <div className="w-full h-full bg-slate-950 rounded-[14px] flex items-center justify-center">
              {isOtpStep ? (
                <Mail className="w-7 h-7 text-emerald-400 animate-pulse" />
              ) : userRole === 'admin' ? (
                <ShieldAlert className="w-7 h-7 text-amber-400" />
              ) : (
                <ShieldCheck className="w-7 h-7 text-emerald-400" />
              )}
            </div>
          </div>

          <h2 className="text-2xl font-black text-white tracking-tight">
            {isOtpStep
              ? 'Verify Email Address'
              : mode === 'login'
              ? userRole === 'admin'
                ? 'Admin Command Login'
                : 'Farmer Sign-In'
              : userRole === 'admin'
              ? 'Create Administrator Account'
              : 'Create Farmer Account'}
          </h2>

          <p className="text-xs text-slate-400 mt-1 max-w-xs">
            {isOtpStep
              ? 'Enter the 6-digit security code dispatched to your registered email.'
              : mode === 'login'
              ? userRole === 'admin'
                ? 'Authorized access for disaster monitoring, field verification & scheme relief'
                : 'Access your fields, real-time satellite telemetry, disaster predictions & Seed AI'
              : userRole === 'admin'
              ? 'Register with your administrative email to receive an email verification code.'
              : 'Sign up with your email to receive live disaster warnings and satellite alerts.'}
          </p>
        </div>

        {/* Mode Switcher: Sign In vs Create Account for both Farmer and Admin */}
        {!isOtpStep && (
          <div className="flex rounded-xl bg-slate-950 p-1 mb-5 border border-slate-800 text-xs font-semibold">
            <button
              type="button"
              onClick={() => { setMode('login'); setError(''); }}
              className={`flex-1 py-2 rounded-lg transition-all ${
                mode === 'login'
                  ? userRole === 'admin'
                    ? 'bg-gradient-to-r from-amber-500 to-rose-500 text-slate-950 shadow font-black'
                    : 'bg-emerald-500 text-white shadow font-bold'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => { setMode('register'); setError(''); }}
              className={`flex-1 py-2 rounded-lg transition-all ${
                mode === 'register'
                  ? userRole === 'admin'
                    ? 'bg-gradient-to-r from-amber-500 to-rose-500 text-slate-950 shadow font-black'
                    : 'bg-emerald-500 text-white shadow font-bold'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Create Account
            </button>
          </div>
        )}

        {/* Notice for Admin Mode Registration */}
        {!isOtpStep && userRole === 'admin' && mode === 'register' && (
          <div className="mb-4 p-3 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-[11px] leading-relaxed">
            🛡️ <strong>Administrator Registration:</strong> An email verification code will be dispatched to your provided email address to activate your administrator credentials.
          </div>
        )}

        {/* Error message */}
        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-start space-x-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {/* ============================================================== */}
        {/* STEP A: EMAIL OTP VERIFICATION FORM */}
        {/* ============================================================== */}
        {isOtpStep ? (
          <form onSubmit={handleVerifyOtpSubmit} className="space-y-4">
            <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-emerald-300 text-xs">
              <div className="flex items-center space-x-2 mb-1">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span className="font-bold">Verification code dispatched</span>
              </div>
              <p className="text-slate-300 text-[11px] leading-relaxed">
                A 6-digit OTP was sent to <strong className="text-white underline">{email}</strong>. Please enter the code below to activate your account.
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                6-Digit Email Verification Code
              </label>
              <div className="relative">
                <input
                  type="text"
                  maxLength={6}
                  required
                  autoFocus
                  value={otpCode}
                  onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, ''))}
                  placeholder="• • • • • •"
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-center text-2xl font-mono tracking-[0.5em] text-emerald-400 font-bold focus:outline-none focus:border-emerald-500"
                />
              </div>
              <p className="text-[11px] text-slate-400 mt-1.5 text-center">
                Code expires in 10 minutes. Check your inbox and spam folder.
              </p>
            </div>

            <button
              type="submit"
              disabled={loading || otpCode.length !== 6}
              className="w-full py-3 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-600 hover:to-teal-600 text-white font-black text-sm shadow-lg shadow-emerald-500/20 transition-all flex items-center justify-center space-x-2 disabled:opacity-50"
            >
              {loading ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  <span>Verifying Code...</span>
                </>
              ) : (
                <>
                  <span>Verify & Activate Account</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>

            <div className="flex items-center justify-between pt-2 text-xs">
              <button
                type="button"
                onClick={handleResendOtp}
                disabled={resendCooldown > 0 || resending}
                className="text-emerald-400 hover:text-emerald-300 font-bold disabled:text-slate-500 disabled:cursor-not-allowed transition-colors"
              >
                {resending
                  ? 'Dispatching fresh OTP...'
                  : resendCooldown > 0
                  ? `Resend Code in ${resendCooldown}s`
                  : 'Resend Verification Code'}
              </button>

              <button
                type="button"
                onClick={() => { setIsOtpStep(false); setError(''); }}
                className="text-slate-400 hover:text-slate-200"
              >
                Back to Sign In
              </button>
            </div>
          </form>
        ) : (
          /* ============================================================== */
          /* STEP B: LOGIN / REGISTER FORMS */
          /* ============================================================== */
          <form onSubmit={mode === 'login' ? handleLoginSubmit : handleRegisterSubmit} className="space-y-4">
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Full Name
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Ramesh Kumar"
                    className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder={userRole === 'admin' ? 'admin@agriguard.in' : 'farmer@example.com'}
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-10 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-2.5 text-slate-500 hover:text-slate-300"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {mode === 'register' && (
              <>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Confirm Password
                  </label>
                  <div className="relative">
                    <Lock className="w-4 h-4 text-slate-500 absolute left-3 top-3" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      required
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="••••••••"
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-emerald-500"
                    />
                  </div>
                </div>

                {/* Password Criteria Checklist */}
                <div className="p-3 bg-slate-950/80 rounded-xl border border-slate-800 space-y-1.5 text-[11px]">
                  <span className="text-slate-400 block font-semibold mb-1">Password Requirements:</span>
                  <div className="grid grid-cols-2 gap-1.5">
                    <span className={`flex items-center space-x-1.5 ${rules.length ? 'text-emerald-400 font-semibold' : 'text-slate-500'}`}>
                      <CheckCircle2 className="w-3 h-3 shrink-0" />
                      <span>8+ Characters</span>
                    </span>
                    <span className={`flex items-center space-x-1.5 ${rules.upper ? 'text-emerald-400 font-semibold' : 'text-slate-500'}`}>
                      <CheckCircle2 className="w-3 h-3 shrink-0" />
                      <span>Uppercase (A-Z)</span>
                    </span>
                    <span className={`flex items-center space-x-1.5 ${rules.lower ? 'text-emerald-400 font-semibold' : 'text-slate-500'}`}>
                      <CheckCircle2 className="w-3 h-3 shrink-0" />
                      <span>Lowercase (a-z)</span>
                    </span>
                    <span className={`flex items-center space-x-1.5 ${rules.number ? 'text-emerald-400 font-semibold' : 'text-slate-500'}`}>
                      <CheckCircle2 className="w-3 h-3 shrink-0" />
                      <span>Number (0-9)</span>
                    </span>
                    <span className={`flex items-center space-x-1.5 ${rules.special ? 'text-emerald-400 font-semibold' : 'text-slate-500'}`}>
                      <CheckCircle2 className="w-3 h-3 shrink-0" />
                      <span>Special Symbol</span>
                    </span>
                    <span className={`flex items-center space-x-1.5 ${rules.match ? 'text-emerald-400 font-semibold' : 'text-slate-500'}`}>
                      <CheckCircle2 className="w-3 h-3 shrink-0" />
                      <span>Passwords Match</span>
                    </span>
                  </div>
                </div>
              </>
            )}

            <button
              type="submit"
              disabled={loading}
              className={`w-full py-3 rounded-xl font-black text-sm shadow-lg transition-all flex items-center justify-center space-x-2 disabled:opacity-50 ${
                userRole === 'admin'
                  ? 'bg-gradient-to-r from-amber-500 to-rose-600 hover:from-amber-600 hover:to-rose-700 text-slate-950 shadow-amber-500/20'
                  : 'bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-600 hover:to-teal-600 text-white shadow-emerald-500/20'
              }`}
            >
              {loading ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  <span>Processing...</span>
                </>
              ) : mode === 'register' ? (
                <>
                  <span>Continue & Send Email Verification Code</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              ) : (
                <>
                  <span>Sign In to {userRole === 'admin' ? 'Admin Portal' : 'AgriGuard'}</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
