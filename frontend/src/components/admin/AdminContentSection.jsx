import React from "react";
import { Save, Eye } from "lucide-react";
import ColorField from "../ColorField";

const DIPLOMA_ELEMENTS = [
  ["logo", "Logótipo (imagem)"],
  ["title", "Título"],
  ["subtitle", "Subtítulo"],
  ["awarded", "Etiqueta \u201cAtribuído a\u201d"],
  ["name", "Nome do aluno"],
  ["school", "Escola"],
  ["message", "Texto do diploma"],
  ["quiz", "Nome do concurso"],
  ["time", "Tempo final"],
  ["avgtime", "Tempo médio da prova"],
  ["ranking", "Posição no ranking"],
  ["footer", "Rodapé"],
];

export default function AdminContentSection({ form, set, save, getL, setL, BgUploader, PdfUploader, backendUrl }) {
  return (
    <>
      <div className="space-y-4 max-w-2xl mt-8">
        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Área de Professores e Encarregados (login)</h2>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3" data-testid="account-login-settings">
          <p className="text-xs text-[#0B1D3A]/50">Controle quais métodos de início de sessão aparecem na área de conta (/account) e no formulário de inscrição.</p>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" checked={form.account_email_enabled !== false}
              onChange={(e) => set("account_email_enabled", e.target.checked)}
              className="h-4 w-4 accent-[#005F73]" data-testid="account-email-enabled" />
            Entrar com email e palavra-passe
          </label>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" checked={form.account_google_enabled !== false}
              onChange={(e) => set("account_google_enabled", e.target.checked)}
              className="h-4 w-4 accent-[#005F73]" data-testid="account-google-enabled" />
            Entrar com Google
          </label>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" checked={form.account_facebook_enabled !== false}
              onChange={(e) => set("account_facebook_enabled", e.target.checked)}
              className="h-4 w-4 accent-[#005F73]" data-testid="account-facebook-enabled" />
            Entrar com Facebook / Instagram
          </label>
          <p className="text-xs text-[#0B1D3A]/40">Nota: se desativar todos, o início de sessão fica indisponível, mas continua a ser possível inscrever turmas sem conta.</p>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Diplomas</h2>
        <BgUploader label="Template do diploma (imagem A4 paisagem)" field="diploma_template_path" ref_={null} />
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <p className="text-sm font-semibold text-[#0B1D3A]">Posicionamento e estilo de cada texto</p>
            <label className="flex items-center gap-2 text-sm">Cor base do texto<ColorField value={form.diploma_text_color || "#0B1D3A"} onChange={(e) => set("diploma_text_color", e.target.value)} className="h-9 w-14 rounded-lg border border-[#0B1D3A]/15"/></label>
          </div>
          <p className="text-xs text-[#0B1D3A]/55">X/Y em fração da página (0–1). X: 0 = esquerda, 0.5 = centro, 1 = direita. Y: 0 = base, 1 = topo. Funciona com ou sem imagem de template.</p>
          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="text-left text-[#0B1D3A]/60 border-b border-[#0B1D3A]/10">
                  <th className="py-2 pr-2">Elemento</th>
                  <th className="py-2 px-1">Visível</th>
                  <th className="py-2 px-1">X</th>
                  <th className="py-2 px-1">Y</th>
                  <th className="py-2 px-1">Tam.</th>
                  <th className="py-2 px-1">Fonte</th>
                  <th className="py-2 px-1">Alinh.</th>
                  <th className="py-2 px-1">Cor</th>
                </tr>
              </thead>
              <tbody>
                {DIPLOMA_ELEMENTS.map(([key, label]) => (
                  <tr key={key} className="border-b border-[#0B1D3A]/5" data-testid={`diploma-el-${key}`}>
                    <td className="py-1.5 pr-2 font-medium text-[#0B1D3A] whitespace-nowrap">{label}</td>
                    <td className="py-1.5 px-1 text-center"><input type="checkbox" checked={!!getL(key, "visible")} onChange={(e) => setL(key, "visible", e.target.checked)} data-testid={`diploma-${key}-visible`}/></td>
                    <td className="py-1.5 px-1"><input type="number" step="0.01" min="0" max="1" value={getL(key, "x")} onChange={(e) => setL(key, "x", parseFloat(e.target.value))} className="w-16 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid={`diploma-${key}-x`}/></td>
                    <td className="py-1.5 px-1"><input type="number" step="0.01" min="0" max="1" value={getL(key, "y")} onChange={(e) => setL(key, "y", parseFloat(e.target.value))} className="w-16 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid={`diploma-${key}-y`}/></td>
                    <td className="py-1.5 px-1"><input type="number" min="6" max="120" value={getL(key, "size")} onChange={(e) => setL(key, "size", parseInt(e.target.value) || 12)} className="w-14 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid={`diploma-${key}-size`}/></td>
                    <td className="py-1.5 px-1">
                      <select value={getL(key, "font")} onChange={(e) => setL(key, "font", e.target.value)} className="px-1.5 py-1 rounded border border-[#0B1D3A]/15 bg-white" data-testid={`diploma-${key}-font`}>
                        <option value="regular">Normal</option>
                        <option value="bold">Negrito</option>
                        <option value="italic">Itálico</option>
                      </select>
                    </td>
                    <td className="py-1.5 px-1">
                      <select value={getL(key, "align")} onChange={(e) => setL(key, "align", e.target.value)} className="px-1.5 py-1 rounded border border-[#0B1D3A]/15 bg-white" data-testid={`diploma-${key}-align`}>
                        <option value="left">Esq.</option>
                        <option value="center">Centro</option>
                        <option value="right">Dir.</option>
                      </select>
                    </td>
                    <td className="py-1.5 px-1"><ColorField value={getL(key, "color") || (form.diploma_text_color || "#0B1D3A")} onChange={(e) => setL(key, "color", e.target.value)} className="h-7 w-10 rounded border border-[#0B1D3A]/15" data-testid={`diploma-${key}-color`}/></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {/* QR Code → ranking público */}
          <div className="rounded-xl border border-[#0B1D3A]/10 bg-[#FDFBF7] p-3 space-y-3" data-testid="diploma-qr-block">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <p className="text-sm font-semibold text-[#0B1D3A]">QR Code → ranking público</p>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={!!getL("qr", "visible")} onChange={(e) => setL("qr", "visible", e.target.checked)} data-testid="diploma-qr-visible"/>
                Mostrar QR Code no diploma
              </label>
            </div>
            <p className="text-xs text-[#0B1D3A]/55">O QR aponta para a página de resultados/ranking do concurso. X/Y em fração da página (0–1), tamanho em pontos.</p>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <label className="block text-xs">X<input type="number" step="0.01" min="0" max="1" value={getL("qr", "x")} onChange={(e) => setL("qr", "x", parseFloat(e.target.value))} className="w-full mt-1 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid="diploma-qr-x"/></label>
              <label className="block text-xs">Y<input type="number" step="0.01" min="0" max="1" value={getL("qr", "y")} onChange={(e) => setL("qr", "y", parseFloat(e.target.value))} className="w-full mt-1 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid="diploma-qr-y"/></label>
              <label className="block text-xs">Tamanho<input type="number" min="40" max="200" value={getL("qr", "size")} onChange={(e) => setL("qr", "size", parseInt(e.target.value) || 92)} className="w-full mt-1 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid="diploma-qr-size"/></label>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <label className="block text-xs">Legenda do QR (PT)<input value={form.diploma_qr_caption_pt || ""} onChange={(e) => set("diploma_qr_caption_pt", e.target.value)} placeholder="Vê o ranking" className="w-full mt-1 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid="diploma-qr-caption-pt"/></label>
              <label className="block text-xs">QR caption (EN)<input value={form.diploma_qr_caption_en || ""} onChange={(e) => set("diploma_qr_caption_en", e.target.value)} placeholder="See the ranking" className="w-full mt-1 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid="diploma-qr-caption-en"/></label>
            </div>
          </div>
          <p className="text-xs text-[#0B1D3A]/60">Textos do diploma (usados no modelo automático quando <b>não</b> há imagem de template carregada):</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">Título (PT)<input value={form.diploma_title_pt || ""} onChange={(e) => set("diploma_title_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-title-pt"/></label>
            <label className="block text-sm">Title (EN)<input value={form.diploma_title_en || ""} onChange={(e) => set("diploma_title_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-title-en"/></label>
            <label className="block text-sm">Subtítulo (PT)<input value={form.diploma_subtitle_pt || ""} onChange={(e) => set("diploma_subtitle_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-subtitle-pt"/></label>
            <label className="block text-sm">Subtitle (EN)<input value={form.diploma_subtitle_en || ""} onChange={(e) => set("diploma_subtitle_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-subtitle-en"/></label>
            <label className="block text-sm">Rodapé (PT)<input value={form.diploma_footer_pt || ""} onChange={(e) => set("diploma_footer_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-footer-pt"/></label>
            <label className="block text-sm">Footer (EN)<input value={form.diploma_footer_en || ""} onChange={(e) => set("diploma_footer_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-footer-en"/></label>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">Texto do diploma (PT) — surge centrado, por baixo da escola
              <textarea value={form.diploma_message_pt || ""} onChange={(e) => set("diploma_message_pt", e.target.value)} rows="3" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-message-pt" placeholder="Ex.: Um especial agradecimento pela participação no concurso de Natal."/></label>
            <label className="block text-sm">Diploma text (EN) — appears centered, below the school
              <textarea value={form.diploma_message_en || ""} onChange={(e) => set("diploma_message_en", e.target.value)} rows="3" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-message-en" placeholder="E.g.: A special thank you for taking part in the Christmas contest."/></label>
          </div>
          <p className="text-xs text-[#0B1D3A]/60">Pré-visualiza um diploma em <code>/api/diploma/&lt;participation_id&gt;?lang=pt</code>. Para enviar a todos os participantes de um concurso, usa o botão "Enviar diplomas" na página de Resultados.</p>
          <div className="flex flex-wrap gap-3 pt-1">
            <button type="button" onClick={() => window.open(`${backendUrl}/api/diploma/preview?lang=pt`, "_blank", "noopener")} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#FF6B6B] text-white font-bold text-sm" data-testid="diploma-preview-pt-btn">
              <Eye size={15}/> Pré-visualizar diploma (PT)
            </button>
            <button type="button" onClick={() => window.open(`${backendUrl}/api/diploma/preview?lang=en`, "_blank", "noopener")} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#005F73] text-white font-bold text-sm" data-testid="diploma-preview-en-btn">
              <Eye size={15}/> Preview diploma (EN)
            </button>
          </div>
          <p className="text-[11px] text-[#0B1D3A]/45">Guarda as alterações antes de pré-visualizar para veres os textos atualizados.</p>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Autorização Parental (disponível para download — já não é anexada ao email)</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <PdfUploader label="PDF Autorização Parental (PT)" field="parental_auth_pdf_pt" testId="parental-pdf-pt" />
          <PdfUploader label="Parental Authorization PDF (EN)" field="parental_auth_pdf_en" testId="parental-pdf-en" />
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Pagamento & Resultados</h2>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <p className="text-xs text-[#0B1D3A]/60">Valor de inscrição <b>por aluno</b> usado quando o concurso não tem preço próprio definido. O total = valor por aluno × nº de alunos.</p>
          <div className="grid grid-cols-2 gap-3 max-w-md">
            <label className="block text-sm">Valor por aluno (EUR €)
              <input type="number" step="0.01" min="0" value={form.enrollment_price_eur ?? 0.50} onChange={(e) => set("enrollment_price_eur", parseFloat(e.target.value) || 0)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="enrollment-price-eur"/>
            </label>
            <label className="block text-sm">Valor por aluno (GBP £)
              <input type="number" step="0.01" min="0" value={form.enrollment_price_gbp ?? 0.40} onChange={(e) => set("enrollment_price_gbp", parseFloat(e.target.value) || 0)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="enrollment-price-gbp"/>
            </label>
          </div>
          <p className="text-xs text-[#0B1D3A]/60 pt-2">Instruções/dados de pagamento incluídos no email de confirmação de inscrição (ex.: titular, IBAN, banco, referência).</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">Dados de pagamento (PT)
              <textarea rows="5" value={form.payment_instructions_pt || ""} onChange={(e) => set("payment_instructions_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="payment-instructions-pt"/>
            </label>
            <label className="block text-sm">Payment details (EN)
              <textarea rows="5" value={form.payment_instructions_en || ""} onChange={(e) => set("payment_instructions_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="payment-instructions-en"/>
            </label>
          </div>
          <label className="block text-sm max-w-xs">Nº de alunos mostrados nos resultados (0 = todos)
            <input type="number" min="0" value={form.results_show_count ?? 10} onChange={(e) => set("results_show_count", parseInt(e.target.value) || 0)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="results-show-count"/>
          </label>
        </div>

        <button onClick={save} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#0B1D3A] text-white font-bold">
          <Save size={16}/> Guardar
        </button>
      </div>
    </>
  );
}
