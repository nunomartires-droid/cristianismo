import React from "react";
import { Image as ImageIcon, Eye } from "lucide-react";
import ColorField from "../ColorField";
import { ColorSelect } from "../ClayCard";
import HeaderLogoRing, { ringConfigFromSettings } from "../HeaderLogoRing";

// Secções movidas de "Definições X" para "Definições principal":
// Logo e Texto, Rodapé & Newsletter, Termos e Política, Contactos no cabeçalho, Rodapé (faixa).
export default function AdminMainExtraSection({ form, set, uploadField, backendUrl, editLang = "pt" }) {
  if (!form) return null;
  const LT = ({ base, label, ml, rows = 2, testid, mono, def = "" }) => {
    const k = `${base}_${editLang}`;
    const val = form[k] !== undefined && form[k] !== null ? form[k] : def;
    return (
      <label className="block text-sm">{label} ({editLang.toUpperCase()})
        {ml
          ? <textarea value={val} onChange={(e) => set(k, e.target.value)} rows={rows} className={`w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15${mono ? " font-mono text-xs" : ""}`} data-testid={testid} />
          : <input value={val} onChange={(e) => set(k, e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid={testid} />}
      </label>
    );
  };
  const SimpleToggle = ({ label, field, color = "#0B1D3A" }) => (
    <div className="flex items-center justify-between rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
      <div className="flex items-center gap-3">
        <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl" style={{ background: color + "15", color }}><Eye size={20} /></span>
        <p className="font-outfit font-semibold text-[#0B1D3A]">{label}</p>
      </div>
      <button onClick={() => set(field, !form[field])} data-testid={`toggle-${field}`}
        className={`w-14 h-8 rounded-full transition ${form[field] ? "bg-[#005F73]" : "bg-[#0B1D3A]/15"} relative`}>
        <span className={`absolute top-1 ${form[field] ? "left-7" : "left-1"} w-6 h-6 rounded-full bg-white transition-all`} />
      </button>
    </div>
  );
  const LogoUploader = ({ label, field }) => (
    <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
      <p className="font-outfit font-semibold text-[#0B1D3A] mb-3 flex items-center gap-2"><ImageIcon size={18} /> {label}</p>
      <div className="flex items-center gap-3">
        <input type="file" accept="image/*" data-testid={`logo-uploader-${field}`}
          onChange={(e) => e.target.files?.[0] && uploadField(e.target.files[0], field)} className="text-sm" />
        {form[field] && (
          <>
            <img src={`${backendUrl}/api/files/${form[field]}`} alt="" className="h-16 w-24 object-cover rounded-lg border" />
            <button onClick={() => set(field, "")} className="text-xs px-2 py-1 rounded-md bg-red-50 text-red-600">Remover</button>
          </>
        )}
      </div>
    </div>
  );

  return (
    <div className="space-y-4 mt-2" data-testid="main-extra-sections">
      {/* ===== Logo e Texto ===== */}
      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Logo e Texto</h2>
      {SimpleToggle({ label: "Mostrar imagem do logotipo", field: "show_logo_image" })}

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 grid grid-cols-1 md:grid-cols-2 gap-4">
        {LT({ base: "header_brand_title", label: "Texto do logo", testid: "logo-text-pt" })}
        <label className="block text-sm md:col-span-2">Link do logo (URL ou âncora)
          <input value={form.header_logo_link || ""} onChange={(e) => set("header_logo_link", e.target.value)} placeholder="/ (predefinido = topo da página)" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="logo-link-input" />
          <span className="block text-xs text-[#0B1D3A]/50 mt-1">Para onde o logo aponta quando clicado. Vazio = início (/). Ex.: /, https://eudactica.com, #hero.</span>
        </label>

        {LT({ base: "header_brand_subtitle", label: "Subtítulo junto ao logo", testid: "logo-subtitle-pt" })}
        <label className="block text-sm">Link do subtítulo (opcional)
          <input value={form.header_brand_subtitle_link || ""} onChange={(e) => set("header_brand_subtitle_link", e.target.value)} placeholder="https://… ou /caminho (vazio = sem link)" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="logo-subtitle-link" />
          <span className="block text-xs text-[#0B1D3A]/50 mt-1">URL externo abre em novo separador; âncora/path interno navega na app.</span>
        </label>

        {LT({ base: "header_extra_text", label: "Texto extra junto ao logo", testid: "logo-extra-pt" })}
        <label className="block text-sm">Link do texto extra (opcional)
          <input value={form.header_extra_text_link || ""} onChange={(e) => set("header_extra_text_link", e.target.value)} placeholder="https://… ou /caminho (vazio = sem link)" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="logo-extra-link" />
          <span className="block text-xs text-[#0B1D3A]/50 mt-1">URL externo abre em novo separador; âncora/path interno navega na app.</span>
        </label>
      </div>

      {LogoUploader({ label: "Logo do cabeçalho (PT) — circular topo esquerdo", field: "header_logo_path_pt" })}
      {LogoUploader({ label: "Header logo (EN) — circular top-left", field: "header_logo_path_en" })}

      {/* ===== Anel em redor do logo ===== */}
      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4" data-testid="logo-ring-panel">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <p className="font-outfit font-bold text-[#0B1D3A] flex items-center gap-2">💍 Anel em redor do logo</p>
          <label className="flex items-center gap-2 text-sm font-semibold">
            <input type="checkbox" checked={form.header_logo_ring_enabled !== false} onChange={(e) => set("header_logo_ring_enabled", e.target.checked)} data-testid="ring-enabled-check" /> Ativar
          </label>
        </div>

        <div className={`grid grid-cols-1 md:grid-cols-4 gap-4 ${form.header_logo_ring_enabled === false ? "opacity-40 pointer-events-none" : ""}`}>
          <label className="block text-sm">Estilo
            <select value={form.header_logo_ring_variant || "rainbow"} onChange={(e) => set("header_logo_ring_variant", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="ring-variant-select">
              <option value="solid">Sólido</option>
              <option value="gradient">Gradiente</option>
              <option value="rainbow">Arco-íris</option>
              <option value="dotted">Pontilhado</option>
              <option value="pulse">Pulsante</option>
              <option value="snow">Neve a orbitar</option>
              <option value="none">Sem anel</option>
            </select>
          </label>
          <label className="block text-sm">Espessura ({form.header_logo_ring_thickness ?? 3}px)
            <input type="range" min="1" max="12" value={form.header_logo_ring_thickness ?? 3} onChange={(e) => set("header_logo_ring_thickness", parseInt(e.target.value))} className="w-full mt-2 accent-[#005F73]" data-testid="ring-thickness-slider" />
          </label>
          <label className="block text-sm">Distância ({form.header_logo_ring_gap ?? 2}px)
            <input type="range" min="0" max="12" value={form.header_logo_ring_gap ?? 2} onChange={(e) => set("header_logo_ring_gap", parseInt(e.target.value))} className="w-full mt-2 accent-[#005F73]" data-testid="ring-gap-slider" />
          </label>
          <label className="block text-sm">Animação
            <select value={form.header_logo_ring_animation || "glow"} onChange={(e) => set("header_logo_ring_animation", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="ring-animation-select">
              <option value="none">Nenhuma</option>
              <option value="glow">Brilho (glow)</option>
              <option value="pulse">Pulsar</option>
              <option value="spin">Rodar</option>
            </select>
          </label>
        </div>

        <div className={`grid grid-cols-1 md:grid-cols-3 gap-4 ${form.header_logo_ring_enabled === false ? "opacity-40 pointer-events-none" : ""}`}>
          <label className="block text-sm">Velocidade ({form.header_logo_ring_speed ?? 6}s)
            <input type="range" min="1" max="20" value={form.header_logo_ring_speed ?? 6} onChange={(e) => set("header_logo_ring_speed", parseInt(e.target.value))} className="w-full mt-2 accent-[#005F73]" data-testid="ring-speed-slider" />
          </label>
          <label className="block text-sm">Direção
            <select value={form.header_logo_ring_direction || "normal"} onChange={(e) => set("header_logo_ring_direction", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="ring-direction-select">
              <option value="normal">Normal (↻)</option>
              <option value="reverse">Inversa (↺)</option>
            </select>
          </label>
          <label className="block text-sm">Intensidade ({form.header_logo_ring_intensity ?? 25}%)
            <input type="range" min="0" max="100" value={form.header_logo_ring_intensity ?? 25} onChange={(e) => set("header_logo_ring_intensity", parseInt(e.target.value))} className="w-full mt-2 accent-[#005F73]" data-testid="ring-intensity-slider" />
          </label>
        </div>

        <div className={`grid grid-cols-1 md:grid-cols-3 gap-4 ${form.header_logo_ring_enabled === false ? "opacity-40 pointer-events-none" : ""}`}>
          <label className="block text-sm">Cor principal
            <ColorField value={form.header_logo_ring_color || "#000000"} onChange={(e) => set("header_logo_ring_color", e.target.value)} className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="ring-color-main" />
          </label>
          <label className="block text-sm">Cor secundária (gradiente)
            <ColorField value={form.header_logo_ring_color2 || "#FFD93D"} onChange={(e) => set("header_logo_ring_color2", e.target.value)} className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="ring-color-2" />
          </label>
          <label className="block text-sm">Cor do brilho (glow)
            <ColorField value={form.header_logo_ring_glow_color || "#ff00c8"} onChange={(e) => set("header_logo_ring_glow_color", e.target.value)} className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="ring-color-glow" />
          </label>
        </div>

        <label className="block text-sm">Tamanho do logo ({form.header_logo_size ?? 56}px)
          <input type="range" min="40" max="96" value={form.header_logo_size ?? 56} onChange={(e) => set("header_logo_size", parseInt(e.target.value))} className="w-full mt-2 accent-[#005F73]" data-testid="logo-size-slider" />
        </label>

        <div>
          <p className="text-xs font-bold uppercase tracking-wide text-[#0B1D3A]/50 mb-2">Pré-visualização</p>
          <div className="rounded-xl border border-[#0B1D3A]/10 bg-[#FDFBF7] p-6 flex items-center justify-center" data-testid="ring-preview">
            {form.header_logo_path_pt ? (
              <HeaderLogoRing src={`${backendUrl}/api/files/${form.header_logo_path_pt}`} {...ringConfigFromSettings(form)} />
            ) : (
              <span className="text-xs text-[#0B1D3A]/40">Carregue um logo (PT) para ver a pré-visualização</span>
            )}
          </div>
        </div>
      </div>

      {/* ===== Seletor de idioma (cabeçalho) ===== */}
      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Seletor de idioma (cabeçalho)</h2>
      <p className="text-xs text-[#0B1D3A]/50 -mt-2">Ativa/oculta cada idioma, edita o texto de cada botão e mostra/oculta as bandeiras.</p>
      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4">
        <div className="grid grid-cols-1 gap-3">
          <label className="flex items-center gap-2 text-sm font-semibold"><input type="checkbox" checked={form.header_lang_show_labels !== false} onChange={(e) => set("header_lang_show_labels", e.target.checked)} data-testid="header-lang-show-labels" /> Mostrar texto dos botões</label>
        </div>
        {[
          ["pt", "Português (Europa)", "PT"],
          ["br", "Português (Brasil)", "PT"],
          ["en", "English", "EN"],
        ].map(([code, name, defLabel]) => (
          <div key={code} className="flex items-center gap-3 rounded-xl border border-[#0B1D3A]/10 p-3 flex-wrap">
            <button type="button" onClick={() => set(`header_lang_${code}_enabled`, form[`header_lang_${code}_enabled`] === false)} data-testid={`header-lang-${code}-toggle`}
              className={`w-12 h-7 rounded-full transition shrink-0 ${form[`header_lang_${code}_enabled`] !== false ? "bg-[#005F73]" : "bg-[#0B1D3A]/15"} relative`}>
              <span className={`absolute top-1 ${form[`header_lang_${code}_enabled`] !== false ? "left-6" : "left-1"} w-5 h-5 rounded-full bg-white transition-all`} />
            </button>
            <div className="flex-1 min-w-[160px]">
              <p className="text-sm font-semibold text-[#0B1D3A]">{name}</p>
              <input value={form[`header_lang_${code}_label`] ?? defLabel} onChange={(e) => set(`header_lang_${code}_label`, e.target.value)} placeholder={defLabel}
                className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid={`header-lang-${code}-label`} />
            </div>
            <label className="flex items-center gap-2 text-sm font-semibold shrink-0"><input type="checkbox" checked={form[`header_lang_${code}_flag`] !== false} onChange={(e) => set(`header_lang_${code}_flag`, e.target.checked)} data-testid={`header-lang-${code}-flag`} /> Bandeira</label>
          </div>
        ))}
      </div>

      {/* ===== Rodapé & Newsletter ===== */}
      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Rodapé & Newsletter</h2>
      <p className="text-xs text-[#0B1D3A]/50 -mt-2">Contactos, redes sociais, newsletter, botão de subscrição e links legais do rodapé.</p>
      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <p className="text-sm font-semibold text-[#0B1D3A]/80">Contactos e redes sociais</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <label className="block text-sm">Email<input value={form.footer_email || ""} onChange={(e) => set("footer_email", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-email-input" /></label>
          <label className="block text-sm">Telefone<input value={form.footer_phone || ""} onChange={(e) => set("footer_phone", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-phone-input" /></label>
          <label className="block text-sm">WhatsApp (só dígitos)<input value={form.footer_whatsapp || ""} onChange={(e) => set("footer_whatsapp", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-whatsapp-input" /></label>
          <label className="block text-sm">Cor de fundo do rodapé<ColorField value={form.footer_bg_color || "#0B1D3A"} onChange={(e) => set("footer_bg_color", e.target.value)} className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-bg-color" /></label>
          <label className="block text-sm">Instagram (URL)<input value={form.social_instagram || ""} onChange={(e) => set("social_instagram", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-instagram-input" /></label>
          <label className="block text-sm">Facebook (URL)<input value={form.social_facebook || ""} onChange={(e) => set("social_facebook", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-facebook-input" /></label>
          <label className="block text-sm">YouTube (URL)<input value={form.social_youtube || ""} onChange={(e) => set("social_youtube", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-youtube-input" /></label>
        </div>
        {LT({ base: "footer_text", label: "Copyright", testid: "footer-copyright-pt" })}
      </div>
      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <p className="text-sm font-semibold text-[#0B1D3A]/80">Newsletter e botão "Subscrever"</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {LT({ base: "newsletter_title", label: "Título", testid: "newsletter-title-pt" })}
          {LT({ base: "newsletter_subtitle", label: "Subtítulo", testid: "newsletter-subtitle-pt" })}
          {LT({ base: "footer_subscribe_label", label: "Texto do botão", testid: "footer-subscribe-label-pt", def: editLang === "en" ? "SUBSCRIBE" : "SUBSCREVER" })}
        </div>
        <label className="block text-sm">Cor do botão "Subscrever"
          <ColorSelect value={form.footer_subscribe_color || "gold"} onChange={(v) => set("footer_subscribe_color", v)} testId="footer-subscribe-color" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" />
        </label>
      </div>
      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <p className="text-sm font-semibold text-[#0B1D3A]/80">Links legais (rodapé inferior)</p>
        {[
          ["footer_terms_enabled", "footer_terms_url", "Termos e Condições", "/terms", "footer-terms"],
          ["footer_privacy_enabled", "footer_privacy_url", "Política de Privacidade", "/privacy", "footer-privacy"],
          ["footer_reclamacoes_enabled", "footer_reclamacoes_url", "Livro de Reclamações", "https://www.livroreclamacoes.pt/", "footer-reclamacoes"],
        ].map(([enField, urlField, label, ph, tid]) => (
          <div key={enField} className="flex items-center gap-3 rounded-xl border border-[#0B1D3A]/10 p-3">
            <button type="button" onClick={() => set(enField, form[enField] === false)} data-testid={`${tid}-toggle`}
              className={`w-12 h-7 rounded-full transition shrink-0 ${form[enField] !== false ? "bg-[#005F73]" : "bg-[#0B1D3A]/15"} relative`}>
              <span className={`absolute top-1 ${form[enField] !== false ? "left-6" : "left-1"} w-5 h-5 rounded-full bg-white transition-all`} />
            </button>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold text-[#0B1D3A]">{label}</p>
              <input value={form[urlField] ?? ph} onChange={(e) => set(urlField, e.target.value)} placeholder={ph}
                className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid={`${tid}-url`} />
            </div>
          </div>
        ))}
      </div>

      {/* ===== Termos e Política de Privacidade ===== */}
      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Termos e Política de Privacidade</h2>
      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        {LT({ base: "terms_content", label: "Termos e Condições", ml: true, rows: 14, mono: true, testid: "terms-pt" })}
        {LT({ base: "privacy_content", label: "Política de Privacidade", ml: true, rows: 14, mono: true, testid: "privacy-pt" })}
        <p className="text-xs text-[#0B1D3A]/50">Visível em /terms e /privacy e nos links do rodapé. A aceitação é obrigatória nos formulários de inscrição e de competição.</p>
      </div>

      {/* ===== Contactos no cabeçalho ===== */}
      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Contactos no cabeçalho (Email / WhatsApp)</h2>
      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={!!form.contact_email_enabled} onChange={(e) => set("contact_email_enabled", e.target.checked)} data-testid="contact-email-enabled" /> Mostrar botão de email no cabeçalho</label>
        <label className="block text-sm">Email de contacto (PT)<input type="email" value={form.contact_email || ""} onChange={(e) => set("contact_email", e.target.value)} placeholder="contacto@exemplo.pt" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="contact-email-input"/></label>
        <label className="block text-sm">Contact email (EN)<input type="email" value={form.contact_email_en || ""} onChange={(e) => set("contact_email_en", e.target.value)} placeholder="contact@example.com" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="contact-email-en-input"/></label>
        <label className="flex items-center gap-2 text-sm mt-3"><input type="checkbox" checked={!!form.contact_whatsapp_enabled} onChange={(e) => set("contact_whatsapp_enabled", e.target.checked)} data-testid="contact-whatsapp-enabled" /> Mostrar botão de WhatsApp no cabeçalho</label>
        <label className="block text-sm">Número WhatsApp PT (formato internacional, ex: 351912345678)<input value={form.contact_whatsapp || ""} onChange={(e) => set("contact_whatsapp", e.target.value)} placeholder="351912345678" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="contact-whatsapp-input"/></label>
        <label className="block text-sm">WhatsApp number EN<input value={form.contact_whatsapp_en || ""} onChange={(e) => set("contact_whatsapp_en", e.target.value)} placeholder="441234567890" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="contact-whatsapp-en-input"/></label>
        {LT({ base: "whatsapp_default_message", label: "Mensagem predefinida WhatsApp" })}
      </div>

      {/* ===== Rodapé (faixa) ===== */}
      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Rodapé (faixa)</h2>
      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        {LT({ base: "footer_text", label: "Texto", ml: true, testid: "footer-pt-input" })}
        <div className="grid grid-cols-2 gap-3">
          <label className="block text-sm">Fundo da faixa<ColorField value={form.footer_bg_color || "#0B1D3A"} onChange={(e) => set("footer_bg_color", e.target.value)} className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15"/></label>
          <label className="block text-sm">Cor do texto<ColorField value={form.footer_text_color || "#FFFFFF"} onChange={(e) => set("footer_text_color", e.target.value)} className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15"/></label>
        </div>
        <p className="text-xs text-[#0B1D3A]/50">O "Texto" acima aparece como copyright no fundo do rodapé.</p>
      </div>
    </div>
  );
}
