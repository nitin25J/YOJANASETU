import { createContext, useContext, useEffect, useMemo, useState } from "react";
import en from "../locales/en.json";
import hi from "../locales/hi.json";
import mr from "../locales/mr.json";

const DICTIONARIES = { en, hi, mr };
const SUPPORTED_LANGS = new Set(["en", "hi", "mr"]);
const THEME_KEY = "yojanasetu_theme";
const LANG_KEY = "yojanasetu_language";

const AppPreferencesContext = createContext({
  theme: "light",
  language: "en",
  toggleTheme: () => {},
  setLanguage: () => {},
  t: (path) => path,
});

function readStored(key, fallback) {
  try {
    const val = localStorage.getItem(key);
    return val || fallback;
  } catch {
    return fallback;
  }
}

export function AppPreferencesProvider({ children }) {
  const [theme, setTheme] = useState(() => {
    const saved = readStored(THEME_KEY, "light");
    return saved === "dark" ? "dark" : "light";
  });

  const [language, setLanguageState] = useState(() => {
    const saved = readStored(LANG_KEY, "en");
    return SUPPORTED_LANGS.has(saved) ? saved : "en";
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem(THEME_KEY, theme);
    } catch {
      // ignore storage errors
    }
  }, [theme]);

  useEffect(() => {
    document.documentElement.setAttribute("lang", language);
    try {
      localStorage.setItem(LANG_KEY, language);
    } catch {
      // ignore storage errors
    }
  }, [language]);

  const value = useMemo(() => {
    const dict = DICTIONARIES[language] || en;
    const t = (key) => {
      const parts = key.split(".");
      let cur = dict;
      for (const p of parts) {
        if (cur && typeof cur === "object" && p in cur) {
          cur = cur[p];
        } else {
          return key;
        }
      }
      return typeof cur === "string" ? cur : key;
    };

    return {
      theme,
      language,
      toggleTheme: () => setTheme((prev) => (prev === "dark" ? "light" : "dark")),
      setLanguage: (lang) => setLanguageState(SUPPORTED_LANGS.has(lang) ? lang : "en"),
      t,
    };
  }, [theme, language]);

  return (
    <AppPreferencesContext.Provider value={value}>
      {children}
    </AppPreferencesContext.Provider>
  );
}

export function useAppPreferences() {
  return useContext(AppPreferencesContext);
}
