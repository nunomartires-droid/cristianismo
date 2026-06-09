import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../../lib/api";
import { toast } from "sonner";
import { Plus, Edit, Trash2, ListChecks, Key, Trophy } from "lucide-react";

export default function AdminQuizzes() {
  const [quizzes, setQuizzes] = useState([]);
  const [form, setForm] = useState({ name_pt: "", name_en: "", type: "training", active: true, order: 0, global_time_seconds: 300 });
  const [editingId, setEditingId] = useState(null);

  const load = async () => {
    const { data } = await api.get("/admin/quizzes");
    setQuizzes(data || []);
  };
  useEffect(() => { load(); }, []);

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
      setForm({ name_pt: "", name_en: "", type: "training", active: true, order: 0, global_time_seconds: 300 });
      setEditingId(null);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Erro");
    }
  };

  const edit = (q) => {
    setEditingId(q.id);
    setForm({ name_pt: q.name_pt, name_en: q.name_en, type: q.type, active: q.active, order: q.order || 0, global_time_seconds: q.global_time_seconds ?? 300 });
  };

  const remove = async (id) => {
    if (!window.confirm("Eliminar este quiz e todas as suas perguntas/credenciais/resultados?")) return;
    await api.delete(`/admin/quizzes/${id}`);
    toast.success("Eliminado");
    load();
  };

  return (
    <div data-testid="admin-quizzes-page">
      <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A] mb-6">Quizzes</h1>

      <form onSubmit={submit} className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 mb-6 grid grid-cols-1 md:grid-cols-8 gap-3" data-testid="quiz-form">
        <input
          placeholder="Nome (PT)"
          value={form.name_pt}
          onChange={(e) => setForm({ ...form, name_pt: e.target.value })}
          required
          className="md:col-span-2 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"
          data-testid="quiz-name-pt-input"
        />
        <input
          placeholder="Name (EN)"
          value={form.name_en}
          onChange={(e) => setForm({ ...form, name_en: e.target.value })}
          required
          className="md:col-span-2 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"
          data-testid="quiz-name-en-input"
        />
        <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })} className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-type-select">
          <option value="training">Treino</option>
          <option value="competition">Concurso</option>
        </select>
        <input
          type="number"
          min="10"
          placeholder="Tempo total (s)"
          title="Tempo total do quiz em segundos"
          value={form.global_time_seconds}
          onChange={(e) => setForm({ ...form, global_time_seconds: parseInt(e.target.value) || 0 })}
          className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15"
          data-testid="quiz-global-time-input"
        />
        <button type="submit" className="md:col-span-2 bg-[#0B1D3A] text-white rounded-lg font-bold inline-flex items-center justify-center gap-2 px-4 py-2" data-testid="quiz-submit-btn">
          <Plus size={16} /> {editingId ? "Atualizar" : "Criar"}
        </button>
      </form>

      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-[#F8FAFC] text-[#0B1D3A]/70">
            <tr>
              <th className="text-left px-4 py-3 font-semibold">Nome</th>
              <th className="text-left px-4 py-3 font-semibold">Tipo</th>
              <th className="text-left px-4 py-3 font-semibold">Tempo</th>
              <th className="text-left px-4 py-3 font-semibold">Ativo</th>
              <th className="text-left px-4 py-3 font-semibold">Ordem</th>
              <th className="text-right px-4 py-3 font-semibold">Ações</th>
            </tr>
          </thead>
          <tbody>
            {quizzes.map((q) => (
              <tr key={q.id} className="border-t border-[#0B1D3A]/5" data-testid={`quiz-row-${q.id}`}>
                <td className="px-4 py-3 font-medium text-[#0B1D3A]">{q.name_pt} <span className="text-[#0B1D3A]/40">/ {q.name_en}</span></td>
                <td className="px-4 py-3">{q.type === "training" ? "Treino" : "Concurso"}</td>
                <td className="px-4 py-3">{q.global_time_seconds ?? 300}s</td>
                <td className="px-4 py-3">{q.active ? "✓" : "✗"}</td>
                <td className="px-4 py-3">{q.order || 0}</td>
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
                    <button onClick={() => edit(q)} className="px-2 py-1.5 rounded-md bg-[#0B1D3A]/5 hover:bg-[#0B1D3A]/10 inline-flex items-center gap-1 text-xs"><Edit size={14} /></button>
                    <button onClick={() => remove(q.id)} className="px-2 py-1.5 rounded-md bg-red-50 text-red-600 hover:bg-red-100 inline-flex items-center gap-1 text-xs"><Trash2 size={14} /></button>
                  </div>
                </td>
              </tr>
            ))}
            {quizzes.length === 0 && (
              <tr><td colSpan="6" className="px-4 py-8 text-center text-[#0B1D3A]/50">Sem quizzes ainda. Cria o primeiro acima!</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
