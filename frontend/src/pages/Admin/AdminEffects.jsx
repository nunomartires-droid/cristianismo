import React, { useEffect, useState } from "react";
import { useApp } from "../../contexts/AppContext";
import api from "../../lib/api";
import { toast } from "sonner";
import { Save, Snowflake, PartyPopper, Sparkles as SparkleIcon, Rocket } from "lucide-react";

export default function AdminEffects() {
  const { settings, refreshSettings } = useApp();
  const [form, setForm] = useState(settings);

  useEffect(() => {
    api.get("/admin/settings/base").then((r) => setForm(r.data)).catch(() => setForm(settings));
  }, [settings]);

  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));

  const save = async () => {
    try {
      await api.put("/admin/settings", form);
      toast.success("Efeitos guardados");
      await refreshSettings();
    } catch (e) { toast.error("Erro"); }
  };

  const Toggle = ({ label, field, icon: Icon, color, testId }) => (
    <div className="flex items-center justify-between rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
      <div className="flex items-center gap-3">
        <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl" style={{ background: color + "15", color }}>
          <Icon size={20}/>
        </span>
        <p className="font-outfit font-semibold text-[#0B1D3A]">{label}</p>
      </div>
      <button onClick={() => set(field, !form[field])} data-testid={testId}
        className={`w-14 h-8 rounded-full transition ${form[field] ? "bg-[#005F73]" : "bg-[#0B1D3A]/15"} relative`}>
        <span className={`absolute top-1 ${form[field] ? "left-7" : "left-1"} w-6 h-6 rounded-full bg-white transition-all`} />
      </button>
    </div>
  );

  return (
    <div data-testid="admin-effects-page">
      <button onClick={save} data-testid="effects-save-floating"
        className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50 inline-flex items-center gap-2 px-6 py-3 rounded-full bg-[#005F73] text-white font-bold shadow-2xl hover:bg-[#00485a] transition-colors">
        <Save size={18}/> Guardar Efeitos
      </button>
      <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A] mb-6">Efeitos</h1>

      <div className="space-y-4 max-w-2xl">
        <Toggle label="Neve a cair" field="snow_enabled" icon={Snowflake} color="#005F73" testId="toggle-snow-effect" />
        <Toggle label="Confetis (no final do quiz)" field="confetti_enabled" icon={PartyPopper} color="#FF6B6B" testId="toggle-confetti-effect" />
        <Toggle label="Fogo de artifício" field="fireworks_enabled" icon={Rocket} color="#FF8C42" testId="toggle-fireworks-effect" />
        <Toggle label="Estrelinhas de Natal" field="sparkles_enabled" icon={SparkleIcon} color="#FFD93D" testId="toggle-sparkles-effect" />
        <Toggle label="Nevão (neve intensa periódica)" field="blizzard_enabled" icon={Snowflake} color="#38BDF8" testId="toggle-blizzard-effect" />
        {form.blizzard_enabled && (
          <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <label className="block text-sm font-semibold">Repetir a cada (segundos)
                <input type="number" min="8" value={form.blizzard_interval ?? 30} onChange={(e) => set("blizzard_interval", parseInt(e.target.value) || 8)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="blizzard-interval" />
                <span className="text-xs text-[#0B1D3A]/50 font-normal">Intervalo entre cada nevão.</span>
              </label>
              <label className="block text-sm font-semibold">Duração do nevão (segundos)
                <input type="number" min="3" value={form.blizzard_duration ?? 8} onChange={(e) => set("blizzard_duration", parseInt(e.target.value) || 3)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="blizzard-duration" />
                <span className="text-xs text-[#0B1D3A]/50 font-normal">Tempo de neve intensa em cada ciclo.</span>
              </label>
              <label className="block text-sm font-semibold">Atraso inicial (segundos)
                <input type="number" min="0" value={form.blizzard_start_delay ?? 0} onChange={(e) => set("blizzard_start_delay", parseInt(e.target.value) || 0)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="blizzard-start-delay" />
                <span className="text-xs text-[#0B1D3A]/50 font-normal">Espera antes do primeiro nevão (ao abrir a página).</span>
              </label>
              <label className="block text-sm font-semibold">Intensidade (nº de flocos)
                <select value={form.blizzard_intensity || "medium"} onChange={(e) => set("blizzard_intensity", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="blizzard-intensity">
                  <option value="light">Leve</option>
                  <option value="medium">Médio</option>
                  <option value="strong">Forte</option>
                </select>
                <span className="text-xs text-[#0B1D3A]/50 font-normal">Densidade da neve durante o nevão.</span>
              </label>
              <label className="block text-sm font-semibold">Suavidade de entrada/saída (segundos)
                <input type="number" min="0.3" step="0.5" value={form.blizzard_fade ?? 3} onChange={(e) => set("blizzard_fade", parseFloat(e.target.value) || 0.3)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="blizzard-fade" />
                <span className="text-xs text-[#0B1D3A]/50 font-normal">Quanto maior, mais lentamente a neve surge e desaparece.</span>
              </label>
            </div>
            <div className="rounded-xl border border-[#0B1D3A]/10 p-4 space-y-3">
              <Toggle label="Intervalo aleatório (varia o tempo entre nevões)" field="blizzard_random" icon={Snowflake} color="#7C3AED" testId="toggle-blizzard-random" />
              {form.blizzard_random && (
                <label className="block text-sm font-semibold">Variação máxima (± segundos)
                  <input type="number" min="0" value={form.blizzard_random_max ?? 10} onChange={(e) => set("blizzard_random_max", parseInt(e.target.value) || 0)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="blizzard-random-max" />
                  <span className="text-xs text-[#0B1D3A]/50 font-normal">Ex.: 30s ± 10s → cada nevão surge entre 20s e 40s.</span>
                </label>
              )}
            </div>
            <Toggle label="Som suave de vento durante o nevão" field="blizzard_wind" icon={Snowflake} color="#0EA5E9" testId="toggle-blizzard-wind" />
          </div>
        )}
      </div>
    </div>
  );
}
