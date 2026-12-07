import React, { useEffect, useState } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { Type, Save, Eye, Mail, Award, Send } from "lucide-react";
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
  const [loaded, setLoaded] = useState(false);
  const [preview, setPreview] = useState(null);
  const [pLang, setPLang] = useState("pt");

  useEffect(() => {
    api.get("/admin/texts").then((r) => {
      const e = (r.data || {}).app_name || {};
      setV({ pt: plain(e.pt), br: plain(e.br), en: plain(e.en) });
      setLoaded(true);
    }).catch(() => {});
  }, []);

  // Live preview (nothing saved): refresh shortly after the admin stops typing.
  useEffect(() => {
    if (!loaded) return undefined;
    const id = setTimeout(() => {
      api.post("/admin/brand/preview", v).then((r) => setPreview(r.data)).catch(() => {});
    }, 400);
    return () => clearTimeout(id);
  }, [v, loaded]);

  const pv = preview?.langs?.[pLang];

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

      <div data-testid="brand-preview" className="mt-6 rounded-xl bg-[#F6F4EE] border border-[#0B1D3A]/5 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <p className="flex items-center gap-2 text-sm font-semibold text-[#0B1D3A]">
            <Eye size={16} className="text-[#1B5E3A]" /> Pré-visualização <span className="font-normal text-[#0B1D3A]/50">(ainda não guardada)</span>
          </p>
          <div className="flex gap-1">
            {[["pt", "PT"], ["br", "BR"], ["en", "EN"]].map(([k, l]) => (
              <button key={k} type="button" data-testid={`brand-preview-lang-${k}`} onClick={() => setPLang(k)}
                className={`px-3 py-1 rounded-full text-xs font-semibold ${pLang === k ? "bg-[#1B5E3A] text-white" : "bg-white text-[#0B1D3A]/70 hover:bg-[#0B1D3A]/5"}`}>
                {l}
              </button>
            ))}
          </div>
        </div>
        {!pv ? (
          <p className="text-xs text-[#0B1D3A]/50">A preparar…</p>
        ) : (
          <div className="space-y-3 text-sm">
            <div className="flex items-start gap-2">
              <Send size={15} className="mt-0.5 text-[#C1121F] shrink-0" />
              <div><p className="text-xs text-[#0B1D3A]/50">Remetente dos emails</p>
                <p data-testid="brand-preview-sender" className="font-medium text-[#0B1D3A] break-all">{pv.sender}</p></div>
            </div>
            <div className="flex items-start gap-2">
              <Mail size={15} className="mt-0.5 text-[#C1121F] shrink-0" />
              <div className="min-w-0 flex-1"><p className="text-xs text-[#0B1D3A]/50">Assuntos dos emails (com dados de exemplo)</p>
                <ul data-testid="brand-preview-subjects" className="mt-1 space-y-1">
                  {pv.subjects.map((s) => (
                    <li key={s.key} className="rounded-lg bg-white px-3 py-1.5">
                      <span className="text-[11px] text-[#0B1D3A]/50 block">{s.label}</span>
                      <span className="text-[#0B1D3A]">{s.subject || "—"}</span>
                    </li>
                  ))}
                </ul></div>
            </div>
            <div className="flex items-start gap-2">
              <Award size={15} className="mt-0.5 text-[#C8A24B] shrink-0" />
              <div><p className="text-xs text-[#0B1D3A]/50">Título do diploma</p>
                <p data-testid="brand-preview-diploma" className="font-outfit font-bold text-lg text-[#0B1D3A]">{pv.diploma_title}</p>
                <p className="text-[11px] text-[#0B1D3A]/50">Usado na imagem de partilha do diploma. O nome que estiver desenhado na imagem de modelo dos diplomas (Admin → Diplomas) não muda.</p></div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
