import React, { useState } from "react";
import { useApp } from "../contexts/AppContext";
import { useAccount } from "../contexts/AccountContext";
import { useNavigate } from "react-router-dom";
import { useGoogleLogin } from "@react-oauth/google";
import api from "../lib/api";
import { toast } from "sonner";

// Inline brand glyphs (no emoji). Google is wired (Phase 1); the rest are placeholders.
const GoogleGlyph = () => (
  <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true">
    <path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.4 29.3 35 24 35c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.9 1.2 8 3.1l5.7-5.7C34.5 6.5 29.6 4.5 24 4.5 13.2 4.5 4.5 13.2 4.5 24S13.2 43.5 24 43.5c11 0 19.5-8 19.5-19.5 0-1.3-.1-2.3-.4-3.5z"/>
    <path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.7 16 19 13 24 13c3.1 0 5.9 1.2 8 3.1l5.7-5.7C34.5 6.5 29.6 4.5 24 4.5 16.3 4.5 9.7 8.9 6.3 14.7z"/>
    <path fill="#4CAF50" d="M24 43.5c5.4 0 10.3-2 13.9-5.3l-6.4-5.4C29.4 34.6 26.8 35.5 24 35.5c-5.3 0-9.6-3.4-11.3-8.1l-6.5 5C9.6 39.1 16.2 43.5 24 43.5z"/>
    <path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.3-2.3 4.2-4.2 5.5l6.4 5.4c-.5.4 6.5-4.7 6.5-14.4 0-1.3-.1-2.3-.4-3.5z"/>
  </svg>
);

const PLACEHOLDERS = [
  { key: "facebook", label: "Facebook" },
  { key: "apple", label: "Apple" },
];

export default function SocialAuthButtons({ redirectTo = "/account/dashboard" }) {
  const { lang } = useApp();
  const { setSession } = useAccount();
  const navigate = useNavigate();
  const tr = (pt, en) => (lang === "pt" ? pt : en);
  const [busy, setBusy] = useState(false);
  const googleEnabled = !!process.env.REACT_APP_GOOGLE_CLIENT_ID;

  const googleLogin = useGoogleLogin({
    flow: "auth-code",
    onSuccess: async ({ code }) => {
      setBusy(true);
      try {
        const { data } = await api.post("/account/google", { code });
        setSession(data.token, data.account);
        toast.success(tr("Sessão iniciada com Google!", "Signed in with Google!"));
        if (redirectTo) navigate(redirectTo);
      } catch (err) {
        toast.error(err.response?.data?.detail || tr("Falha no login Google", "Google login failed"));
      } finally {
        setBusy(false);
      }
    },
    onError: () => toast.error(tr("Login Google cancelado", "Google login cancelled")),
  });

  return (
    <div className="grid grid-cols-1 gap-2" data-testid="social-auth-buttons">
      <button
        type="button"
        disabled={!googleEnabled || busy}
        onClick={() => googleLogin()}
        data-testid="social-google"
        className="w-full flex items-center justify-center gap-2 border-2 border-[#0B1D3A]/10 rounded-xl py-2.5 font-semibold text-[#0B1D3A] hover:border-[#0B1D3A]/25 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
      >
        <GoogleGlyph />
        {busy ? tr("A entrar...", "Signing in...") : `${tr("Continuar com", "Continue with")} Google`}
      </button>

      {PLACEHOLDERS.map((p) => (
        <button
          key={p.key}
          type="button"
          disabled
          data-testid={`social-${p.key}`}
          title={tr("Disponível em breve", "Coming soon")}
          className="w-full flex items-center justify-center gap-2 border-2 border-[#0B1D3A]/10 rounded-xl py-2.5 font-semibold text-[#0B1D3A] opacity-50 cursor-not-allowed"
        >
          {tr("Continuar com", "Continue with")} {p.label}
          <span className="text-[10px] uppercase tracking-wide text-[#0B1D3A]/40">({tr("brevemente", "soon")})</span>
        </button>
      ))}
    </div>
  );
}
