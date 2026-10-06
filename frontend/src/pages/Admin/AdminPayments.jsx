import React, { useEffect, useState, useCallback } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { RefreshCw, CreditCard, Loader2, Save, Trash2, CheckCircle2, RotateCcw } from "lucide-react";
import { useApp } from "../../contexts/AppContext";

const PROVIDER_LABEL = {
  stripe: "Cartão (Stripe)", paypal: "PayPal", mbway: "MB WAY",
  multibanco: "Multibanco", pix: "PIX",
};

const STATUS_STYLE = {
  paid: "bg-[#E7F7EE] text-[#2D9C5A]",
  pending: "bg-[#FFF6E5] text-[#B7791F]",
  failed: "bg-[#FDECEC] text-[#E63946]",
};

export default function AdminPayments() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [filter, setFilter] = useState("all");
  const [selected, setSelected] = useState(() => new Set());
  const toggleOne = (id) => setSelected((prev) => {
    const n = new Set(prev);
    n.has(id) ? n.delete(id) : n.add(id);
    return n;
  });

  // Settings: "Pagamento & Resultados" (moved from Definições X)
  const { settingsRaw: settings, refreshSettings } = useApp();
  const [cfg, setCfg] = useState(null);
  const [savingCfg, setSavingCfg] = useState(false);
  useEffect(() => {
    if (!settings || cfg) return;
    setCfg({
      enrollment_price_pt: settings.enrollment_price_pt ?? settings.enrollment_price_eur ?? 0.50,
      enrollment_price_br: settings.enrollment_price_br ?? 2.50,
      enrollment_price_en: settings.enrollment_price_en ?? settings.enrollment_price_gbp ?? 0.40,
      enrollment_currency_pt: settings.enrollment_currency_pt ?? "eur",
      enrollment_currency_br: settings.enrollment_currency_br ?? "brl",
      enrollment_currency_en: settings.enrollment_currency_en ?? "gbp",
      payment_instructions_pt: settings.payment_instructions_pt || "",
      payment_instructions_br: settings.payment_instructions_br || "",
      payment_instructions_en: settings.payment_instructions_en || "",
      results_show_count: settings.results_show_count ?? 10,
    });
  }, [settings, cfg]);
  const setC = (k, v) => setCfg((c) => ({ ...c, [k]: v }));
  const saveCfg = async () => {
    setSavingCfg(true);
    try {
      await api.put("/admin/settings_x", cfg);
      await refreshSettings();
      toast.success("Configuração de pagamentos guardada");
    } catch (_) { toast.error("Erro ao guardar"); }
    finally { setSavingCfg(false); }
  };

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/admin/payments");
      setItems(data || []);
      setSelected(new Set());
    } catch (_) { toast.error("Erro ao carregar pagamentos"); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  const updateDocRef = (id, doc_ref) =>
    setItems((prev) => prev.map((t) => (t.id === id ? { ...t, doc_ref } : t)));

  const removeOne = async (id) => {    if (!window.confirm("Eliminar este registo de pagamento?")) return;
    try { await api.delete(`/admin/payments/${id}`); toast.success("Registo eliminado"); load(); }
    catch (_) { toast.error("Erro ao eliminar"); }
  };
  const markPaid = async (id) => {
    if (!window.confirm("Marcar este pagamento como PAGO? As credenciais da turma serão enviadas por email.")) return;
    try {
      const { data } = await api.post(`/admin/payments/${id}/mark-paid`);
      toast.success(data.credentials_sent ? "Marcado como pago · credenciais enviadas." : "Marcado como pago.");
      load();
    } catch (_) { toast.error("Erro ao marcar como pago"); }
  };
  const markPending = async (id) => {
    if (!window.confirm("Reverter este pagamento para PENDENTE?")) return;
    try { await api.post(`/admin/payments/${id}/mark-pending`); toast.success("Revertido para pendente"); load(); }
    catch (_) { toast.error("Erro ao reverter"); }
  };
  const removeSelected = async () => {
    const ids = [...selected];
    if (ids.length === 0) return;
    if (!window.confirm(`Eliminar ${ids.length} registo(s) de pagamento selecionado(s)?`)) return;
    try { const { data } = await api.post("/admin/payments/delete-bulk", { ids }); toast.success(`${data.deleted} registo(s) eliminado(s)`); load(); }
    catch (_) { toast.error("Erro ao eliminar"); }
  };

  const sync = async () => {
    setSyncing(true);
    try {
      const { data } = await api.post("/admin/payments/sync");
      toast.success(`Sincronização concluída: ${data.confirmed} pagamento(s) confirmado(s) (Stripe: ${data.stripe ?? 0}, Multibanco/PIX: ${data.ifthenpay ?? 0}).`);
      load();
    } catch (_) { toast.error("Erro ao sincronizar"); }
    finally { setSyncing(false); }
  };

  const displayed = items.filter((t) => filter === "all" || t.payment_status === filter);
  const allSelected = displayed.length > 0 && displayed.every((t) => selected.has(t.id));
  const toggleAll = () => setSelected(allSelected ? new Set() : new Set(displayed.map((t) => t.id)));

  const CUR_SYM = { eur: "€", brl: "R$", gbp: "£", usd: "$" };
  const paidByCurrency = items.filter((t) => t.payment_status === "paid")
    .reduce((acc, t) => { const c = (t.currency || "eur").toLowerCase(); acc[c] = (acc[c] || 0) + (t.amount || 0); return acc; }, {});
  const totalPaidLabel = Object.keys(paidByCurrency).length === 0
    ? "0.00 €"
    : Object.entries(paidByCurrency)
        .map(([c, v]) => (c === "eur" ? `${v.toFixed(2)} €` : `${CUR_SYM[c] || c.toUpperCase()}${v.toFixed(2)}`))
        .join(" · ");

  const money = (t) => {
    const sym = CUR_SYM[(t.currency || "eur").toLowerCase()];
    const amt = (t.amount || 0).toFixed(2);
    return (t.currency || "eur").toLowerCase() === "eur" ? `${amt} €` : `${sym || (t.currency || "").toUpperCase()}${amt}`;
  };
  const fmtDate = (iso) => { try { return new Date(iso).toLocaleString("pt-PT"); } catch { return iso; } };

  return (
    <div data-testid="admin-payments-page">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <div>
          <h1 className="font-outfit text-2xl font-bold text-[#0B1D3A] flex items-center gap-2"><CreditCard size={22} /> Pagamentos</h1>
          <p className="text-sm text-[#0B1D3A]/60">Total recebido (pago): <strong className="text-[#2D9C5A]">{totalPaidLabel}</strong> · {items.length} transações</p>
        </div>
        <button onClick={sync} disabled={syncing} data-testid="payments-sync-btn"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#0B1D3A] text-white font-semibold text-sm disabled:opacity-60">
          {syncing ? <Loader2 size={16} className="animate-spin" /> : <RefreshCw size={16} />} Sincronizar pagamentos
        </button>
      </div>

      {/* Pagamento & Resultados (configuração) */}
      {cfg && (
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4 mb-6" data-testid="payments-config-section">
          <h2 className="font-outfit font-bold text-[#0B1D3A]">Pagamento & Resultados</h2>
          <p className="text-xs text-[#0B1D3A]/60">Define o <b>valor por aluno</b> e a <b>moeda</b> para cada versão do site. O total = valor por aluno × nº de alunos. Cada idioma cobra na sua moeda.</p>

          {/* Per-language price + currency */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {[
              { key: "pt", flag: "🇵🇹", label: "Português (Europa)" },
              { key: "br", flag: "🇧🇷", label: "Português (Brasil)" },
              { key: "en", flag: "🇬🇧", label: "English" },
            ].map(({ key, flag, label }) => (
              <div key={key} className="rounded-xl border border-[#0B1D3A]/10 p-3 space-y-2" data-testid={`price-block-${key}`}>
                <p className="text-sm font-semibold">{flag} {label}</p>
                <label className="block text-xs text-[#0B1D3A]/60">Valor por aluno
                  <input type="number" step="0.01" min="0" value={cfg[`enrollment_price_${key}`]}
                    onChange={(e) => setC(`enrollment_price_${key}`, parseFloat(e.target.value) || 0)}
                    className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid={`enrollment-price-${key}`} />
                </label>
                <label className="block text-xs text-[#0B1D3A]/60">Moeda
                  <select value={cfg[`enrollment_currency_${key}`]}
                    onChange={(e) => setC(`enrollment_currency_${key}`, e.target.value)}
                    className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm bg-white" data-testid={`enrollment-currency-${key}`}>
                    <option value="eur">EUR (€)</option>
                    <option value="brl">BRL (R$)</option>
                    <option value="gbp">GBP (£)</option>
                    <option value="usd">USD ($)</option>
                  </select>
                </label>
              </div>
            ))}
          </div>
          <p className="text-[11px] text-[#0B1D3A]/50">Nota: MB WAY e Multibanco só funcionam em EUR (inscrições de Portugal). Em BRL fica disponível Cartão (Stripe) + PayPal + PIX (via Ifthenpay). Cartão e PayPal aceitam qualquer moeda escolhida.</p>

          <p className="text-xs text-[#0B1D3A]/60 pt-2">Instruções/dados de pagamento incluídos no email de confirmação e no separador "Pagar por transferência" (ex.: titular, IBAN/chave PIX, banco, referência) — por idioma.</p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <label className="block text-sm">🇵🇹 Instruções (Português Europeu)
              <textarea rows="5" value={cfg.payment_instructions_pt} onChange={(e) => setC("payment_instructions_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="payment-instructions-pt"/>
            </label>
            <label className="block text-sm">🇧🇷 Instruções (Português Brasil)
              <textarea rows="5" value={cfg.payment_instructions_br} onChange={(e) => setC("payment_instructions_br", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="payment-instructions-br"/>
            </label>
            <label className="block text-sm">🇬🇧 Payment details (English)
              <textarea rows="5" value={cfg.payment_instructions_en} onChange={(e) => setC("payment_instructions_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="payment-instructions-en"/>
            </label>
          </div>
          <label className="block text-sm max-w-xs">Nº de alunos mostrados nos resultados (0 = todos)
            <input type="number" min="0" value={cfg.results_show_count} onChange={(e) => setC("results_show_count", parseInt(e.target.value) || 0)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="results-show-count"/>
          </label>
          <button onClick={saveCfg} disabled={savingCfg} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#0B1D3A] text-white font-bold disabled:opacity-60" data-testid="payments-config-save">
            {savingCfg ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />} Guardar
          </button>
        </div>
      )}

      <div className="flex items-center gap-2 mb-4 flex-wrap">
        {["all", "paid", "pending", "failed"].map((f) => (
          <button key={f} onClick={() => setFilter(f)} data-testid={`payments-filter-${f}`}
            className={`px-3 py-1.5 rounded-full text-sm font-semibold transition ${filter === f ? "bg-[#0B1D3A] text-white" : "bg-[#0B1D3A]/5 text-[#0B1D3A]"}`}>
            {{ all: "Todos", paid: "Pagos", pending: "Pendentes", failed: "Falhados" }[f]}
          </button>
        ))}
        <button onClick={removeSelected} disabled={selected.size === 0} data-testid="payments-delete-selected-btn"
          className="ml-auto inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-red-500 text-white font-semibold text-sm disabled:opacity-40">
          <Trash2 size={15} /> Eliminar selecionados{selected.size > 0 ? ` (${selected.size})` : ""}
        </button>
      </div>

      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-[#F8FAFC] text-[#0B1D3A]/60 text-left">
            <tr>
              <th className="px-4 py-3 w-10"><input type="checkbox" checked={allSelected} onChange={toggleAll} data-testid="payments-select-all" className="cursor-pointer" /></th>
              <th className="px-4 py-3">Data</th>
              <th className="px-4 py-3">Método</th>
              <th className="px-4 py-3">Estado</th>
              <th className="px-4 py-3">Doc.</th>
              <th className="px-4 py-3 text-right">Montante</th>
              <th className="px-4 py-3">Professor</th>
              <th className="px-4 py-3">Turma / Escola</th>
              <th className="px-4 py-3">Concurso</th>
              <th className="px-4 py-3">Código Insc.</th>
              <th className="px-4 py-3">Ref. / Código</th>
              <th className="px-4 py-3 text-center">Credenciais</th>
              <th className="px-4 py-3 text-center">Ações</th>
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan="13" className="px-4 py-8 text-center text-[#0B1D3A]/50"><Loader2 className="animate-spin inline" size={20} /></td></tr>}
            {!loading && displayed.map((t) => (
              <tr key={t.id} className="border-t border-[#0B1D3A]/5" data-testid={`payment-row-${t.id}`}>
                <td className="px-4 py-3"><input type="checkbox" checked={selected.has(t.id)} onChange={() => toggleOne(t.id)} data-testid={`payment-select-${t.id}`} className="cursor-pointer" /></td>
                <td className="px-4 py-3 text-[#0B1D3A]/70 whitespace-nowrap">{fmtDate(t.created_at)}</td>
                <td className="px-4 py-3 font-medium">{PROVIDER_LABEL[t.provider] || t.provider}</td>
                <td className="px-4 py-3">
                  <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${STATUS_STYLE[t.payment_status] || "bg-gray-100 text-gray-500"}`}>
                    {{ paid: "Pago", pending: "Pendente", failed: "Falhado" }[t.payment_status] || t.payment_status}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <DocRefCell tx={t} onSaved={updateDocRef} />
                </td>
                <td className="px-4 py-3 text-right font-bold text-[#0B1D3A]">{money(t)}</td>
                <td className="px-4 py-3">{t.teacher_name}<br /><span className="text-xs text-[#0B1D3A]/50">{t.teacher_email}</span></td>
                <td className="px-4 py-3">{t.class_name}<br /><span className="text-xs text-[#0B1D3A]/50">{t.school}</span></td>
                <td className="px-4 py-3 text-[#0B1D3A]/70">{t.quiz_name}</td>
                <td className="px-4 py-3 font-mono text-[#005F73] font-semibold whitespace-nowrap" data-testid={`payment-enroll-code-${t.id}`}>{t.enrollment_code || "—"}</td>
                <td className="px-4 py-3 text-[#0B1D3A]/70">{t.entity ? `${t.entity} / ${t.reference}` : t.enrollment_code}</td>
                <td className="px-4 py-3 text-center">{t.credentials_sent ? "✅" : "—"}</td>
                <td className="px-4 py-3 text-center">
                  <div className="inline-flex items-center gap-2">
                    {t.payment_status !== "paid" ? (
                      <button onClick={() => markPaid(t.id)} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#2D9C5A]/10 text-[#2D9C5A] hover:bg-[#2D9C5A]/20 text-xs font-bold" title="Marcar como pago e enviar credenciais" data-testid={`payment-mark-paid-${t.id}`}><CheckCircle2 size={14} /> Pago</button>
                    ) : (
                      <button onClick={() => markPending(t.id)} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-100 text-amber-700 hover:bg-amber-200 text-xs font-bold" title="Reverter para pendente" data-testid={`payment-mark-pending-${t.id}`}><RotateCcw size={14} /> Reverter</button>
                    )}
                    <button onClick={() => removeOne(t.id)} className="text-red-600 hover:text-red-700" title="Eliminar registo" data-testid={`payment-delete-${t.id}`}><Trash2 size={15} /></button>
                  </div>
                </td>
              </tr>
            ))}
            {!loading && displayed.length === 0 && <tr><td colSpan="13" className="px-4 py-8 text-center text-[#0B1D3A]/50">Sem pagamentos.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function DocRefCell({ tx, onSaved }) {
  const [value, setValue] = useState(tx.doc_ref || "");
  const [saving, setSaving] = useState(false);
  useEffect(() => { setValue(tx.doc_ref || ""); }, [tx.doc_ref]);

  const save = async () => {
    const v = value.trim();
    if (v === (tx.doc_ref || "")) return;
    setSaving(true);
    try {
      await api.put(`/admin/payments/${tx.id}/doc-ref`, { doc_ref: v });
      onSaved(tx.id, v);
      toast.success("Referência do documento guardada");
    } catch (_) {
      toast.error("Erro ao guardar referência");
      setValue(tx.doc_ref || "");
    } finally { setSaving(false); }
  };

  return (
    <input
      type="text"
      value={value}
      onChange={(e) => setValue(e.target.value)}
      onBlur={save}
      onKeyDown={(e) => { if (e.key === "Enter") e.currentTarget.blur(); }}
      disabled={saving}
      placeholder="—"
      title="Referência do documento contabilístico"
      data-testid={`payment-doc-ref-${tx.id}`}
      className="w-28 px-2 py-1.5 rounded-md border border-[#0B1D3A]/15 focus:border-[#005F73] outline-none text-xs disabled:opacity-50"
    />
  );
}
