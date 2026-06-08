import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import api from "../lib/api";

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [lang, setLang] = useState(localStorage.getItem("lang") || "pt");
  const [texts, setTexts] = useState({});
  const [settings, setSettings] = useState({
    snow_enabled: true,
    confetti_enabled: true,
    lights_enabled: true,
    ranking_top_n: 10,
    show_school_in_ranking: true,
  });
  const [admin, setAdmin] = useState(null); // null=loading, false=guest, obj=user
  const [loadedOnce, setLoadedOnce] = useState(false);

  const refreshTexts = useCallback(async () => {
    try {
      const { data } = await api.get("/texts");
      setTexts(data || {});
    } catch (e) {
      console.error("texts fetch failed", e);
    }
  }, []);

  const refreshSettings = useCallback(async () => {
    try {
      const { data } = await api.get("/settings");
      setSettings((prev) => ({ ...prev, ...data }));
    } catch (e) {
      console.error("settings fetch failed", e);
    }
  }, []);

  const checkAdmin = useCallback(async () => {
    // Only check if a token exists locally to avoid 401 console noise on public pages
    if (!localStorage.getItem("admin_token")) {
      setAdmin(false);
      return;
    }
    try {
      const { data } = await api.get("/auth/me");
      setAdmin(data);
    } catch {
      setAdmin(false);
    }
  }, []);

  useEffect(() => {
    (async () => {
      await Promise.all([refreshTexts(), refreshSettings(), checkAdmin()]);
      setLoadedOnce(true);
    })();
  }, [refreshTexts, refreshSettings, checkAdmin]);

  const switchLang = () => {
    const next = lang === "pt" ? "en" : "pt";
    setLang(next);
    localStorage.setItem("lang", next);
  };

  const t = (key, fallback = "") => {
    const entry = texts[key];
    if (!entry) return fallback || key;
    return entry[lang] || entry.pt || entry.en || fallback || key;
  };

  return (
    <AppContext.Provider
      value={{
        lang,
        setLang,
        switchLang,
        texts,
        refreshTexts,
        settings,
        refreshSettings,
        admin,
        setAdmin,
        checkAdmin,
        loadedOnce,
        t,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export const useApp = () => useContext(AppContext);
