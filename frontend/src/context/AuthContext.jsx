import React, { createContext, useContext, useState, useEffect } from 'react';
import { api } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem('agriguard_token'));
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadUser() {
      // If user requested to start from the first page:
      if (
        window.location.search.includes('start=true') ||
        window.location.search.includes('first=true') ||
        window.location.search.includes('reset=true') ||
        window.location.search.includes('logout=true')
      ) {
        localStorage.removeItem('agriguard_token');
        localStorage.removeItem('agriguard_user');
        setToken(null);
        setUser(null);
        setLoading(false);
        try {
          window.history.replaceState({}, document.title, window.location.pathname);
        } catch (e) {}
        return;
      }

      const savedToken = localStorage.getItem('agriguard_token');
      if (savedToken) {
        try {
          const userData = await api.getMe();
          setUser(userData);
          localStorage.setItem('agriguard_user', JSON.stringify(userData));
        } catch (err) {
          console.warn("Session expired or invalid token:", err);
          logout();
        }
      }
      setLoading(false);
    }

    loadUser();

    const handleAuthExpired = () => {
      setUser(null);
      setToken(null);
    };
    window.addEventListener('auth_expired', handleAuthExpired);
    return () => window.removeEventListener('auth_expired', handleAuthExpired);
  }, []);

  const login = async (email, password, role = 'user') => {
    const data = await api.login({ email, password, role });
    localStorage.setItem('agriguard_token', data.access_token);
    localStorage.setItem('agriguard_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (userData) => {
    const data = await api.register(userData);
    return data;
  };

  const verifyEmailOtp = async (email, otp) => {
    const data = await api.verifyEmailOtp({ email, otp });
    localStorage.setItem('agriguard_token', data.access_token);
    localStorage.setItem('agriguard_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const resendEmailOtp = async (email) => {
    return await api.resendEmailOtp({ email });
  };

  const verifyIdentity = async (verificationData) => {
    const updatedUser = await api.verifyIdentity(verificationData);
    setUser(updatedUser);
    localStorage.setItem('agriguard_user', JSON.stringify(updatedUser));
    return updatedUser;
  };

  const updateUser = (userData) => {
    setUser(userData);
    localStorage.setItem('agriguard_user', JSON.stringify(userData));
  };

  const logout = () => {
    localStorage.removeItem('agriguard_token');
    localStorage.removeItem('agriguard_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{
      user,
      token,
      loading,
      login,
      register,
      verifyEmailOtp,
      resendEmailOtp,
      verifyIdentity,
      updateUser,
      logout
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
