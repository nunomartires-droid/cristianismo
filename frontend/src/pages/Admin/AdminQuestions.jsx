import React, { useEffect, useState, useRef } from "react";
import { useParams, Link } from "react-router-dom";
import api from "../../lib/api";
import { useApp } from "../../contexts/AppContext";
import { paletteFromColor } from "../../components/ClayCard";
import { toast } from "sonner";
import { Plus, Trash2, Upload, ArrowLeft, Eye, Copy, Power, X } from "lucide-react";

const clampN = (v, min, max, fb) => { const n = Number(v); return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : fb; };

const EMPTY = {
  image_path: "",
  question_pt: "",
  question_en: "",
  options_pt: ["", "", "", "", ""],
  options_en: ["", "", "", "", ""],
  options_br: ["", "", "", "", ""],
  correct_index: 0,
  max_time_seconds: 60,
  penalty_seconds: 10,
  order: 0,
  active: true,
};

export default function AdminQuestions() {
  const { quizId } = useParams();
  const { settingsRaw: settings } = useApp();
  const [questions, setQuestions] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [editingId, setEditingId] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [pvLang, setPvLang] = useState("pt");
  const [transLang, setTransLang] = useState("en");
  const [importOpen, setImportOpen] = useState(false);
  const [otherQuizzes, setOtherQuizzes] = useState([]);
  const [srcQuizId, setSrcQuizId] = useState("");
  const [srcQuestions, setSrcQuestions] = useState([]);
  const fileRef = useRef(null);

  const load = async () => {
    const { data } = await api.get(`/quizzes/${quizId}/questions`);
    setQuestions(data || []);
  };
  useEffect(() => { load(); }, [quizId]);

  const toggleActive = async (q) => {
    try {
      await api.put(`/admin/questions/${q.id}`, { active: q.active === false });
      load();
    } catch (e) {
      toast.error("Não foi possível alterar o estado");
    }
  };

  const openImport = async () => {
    try {
      const { data } = await api.get(`/admin/quizzes`);
      setOtherQuizzes((data || []).filter((qz) => qz.id !== quizId));
      setSrcQuizId("");
      setSrcQuestions([]);
      setImportOpen(true);
    } catch (e) {
      toast.error("Não foi possível carregar os quizzes");
    }
  };

  const pickSrcQuiz = async (qid) => {
    setSrcQuizId(qid);
    setSrcQuestions([]);
    if (!qid) return;
    try {
      const { data } = await api.get(`/quizzes/${qid}/questions`);
      setSrcQuestions(data || []);
    } catch (e) {
      toast.error("Não foi possível carregar as perguntas");
    }
  };

  const importQuestion = async (sourceId) => {
    try {
      await api.post(`/admin/quizzes/${quizId}/questions/import`, { source_question_id: sourceId });
      toast.success("Pergunta importada para este quiz");
      setImportOpen(false);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Falha ao importar");
    }
  };

  const upload = async (file) => {
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
      setForm((f) => ({ ...f, image_path: data.path }));
      toast.success("Imagem carregada");
    } catch (e) {
      toast.error(e.response?.data?.detail || "Upload falhou");
    } finally {
      setUploading(false);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    if (!form.image_path) {
      toast.error("Carrega uma imagem primeiro");
      return;
    }
    try {
      if (editingId) {
        await api.put(`/admin/questions/${editingId}`, form);
        toast.success("Pergunta atualizada");
      } else {
        await api.post(`/admin/quizzes/${quizId}/questions`, form);
        toast.success("Pergunta criada");
      }
      setForm(EMPTY);
      setEditingId(null);
      if (fileRef.current) fileRef.current.value = "";
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Erro");
    }
  };

  const remove = async (id) => {
    if (!window.confirm("Eliminar esta pergunta?")) return;
    await api.delete(`/admin/questions/${id}`);
    load();
  };

  const edit = (q) => {
    setEditingId(q.id);
    setForm({ ...EMPTY, ...q });
  };

  const setOpt = (lg, i, v) => {
    const key = `options_${lg}`;
    const arr = [...(form[key] || [])];
    while (arr.length < (form.options_pt || []).length) arr.push("");
    arr[i] = v;
    setForm({ ...form, [key]: arr });
  };

  const backendUrl = process.env.REACT_APP_BACKEND_URL;

  // Live preview using the global quiz appearance settings
  const pvWidthPct = clampN(settings?.quiz_image_width_pct, 20, 100, 70);
  const pvQuestionPx = clampN(settings?.quiz_question_text_px, 12, 48, 22);
  const pvAnswerPx = clampN(settings?.quiz_answer_text_px, 12, 36, 16);
  const pvAspect = settings?.quiz_image_aspect || "auto";
  const pvFit = settings?.quiz_image_fit === "cover" ? "cover" : "contain";
  const pvFixed = pvAspect !== "auto";
  const pvAnsFormat = settings?.quiz_answer_format || "soft";
  const pvAnsEffect = settings?.quiz_answer_effect || "lift";
  const pvAnsFont = settings?.quiz_answer_font || "fredoka";
  const pvAnsPalette = paletteFromColor(settings?.quiz_answer_color || "snow");
  const pvImageUrl = form.image_path ? `${backendUrl}/api/files/${form.image_path}` : null;
  const pvIsEn = pvLang === "en";
  const pvQuestionText = pvLang === "en" ? form.question_en : (pvLang === "br" ? (form.question_br || form.question_pt) : form.question_pt);
  const pvOptsSrc = pvLang === "en" ? (form.options_en || []) : (pvLang === "br" ? (form.options_pt || []).map((o, i) => (form.options_br && form.options_br[i]) || o) : (form.options_pt || []));
  const pvOptions = pvOptsSrc.map((o, i) => ({ o, i })).filter(({ o }) => o && String(o).trim());

  return (
    <div data-testid="admin-questions-page">
      <Link to="/admin/quizzes" className="inline-flex items-center gap-1 text-sm text-[#0B1D3A]/60 mb-4"><ArrowLeft size={14}/> Voltar</Link>
      <div className="flex items-center justify-between gap-3 mb-6 flex-wrap">
        <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A]">Perguntas</h1>
        <button type="button" onClick={openImport} data-testid="import-question-btn"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#005F73] text-white text-sm font-bold hover:bg-[#024a59] transition-colors">
          <Copy size={15} /> Usar pergunta de outro quiz
        </button>
      </div>

      <form onSubmit={submit} className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 mb-6 space-y-4">
        <div>
          <label className="block text-sm font-semibold mb-2">Imagem da pergunta</label>
          <div className="flex items-center gap-4">
            <input
              type="file"
              ref={fileRef}
              accept="image/*"
              onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
              className="text-sm"
              data-testid="question-image-input"
            />
            {uploading && <span className="text-sm text-[#0B1D3A]/60">A carregar...</span>}
            {form.image_path && (
              <img src={`${backendUrl}/api/files/${form.image_path}`} alt="" className="h-16 w-16 object-cover rounded-lg border" />
            )}
          </div>
        </div>

        <div className="flex items-center justify-between">
          <p className="text-xs text-[#0B1D3A]/50">PT é a base. A tradução (BR/EN) é opcional — se vazia, o site usa o PT.</p>
          <div className="inline-flex rounded-full border border-[#0B1D3A]/15 overflow-hidden text-xs font-bold" data-testid="question-trans-lang">
            {[["en", "EN"], ["br", "BR"]].map(([v, l]) => (
              <button key={v} type="button" onClick={() => setTransLang(v)} data-testid={`question-trans-lang-${v}`}
                className={`px-3 py-1 ${transLang === v ? "bg-[#005F73] text-white" : "bg-white text-[#0B1D3A]/60"}`}>{l}</button>
            ))}
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <textarea placeholder="Pergunta (PT)" value={form.question_pt} onChange={(e) => setForm({ ...form, question_pt: e.target.value })} required className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15" rows="2" data-testid="question-pt-input" />
          <textarea placeholder={`Pergunta (${transLang.toUpperCase()})`} value={form[`question_${transLang}`] || ""} onChange={(e) => setForm({ ...form, [`question_${transLang}`]: e.target.value })} required={transLang === "en"} className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15" rows="2" data-testid="question-en-input" />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-2">
            <p className="text-sm font-semibold">Opções (PT) - escolhe a correta</p>
            <p className="text-xs text-[#0B1D3A]/50">Deixa em branco as que não usares (mínimo 2 opções).</p>
            {form.options_pt.map((opt, i) => (
              <div key={i} className="flex items-center gap-2">
                <input type="radio" name="correct" checked={form.correct_index === i} onChange={() => setForm({ ...form, correct_index: i })} data-testid={`correct-radio-${i}`} />
                <input value={opt} onChange={(e) => setOpt("pt", i, e.target.value)} placeholder={`Opção ${String.fromCharCode(65 + i)} (opcional)`} className="flex-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid={`option-pt-${i}`} />
              </div>
            ))}
          </div>
          <div className="space-y-2">
            <p className="text-sm font-semibold">Opções ({transLang.toUpperCase()})</p>
            <p className="text-xs text-[#0B1D3A]/50">Deixa em branco para usar o PT.</p>
            {(form.options_pt || []).map((_, i) => (
              <input key={i} value={(form[`options_${transLang}`] || [])[i] || ""} onChange={(e) => setOpt(transLang, i, e.target.value)} placeholder={`Opção ${String.fromCharCode(65 + i)} (opcional)`} className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid={`option-en-${i}`} />
            ))}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3">
          <label className="text-sm">Penalização por erro (s)<input type="number" value={form.penalty_seconds} onChange={(e) => setForm({ ...form, penalty_seconds: parseInt(e.target.value) || 0 })} className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15 mt-1" /></label>
          <label className="text-sm">Ordem<input type="number" value={form.order} onChange={(e) => setForm({ ...form, order: parseInt(e.target.value) || 0 })} className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15 mt-1" /></label>
        </div>

        <label className="flex items-center gap-2.5 text-sm font-semibold text-[#0B1D3A] cursor-pointer select-none" data-testid="question-active-toggle">
          <input type="checkbox" checked={form.active !== false} onChange={(e) => setForm({ ...form, active: e.target.checked })} className="h-4 w-4 accent-[#2D9C5A]" />
          Pergunta ativa <span className="text-xs font-normal text-[#0B1D3A]/50">(só as perguntas ativas entram no jogo)</span>
        </label>

        <button type="submit" className="bg-[#0B1D3A] text-white rounded-lg font-bold inline-flex items-center gap-2 px-5 py-2.5" data-testid="question-submit-btn">
          <Plus size={16} /> {editingId ? "Atualizar pergunta" : "Adicionar pergunta"}
        </button>
      </form>

      {/* Live preview — how this question looks in the game (uses Aparência do Quiz settings) */}
      <div className="rounded-2xl bg-[#FDFBF7] p-4 sm:p-6 border border-[#0B1D3A]/10 mb-6" data-testid="question-game-preview">
        <div className="flex items-center justify-between mb-3">
          <span className="inline-flex items-center gap-1.5 text-xs font-bold text-[#0B1D3A]/45 uppercase tracking-wide">
            <Eye size={13} /> Pré-visualização no jogo
          </span>
          <div className="flex items-center gap-3">
            <div className="inline-flex rounded-full border border-[#0B1D3A]/15 overflow-hidden text-xs font-bold" data-testid="preview-lang-toggle">
              {["pt", "br", "en"].map((lg) => (
                <button key={lg} type="button" onClick={() => setPvLang(lg)} data-testid={`preview-lang-${lg}`}
                  className={`px-3 py-1 transition-colors ${pvLang === lg ? "bg-[#005F73] text-white" : "bg-white text-[#0B1D3A]/60 hover:text-[#0B1D3A]"}`}>
                  {lg.toUpperCase()}
                </button>
              ))}
            </div>
            <Link to="/admin/quiz-appearance" className="text-xs font-semibold text-[#005F73] hover:underline">Ajustar tamanhos</Link>
          </div>
        </div>

        {pvImageUrl ? (
          <div className="mx-auto rounded-3xl overflow-hidden bg-white shadow-[0_12px_40px_-10px_rgba(11,29,58,0.15)] border border-[#0B1D3A]/5 mb-5"
            style={{ width: `${pvWidthPct}%`, maxWidth: "100%", aspectRatio: pvFixed ? pvAspect.replace("/", " / ") : undefined }}>
            <img src={pvImageUrl} alt="" className={`bg-white ${pvFixed ? "w-full h-full" : "w-full h-auto"}`}
              style={{ objectFit: pvFit, maxHeight: pvFixed ? undefined : "40vh" }} />
          </div>
        ) : (
          <p className="text-center text-sm text-[#0B1D3A]/40 mb-5">Carrega uma imagem para a veres aqui.</p>
        )}

        <h2 className="font-fredoka font-bold text-[#0B1D3A] mb-5 text-center leading-snug" style={{ fontSize: `${pvQuestionPx}px` }} data-testid="preview-q-text">
          {pvQuestionText || (pvIsEn ? "Your question will appear here…" : "A tua pergunta aparecerá aqui…")}
        </h2>

        {pvOptions.length > 0 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {pvOptions.map(({ o, i }) => {
              const correct = form.correct_index === i;
              const vars = correct
                ? { "--btn-bg": "#2D9C5A", "--btn-dark": "#1f6e40", "--btn-text": "#FFFFFF" }
                : { "--btn-bg": pvAnsPalette.bg, "--btn-dark": pvAnsPalette.dark, "--btn-text": pvAnsPalette.text };
              return (
                <button key={i} type="button" style={{ fontSize: `${pvAnswerPx}px`, ...vars }}
                  className={`home-btn fmt-${pvAnsFormat} fx-${correct ? "none" : pvAnsEffect} px-5 py-4 font-${pvAnsFont} font-semibold`}>
                  <span className="relative z-[1] inline-flex h-8 w-8 items-center justify-center rounded-full font-bold mr-3 bg-white/25" style={{ color: "var(--btn-text)" }}>
                    {String.fromCharCode(65 + i)}
                  </span>
                  <span className="relative z-[1]">{o}</span>
                </button>
              );
            })}
          </div>
        )}
        <p className="text-[11px] text-[#0B1D3A]/40 mt-3 text-center">A opção verde é a resposta correta. Tamanhos definidos em <b>Aparência do Quiz</b>.</p>
      </div>

      <div className="space-y-3">
        {questions.map((q, idx) => {
          const isActive = q.active !== false;
          return (
          <div key={q.id} className={`rounded-xl bg-white p-4 border flex items-center gap-4 ${isActive ? "border-[#0B1D3A]/5" : "border-[#0B1D3A]/10 opacity-60"}`} data-testid={`question-row-${q.id}`}>
            {q.image_path && <img src={`${backendUrl}/api/files/${q.image_path}`} alt="" className="h-14 w-14 object-cover rounded-lg" />}
            <div className="flex-1 min-w-0">
              <p className="font-semibold text-[#0B1D3A] truncate">{idx + 1}. {q.question_pt}</p>
              <p className="text-xs text-[#0B1D3A]/60">Correta: {String.fromCharCode(65 + q.correct_index)} • Penalização {q.penalty_seconds}s</p>
            </div>
            <button onClick={() => toggleActive(q)} data-testid={`question-toggle-active-${q.id}`}
              className={`text-xs px-3 py-1.5 rounded-md inline-flex items-center gap-1.5 font-bold transition-colors ${isActive ? "bg-[#2D9C5A]/10 text-[#2D9C5A] hover:bg-[#2D9C5A]/20" : "bg-[#0B1D3A]/5 text-[#0B1D3A]/50 hover:bg-[#0B1D3A]/10"}`}>
              <Power size={13} /> {isActive ? "Ativa" : "Inativa"}
            </button>
            <button onClick={() => edit(q)} className="text-xs px-3 py-1.5 rounded-md bg-[#0B1D3A]/5">Editar</button>
            <button onClick={() => remove(q.id)} className="text-xs px-3 py-1.5 rounded-md bg-red-50 text-red-600"><Trash2 size={14} /></button>
          </div>
          );
        })}
        {questions.length === 0 && <p className="text-sm text-[#0B1D3A]/50">Sem perguntas ainda.</p>}
      </div>

      {importOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0B1D3A]/60 backdrop-blur-sm p-4" data-testid="import-question-modal" onClick={() => setImportOpen(false)}>
          <div className="bg-white rounded-2xl w-full max-w-2xl max-h-[85vh] overflow-y-auto shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between px-5 py-4 border-b border-[#0B1D3A]/10 sticky top-0 bg-white">
              <h3 className="font-outfit font-bold text-lg text-[#0B1D3A]">Usar pergunta de outro quiz</h3>
              <button onClick={() => setImportOpen(false)} data-testid="import-close-btn" className="p-1.5 rounded-lg hover:bg-[#0B1D3A]/5"><X size={18} /></button>
            </div>
            <div className="p-5 space-y-4">
              <label className="block text-sm font-semibold text-[#0B1D3A]">Escolhe o quiz de origem
                <select value={srcQuizId} onChange={(e) => pickSrcQuiz(e.target.value)} data-testid="import-quiz-select"
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm">
                  <option value="">— Seleciona um quiz —</option>
                  {otherQuizzes.map((qz) => (
                    <option key={qz.id} value={qz.id}>{qz.name_pt || qz.name_en || qz.id}</option>
                  ))}
                </select>
              </label>

              {srcQuizId && (
                <div className="space-y-2">
                  <p className="text-xs font-bold text-[#0B1D3A]/50 uppercase tracking-wide">Perguntas disponíveis</p>
                  {srcQuestions.length === 0 && <p className="text-sm text-[#0B1D3A]/50">Este quiz não tem perguntas.</p>}
                  {srcQuestions.map((sq, i) => (
                    <div key={sq.id} className="flex items-center gap-3 rounded-lg border border-[#0B1D3A]/10 p-2.5" data-testid={`import-source-question-${sq.id}`}>
                      {sq.image_path && <img src={`${backendUrl}/api/files/${sq.image_path}`} alt="" className="h-10 w-10 object-cover rounded-md" />}
                      <p className="flex-1 min-w-0 text-sm text-[#0B1D3A] truncate">{i + 1}. {sq.question_pt}</p>
                      <button onClick={() => importQuestion(sq.id)} data-testid={`import-do-${sq.id}`}
                        className="shrink-0 text-xs px-3 py-1.5 rounded-md bg-[#005F73] text-white font-bold inline-flex items-center gap-1.5 hover:bg-[#024a59]">
                        <Plus size={13} /> Importar
                      </button>
                    </div>
                  ))}
                </div>
              )}
              <p className="text-[11px] text-[#0B1D3A]/45">A pergunta é <b>copiada</b> para este quiz (cópia independente). Alterações posteriores não afetam o quiz de origem.</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
