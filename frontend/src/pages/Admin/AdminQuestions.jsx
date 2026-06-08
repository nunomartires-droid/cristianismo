import React, { useEffect, useState, useRef } from "react";
import { useParams, Link } from "react-router-dom";
import api from "../../lib/api";
import { toast } from "sonner";
import { Plus, Trash2, Upload, ArrowLeft } from "lucide-react";

const EMPTY = {
  image_path: "",
  question_pt: "",
  question_en: "",
  options_pt: ["", "", "", "", ""],
  options_en: ["", "", "", "", ""],
  correct_index: 0,
  max_time_seconds: 60,
  penalty_seconds: 10,
  order: 0,
};

export default function AdminQuestions() {
  const { quizId } = useParams();
  const [questions, setQuestions] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [editingId, setEditingId] = useState(null);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef(null);

  const load = async () => {
    const { data } = await api.get(`/quizzes/${quizId}/questions`);
    setQuestions(data || []);
  };
  useEffect(() => { load(); }, [quizId]);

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

  const setOpt = (lang, i, v) => {
    const key = lang === "pt" ? "options_pt" : "options_en";
    const arr = [...form[key]];
    arr[i] = v;
    setForm({ ...form, [key]: arr });
  };

  const backendUrl = process.env.REACT_APP_BACKEND_URL;

  return (
    <div data-testid="admin-questions-page">
      <Link to="/admin/quizzes" className="inline-flex items-center gap-1 text-sm text-[#0B1D3A]/60 mb-4"><ArrowLeft size={14}/> Voltar</Link>
      <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A] mb-6">Perguntas</h1>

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

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <textarea placeholder="Pergunta (PT)" value={form.question_pt} onChange={(e) => setForm({ ...form, question_pt: e.target.value })} required className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15" rows="2" data-testid="question-pt-input" />
          <textarea placeholder="Question (EN)" value={form.question_en} onChange={(e) => setForm({ ...form, question_en: e.target.value })} required className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15" rows="2" data-testid="question-en-input" />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-2">
            <p className="text-sm font-semibold">Opções (PT) - escolhe a correta</p>
            {form.options_pt.map((opt, i) => (
              <div key={i} className="flex items-center gap-2">
                <input type="radio" name="correct" checked={form.correct_index === i} onChange={() => setForm({ ...form, correct_index: i })} data-testid={`correct-radio-${i}`} />
                <input value={opt} onChange={(e) => setOpt("pt", i, e.target.value)} required placeholder={`Opção ${String.fromCharCode(65 + i)}`} className="flex-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid={`option-pt-${i}`} />
              </div>
            ))}
          </div>
          <div className="space-y-2">
            <p className="text-sm font-semibold">Options (EN)</p>
            {form.options_en.map((opt, i) => (
              <input key={i} value={opt} onChange={(e) => setOpt("en", i, e.target.value)} required placeholder={`Option ${String.fromCharCode(65 + i)}`} className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid={`option-en-${i}`} />
            ))}
          </div>
        </div>

        <div className="grid grid-cols-3 gap-3">
          <label className="text-sm">Tempo máx (s)<input type="number" value={form.max_time_seconds} onChange={(e) => setForm({ ...form, max_time_seconds: parseInt(e.target.value) || 0 })} className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15 mt-1" /></label>
          <label className="text-sm">Penalização (s)<input type="number" value={form.penalty_seconds} onChange={(e) => setForm({ ...form, penalty_seconds: parseInt(e.target.value) || 0 })} className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15 mt-1" /></label>
          <label className="text-sm">Ordem<input type="number" value={form.order} onChange={(e) => setForm({ ...form, order: parseInt(e.target.value) || 0 })} className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15 mt-1" /></label>
        </div>

        <button type="submit" className="bg-[#0B1D3A] text-white rounded-lg font-bold inline-flex items-center gap-2 px-5 py-2.5" data-testid="question-submit-btn">
          <Plus size={16} /> {editingId ? "Atualizar pergunta" : "Adicionar pergunta"}
        </button>
      </form>

      <div className="space-y-3">
        {questions.map((q, idx) => (
          <div key={q.id} className="rounded-xl bg-white p-4 border border-[#0B1D3A]/5 flex items-center gap-4">
            {q.image_path && <img src={`${backendUrl}/api/files/${q.image_path}`} alt="" className="h-14 w-14 object-cover rounded-lg" />}
            <div className="flex-1 min-w-0">
              <p className="font-semibold text-[#0B1D3A] truncate">{idx + 1}. {q.question_pt}</p>
              <p className="text-xs text-[#0B1D3A]/60">Correta: {String.fromCharCode(65 + q.correct_index)} • Penalização {q.penalty_seconds}s</p>
            </div>
            <button onClick={() => edit(q)} className="text-xs px-3 py-1.5 rounded-md bg-[#0B1D3A]/5">Editar</button>
            <button onClick={() => remove(q.id)} className="text-xs px-3 py-1.5 rounded-md bg-red-50 text-red-600"><Trash2 size={14} /></button>
          </div>
        ))}
        {questions.length === 0 && <p className="text-sm text-[#0B1D3A]/50">Sem perguntas ainda.</p>}
      </div>
    </div>
  );
}
