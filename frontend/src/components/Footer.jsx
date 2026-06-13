import React, { useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Mail, Phone, MessageCircle, Instagram, Facebook, Youtube, Send, Sparkles } from "lucide-react";
import { useApp } from "../contexts/AppContext";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function Footer() {
  const { lang, settings } = useApp();
  const tr = (pt, en) => (lang === "pt" ? pt : en);
  const bg = settings.footer_bg_color || "#0B1D3A";
  const copyright = lang === "en" ? settings.footer_text_en : settings.footer_text_pt;
  const nlTitle = lang === "en" ? settings.newsletter_title_en : settings.newsletter_title_pt;
  const nlSubtitle = lang === "en" ? settings.newsletter_subtitle_en : settings.newsletter_subtitle_pt;

  const email = settings.footer_email;
  const phone = settings.footer_phone;
  const whatsapp = settings.footer_whatsapp;
  const reclamacoes = settings.footer_reclamacoes_url;
  const socials = [
    { url: settings.social_instagram, Icon: Instagram, label: "Instagram" },
    { url: settings.social_facebook, Icon: Facebook, label: "Facebook" },
    { url: settings.social_youtube, Icon: Youtube, label: "YouTube" },
  ].filter((s) => s.url);

  const [nlEmail, setNlEmail] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);

  const subscribe = async (e) => {
    e.preventDefault();
    if (!consent) { toast.error(tr("Aceite receber comunicações para subscrever.", "Please accept to subscribe.")); return; }
    setBusy(true);
    try {
      const { data } = await axios.post(`${API}/newsletter/subscribe`, { email: nlEmail, consent: true, source: "footer" });
      toast.success(data.already
        ? tr("Já estavas subscrito. Obrigado!", "You're already subscribed. Thanks!")
        : tr("Subscrição feita com sucesso! 🎄", "Successfully subscribed! 🎄"));
      setNlEmail(""); setConsent(false);
    } catch (err) {
      toast.error(err?.response?.data?.detail || tr("Não foi possível subscrever.", "Could not subscribe."));
    } finally { setBusy(false); }
  };

  const contactPill = "flex items-center gap-3 rounded-full border border-white/15 bg-white/5 px-4 py-3 text-white/90 hover:bg-white/10 transition-colors";

  return (
    <footer className="relative z-30 mt-16 text-white" style={{ background: bg }} data-testid="site-footer">
      <div className="max-w-6xl mx-auto px-6 md:px-10 pt-12 pb-8">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-10 lg:gap-16">
          {/* Left: brand + newsletter */}
          <div>
            <div className="flex items-center gap-3">
              <span className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FFD93D] shadow-[0_4px_0_#C99700]">
                <Sparkles className="text-[#0B1D3A]" strokeWidth={2.5} />
              </span>
              <div className="leading-none">
                <p className="font-fredoka text-2xl font-bold tracking-wide">EUDACTICA</p>
                <p className="font-nunito text-xs font-semibold tracking-[0.22em] text-white/60 mt-1">EDITORES</p>
              </div>
            </div>

            <div className="mt-8 max-w-md">
              <p className="font-fredoka text-lg font-bold text-[#FFD93D] tracking-wide">{(nlTitle || "Newsletter").toUpperCase()}</p>
              <p className="font-nunito text-white/70 mt-1">{nlSubtitle || tr("Um passo à frente!", "One step ahead!")}</p>
              <form onSubmit={subscribe} className="mt-4 space-y-3" data-testid="newsletter-form">
                <div className="flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-4 py-3 focus-within:border-[#FFD93D] transition-colors">
                  <Mail size={18} className="text-white/50 shrink-0" />
                  <input
                    type="email" required value={nlEmail} onChange={(e) => setNlEmail(e.target.value)}
                    placeholder={tr("O seu e-mail", "Your e-mail")}
                    className="w-full bg-transparent outline-none text-white placeholder-white/40 font-nunito"
                    data-testid="newsletter-email"
                  />
                </div>
                <label className="flex items-start gap-2 text-sm text-white/70 font-nunito cursor-pointer">
                  <input type="checkbox" required checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-0.5 h-4 w-4 accent-[#FFD93D]" data-testid="newsletter-consent" />
                  <span>{tr("Aceito receber comunicações por e-mail. Posso cancelar a qualquer momento.", "I agree to receive emails. I can unsubscribe anytime.")}</span>
                </label>
                <button type="submit" disabled={busy} className="w-full inline-flex items-center justify-center gap-2 rounded-full bg-[#FFD93D] text-[#0B1D3A] font-fredoka font-bold py-3.5 hover:bg-[#ffe35c] transition-colors disabled:opacity-60" data-testid="newsletter-submit">
                  <Send size={18} /> {tr("SUBSCREVER", "SUBSCRIBE")}
                </button>
              </form>
            </div>
          </div>

          {/* Right: contacts + social */}
          <div className="lg:pl-8">
            <p className="font-fredoka text-lg font-bold text-[#FF4D8D] tracking-wide flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-[#FF4D8D]" /> {tr("CONTACTOS", "CONTACT")}
            </p>
            <div className="mt-5 space-y-3 max-w-md">
              {email && (
                <a href={`mailto:${email}`} className={contactPill} data-testid="footer-email-link">
                  <span className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-white/10"><Mail size={16} /></span>
                  {email}
                </a>
              )}
              {phone && (
                <a href={`tel:${phone.replace(/\s/g, "")}`} className={contactPill} data-testid="footer-phone-link">
                  <span className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-white/10"><Phone size={16} /></span>
                  {phone}
                </a>
              )}
              {whatsapp && (
                <a href={`https://wa.me/${whatsapp.replace(/[^0-9]/g, "")}`} target="_blank" rel="noreferrer" className={`${contactPill} border-[#25D366]/50 hover:border-[#25D366]`} data-testid="footer-whatsapp-link">
                  <span className="inline-flex h-9 w-9 items-center justify-center rounded-full bg-[#25D366]/15 text-[#25D366]"><MessageCircle size={16} /></span>
                  WhatsApp
                </a>
              )}
            </div>

            {socials.length > 0 && (
              <div className="mt-8">
                <p className="font-nunito text-sm font-bold tracking-[0.22em] text-white/50">{tr("REDES SOCIAIS", "SOCIAL")}</p>
                <div className="mt-4 flex items-center gap-3">
                  {socials.map(({ url, Icon, label }) => (
                    <a key={label} href={url} target="_blank" rel="noreferrer" aria-label={label} title={label}
                      className="inline-flex h-11 w-11 items-center justify-center rounded-full bg-white/8 border border-white/15 text-white/80 hover:bg-[#FFD93D] hover:text-[#0B1D3A] transition-colors"
                      data-testid={`footer-social-${label.toLowerCase()}`}>
                      <Icon size={18} />
                    </a>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Bottom bar */}
        <div className="mt-10 pt-6 border-t border-white/10 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm font-nunito text-white/75">
            <a href="/terms" className="hover:text-white transition-colors" data-testid="footer-terms-link">{tr("Termos e Condições", "Terms & Conditions")}</a>
            <a href="/privacy" className="hover:text-white transition-colors" data-testid="footer-privacy-link">{tr("Política de Privacidade", "Privacy Policy")}</a>
            {reclamacoes && (
              <a href={reclamacoes} target="_blank" rel="noreferrer" className="hover:text-white transition-colors" data-testid="footer-reclamacoes-link">{tr("Livro de Reclamações", "Complaints Book")}</a>
            )}
          </div>
          {copyright && <p className="text-sm font-nunito text-white/55">{copyright}</p>}
        </div>
      </div>
    </footer>
  );
}
