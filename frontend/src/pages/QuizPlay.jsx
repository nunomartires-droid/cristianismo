import React, { useEffect, useState, useRef, useCallback } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api from "../lib/api";
import { useApp } from "../contexts/AppContext";
import { toast } from "sonner";

export default function QuizPlay() {
  const { mode, quizId } = useParams();
  const navigate = useNavigate();
  const { t, lang } = useApp();
  const [questions, setQuestions] = useState([]);
  const [idx, setIdx] = useState(0);
  const [penaltyTotal, setPenaltyTotal] = useState(0);
  const [wrongAttempts, setWrongAttempts] = useState(0);
  const [startTime, setStartTime] = useState(null);
  const [shake, setShake] = useState(false);
  const [loading, setLoading] = useState(true);
  const finishedRef = useRef(false);

  useEffect(() => {
    api
      .get(`/quizzes/${quizId}/questions`, { params: { randomize: mode === "competition" } })
      .then((r) => {
        setQuestions(r.data || []);
        setStartTime(Date.now());
        setLoading(false);
      })
      .catch(() => {
        toast.error(lang === "pt" ? "Quiz não encontrado" : "Quiz not found");
        navigate("/");
      });
  }, [quizId, mode, navigate, lang]);

  const finishQuiz = useCallback(
    async () => {
      if (finishedRef.current) return;
      finishedRef.current = true;
      const resolution = (Date.now() - startTime) / 1000;
      const participantId = sessionStorage.getItem("participant_id");
      const participantName = sessionStorage.getItem("participant_name");
      try {
        await api.post("/play/submit", {
          quiz_id: quizId,
          participant_id: mode === "competition" ? participantId : null,
          participant_name: mode === "training" ? (participantName || "") : null,
          resolution_seconds: resolution,
          penalty_seconds: penaltyTotal,
          wrong_attempts: wrongAttempts,
        });
      } catch (e) {
        console.error(e);
      }
      sessionStorage.setItem(
        "last_result",
        JSON.stringify({
          resolution,
          penalty: penaltyTotal,
          final: resolution + penaltyTotal,
          wrong: wrongAttempts,
          quizId,
          mode,
        })
      );
      navigate("/complete");
    },
    [startTime, penaltyTotal, wrongAttempts, quizId, mode, navigate]
  );

  const onAnswer = (optIdx) => {
    const q = questions[idx];
    if (optIdx === q.correct_index) {
      if (idx + 1 >= questions.length) {
        finishQuiz();
      } else {
        setIdx(idx + 1);
      }
    } else {
      setPenaltyTotal((p) => p + (q.penalty_seconds || 10));
      setWrongAttempts((w) => w + 1);
      setShake(true);
      setTimeout(() => setShake(false), 500);
      toast.error(t("quiz_wrong"));
    }
  };

  if (loading) {
    return <div className="text-center pt-20 font-fredoka text-2xl">{t("loading")}</div>;
  }
  if (questions.length === 0) {
    return (
      <div className="max-w-2xl mx-auto px-6 pt-20 text-center">
        <p className="font-fredoka text-2xl text-[#0B1D3A]">
          {lang === "pt" ? "Este quiz ainda não tem perguntas." : "This quiz has no questions yet."}
        </p>
        <button onClick={() => navigate("/")} className="mt-6 px-6 py-3 rounded-full bg-[#0B1D3A] text-white font-bold">
          {t("back")}
        </button>
      </div>
    );
  }

  const q = questions[idx];
  const opts = lang === "pt" ? q.options_pt : q.options_en;
  const questionText = lang === "pt" ? q.question_pt : q.question_en;
  const backendUrl = process.env.REACT_APP_BACKEND_URL;
  const imageUrl = q.image_path ? `${backendUrl}/api/files/${q.image_path}` : null;
  const progress = ((idx + 1) / questions.length) * 100;

  return (
    <div className={`max-w-3xl mx-auto px-6 md:px-10 pt-6 pb-20 ${shake ? "animate-pulse" : ""}`} data-testid="quiz-play-page">
      {/* Progress */}
      <div className="mb-6">
        <div className="flex justify-between font-nunito text-sm font-bold text-[#0B1D3A]/70 mb-2">
          <span>{t("quiz_question")} {idx + 1} {t("quiz_of")} {questions.length}</span>
          <span>{Math.round(progress)}%</span>
        </div>
        <div className="h-3 rounded-full bg-[#0B1D3A]/10 overflow-hidden" data-testid="quiz-timer-bar">
          <div className="h-full bg-[#FF6B6B] transition-all duration-500" style={{ width: `${progress}%` }} />
        </div>
      </div>

      {/* Image */}
      {imageUrl && (
        <div className="rounded-3xl overflow-hidden bg-white shadow-[0_12px_40px_-10px_rgba(11,29,58,0.15)] border border-[#0B1D3A]/5 mb-6">
          <img src={imageUrl} alt="" className="w-full max-h-[36vh] object-contain bg-[#FDFBF7]" />
        </div>
      )}

      {/* Question */}
      <h2 className="font-fredoka text-2xl md:text-3xl font-bold text-[#0B1D3A] mb-6 text-center" data-testid="quiz-question-text">
        {questionText}
      </h2>

      {/* Options */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 md:gap-4">
        {opts.map((opt, i) => (
          <button
            key={i}
            onClick={() => onAnswer(i)}
            data-testid={`quiz-answer-option-${i}`}
            className="rounded-2xl bg-white border-2 border-[#0B1D3A]/10 hover:border-[#005F73] hover:-translate-y-0.5 transition-all px-5 py-4 text-left font-fredoka text-lg font-semibold text-[#0B1D3A] shadow-[0_4px_0_rgba(11,29,58,0.08)]"
          >
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-[#FFD93D] text-[#0B1D3A] font-bold mr-3">
              {String.fromCharCode(65 + i)}
            </span>
            {opt}
          </button>
        ))}
      </div>
    </div>
  );
}
