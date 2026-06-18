import React, { useEffect, useState, useCallback } from "react";
import api from "../../lib/api";
import { Activity, Database, Users, ListChecks, Clock, RefreshCw, AlertTriangle } from "lucide-react";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";

const fmtSec = (s) => (s == null ? "—" : `${Number(s).toFixed(1)}s`);

const StatCard = ({ icon: Icon, label, value, sub, color, testid }) => (
  <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5" data-testid={testid}>
    <Icon className={color} size={22} />
    <p className="text-3xl font-outfit font-bold mt-3 text-[#0B1D3A] tabular-nums">{value}</p>
    <p className="text-sm text-[#0B1D3A]/60">{label}</p>
    {sub && <p className="text-xs text-[#0B1D3A]/40 mt-1">{sub}</p>}
  </div>
);

export default function AdminMetrics() {
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [auto, setAuto] = useState(true);
  const [updatedAt, setUpdatedAt] = useState(null);

  const load = useCallback(async () => {
    try {
      const r = await api.get("/admin/metrics");
      setData(r.data);
      setErr("");
      setUpdatedAt(new Date());
    } catch (e) {
      setErr("Não foi possível carregar as métricas.");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!auto) return;
    const id = setInterval(load, 10000); // refresh every 10s
    return () => clearInterval(id);
  }, [auto, load]);

  const pingColor = !data?.db?.ok
    ? "text-[#E63946]"
    : data.db.ping_ms < 50
    ? "text-[#2D6A4F]"
    : data.db.ping_ms < 200
    ? "text-[#FF9F1C]"
    : "text-[#E63946]";

  return (
    <div data-testid="admin-metrics">
      <div className="flex items-center justify-between flex-wrap gap-3 mb-2">
        <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A]">Health &amp; Métricas</h1>
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-2 text-sm text-[#0B1D3A]/70 cursor-pointer">
            <input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)}
              className="h-4 w-4 accent-[#005F73]" data-testid="metrics-autorefresh" />
            Atualização automática (10s)
          </label>
          <button onClick={load} data-testid="metrics-refresh-btn"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#0B1D3A] text-white text-sm font-medium hover:bg-[#0B1D3A]/90 transition">
            <RefreshCw size={16} /> Atualizar
          </button>
        </div>
      </div>
      <p className="text-[#0B1D3A]/60 mb-6">
        Monitorização ao vivo da aplicação{updatedAt ? ` — atualizado às ${updatedAt.toLocaleTimeString()}` : ""}
      </p>

      {err && (
        <div className="rounded-xl bg-[#E63946]/10 border border-[#E63946]/30 text-[#E63946] px-4 py-3 mb-6 flex items-center gap-2" data-testid="metrics-error">
          <AlertTriangle size={18} /> {err}
        </div>
      )}

      {!data ? (
        <p className="text-[#0B1D3A]/50">A carregar…</p>
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
            <StatCard testid="metric-db" icon={Database} color={pingColor}
              label="Base de dados" value={data.db.ok ? `${data.db.ping_ms} ms` : "OFFLINE"}
              sub={data.db.ok ? "Latência do ping" : "Sem ligação"} />
            <StatCard testid="metric-active-5m" icon={Activity} color="text-[#FF6B6B]"
              label="Provas (últimos 5 min)" value={data.activity.last_5m} sub="Submissões recentes" />
            <StatCard testid="metric-active-1h" icon={Clock} color="text-[#005F73]"
              label="Provas (última hora)" value={data.activity.last_1h} />
            <StatCard testid="metric-active-24h" icon={Clock} color="text-[#2D6A4F]"
              label="Provas (24 h)" value={data.activity.last_24h} />
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            <StatCard testid="metric-total-parts" icon={Users} color="text-[#FF6B6B]"
              label="Participações totais" value={data.totals.participations} />
            <StatCard testid="metric-total-creds" icon={Users} color="text-[#005F73]"
              label="Credenciais" value={data.totals.credentials} />
            <StatCard testid="metric-total-enroll" icon={ListChecks} color="text-[#2D6A4F]"
              label="Inscrições" value={data.totals.enrollments} />
            <StatCard testid="metric-total-quizzes" icon={ListChecks} color="text-[#FFB703]"
              label="Quizzes" value={data.totals.quizzes} />
          </div>

          <h2 className="font-outfit font-bold text-[#0B1D3A] mb-3">Submissões nas últimas 24 h (por hora)</h2>
          <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 p-4 mb-8" data-testid="metrics-timeline-chart">
            <ResponsiveContainer width="100%" height={240}>
              <AreaChart data={data.timeline || []} margin={{ top: 10, right: 10, left: -18, bottom: 0 }}>
                <defs>
                  <linearGradient id="subFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#FF6B6B" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="#FF6B6B" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#0B1D3A12" vertical={false} />
                <XAxis dataKey="hour" tick={{ fontSize: 11, fill: "#0B1D3A99" }} interval={2} tickLine={false} axisLine={false} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#0B1D3A99" }} tickLine={false} axisLine={false} width={36} />
                <Tooltip
                  contentStyle={{ borderRadius: 12, border: "1px solid #0B1D3A15", fontSize: 13 }}
                  labelFormatter={(l) => `${l}`}
                  formatter={(v) => [v, "Submissões"]}
                />
                <Area type="monotone" dataKey="count" stroke="#FF6B6B" strokeWidth={2.5} fill="url(#subFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          <h2 className="font-outfit font-bold text-[#0B1D3A] mb-3">Por prova</h2>
          <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm" data-testid="metrics-per-quiz-table">
                <thead>
                  <tr className="bg-[#0B1D3A]/[0.03] text-[#0B1D3A]/60 text-left">
                    <th className="px-4 py-3 font-semibold">Prova</th>
                    <th className="px-4 py-3 font-semibold">Tipo</th>
                    <th className="px-4 py-3 font-semibold text-right">Credenciais</th>
                    <th className="px-4 py-3 font-semibold text-right">Participações</th>
                    <th className="px-4 py-3 font-semibold text-right">Concluídas</th>
                    <th className="px-4 py-3 font-semibold text-right">Tempo esgotado</th>
                    <th className="px-4 py-3 font-semibold text-right">Tempo médio</th>
                  </tr>
                </thead>
                <tbody>
                  {data.per_quiz.length === 0 && (
                    <tr><td colSpan={7} className="px-4 py-6 text-center text-[#0B1D3A]/40">Sem provas.</td></tr>
                  )}
                  {data.per_quiz.map((q) => (
                    <tr key={q.quiz_id} className="border-t border-[#0B1D3A]/5" data-testid={`metrics-row-${q.quiz_id}`}>
                      <td className="px-4 py-3 font-medium text-[#0B1D3A]">
                        {q.name_pt || q.quiz_id}
                        {q.active ? <span className="ml-2 text-[10px] px-2 py-0.5 rounded-full bg-[#2D6A4F]/10 text-[#2D6A4F]">ativa</span> : null}
                      </td>
                      <td className="px-4 py-3 text-[#0B1D3A]/60">{q.type}</td>
                      <td className="px-4 py-3 text-right tabular-nums">{q.credentials}</td>
                      <td className="px-4 py-3 text-right tabular-nums font-semibold">{q.participations}</td>
                      <td className="px-4 py-3 text-right tabular-nums text-[#2D6A4F]">{q.completed}</td>
                      <td className="px-4 py-3 text-right tabular-nums text-[#E63946]">{q.timed_out}</td>
                      <td className="px-4 py-3 text-right tabular-nums">{fmtSec(q.avg_seconds)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
