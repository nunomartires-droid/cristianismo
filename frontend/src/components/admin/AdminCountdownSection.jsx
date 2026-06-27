import React from "react";
import Countdown from "../Countdown";
import ColorField from "../ColorField";

export default function AdminCountdownSection({ form, set, previewLang, setPreviewLang }) {
  return (
    <>
      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Contagem Decrescente</h2>
      <div className="rounded-2xl p-5 border border-[#0B1D3A]/5 mb-3"
           style={{ background: "linear-gradient(180deg, #FFE0B5 0%, #FF9AA2 100%)" }} data-testid="countdown-live-preview">
        <div className="flex items-center justify-between mb-3">
          <p className="text-sm font-semibold text-[#0B1D3A]/80">Pré-visualização ao vivo</p>
          <div className="flex gap-1 bg-white/70 rounded-full p-1">
            {["pt", "en"].map((l) => (
              <button key={l} type="button" onClick={() => setPreviewLang(l)}
                className={`px-3 py-1 rounded-full text-xs font-bold uppercase transition-colors ${previewLang === l ? "bg-[#0B1D3A] text-white" : "text-[#0B1D3A]/60"}`}
                data-testid={`preview-lang-${l}`}>{l}</button>
            ))}
          </div>
        </div>
        <div className="flex justify-center py-2">
          <Countdown previewSettings={form} previewLang={previewLang} forceShow />
        </div>
        <p className="text-[11px] text-[#0B1D3A]/50 mt-2 text-center">Atualiza em tempo real conforme editas em baixo. Os avisos só aparecem quando faltarem os dias definidos.</p>
      </div>
      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={!!form.countdown_enabled} onChange={(e) => set("countdown_enabled", e.target.checked)} data-testid="countdown-enabled-checkbox" />
          Ativar contagem decrescente
        </label>
        <label className="block text-sm">Data/Hora alvo
          <input type="datetime-local" value={form.countdown_target_iso ? form.countdown_target_iso.slice(0,16) : ""}
            onChange={(e) => set("countdown_target_iso", e.target.value ? new Date(e.target.value).toISOString() : "")}
            className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-target-input"/>
        </label>
        <div className="grid grid-cols-2 gap-3">
          <label className="block text-sm">Posição
            <select value={form.countdown_position || "below_tagline"} onChange={(e) => set("countdown_position", e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-position-select">
              <option value="below_badge">Centrado abaixo da badge "Edição"</option>
              <option value="center">Centrado horizontalmente no ecrã</option>
              <option value="below_logo">Abaixo do logo</option>
              <option value="below_tagline">Abaixo do subtítulo</option>
              <option value="below_buttons">Abaixo dos botões</option>
              <option value="below_lang">Abaixo dos botões Início/EN (canto sup. dir.)</option>
              <option value="header_below_buttons">Abaixo dos botões Início/EN (dentro do cabeçalho)</option>
              <option value="right_of_logo">À direita do logo (dentro do cabeçalho)</option>
              <option value="below_logo_corner">Canto sup. esquerdo (abaixo do logo)</option>
              <option value="above_alunos">Acima da coluna "Alunos" (esquerda)</option>
              <option value="above_docentes">Acima da coluna "Docentes" (direita)</option>
              <option value="above_laptop">Acima do portátil (canto inf. direito)</option>
              <option value="above_loja">Acima da "Loja online" (cartão promo)</option>
              <option value="above_bottom_box">Acima da caixa inferior</option>
              <optgroup label="Bloco principal (Definições principal)">
                <option value="mh_below_title">Hero — abaixo do título</option>
                <option value="mh_below_buttons">Hero — abaixo dos botões</option>
                <option value="mh_below_band">Abaixo da faixa de botões</option>
                <option value="mh_above_about">Acima da secção "Sobre o concurso"</option>
                <option value="mh_below_about">Abaixo da secção "Sobre o concurso"</option>
                <option value="mh_below_strip">Abaixo da faixa de informação (verde)</option>
              </optgroup>
            </select>
          </label>
          <label className="block text-sm">Tamanho
            <select value={form.countdown_size || "md"} onChange={(e) => set("countdown_size", e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-size-select">
              <option value="xxxs">Minúsculo</option><option value="xxs">Muito Pequeno</option><option value="xs">Extra Pequeno</option><option value="sm">Pequeno</option><option value="md">Médio</option>
              <option value="lg">Grande</option><option value="xl">Extra Grande</option>
            </select>
          </label>
          <label className="block text-sm">Tipo de letra
            <select value={form.countdown_font || "fredoka"} onChange={(e) => set("countdown_font", e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-font-select">
              <option value="fredoka">Fredoka (arredondada)</option>
              <option value="outfit">Outfit (moderna)</option>
              <option value="nunito">Nunito (suave)</option>
              <option value="manrope">Manrope (clean)</option>
            </select>
          </label>
          <label className="block text-sm">Cor da etiqueta
            <ColorField value={form.countdown_label_color || "#FF6B6B"} onChange={(e) => set("countdown_label_color", e.target.value)}
              className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15"/>
          </label>
          <label className="block text-sm">Cor dos números
            <ColorField value={form.countdown_number_color || "#FFD93D"} onChange={(e) => set("countdown_number_color", e.target.value)}
              className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15"/>
          </label>
          <label className="block text-sm">Fundo dos cartões
            <ColorField value={form.countdown_number_bg || "#0B1D3A"} onChange={(e) => set("countdown_number_bg", e.target.value)}
              className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15"/>
          </label>
        </div>
        <div className="rounded-xl border border-[#0B1D3A]/10 p-3">
          <p className="text-sm font-semibold mb-2">Indicadores a mostrar</p>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {[["countdown_show_days","Dias"],["countdown_show_hours","Horas"],["countdown_show_minutes","Minutos"],["countdown_show_seconds","Segundos"]].map(([field, lbl]) => (
              <label key={field} className="flex items-center gap-2 text-sm cursor-pointer rounded-lg border border-[#0B1D3A]/10 px-3 py-2">
                <input type="checkbox" checked={form[field] !== false} onChange={(e) => set(field, e.target.checked)} className="h-4 w-4 accent-[#005F73]" data-testid={`toggle-${field}`} />
                {lbl}
              </label>
            ))}
          </div>
        </div>
        <label className="flex items-center gap-2 text-sm cursor-pointer rounded-lg border border-[#0B1D3A]/10 px-3 py-2" data-testid="countdown-label-enabled-wrap">
          <input type="checkbox" checked={form.countdown_label_enabled !== false}
            onChange={(e) => set("countdown_label_enabled", e.target.checked)}
            className="h-4 w-4 accent-[#005F73]" data-testid="countdown-label-enabled" />
          Mostrar etiqueta (★ título ★) por cima do contador
        </label>
        <label className="block text-sm">Etiqueta (PT)
          <input value={form.countdown_label_pt || ""} onChange={(e) => set("countdown_label_pt", e.target.value)}
            disabled={form.countdown_label_enabled === false}
            className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 disabled:opacity-50"/>
        </label>
        <label className="block text-sm">Label (EN)
          <input value={form.countdown_label_en || ""} onChange={(e) => set("countdown_label_en", e.target.value)}
            disabled={form.countdown_label_enabled === false}
            className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 disabled:opacity-50"/>
        </label>
        <div className="rounded-xl border border-[#0B1D3A]/10 p-3">
          <p className="text-sm font-semibold mb-2">Número grande (ex: "12") — tipo de letra e tamanho</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-sm">Tipo de letra
              <select value={form.countdown_number_font || ""} onChange={(e) => set("countdown_number_font", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-number-font">
                <option value="">(herdar global)</option>
                <option value="fredoka">Fredoka (arredondada)</option>
                <option value="outfit">Outfit (moderna)</option>
                <option value="nunito">Nunito (suave)</option>
                <option value="manrope">Manrope (clean)</option>
              </select>
            </label>
            <label className="block text-sm">Tamanho (px) — 0 = automático
              <input type="number" min="0" value={form.countdown_number_size_px ?? 0}
                onChange={(e) => set("countdown_number_size_px", e.target.value === "" ? 0 : parseInt(e.target.value, 10))}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-number-size"/>
            </label>
          </div>
        </div>
        <div className="rounded-xl border border-[#0B1D3A]/10 p-3">
          <p className="text-sm font-semibold mb-2">Texto "Dias" (mostrado por baixo do número)</p>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <label className="block text-sm">Texto (PT)
              <input value={form.countdown_days_label_pt ?? ""} onChange={(e) => set("countdown_days_label_pt", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-days-label-pt"/>
            </label>
            <label className="block text-sm">Text (EN)
              <input value={form.countdown_days_label_en ?? ""} onChange={(e) => set("countdown_days_label_en", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-days-label-en"/>
            </label>
            <label className="block text-sm">Cor do texto
              <ColorField value={form.countdown_days_label_color || "#FF6B6B"} onChange={(e) => set("countdown_days_label_color", e.target.value)}
                className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-days-label-color"/>
            </label>
            <label className="block text-sm">Tipo de letra
              <select value={form.countdown_days_label_font || ""} onChange={(e) => set("countdown_days_label_font", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-days-label-font">
                <option value="">(herdar global)</option>
                <option value="fredoka">Fredoka (arredondada)</option>
                <option value="outfit">Outfit (moderna)</option>
                <option value="nunito">Nunito (suave)</option>
                <option value="manrope">Manrope (clean)</option>
              </select>
            </label>
            <label className="block text-sm">Tamanho (px) — 0 = automático
              <input type="number" min="0" value={form.countdown_days_label_size_px ?? 0}
                onChange={(e) => set("countdown_days_label_size_px", e.target.value === "" ? 0 : parseInt(e.target.value, 10))}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-days-label-size"/>
            </label>
          </div>
        </div>
        <div className="rounded-xl border border-[#0B1D3A]/10 p-3">
          <p className="text-sm font-semibold mb-2">Mensagem no fim do prazo (quando a contagem chega a zero)</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-sm">Mensagem (PT)
              <input value={form.countdown_finished_msg_pt ?? ""} onChange={(e) => set("countdown_finished_msg_pt", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-finished-pt"/>
            </label>
            <label className="block text-sm">Message (EN)
              <input value={form.countdown_finished_msg_en ?? ""} onChange={(e) => set("countdown_finished_msg_en", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-finished-en"/>
            </label>
          </div>
        </div>
        <div className="rounded-xl border border-[#0B1D3A]/10 p-3 space-y-4">
          <p className="text-sm font-semibold">Avisos automáticos (banner junto à contagem)</p>
          <p className="text-xs text-[#0B1D3A]/50">Cada aviso aparece quando faltarem N dias (ou menos). Mostra-se sempre o aviso mais próximo do prazo.</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-sm">Tipo de letra das mensagens
              <select value={form.countdown_message_font || ""} onChange={(e) => set("countdown_message_font", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-message-font">
                <option value="">(herdar global)</option>
                <option value="fredoka">Fredoka (arredondada)</option>
                <option value="outfit">Outfit (moderna)</option>
                <option value="nunito">Nunito (suave)</option>
                <option value="manrope">Manrope (clean)</option>
              </select>
            </label>
            <label className="block text-sm">Tamanho das mensagens (px) — 0 = automático
              <input type="number" min="0" value={form.countdown_message_size_px ?? 0}
                onChange={(e) => set("countdown_message_size_px", e.target.value === "" ? 0 : parseInt(e.target.value, 10))}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-message-size"/>
            </label>
          </div>
          {[1, 2, 3].map((i) => (
            <div key={i} className="rounded-lg bg-[#0B1D3A]/[0.03] p-3 space-y-2">
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <label className="flex items-center gap-2 text-sm font-medium">
                  <input type="checkbox" checked={!!form[`countdown_reminder${i}_enabled`]}
                    onChange={(e) => set(`countdown_reminder${i}_enabled`, e.target.checked)}
                    className="h-4 w-4 accent-[#005F73]" data-testid={`reminder${i}-enabled`} />
                  Ativar aviso {i}
                </label>
                <label className="flex items-center gap-2 text-sm">
                  Dias antes
                  <input type="number" min="0" value={form[`countdown_reminder${i}_days`] ?? ""}
                    onChange={(e) => set(`countdown_reminder${i}_days`, e.target.value === "" ? null : parseInt(e.target.value, 10))}
                    className="w-20 px-2 py-1 rounded-lg border border-[#0B1D3A]/15" data-testid={`reminder${i}-days`} />
                </label>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <label className="block text-sm">Mensagem (PT)
                  <input value={form[`countdown_reminder${i}_pt`] ?? ""} onChange={(e) => set(`countdown_reminder${i}_pt`, e.target.value)}
                    className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid={`reminder${i}-pt`} />
                </label>
                <label className="block text-sm">Message (EN)
                  <input value={form[`countdown_reminder${i}_en`] ?? ""} onChange={(e) => set(`countdown_reminder${i}_en`, e.target.value)}
                    className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid={`reminder${i}-en`} />
                </label>
              </div>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
