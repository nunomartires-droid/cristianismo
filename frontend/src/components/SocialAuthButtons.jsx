import React from "react";
import { useApp } from "../contexts/AppContext";

// Social login buttons. Providers are wired progressively:
// Phase 1 = Google, Phase 2 = Facebook/Instagram, Phase 3 = Apple.
// While a provider has no credentials configured it renders disabled ("brevemente").
const PROVIDERS = [
  { key: "google", label: "Google", enabled: false },
  { key: "facebook", label: "Facebook", enabled: false },
  { key: "apple", label: "Apple", enabled: false },
];

export default function SocialAuthButtons() {
  const { lang } = useApp();
  const tr = (pt, en) => (lang === "pt" ? pt : en);

  return (
    <div className="grid grid-cols-1 gap-2" data-testid="social-auth-buttons">
      {PROVIDERS.map((p) => (
        <button
          key={p.key}
          type="button"
          disabled={!p.enabled}
          data-testid={`social-${p.key}`}
          title={p.enabled ? "" : tr("Disponível em breve", "Coming soon")}
          className="w-full flex items-center justify-center gap-2 border-2 border-[#0B1D3A]/10 rounded-xl py-2.5 font-semibold text-[#0B1D3A] hover:border-[#0B1D3A]/25 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {tr("Continuar com", "Continue with")} {p.label}
          {!p.enabled && (
            <span className="text-[10px] uppercase tracking-wide text-[#0B1D3A]/40">
              ({tr("brevemente", "soon")})
            </span>
          )}
        </button>
      ))}
    </div>
  );
}
