import React, { createContext, useContext, useState, useEffect } from 'react';
import { translate, getLangCode } from '../utils/translations';

const LanguageContext = createContext(null);

export const SUPPORTED_LANGUAGES = [
  'English',
  'ಕನ್ನಡ (Kannada)',
  'हिन्दी (Hindi)',
  'తెలుగు (Telugu)',
  'मराठी (Marathi)'
];

function clearGoogleTranslateCookies() {
  try {
    const hostname = window.location.hostname;
    const domains = ['', `.${hostname}`, hostname];
    const paths = ['/', '/#'];
    domains.forEach(domain => {
      paths.forEach(path => {
        document.cookie = `googtrans=; expires=Thu, 01 Jan 1970 00:00:00 UTC; path=${path};${domain ? ` domain=${domain};` : ''}`;
      });
    });
  } catch (e) {
    console.warn("Could not clear translation cookie:", e);
  }
}

export function LanguageProvider({ children }) {
  const [currentLang, setCurrentLang] = useState(() => {
    // English is strictly the default language on initial page load
    const saved = localStorage.getItem('agriguard_language');
    if (!saved || saved === 'en' || saved === 'English') {
      clearGoogleTranslateCookies();
      return 'English';
    }
    return saved;
  });

  const setLanguage = (lang) => {
    setCurrentLang(lang);
    localStorage.setItem('agriguard_language', lang);
    const langCode = getLangCode(lang);

    if (lang === 'English' || langCode === 'en') {
      clearGoogleTranslateCookies();
      const select = document.querySelector('.goog-te-combo');
      if (select) {
        select.value = '';
        select.dispatchEvent(new Event('change'));
      }
      return;
    }

    // Trigger Google Translate widget to translate the entire DOM for non-English languages
    const select = document.querySelector('.goog-te-combo');
    if (select) {
      select.value = langCode;
      select.dispatchEvent(new Event('change'));
    }
  };

  // On mount: Ensure English is default and no auto-translation occurs unless user saved a non-English language
  useEffect(() => {
    if (currentLang === 'English') {
      clearGoogleTranslateCookies();
      return;
    }

    const applyTranslation = () => {
      const langCode = getLangCode(currentLang);
      if (langCode && langCode !== 'en') {
        const select = document.querySelector('.goog-te-combo');
        if (select) {
          select.value = langCode;
          select.dispatchEvent(new Event('change'));
        }
      }
    };

    const timer = setTimeout(applyTranslation, 1200);
    return () => clearTimeout(timer);
  }, [currentLang]);

  const t = (text, fallback = null) => {
    if (!text) return text;
    if (currentLang === 'English') return text;
    const translated = translate(text, currentLang);
    return translated || fallback || text;
  };

  const langCode = getLangCode(currentLang);

  return (
    <LanguageContext.Provider value={{ currentLang, setLanguage, t, langCode, languages: SUPPORTED_LANGUAGES }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) {
    return {
      currentLang: 'English',
      langCode: 'en',
      setLanguage: () => {},
      t: (txt) => txt,
      languages: SUPPORTED_LANGUAGES
    };
  }
  return context;
}
