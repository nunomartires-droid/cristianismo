import React, { useEffect, useState } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { Type, Save } from "lucide-react";
import { useApp } from "../../contexts/AppContext";
import { BRAND_DEFAULTS } from "../../lib/brand";

const plain = (v) => {
  const d = document.createElement("div");
  d.innerHTML = String(v || "");
  return (d.textContent || "").trim();
};

export default function BrandNameCard() {
  const { refreshTexts } = useApp();
  const [v, setV] = useState({ pt: "", br: "", en: "" });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.get("/admin/texts").then((r) => {
      const e = (r.data || {}).app_name || {};
      setV({ pt: plain(e.pt), br: plain(e.br), en: plain(e.en) });
    }).catch(() => {});
  }, []);

  const save = async () => {
    if (!v.pt.trim() || !v.en.trim()) {
      toast.error("Preencha o nome em PT e EN.");
      return;
    }
    setSaving(true);
    try {
      await api.put("/admin/texts", { key: "app_name", pt: v.pt.trim(), en: v.en.trim(), br: v.br.trim() });
      await refreshTexts();
      toast.success("Nome do site guardado");
    } catch {
      toast.error("Não foi possível guardar");
    } finally {
      setSaving(false);
    }
  };

  const field = (k, label, ph) => (
    <label className="block text-xs font-semibold text-[#0B1D3A]/70">
      {label}
      <input
        data-testid={`brand-name-${k}`}
        value={v[k]}
        onChange={(e) => setV((s) => ({ ...s, [k]: e.target.value }))}
        placeholder={ph}
        maxLength={60}
        className="mt-1 w-full rounded-xl border border-[#0B1D3A]/15 px-3 py-2 text-sm font-normal text-[#0B1D3A] focus:outline-none focus:border-[#1B5E3A]"
      />
    </label>
  );

  return (
    <div data-testid="brand-name-card" className="rounded-2xl bg-white p-6 border border-[#0B1D3A]/5 mt-6">
      <div className="flex items-center gap-2 mb-1">
        <Type className="text-[#1B5E3A]" size={20} />
        <h2 className="font-outfit font-bold text-lg text-[#0B1D3A]">Nome do site</h2>
      </div>
      <p className="text-sm text-[#0B1D3A]/60 mb-4">
        Aparece no cabeçalho, no Back Office, nos assuntos e textos dos emails, nos diplomas e nas descrições de pagamento.
        Onde estiver escrito {BRAND_DEFAULTS.pt} (ou {BRAND_DEFAULTS.en} em inglês), passa a aparecer este nome.
      </p>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {field("pt", "Português (PT)", BRAND_DEFAULTS.pt)}
        {field("br", "Português (BR) — opcional", "igual ao PT")}
        {field("en", "Inglês (EN)", BRAND_DEFAULTS.en)}
      </div>
      <button
        data-testid="brand-name-save"
        onClick={save}
        disabled={saving}
        className="mt-4 inline-flex items-center gap-2 rounded-full bg-[#1B5E3A] text-white px-5 py-2 text-sm font-semibold hover:bg-[#164d30] disabled:opacity-60"
      >
        <Save size={16} /> {saving ? "A guardar…" : "Guardar"}
      </button>
    </div>
  );
}
