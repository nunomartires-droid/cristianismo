import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../../lib/api";
import { toast } from "sonner";
import { Plus, Edit, Trash2, ListChecks, Key, Trophy, FileUp, FileText, Download, Upload, Copy, GripVertical, ChevronUp, ChevronDown } from "lucide-react";
import { QUIZ_ICONS, QUIZ_ICON_OPTIONS, darkenHex } from "../../lib/quizIcons";
import ColorField from "../../components/ColorField";

const EMPTY = { name_pt: "", name_en: "", type: "training", active: true, order: 0, global_time_seconds: 300, penalty_seconds: 90, question_order: "created", questions_count: 0, pdf_path: "", icon: "play", icon_color: "", price_eur: 0, price_gbp: 0, ranking_enabled: true, ranking_top_n: 10 };

export default function AdminQuizzes() {
  const [quizzes, setQuizzes] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [editingId, setEditingId] = useState(null);
  const backendUrl = process.env.REACT_APP_BACKEND_URL;

  const load = async () => {
    const { data } = await api.get("/admin/quizzes");
    setQuizzes(data || []);
  };
  useEffect(() => { load(); }, []);

  // ── Exportar / importar (cópia completa: definições + perguntas + imagens) ──
  const [transferBusy, setTransferBusy] = useState("");
  const importRef = React.useRef(null);
  const download = async (url, fallbackName, busyKey) => {
    setTransferBusy(busyKey);
    try {
      const res = await api.get(url, { responseType: "blob" });
      const cd = res.headers?.["content-disposition"] || "";
      const m = cd.match(/filename="?([^";]+)"?/);
      const a = document.createElement("a");
      a.href = URL.createObjectURL(res.data);
      a.download = m ? m[1] : fallbackName;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      const missing = Number(res.headers?.["x-missing-files"] || 0);
      if (missing > 0) toast.warning(`Exportado, mas ${missing} imagem(ns) não puderam ser incluídas. Tente exportar de novo.`);
      else toast.success("Ficheiro exportado");
    } catch (e) {
      toast.error("Não foi possível exportar");
    } finally {
      setTransferBusy("");
    }
  };
  const exportAll = () => download("/admin/quizzes/export", "quizzes.json", "all");
  // ── Reordenar arrastando (ou com as setas) ──
  const [armedId, setArmedId] = useState(null);   // row whose handle is pressed
  const [dragId, setDragId] = useState(null);
  const dragStartList = React.useRef(null);
  const saveOrder = async (list) => {
    setQuizzes(list.map((q, i) => ({ ...q, order: i + 1 })));
    try {
      await api.put("/admin/quizzes-order", { ids: list.map((q) => q.id) });
      toast.success("Ordem guardada");
    } catch (e) {
      toast.error("Não foi possível guardar a ordem");
      load();
    }
  };
  const onDragStart = (e, id) => {
    setDragId(id);
    dragStartList.current = quizzes.map((q) => q.id).join(",");
    e.dataTransfer.effectAllowed = "move";
    try { e.dataTransfer.setData("text/plain", id); } catch { /* ignore */ }
  };
  const onDragOverRow = (e, overId) => {
    if (!dragId) return;
    e.preventDefault();
    if (overId === dragId) return;
    setQuizzes((list) => {
      const from = list.findIndex((q) => q.id === dragId);
      const to = list.findIndex((q) => q.id === overId);
      if (from < 0 || to < 0) return list;
      const next = [...list];
      const [m] = next.splice(from, 1);
      next.splice(to, 0, m);
      return next;
    });
  };
  const onDragEnd = () => {
    const changed = dragStartList.current !== quizzes.map((q) => q.id).join(",");
    setDragId(null);
    setArmedId(null);
    dragStartList.current = null;
    if (changed) saveOrder(quizzes);
  };
  const moveBy = (id, delta) => {
    const i = quizzes.findIndex((q) => q.id === id);
    const j = i + delta;
    if (i < 0 || j < 0 || j >= quizzes.length) return;
    const next = [...quizzes];
    [next[i], next[j]] = [next[j], next[i]];
    saveOrder(next);
  };

  // Seleção para exportar só alguns
  const [selected, setSelected] = useState([]);
  const toggleSel = (id) => setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));
  const allSel = quizzes.length > 0 && quizzes.every((q) => selected.includes(q.id));
  const toggleAll = () => setSelected(allSel ? [] : quizzes.map((q) => q.id));
  const exportSelected = () => {
    const ids = selected.filter((id) => quizzes.some((q) => q.id === id));
    if (!ids.length) return;
    download(`/admin/quizzes/export?ids=${ids.map(encodeURIComponent).join(",")}`, "quizzes.json", "sel");
  };
  const duplicate = async (q) => {
    setTransferBusy(`dup-${q.id}`);
    try {
      const { data } = await api.post(`/admin/quizzes/${q.id}/duplicate`);
      toast.success(`Criado "${data.name_pt}" com ${data.questions} pergunta(s) — fica inativo até o ativar.`);
      await load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Não foi possível duplicar");
    } finally {
      setTransferBusy("");
    }
  };
  const exportOne = (q) => download(`/admin/quizzes/${q.id}/export`, "quiz.json", q.id);
  const importFile = async (file) => {
    if (!file) return;
    setTransferBusy("import");
    try {
      const fd = new FormData();
      fd.append("file", file);
      const { data } = await api.post("/admin/quizzes/import", fd, { headers: { "Content-Type": "multipart/form-data" }, timeout: 300000 });
      const n = data.created?.length || 0;
      toast.success(`${n} quiz(zes) importado(s) como cópia nova — ficam inativos até os ativar.`);
      if (data.files_failed?.length) toast.warning(`${data.files_failed.length} imagem(ns) não foram copiadas.`);
      await load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Importação falhou");
    } finally {
      setTransferBusy("");
      if (importRef.current) importRef.current.value = "";
    }
  };

  const uploadPdf = async (file) => {
    try {
      const fd = new FormData();
      fd.append("file", file);
      const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
      setForm((f) => ({ ...f, pdf_path: data.path }));
      toast.success("PDF carregado");
    } catch (e) { toast.error(e.response?.data?.detail || "Upload falhou"); }
  };

  const submit = async (e) => {
    e.preventDefault();
    try {
      if (editingId) {
        await api.put(`/admin/quizzes/${editingId}`, form);
        toast.success("Quiz atualizado");
      } else {
        await api.post("/admin/quizzes", form);
        toast.success("Quiz criado");
      }
      setForm(EMPTY);
      setEditingId(null);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Erro");
    }
  };

  const edit = (q) => {
    setEditingId(q.id);
    setForm({ ...EMPTY, ...q });
  };

  // ── Eliminar (com opção de limpar perguntas/imagens só deste quiz) ──
  const [delDialog, setDelDialog] = useState(null); // { ids, names, preview, purge, busy }
  const remove = async (id) => {
    const q = quizzes.find((x) => x.id === id);
    setDelDialog({ ids: [id], names: [q?.name_pt || ""], preview: null, purge: true, busy: false });
    try {
      const { data } = await api.get(`/admin/quizzes/${id}/delete-preview`);
      setDelDialog((d) => (d && d.ids[0] === id ? { ...d, preview: data, purge: (data.questions_exclusive + data.files_exclusive) > 0 } : d));
    } catch { /* preview is optional */ }
  };
  const confirmDelete = async () => {
    const d = delDialog;
    if (!d) return;
    setDelDialog({ ...d, busy: true });
    try {
      let msg = "";
      if (d.ids.length === 1) {
        if (d.purge) {
          const { data } = await api.delete(`/admin/quizzes/${d.ids[0]}/purge`);
          msg = `Quiz eliminado (+ ${data.questions_deleted} pergunta(s) e ${data.files_deleted} imagem(ns) só dele)`;
        } else {
          await api.delete(`/admin/quizzes/${d.ids[0]}`);
          msg = "Quiz eliminado (perguntas ficam no arquivo)";
        }
        toast.success(msg);
      } else {
        const { data } = await api.post("/admin/quizzes/bulk", { ids: d.ids, action: "delete", purge: d.purge });
        toast.success(`${data.deleted} quiz(zes) eliminado(s)` + (d.purge ? ` (+ ${data.questions_deleted} pergunta(s) e ${data.files_deleted} imagem(ns) só deles)` : ""));
        (data.skipped || []).forEach((s) => toast.warning(`Não eliminado: ${s.name_pt || s.id} — ${s.reason}`));
      }
      setSelected((s) => s.filter((x) => !d.ids.includes(x)));
      setDelDialog(null);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Não foi possível eliminar");
      setDelDialog((x) => (x ? { ...x, busy: false } : x));
    }
  };
  const bulkSetActive = async (active) => {
    const ids = selected.filter((id) => quizzes.some((q) => q.id === id));
    if (!ids.length) return;
    setTransferBusy(active ? "on" : "off");
    try {
      const { data } = await api.post("/admin/quizzes/bulk", { ids, action: active ? "activate" : "deactivate" });
      toast.success(`${data.updated} quiz(zes) ${active ? "ligado(s)" : "desligado(s)"}`);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Não foi possível atualizar");
    } finally {
      setTransferBusy("");
    }
  };
  const bulkDelete = () => {
    const ids = selected.filter((id) => quizzes.some((q) => q.id === id));
    if (!ids.length) return;
    setDelDialog({ ids, names: ids.map((id) => quizzes.find((q) => q.id === id)?.name_pt || ""), preview: null, purge: false, busy: false });
  };

  return (
    <div data-testid="admin-quizzes-page">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A]">Quizzes</h1>
        <div className="flex flex-wrap items-center gap-2">
          {selected.length > 0 && (
            <button type="button" onClick={exportSelected} disabled={!!transferBusy} data-testid="quizzes-export-selected"
              className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-[#F08A1C] text-white text-sm font-semibold hover:bg-[#D97A12] disabled:opacity-50">
              <Download size={16} /> {transferBusy === "sel" ? "A exportar…" : `Exportar selecionados (${selected.length})`}
            </button>
          )}
          <button type="button" onClick={exportAll} disabled={!!transferBusy || quizzes.length === 0} data-testid="quizzes-export-all"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white border border-[#10609F]/30 text-[#10609F] text-sm font-semibold hover:bg-[#10609F]/5 disabled:opacity-50">
            <Download size={16} /> {transferBusy === "all" ? "A exportar…" : "Exportar todos"}
          </button>
          <button type="button" onClick={() => importRef.current?.click()} disabled={!!transferBusy} data-testid="quizzes-import-btn"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-[#10609F] text-white text-sm font-semibold hover:bg-[#0C4E82] disabled:opacity-50">
            <Upload size={16} /> {transferBusy === "import" ? "A importar…" : "Importar"}
          </button>
          <input ref={importRef} type="file" accept=".json,application/json" className="hidden" data-testid="quizzes-import-input"
            onChange={(e) => importFile(e.target.files?.[0])} />
        </div>
      </div>
      <p className="-mt-4 mb-6 text-xs text-[#0B1D3A]/55">Exportar cria um ficheiro com o quiz completo (definições, perguntas e imagens), para guardar ou passar para outro site (ex.: da pré-visualização para o site publicado). Importar cria sempre uma <b>cópia nova</b>, inativa, sem alterar os quizzes existentes.</p>
      {selected.length > 0 && (
        <div className="mb-6 flex flex-wrap items-center gap-2 rounded-2xl bg-[#10609F]/[0.06] border border-[#10609F]/15 px-4 py-3" data-testid="quizzes-bulk-bar">
          <span className="text-sm font-semibold text-[#10609F] mr-2">{selected.length} selecionado(s):</span>
          <button type="button" onClick={() => bulkSetActive(true)} disabled={!!transferBusy} data-testid="quizzes-bulk-activate"
            className="px-3 py-1.5 rounded-full bg-[#6FAF80] text-white text-xs font-semibold hover:bg-[#5E9E70] disabled:opacity-50">{transferBusy === "on" ? "…" : "Ligar"}</button>
          <button type="button" onClick={() => bulkSetActive(false)} disabled={!!transferBusy} data-testid="quizzes-bulk-deactivate"
            className="px-3 py-1.5 rounded-full bg-[#0B1D3A]/70 text-white text-xs font-semibold hover:bg-[#0B1D3A] disabled:opacity-50">{transferBusy === "off" ? "…" : "Desligar"}</button>
          <button type="button" onClick={bulkDelete} disabled={!!transferBusy} data-testid="quizzes-bulk-delete"
            className="px-3 py-1.5 rounded-full bg-red-600 text-white text-xs font-semibold hover:bg-red-700 disabled:opacity-50 inline-flex items-center gap-1"><Trash2 size={13} /> Eliminar</button>
          <button type="button" onClick={() => setSelected([])} className="ml-auto text-xs text-[#0B1D3A]/60 hover:text-[#0B1D3A]" data-testid="quizzes-bulk-clear">Limpar seleção</button>
        </div>
      )}
      {delDialog && (
        <div className="fixed inset-0 z-[200] bg-black/40 flex items-center justify-center p-4" data-testid="quiz-delete-dialog" onClick={() => !delDialog.busy && setDelDialog(null)}>
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <h3 className="font-outfit text-xl font-bold text-[#0B1D3A]">
              {delDialog.ids.length === 1 ? "Eliminar quiz" : `Eliminar ${delDialog.ids.length} quizzes`}
            </h3>
            <p className="text-sm text-[#0B1D3A]/70 mt-1 break-words">{delDialog.names.filter(Boolean).join(", ")}</p>
            <p className="text-sm text-[#0B1D3A]/70 mt-3">São apagados também as credenciais, inscrições e resultados {delDialog.ids.length === 1 ? "deste quiz" : "destes quizzes"}.</p>
            {delDialog.ids.length === 1 && (
              <div className="mt-3 rounded-xl bg-[#F8FAFC] border border-[#0B1D3A]/5 p-3 text-sm text-[#0B1D3A]/80" data-testid="quiz-delete-preview">
                {!delDialog.preview ? "A verificar perguntas e imagens…" : (
                  <>
                    <b>{delDialog.preview.questions_total}</b> pergunta(s): <b data-testid="del-q-exclusive">{delDialog.preview.questions_exclusive}</b> só deste quiz
                    {delDialog.preview.questions_shared > 0 && <>, <b>{delDialog.preview.questions_shared}</b> usada(s) também noutros quizzes (ficam)</>}
                    . <b data-testid="del-f-exclusive">{delDialog.preview.files_exclusive}</b> imagem(ns) só dele.
                  </>
                )}
              </div>
            )}
            <label className="mt-4 flex items-start gap-2 text-sm font-semibold text-[#0B1D3A] cursor-pointer">
              <input type="checkbox" checked={delDialog.purge} onChange={(e) => setDelDialog({ ...delDialog, purge: e.target.checked })}
                className="mt-0.5 h-4 w-4 accent-red-600" data-testid="quiz-delete-purge" />
              <span>Apagar também as perguntas e imagens que só {delDialog.ids.length === 1 ? "este quiz usa" : "estes quizzes usam"}
                <span className="block font-normal text-xs text-[#0B1D3A]/55">Perguntas usadas noutros quizzes e imagens usadas noutros sítios do site nunca são apagadas. Sem esta opção, as perguntas ficam no arquivo de perguntas.</span>
              </span>
            </label>
            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={() => setDelDialog(null)} disabled={delDialog.busy} className="px-4 py-2 rounded-full bg-[#0B1D3A]/5 text-sm font-semibold" data-testid="quiz-delete-cancel">Cancelar</button>
              <button type="button" onClick={confirmDelete} disabled={delDialog.busy} className="px-4 py-2 rounded-full bg-red-600 text-white text-sm font-semibold hover:bg-red-700 disabled:opacity-60 inline-flex items-center gap-1" data-testid="quiz-delete-confirm">
                <Trash2 size={15} /> {delDialog.busy ? "A eliminar…" : "Eliminar"}
              </button>
            </div>
          </div>
        </div>
      )}

      <form onSubmit={submit} className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 mb-6 space-y-3" data-testid="quiz-form">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <input placeholder="Nome (PT)" value={form.name_pt} onChange={(e) => setForm({ ...form, name_pt: e.target.value })} required className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-name-pt-input" />
          <input placeholder="Nome (BR) — opcional" value={form.name_br || ""} onChange={(e) => setForm({ ...form, name_br: e.target.value })} className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-name-br-input" />
          <input placeholder="Name (EN)" value={form.name_en} onChange={(e) => setForm({ ...form, name_en: e.target.value })} required className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-name-en-input" />
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <label className="text-xs font-semibold text-[#0B1D3A]/70">Tipo
            <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-normal" data-testid="quiz-type-select">
              <option value="training">Treino</option>
              <option value="competition">Concurso</option>
              <option value="second_life">Segunda Vida</option>
            </select>
          </label>
          <label className="text-xs font-semibold text-[#0B1D3A]/70">Tempo total (s)
            <input type="number" min="10" value={form.global_time_seconds} onChange={(e) => setForm({ ...form, global_time_seconds: parseInt(e.target.value) || 0 })} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-normal" data-testid="quiz-global-time-input" />
          </label>
          <label className="text-xs font-semibold text-[#0B1D3A]/70">Penalização por erro (s)
            <input type="number" min="0" value={form.penalty_seconds ?? 90} onChange={(e) => setForm({ ...form, penalty_seconds: parseInt(e.target.value) || 0 })} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-normal" data-testid="quiz-penalty-input" />
          </label>
          <label className="text-xs font-semibold text-[#0B1D3A]/70">Ordem das perguntas
            <select value={form.question_order} onChange={(e) => setForm({ ...form, question_order: e.target.value })} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-normal" data-testid="quiz-question-order-select">
              <option value="created">Por ordem de criação</option>
              <option value="random">Aleatório</option>
            </select>
          </label>
          <label className="text-xs font-semibold text-[#0B1D3A]/70">N.º de questões por jogo
            <input type="number" min="0" value={form.questions_count ?? 0} onChange={(e) => setForm({ ...form, questions_count: Math.max(0, parseInt(e.target.value) || 0) })} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-normal" data-testid="quiz-questions-count-input" />
            <span className="block mt-1 font-normal text-[10px] text-[#0B1D3A]/50">0 = todas. Se houver mais, são sorteadas ao começar.</span>
          </label>
          <label className="text-xs font-semibold text-[#0B1D3A]/70">Ordem (apresentação)
            <input type="number" value={form.order} onChange={(e) => setForm({ ...form, order: parseInt(e.target.value) || 0 })} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-normal" data-testid="quiz-order-input" />
          </label>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 items-end">
          <label className="text-xs font-semibold text-[#0B1D3A]/70">Preço (EUR)
            <input type="number" step="0.01" min="0" value={form.price_eur} onChange={(e) => setForm({ ...form, price_eur: parseFloat(e.target.value) || 0 })} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-normal" data-testid="quiz-price-eur-input" />
          </label>
          <label className="text-xs font-semibold text-[#0B1D3A]/70">PDF da prova
            <div className="flex items-center gap-2 mt-1">
              <input type="file" accept="application/pdf" onChange={(e) => e.target.files?.[0] && uploadPdf(e.target.files[0])} className="text-xs font-normal" data-testid="quiz-pdf-input" />
              {form.pdf_path && <a href={`${backendUrl}/api/files/${form.pdf_path}`} target="_blank" rel="noreferrer" className="text-xs text-[#005F73] underline whitespace-nowrap">Ver</a>}
            </div>
          </label>
          <label className="flex items-center gap-2 text-xs font-semibold text-[#0B1D3A]/70 pb-2">
            <input type="checkbox" checked={form.active} onChange={(e) => setForm({ ...form, active: e.target.checked })} data-testid="quiz-active-check" /> Ativo
          </label>
        </div>
        {form.type === "competition" && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 items-center rounded-xl border border-[#0B1D3A]/10 p-3" data-testid="quiz-ranking-config">
            <label className="flex items-center gap-2 text-xs font-semibold text-[#0B1D3A]/70">
              <input type="checkbox" checked={form.ranking_enabled !== false} onChange={(e) => setForm({ ...form, ranking_enabled: e.target.checked })} data-testid="quiz-ranking-enabled-check" /> Ranking público ativo (para este concurso)
            </label>
            <label className="text-xs font-semibold text-[#0B1D3A]/70">Nº de alunos no ranking
              <select value={String(form.ranking_top_n ?? 10)} disabled={form.ranking_enabled === false} onChange={(e) => setForm({ ...form, ranking_top_n: parseInt(e.target.value, 10) })} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-normal disabled:opacity-50" data-testid="quiz-ranking-topn-select">
                <option value="10">Top 10</option>
                <option value="20">Top 20</option>
                <option value="50">Top 50</option>
                <option value="100">Top 100</option>
                <option value="0">Todos</option>
              </select>
            </label>
          </div>
        )}
        <div className="rounded-xl border border-[#0B1D3A]/10 p-3 space-y-2" data-testid="quiz-icon-config">
          <p className="text-xs font-semibold text-[#0B1D3A]/70">Ícone do botão (cada prova pode ter um ícone e cor diferentes)</p>
          <div className="flex flex-wrap items-center gap-2">
            {QUIZ_ICON_OPTIONS.map((name) => {
              const Ic = QUIZ_ICONS[name];
              const selected = (form.icon || "play") === name;
              return (
                <button key={name} type="button" onClick={() => setForm({ ...form, icon: name })} data-testid={`quiz-icon-${name}`}
                  className={`h-10 w-10 inline-flex items-center justify-center rounded-xl border-2 transition ${selected ? "border-[#FF6B6B] bg-[#FF6B6B]/10" : "border-[#0B1D3A]/10 hover:border-[#0B1D3A]/30"}`}>
                  <Ic size={18} className="text-[#0B1D3A]" />
                </button>
              );
            })}
          </div>
          <div className="flex items-center gap-3 pt-1">
            <label className="flex items-center gap-2 text-xs font-semibold text-[#0B1D3A]/70">Cor do ícone
              <ColorField value={form.icon_color || "#FF6B6B"} onChange={(e) => setForm({ ...form, icon_color: e.target.value })} className="h-9 w-14 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-icon-color" />
            </label>
            {form.icon_color && <button type="button" onClick={() => setForm({ ...form, icon_color: "" })} className="text-xs text-[#0B1D3A]/50 underline" data-testid="quiz-icon-color-auto">Cor automática (diferente por botão)</button>}
            <span className="inline-flex h-10 w-10 items-center justify-center rounded-2xl ml-auto" style={{ background: form.icon_color || "#FF6B6B", boxShadow: `0 4px 0 ${darkenHex(form.icon_color || "#FF6B6B")}` }} data-testid="quiz-icon-preview">
              {(() => { const Ic = QUIZ_ICONS[form.icon || "play"]; return <Ic size={18} className="text-white" />; })()}
            </span>
          </div>
          <p className="text-[11px] text-[#0B1D3A]/45">Deixe a cor vazia ("automática") para que cada prova use uma cor distinta da paleta.</p>
        </div>

        <button type="submit" className="bg-[#0B1D3A] text-white rounded-lg font-bold inline-flex items-center justify-center gap-2 px-5 py-2.5" data-testid="quiz-submit-btn">
          <Plus size={16} /> {editingId ? "Atualizar" : "Criar"}
        </button>
      </form>

      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-x-auto">
        <table className="w-full text-sm min-w-[920px]">
          <thead className="bg-[#F8FAFC] text-[#0B1D3A]/70">
            <tr>
              <th className="pl-3 pr-0 py-3 w-6" aria-label="Arrastar para reordenar" />
              <th className="px-3 py-3 w-8">
                <input type="checkbox" checked={allSel} onChange={toggleAll} disabled={quizzes.length === 0}
                  aria-label="Selecionar todos" data-testid="quizzes-select-all" className="h-4 w-4 accent-[#10609F]" />
              </th>
              <th className="text-left px-4 py-3 font-semibold">Nome</th>
              <th className="text-left px-4 py-3 font-semibold">Tipo</th>
              <th className="text-left px-4 py-3 font-semibold">Tempo</th>
              <th className="text-left px-4 py-3 font-semibold">Penalização</th>
              <th className="text-left px-4 py-3 font-semibold">Ativo</th>
              <th className="text-left px-4 py-3 font-semibold">Ordem</th>
              <th className="text-left px-4 py-3 font-semibold">PDF</th>
              <th className="text-right px-4 py-3 font-semibold">Ações</th>
            </tr>
          </thead>
          <tbody>
            {quizzes.map((q, idx) => (
              <tr key={q.id}
                className={`border-t border-[#0B1D3A]/5 transition-colors ${dragId === q.id ? "bg-[#F08A1C]/10 opacity-70" : selected.includes(q.id) ? "bg-[#10609F]/[0.04]" : ""}`}
                data-testid={`quiz-row-${q.id}`}
                draggable={armedId === q.id}
                onDragStart={(e) => onDragStart(e, q.id)}
                onDragOver={(e) => onDragOverRow(e, q.id)}
                onDrop={(e) => e.preventDefault()}
                onDragEnd={onDragEnd}>
                <td className="pl-3 pr-0 py-3">
                  <span
                    className="inline-flex cursor-grab active:cursor-grabbing text-[#0B1D3A]/35 hover:text-[#10609F] p-1 -m-1 select-none"
                    title="Arraste para mudar a ordem"
                    onMouseDown={() => setArmedId(q.id)}
                    onMouseUp={() => !dragId && setArmedId(null)}
                    data-testid={`quiz-drag-${q.id}`}
                  >
                    <GripVertical size={16} />
                  </span>
                </td>
                <td className="px-3 py-3">
                  <input type="checkbox" checked={selected.includes(q.id)} onChange={() => toggleSel(q.id)}
                    aria-label={`Selecionar ${q.name_pt}`} data-testid={`quiz-select-${q.id}`} className="h-4 w-4 accent-[#10609F]" />
                </td>
                <td className="px-4 py-3 font-medium text-[#0B1D3A]">{q.name_pt} <span className="text-[#0B1D3A]/40">/ {q.name_en}</span></td>
                <td className="px-4 py-3">{q.type === "training" ? "Treino" : q.type === "second_life" ? "Segunda Vida" : "Concurso"}</td>
                <td className="px-4 py-3">{q.global_time_seconds ?? 300}s</td>
                <td className="px-4 py-3">{q.penalty_seconds ?? 90}s</td>
                <td className="px-4 py-3">{q.active ? "✓" : "✗"}</td>
                <td className="px-4 py-3">
                  <span className="inline-flex items-center gap-1">
                    <span className="w-5 text-center">{q.order || 0}</span>
                    <span className="inline-flex flex-col">
                      <button type="button" onClick={() => moveBy(q.id, -1)} disabled={idx === 0} aria-label="Subir" data-testid={`quiz-up-${q.id}`}
                        className="text-[#10609F]/70 hover:text-[#10609F] disabled:opacity-25 leading-none p-0.5"><ChevronUp size={17} /></button>
                      <button type="button" onClick={() => moveBy(q.id, 1)} disabled={idx === quizzes.length - 1} aria-label="Descer" data-testid={`quiz-down-${q.id}`}
                        className="text-[#10609F]/70 hover:text-[#10609F] disabled:opacity-25 leading-none p-0.5"><ChevronDown size={17} /></button>
                    </span>
                  </span>
                </td>
                <td className="px-4 py-3">
                  <div className="inline-flex gap-1.5">
                    <a href={`${backendUrl}/api/admin/quizzes/${q.id}/questions-pdf?lang=pt`} download className="px-2 py-1.5 rounded-md bg-[#FF6B6B]/10 text-[#FF6B6B] hover:bg-[#FF6B6B]/20 inline-flex items-center gap-1 text-xs font-semibold" data-testid={`quiz-pdf-pt-${q.id}`}>
                      <FileText size={14} /> PT
                    </a>
                    <a href={`${backendUrl}/api/admin/quizzes/${q.id}/questions-pdf?lang=br`} download className="px-2 py-1.5 rounded-md bg-[#2D9C5A]/10 text-[#2D9C5A] hover:bg-[#2D9C5A]/20 inline-flex items-center gap-1 text-xs font-semibold" data-testid={`quiz-pdf-br-${q.id}`}>
                      <FileText size={14} /> BR
                    </a>
                    <a href={`${backendUrl}/api/admin/quizzes/${q.id}/questions-pdf?lang=en`} download className="px-2 py-1.5 rounded-md bg-[#005F73]/10 text-[#005F73] hover:bg-[#005F73]/20 inline-flex items-center gap-1 text-xs font-semibold" data-testid={`quiz-pdf-en-${q.id}`}>
                      <FileText size={14} /> EN
                    </a>
                  </div>
                </td>
                <td className="px-4 py-3 text-right">
                  <div className="inline-flex gap-2">
                    <Link to={`/admin/quizzes/${q.id}/questions`} className="px-2 py-1.5 rounded-md bg-[#FF6B6B]/10 text-[#FF6B6B] hover:bg-[#FF6B6B]/20 inline-flex items-center gap-1 text-xs font-semibold">
                      <ListChecks size={14} /> Perguntas
                    </Link>
                    {q.type === "competition" && (
                      <>
                        <Link to={`/admin/quizzes/${q.id}/credentials`} className="px-2 py-1.5 rounded-md bg-[#005F73]/10 text-[#005F73] hover:bg-[#005F73]/20 inline-flex items-center gap-1 text-xs font-semibold">
                          <Key size={14} /> Credenciais
                        </Link>
                        <Link to={`/admin/quizzes/${q.id}/results`} className="px-2 py-1.5 rounded-md bg-[#FFD93D]/30 text-[#856404] hover:bg-[#FFD93D]/50 inline-flex items-center gap-1 text-xs font-semibold">
                          <Trophy size={14} /> Resultados
                        </Link>
                      </>
                    )}
                    <button onClick={() => edit(q)} data-testid={`quiz-edit-${q.id}`} className="px-2 py-1.5 rounded-md bg-[#0B1D3A]/5 hover:bg-[#0B1D3A]/10 inline-flex items-center gap-1 text-xs font-semibold"><Edit size={14} /> Editar</button>
                    <button onClick={() => duplicate(q)} disabled={!!transferBusy} data-testid={`quiz-duplicate-${q.id}`} className="px-2 py-1.5 rounded-md bg-[#6FAF80]/15 text-[#3F7D52] hover:bg-[#6FAF80]/25 inline-flex items-center gap-1 text-xs font-semibold disabled:opacity-50"><Copy size={14} /> {transferBusy === `dup-${q.id}` ? "…" : "Duplicar"}</button>
                    <button onClick={() => exportOne(q)} disabled={!!transferBusy} data-testid={`quiz-export-${q.id}`} className="px-2 py-1.5 rounded-md bg-[#10609F]/10 text-[#10609F] hover:bg-[#10609F]/20 inline-flex items-center gap-1 text-xs font-semibold disabled:opacity-50"><Download size={14} /> {transferBusy === q.id ? "…" : "Exportar"}</button>
                    <button onClick={() => remove(q.id)} data-testid={`quiz-delete-${q.id}`} className="px-2 py-1.5 rounded-md bg-red-50 text-red-600 hover:bg-red-100 inline-flex items-center gap-1 text-xs font-semibold"><Trash2 size={14} /> Eliminar</button>
                  </div>
                </td>
              </tr>
            ))}
            {quizzes.length === 0 && (
              <tr><td colSpan="10" className="px-4 py-8 text-center text-[#0B1D3A]/50">Sem quizzes ainda. Cria o primeiro acima!</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
