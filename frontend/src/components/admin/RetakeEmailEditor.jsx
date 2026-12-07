import React, { useState } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { Mail, ChevronDown, Save, RotateCcw } from "lucide-react";

const KEY = "second_life_retake";
const FIELDS = [
  ["pt", "Versão PT (PT-PT e PT-BR)"],
  ["en", "Versão EN"],
];

export default function RetakeEmailEditor() {
  const [open, setOpen] = useState(false);
  const [tpl, setTpl] = useState(null);
  const [saving, setSaving] = useState(false);

  const load = async () => {
    const { data } = await api.get("/admin/email-templates");
    setTpl((data || []).find((t) => t.key === KEY) || null);
  };
  const toggle = () => { if (!open && !tpl) load(); setOpen(!open); };
  const set = (k, v) => setTpl((t) => ({ ...t, [k]: v }));

  const save = async () => {
    setSaving(true);
    try {
      await api.put("/admin/email-templates", { key: KEY, cc: (tpl.cc || "").trim(), pt_subject: tpl.pt_subject, pt_body: tpl.pt_body, en_subject: tpl.en_subject, en_body: tpl.en_body, br_subject: "", br_body: "" });
      toast.success("Texto do email guardado");
    } catch (e) { toast.error(e?.response?.data?.detail || "Erro ao guardar"); }
    finally { setSaving(false); }
  };
  const reset = async () => {
    if (!window.confirm("Repor o texto original do email?")) return;
    await api.post(`/admin/email-templates/${KEY}/reset`);
    await load();
    toast.success("Texto original reposto");
  };

  return (
    <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 mb-6" data-testid="retake-email-editor">
      <button onClick={toggle} className="w-full flex items-center gap-2 px-5 py-3 text-sm font-bold text-[#0B1D3A]" data-testid="retake-email-toggle">
        <Mail size={16} className="text-[#7C3AED]" /> Email de Segunda Vida (enviado ao professor)
        <ChevronDown size={16} className={`ml-auto transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      {open && tpl && (
        <div className="px-5 pb-5 space-y-4">
          <p className="text-xs text-[#0B1D3A]/55">Use <code className="bg-[#7C3AED]/10 px-1 rounded">{"{students_list}"}</code> onde deve aparecer a lista de alunos e credenciais. Também disponível: {"{quiz_name}"}, {"{site_url}"}.</p>
          <div className="space-y-1">
            <p className="text-sm font-semibold text-[#0B1D3A]">Email em CC (cópia)</p>
            <input type="email" value={tpl.cc || ""} onChange={(e) => set("cc", e.target.value)} placeholder="ex: geral@escola.pt (vazio = sem CC)" className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid="retake-email-cc" />
          </div>
          {FIELDS.map(([lg, label]) => (
            <div key={lg} className="space-y-2">
              <p className="text-sm font-semibold text-[#0B1D3A]">{label}</p>
              <input value={tpl[`${lg}_subject`] || ""} onChange={(e) => set(`${lg}_subject`, e.target.value)} placeholder="Assunto" className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid={`retake-email-${lg}-subject`} />
              <textarea value={tpl[`${lg}_body`] || ""} onChange={(e) => set(`${lg}_body`, e.target.value)} rows={9} className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm font-mono" data-testid={`retake-email-${lg}-body`} />
            </div>
          ))}
          <div className="flex gap-2 justify-end">
            <button onClick={reset} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0B1D3A]/5 text-sm font-semibold" data-testid="retake-email-reset"><RotateCcw size={14} /> Repor original</button>
            <button onClick={save} disabled={saving} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#0B1D3A] text-white text-sm font-semibold disabled:opacity-50" data-testid="retake-email-save"><Save size={14} /> Guardar</button>
          </div>
        </div>
      )}
    </div>
  );
}
