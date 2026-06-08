import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../lib/api";
import { useApp } from "../contexts/AppContext";
import { toast } from "sonner";
import { LogIn } from "lucide-react";

export default function Compete() {
  const navigate = useNavigate();
  const { t, lang } = useApp();
  const [quizzes, setQuizzes] = useState([]);
  const [quizId, setQuizId] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [school, setSchool] = useState("");
  const [step, setStep] = useState(1); // 1 = login, 2 = name+school
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.get("/quizzes", { params: { type: "competition" } }).then((r) => {
      setQuizzes(r.data || []);
      if ((r.data || []).length > 0) setQuizId(r.data[0].id);
    });
  }, []);

  const doLogin = async (e) => {
    e.preventDefault();
    if (!quizId) {
      toast.error(lang === "pt" ? "Escolhe um concurso" : "Pick a contest");
      return;
    }
    setBusy(true);
    try {
      await api.post("/play/compete/login", { quiz_id: quizId, username, password });
      setStep(2);
    } catch (err) {
      toast.error(err.response?.data?.detail || "Erro");
    } finally {
      setBusy(false);
    }
  };

  const doStart = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      const { data } = await api.post("/play/compete/start", {
        quiz_id: quizId, username, name, school,
      });
      sessionStorage.setItem("participant_id", data.participant_id);
      sessionStorage.setItem("participant_name", name);
      navigate(`/play/competition/${quizId}`);
    } catch (err) {
      toast.error(err.response?.data?.detail || "Erro");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-xl mx-auto px-6 md:px-10 pt-10 pb-20" data-testid="compete-page">
      <h1 className="font-fredoka text-4xl md:text-5xl font-bold text-[#0B1D3A] mb-8">
        {t("compete_title")}
      </h1>

      <div className="rounded-3xl bg-white p-7 md:p-9 shadow-[0_12px_40px_-10px_rgba(11,29,58,0.15)] border border-[#0B1D3A]/5">
        {step === 1 ? (
          <form onSubmit={doLogin} className="space-y-4" data-testid="compete-login-form">
            <div>
              <label className="block font-nunito font-bold text-sm text-[#0B1D3A] mb-2">
                {lang === "pt" ? "Concurso" : "Contest"}
              </label>
              <select
                value={quizId}
                onChange={(e) => setQuizId(e.target.value)}
                className="w-full px-4 py-3 rounded-2xl border-2 border-[#0B1D3A]/10 focus:border-[#005F73] outline-none font-nunito"
                data-testid="compete-quiz-select"
              >
                {quizzes.length === 0 && <option>{lang === "pt" ? "Sem concursos ativos" : "No active contests"}</option>}
                {quizzes.map((q) => (
                  <option key={q.id} value={q.id}>{lang === "pt" ? q.name_pt : q.name_en}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block font-nunito font-bold text-sm text-[#0B1D3A] mb-2">{t("compete_username")}</label>
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                className="w-full px-4 py-3 rounded-2xl border-2 border-[#0B1D3A]/10 focus:border-[#005F73] outline-none font-nunito"
                data-testid="compete-username-input"
              />
            </div>
            <div>
              <label className="block font-nunito font-bold text-sm text-[#0B1D3A] mb-2">{t("compete_password")}</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full px-4 py-3 rounded-2xl border-2 border-[#0B1D3A]/10 focus:border-[#005F73] outline-none font-nunito"
                data-testid="compete-password-input"
              />
            </div>
            <button
              type="submit"
              disabled={busy}
              className="w-full inline-flex items-center justify-center gap-2 rounded-full bg-[#005F73] text-white font-fredoka font-bold text-lg py-4 shadow-[0_8px_0_#003847] active:translate-y-2 active:shadow-none transition-transform"
              data-testid="compete-login-btn"
            >
              <LogIn size={20} /> {t("compete_login")}
            </button>
          </form>
        ) : (
          <form onSubmit={doStart} className="space-y-4" data-testid="compete-info-form">
            <div>
              <label className="block font-nunito font-bold text-sm text-[#0B1D3A] mb-2">{t("compete_name")}</label>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                className="w-full px-4 py-3 rounded-2xl border-2 border-[#0B1D3A]/10 focus:border-[#005F73] outline-none font-nunito"
                data-testid="compete-name-input"
              />
            </div>
            <div>
              <label className="block font-nunito font-bold text-sm text-[#0B1D3A] mb-2">{t("compete_school")}</label>
              <input
                value={school}
                onChange={(e) => setSchool(e.target.value)}
                required
                className="w-full px-4 py-3 rounded-2xl border-2 border-[#0B1D3A]/10 focus:border-[#005F73] outline-none font-nunito"
                data-testid="compete-school-input"
              />
            </div>
            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-full bg-[#FF6B6B] text-white font-fredoka font-bold text-lg py-4 shadow-[0_8px_0_#C92A2A] active:translate-y-2 active:shadow-none transition-transform"
              data-testid="compete-start-btn"
            >
              {t("compete_start")}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
