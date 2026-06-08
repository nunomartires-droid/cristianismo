import React, { useEffect, useState, useRef } from "react";
import api from "../../lib/api";
import { useApp } from "../../contexts/AppContext";
import { toast } from "sonner";
import { Save, Snowflake, PartyPopper, Lightbulb, Upload, Image as ImageIcon } from "lucide-react";

export default function AdminSettings() {
  const { settings, refreshSettings } = useApp();
  const [form, setForm] = useState(settings);
  const ptRef = useRef(null);
  const enRef = useRef(null);

  useEffect(() => { setForm(settings); }, [settings]);

  const upload = async (file, field) => {
    try {
      const fd = new FormData();
      fd.append("file", file);
      const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
      setForm((f) => ({ ...f, [field]: data.path }));
      toast.success("Imagem carregada");
    } catch (e) {
      toast.error("Upload falhou");
    }
  };

  const save = async () => {
    try {
      await api.put("/admin/settings", form);
      toast.success("Definições guardadas");
      await refreshSettings();
    } catch (e) {
      toast.error("Erro");
    }
  };

  const Toggle = ({ label, value, onChange, icon: Icon, color, testId }) => (
    <div className="flex items-center justify-between rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
      <div className="flex items-center gap-3">
        <span className={`inline-flex h-10 w-10 items-center justify-center rounded-xl`} style={{ background: color + "15", color }}>
          <Icon size={20}/>
        </span>
        <div>
          <p className="font-outfit font-semibold text-[#0B1D3A]">{label}</p>
        </div>
      </div>
      <button
        onClick={() => onChange(!value)}
        data-testid={testId}
        className={`w-14 h-8 rounded-full transition ${value ? "bg-[#005F73]" : "bg-[#0B1D3A]/15"} relative`}
        aria-pressed={value}
      >
        <span className={`absolute top-1 ${value ? "left-7" : "left-1"} w-6 h-6 rounded-full bg-white transition-all`} />
      </button>
    </div>
  );

  const backendUrl = process.env.REACT_APP_BACKEND_URL;

  const BgUploader = ({ label, field, ref_ }) => (
    <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
      <p className="font-outfit font-semibold text-[#0B1D3A] mb-3 flex items-center gap-2"><ImageIcon size={18}/> {label}</p>
      <div className="flex items-center gap-3">
        <input
          type="file"
          accept="image/*"
          ref={ref_}
          onChange={(e) => e.target.files?.[0] && upload(e.target.files[0], field)}
          className="text-sm"
        />
        {form[field] && (
          <>
            <img src={`${backendUrl}/api/files/${form[field]}`} alt="" className="h-16 w-24 object-cover rounded-lg border" />
            <button onClick={() => setForm({ ...form, [field]: "" })} className="text-xs px-2 py-1 rounded-md bg-red-50 text-red-600">Remover</button>
          </>
        )}
      </div>
      <p className="text-xs text-[#0B1D3A]/50 mt-2">Será aplicado como fundo da página principal {field.includes("_en") ? "(versão EN)" : "(versão PT)"}. Vazio = usa o fundo natalício animado por defeito.</p>
    </div>
  );

  return (
    <div data-testid="admin-settings-page">
      <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A] mb-6">Definições</h1>

      <div className="space-y-4 max-w-2xl">
        <Toggle label="Neve a cair" value={!!form.snow_enabled} onChange={(v) => setForm({ ...form, snow_enabled: v })} icon={Snowflake} color="#005F73" testId="toggle-snow-effect" />
        <Toggle label="Confetis (no final do quiz)" value={!!form.confetti_enabled} onChange={(v) => setForm({ ...form, confetti_enabled: v })} icon={PartyPopper} color="#FF6B6B" testId="toggle-confetti-effect" />
        <Toggle label="Luzes natalícias" value={!!form.lights_enabled} onChange={(v) => setForm({ ...form, lights_enabled: v })} icon={Lightbulb} color="#FFD93D" testId="toggle-lights-effect" />

        <BgUploader label="Fundo da Home (PT)" field="background_image_path" ref_={ptRef} />
        <BgUploader label="Home background (EN)" field="background_image_path_en" ref_={enRef} />
        <BgUploader label="Logo NATALMÁTICO (PT) — opcional" field="logo_image_path_pt" ref_={null} />
        <BgUploader label="X-MATHS Logo (EN) — optional" field="logo_image_path_en" ref_={null} />

        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
          <p className="font-outfit font-semibold text-[#0B1D3A] mb-3">Contagem decrescente na Home</p>
          <label className="flex items-center gap-2 text-sm mb-3">
            <input
              type="checkbox"
              checked={!!form.countdown_enabled}
              onChange={(e) => setForm({ ...form, countdown_enabled: e.target.checked })}
              data-testid="countdown-enabled-checkbox"
            />
            Ativar contagem decrescente
          </label>
          <label className="block text-sm mb-3">Data/Hora alvo (formato local)
            <input
              type="datetime-local"
              value={form.countdown_target_iso ? form.countdown_target_iso.slice(0,16) : ""}
              onChange={(e) => setForm({ ...form, countdown_target_iso: e.target.value ? new Date(e.target.value).toISOString() : "" })}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"
              data-testid="countdown-target-input"
            />
          </label>
          <label className="block text-sm mb-2">Etiqueta (PT)
            <input
              value={form.countdown_label_pt || ""}
              onChange={(e) => setForm({ ...form, countdown_label_pt: e.target.value })}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"
            />
          </label>
          <label className="block text-sm">Label (EN)
            <input
              value={form.countdown_label_en || ""}
              onChange={(e) => setForm({ ...form, countdown_label_en: e.target.value })}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"
            />
          </label>
        </div>

        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
          <p className="font-outfit font-semibold text-[#0B1D3A] mb-3">Ranking público</p>
          <label className="block text-sm">Top N (máx visível)
            <input type="number" min="1" max="100" value={form.ranking_top_n || 10} onChange={(e) => setForm({ ...form, ranking_top_n: parseInt(e.target.value) || 10 })} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="ranking-top-input" />
          </label>
          <label className="mt-3 flex items-center gap-2 text-sm">
            <input type="checkbox" checked={!!form.show_school_in_ranking} onChange={(e) => setForm({ ...form, show_school_in_ranking: e.target.checked })} data-testid="show-school-checkbox" />
            Mostrar escola no ranking público
          </label>
        </div>

        <button onClick={save} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#0B1D3A] text-white font-bold" data-testid="settings-save-btn">
          <Save size={16}/> Guardar
        </button>
      </div>
    </div>
  );
}
