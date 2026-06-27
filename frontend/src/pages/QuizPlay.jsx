import React, { useEffect, useState, useRef, useCallback } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api from "../lib/api";
import { useApp } from "../contexts/AppContext";
import { toast } from "sonner";
import { LogOut, Clock, FileText } from "lucide-react";
import { paletteFromColor } from "../components/ClayCard";

const QUESTION_FONT = { sm: "text-xl md:text-2xl", md: "text-2xl md:text-3xl", lg: "text-3xl md:text-4xl", xl: "text-4xl md:text-5xl" };
const IMAGE_MAX = { sm: "max-h-[24vh]", md: "max-h-[36vh]", lg: "max-h-[48vh]", xl: "max-h-[60vh]" };

const clampNum = (v, min, max, fallback) => {
  const n = Number(v);
  return Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : fallback;
};

export default function QuizPlay() {
  const { mode, quizId } = useParams();
  const navigate = useNavigate();
  const { t, lang, settings } = useApp();
  const [questions, setQuestions] = useState([]);
  const [idx, setIdx] = useState(0);
  const [penaltyTotal, setPenaltyTotal] = useState(0);
  const [wrongAttempts, setWrongAttempts] = useState(0);
  const [startTime, setStartTime] = useState(null);
  const [loading, setLoading] = useState(true);
  const [totalTime, setTotalTime] = useState(300);
  const [remaining, setRemaining] = useState(300);
  const [timeUp, setTimeUp] = useState(false);
  const [grace, setGrace] = useState(false);
  const [showExit, setShowExit] = useState(false);
  const [wrongIdx, setWrongIdx] = useState([]); // option indices chosen wrong this question
  const [correctIdx, setCorrectIdx] = useState(null); // chosen correct option (green flash)
  const finishedRef = useRef(false);
  const graceRef = useRef(false);
  const penaltyRef = useRef(0);
  const wrongRef = useRef(0);
  const correctRef = useRef(0);

  const L = (key) => settings[`${key}_${lang}`] || settings[`${key}_pt`] || "";
  const fontSize = QUESTION_FONT[settings.quiz_question_font_size] || QUESTION_FONT.md;
  const imageMax = IMAGE_MAX[settings.quiz_image_size] || IMAGE_MAX.md;
  // Fine-grained sizing (configured in Admin → Aparência do Quiz)
  const questionPx = clampNum(settings.quiz_question_text_px, 12, 48, 22);
  const answerPx = clampNum(settings.quiz_answer_text_px, 12, 36, 16);
  const imageAspect = settings.quiz_image_aspect || "auto"; // "auto" | "1/1" | "4/3" | "16/9" | "3/4"
  const imageFit = settings.quiz_image_fit === "cover" ? "cover" : "contain";
  const fixedAspect = imageAspect !== "auto";
  // Answer button styling (configured in Admin → Aparência do Quiz, inspired by "Botões X")
  const answerFormat = settings.quiz_answer_format || "soft";
  const answerEffect = settings.quiz_answer_effect || "lift";
  const answerFont = settings.quiz_answer_font || "fredoka";
  const answerPalette = paletteFromColor(settings.quiz_answer_color || "snow");
  // 3-area layout proportions (configured in Admin → Aparência do Quiz). Total is arbitrary; fr-based.
  const colL = clampNum(settings.quiz_col_left, 1, 16, 2);
  const colC = clampNum(settings.quiz_col_center, 1, 16, 11);
  const colR = clampNum(settings.quiz_col_right, 1, 16, 5);
  const sideVCenter = settings.quiz_side_vcenter === true || settings.quiz_side_vcenter === "true";

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get(`/quizzes/${quizId}`),
      api.get(`/quizzes/${quizId}/questions?active_only=true`),
    ])
      .then(([quizRes, qRes]) => {
        if (!active) return;
        const gt = parseInt(quizRes.data?.global_time_seconds, 10) || 300;
        setTotalTime(gt);
        setRemaining(gt);
        setQuestions(qRes.data || []);
        setStartTime(Date.now());
        setLoading(false);
      })
      .catch(() => {
        toast.error(lang === "pt" ? "Quiz não encontrado" : "Quiz not found");
        navigate("/");
      });
    return () => { active = false; };
  }, [quizId, mode, navigate, lang]);

  const finishQuiz = useCallback(
    async (timedOut = false) => {
      if (finishedRef.current) return;
      finishedRef.current = true;
      const rawResolution = (Date.now() - startTime) / 1000;
      // Tolerance rule: if completed during the grace window, cap the recorded time at the limit.
      const resolution = timedOut ? rawResolution : Math.min(rawResolution, totalTime);
      const participantId = sessionStorage.getItem("participant_id");
      const participantName = sessionStorage.getItem("participant_name");
      try {
        await api.post("/play/submit", {
          quiz_id: quizId,
          participant_id: mode === "competition" ? participantId : null,
          participant_name: mode === "training" ? (participantName || "") : null,
          resolution_seconds: resolution,
          penalty_seconds: penaltyRef.current,
          wrong_attempts: wrongRef.current,
          correct_count: correctRef.current,
          timed_out: timedOut,
        });
      } catch (e) {
        console.error(e);
      }
      sessionStorage.setItem(
        "last_result",
        JSON.stringify({
          resolution,
          penalty: penaltyRef.current,
          final: resolution + penaltyRef.current,
          wrong: wrongRef.current,
          quizId,
          mode,
          timedOut,
        })
      );
      if (!timedOut) navigate("/complete");
    },
    [startTime, quizId, mode, navigate, totalTime]
  );

  // Global countdown
  useEffect(() => {
    if (loading || startTime === null || timeUp || finishedRef.current) return;
    const tick = () => {
      const elapsed = (Date.now() - startTime) / 1000;
      const left = totalTime - elapsed;
      if (left <= 0) {
        setRemaining(0);
        // Time limit reached: enter the 3s tolerance window. The quiz stays fully
        // playable (only a slight dim) and answers remain valid. If the player has
        // not finished by the end of the window, the quiz ends as "time ran out".
        if (!graceRef.current) {
          graceRef.current = true;
          setGrace(true);
          setTimeout(() => {
            if (!finishedRef.current) {
              setTimeUp(true);
              finishQuiz(true);
            }
          }, 3000);
        }
      } else {
        setRemaining(left);
      }
    };
    const interval = setInterval(tick, 200);
    return () => clearInterval(interval);
  }, [loading, startTime, totalTime, timeUp, finishQuiz]);

  const onAnswer = (optIdx) => {
    if (timeUp || correctIdx !== null) return;
    if (wrongIdx.includes(optIdx)) return;
    const q = questions[idx];
    if (optIdx === q.correct_index) {
      setCorrectIdx(optIdx);
      correctRef.current += 1;
      setTimeout(() => {
        setWrongIdx([]);
        setCorrectIdx(null);
        if (idx + 1 >= questions.length) {
          finishQuiz(false);
        } else {
          setIdx(idx + 1);
        }
      }, 650);
    } else {
      const pen = q.penalty_seconds || 10;
      penaltyRef.current += pen;
      wrongRef.current += 1;
      setPenaltyTotal((p) => p + pen);
      setWrongAttempts((w) => w + 1);
      setWrongIdx((arr) => [...arr, optIdx]);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center font-fredoka text-2xl text-[#0B1D3A]">
        {t("loading", "A carregar...")}
      </div>
    );
  }

  if (questions.length === 0) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center px-6 text-center">
        <p className="font-fredoka text-2xl text-[#0B1D3A]">
          {lang === "pt" ? "Este quiz ainda não tem perguntas." : "This quiz has no questions yet."}
        </p>
        <button onClick={() => navigate("/")} className="mt-6 px-6 py-3 rounded-full bg-[#0B1D3A] text-white font-bold" data-testid="quiz-back-btn">
          {t("back", "Voltar")}
        </button>
      </div>
    );
  }

  const q = questions[idx];
  const opts = lang === "pt" ? q.options_pt : q.options_en;
  const questionText = lang === "pt" ? q.question_pt : q.question_en;
  const backendUrl = process.env.REACT_APP_BACKEND_URL;
  const imageUrl = q.image_path ? `${backendUrl}/api/files/${q.image_path}` : null;

  // Time bar: width = remaining %, color by elapsed thresholds (green <50%, yellow 50-80%, red >80%)
  const remainingPct = totalTime > 0 ? (remaining / totalTime) * 100 : 0;
  const elapsedPct = 100 - remainingPct;
  const barColor = elapsedPct < 50 ? "#2D9C5A" : elapsedPct < 80 ? "#FFC107" : "#E63946";

  // Time-up overlay (neutral / grey, no festive framing)
  if (timeUp) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center px-6 text-center bg-[#E5E7EB]" data-testid="quiz-time-up">
        <Clock size={64} className="text-[#6B7280] mb-4" />
        <h1 className="font-fredoka text-4xl md:text-5xl font-bold text-[#374151] mb-8" data-testid="quiz-time-up-message">
          {L("quiz_time_up_message") || (lang === "pt" ? "O tempo terminou!" : "Time's up!")}
        </h1>
        <button onClick={() => navigate("/")} className="px-8 py-3 rounded-full bg-[#4B5563] hover:bg-[#374151] text-white font-bold text-lg transition-colors" data-testid="quiz-time-up-home">
          {lang === "pt" ? "Voltar ao início" : "Back to home"}
        </button>
      </div>
    );
  }

  return (
    <div className="min-h-screen lg:h-screen lg:overflow-hidden bg-[#FDFBF7] flex flex-col" data-testid="quiz-play-page">
      <div className="flex-1 min-h-0 w-full max-w-[1700px] mx-auto px-4 md:px-6 py-4 lg:py-6 grid grid-cols-1 quiz-play-grid gap-4 lg:gap-6 items-start lg:items-stretch"
        style={{ "--quiz-cols": `${colL}fr ${colC}fr ${colR}fr` }}>

        {/* LEFT (area 1): timer + question counter + exit */}
        <aside className={`flex flex-row lg:flex-col items-center lg:items-start justify-between gap-4 lg:gap-7 min-w-0 ${sideVCenter ? "lg:justify-center" : "lg:justify-start lg:pt-6"}`} data-testid="quiz-sidebar">
          <div className="flex flex-row lg:flex-col items-center lg:items-start gap-3 lg:gap-2">
            <Clock size={34} strokeWidth={2} style={{ color: barColor }} className="shrink-0" />
            <div className="text-center lg:text-left">
              <div className="font-fredoka font-bold text-[#0B1D3A] leading-none text-3xl lg:text-4xl tabular-nums" data-testid="quiz-time-remaining">
                {Math.max(0, Math.ceil(remaining))}<span className="text-lg lg:text-xl font-semibold"> s</span>
              </div>
              <div className="font-nunito text-[10px] lg:text-xs font-bold text-[#0B1D3A]/45 uppercase tracking-wide mt-1">
                {lang === "pt" ? "Tempo restante" : "Time left"}
              </div>
            </div>
          </div>

          <div className="hidden lg:block w-full h-2 rounded-full bg-[#0B1D3A]/10 overflow-hidden" data-testid="quiz-timer-bar">
            <div className="h-full rounded-full transition-all duration-200" style={{ width: `${remainingPct}%`, background: barColor }} data-testid="quiz-timer-bar-fill" />
          </div>

          <div className="flex flex-row lg:flex-col items-center lg:items-start gap-2 lg:gap-1 lg:pt-2 lg:border-t lg:border-[#0B1D3A]/10 lg:w-full">
            <FileText size={22} className="text-[#2D9C5A] shrink-0 lg:mb-1" />
            <span className="font-nunito text-xs font-bold text-[#0B1D3A]/50">{t("quiz_question", "Pergunta")}</span>
            <span className="font-fredoka font-bold text-[#0B1D3A] text-lg" data-testid="quiz-counter">
              {idx + 1} {t("quiz_of", "de")} {questions.length}
            </span>
          </div>

          <button
            onClick={() => setShowExit(true)}
            data-testid="quiz-exit-btn"
            className="lg:mt-2 shrink-0 inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-[#0B1D3A]/5 hover:bg-[#0B1D3A]/10 text-[#0B1D3A] font-bold text-sm transition-colors"
          >
            <LogOut size={15} /> {L("quiz_exit_label") || (lang === "pt" ? "Sair" : "Exit")}
          </button>
        </aside>

        {/* CENTER (11 units): question image — as large as possible */}
        <div className="w-full min-h-0 flex items-center justify-center lg:h-full" data-testid="quiz-image-col">
          {imageUrl ? (
            <div className="rounded-3xl overflow-hidden bg-white shadow-[0_12px_40px_-10px_rgba(11,29,58,0.15)] border border-[#0B1D3A]/5 flex items-center justify-center max-w-full lg:h-full"
              style={{ aspectRatio: fixedAspect ? imageAspect.replace("/", " / ") : undefined }} data-testid="quiz-question-image-wrap">
              <img src={imageUrl} alt=""
                className={`bg-white ${fixedAspect ? "w-full h-full" : "max-w-full max-h-[78vh] w-auto h-auto"}`}
                style={{ objectFit: imageFit }} />
            </div>
          ) : null}
        </div>

        {/* RIGHT (area 3): question text + answer options (vertical) */}
        <div className={`w-full min-w-0 lg:h-full lg:overflow-y-auto lg:flex lg:flex-col ${sideVCenter ? "lg:justify-center" : ""}`} data-testid="quiz-answer-col">
          <h2 className="font-fredoka font-bold text-[#0B1D3A] mb-5 lg:mb-6 leading-snug text-center lg:text-left" style={{ fontSize: `${questionPx}px` }} data-testid="quiz-question-text">
            {questionText}
          </h2>

          <div className="flex flex-col gap-3 md:gap-4">
            {opts
              .map((opt, i) => ({ opt, i }))
              .filter(({ opt }) => opt && String(opt).trim())
              .map(({ opt, i }) => {
                const isWrong = wrongIdx.includes(i);
                const isCorrect = correctIdx === i;
                let vars = { "--btn-bg": answerPalette.bg, "--btn-dark": answerPalette.dark, "--btn-text": answerPalette.text };
                if (isCorrect) vars = { "--btn-bg": "#2D9C5A", "--btn-dark": "#1f6e40", "--btn-text": "#FFFFFF" };
                else if (isWrong) vars = { "--btn-bg": "#E63946", "--btn-dark": "#a82531", "--btn-text": "#FFFFFF" };
                return (
                  <button
                    key={i}
                    onClick={() => onAnswer(i)}
                    disabled={isWrong || correctIdx !== null}
                    data-testid={`quiz-answer-option-${i}`}
                    style={{ fontSize: `${answerPx}px`, ...vars }}
                    className={`home-btn fmt-${answerFormat} fx-${isCorrect || isWrong ? "none" : answerEffect} px-5 py-4 font-${answerFont} font-semibold ${isWrong ? "cursor-not-allowed opacity-90" : ""}`}
                  >
                    <span className="relative z-[1] inline-flex h-8 w-8 items-center justify-center rounded-full font-bold mr-3 bg-white/25" style={{ color: "var(--btn-text)" }}>
                      {String.fromCharCode(65 + i)}
                    </span>
                    <span className="relative z-[1]">{opt}</span>
                  </button>
                );
              })}
          </div>
        </div>
      </div>

      {/* Exit confirmation modal */}
      {showExit && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0B1D3A]/60 backdrop-blur-sm px-6" data-testid="quiz-exit-modal">
          <div className="bg-white rounded-3xl p-8 max-w-md w-full text-center shadow-2xl">
            <p className="font-fredoka text-2xl font-bold text-[#0B1D3A] mb-6" data-testid="quiz-exit-confirm-text">
              {L("quiz_exit_confirm") || (lang === "pt" ? "Tem a certeza que pretende desistir?" : "Are you sure you want to quit?")}
            </p>
            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <button
                onClick={() => setShowExit(false)}
                data-testid="quiz-exit-continue-btn"
                className="px-6 py-3 rounded-full bg-[#2D9C5A] text-white font-bold text-lg flex-1"
              >
                {L("quiz_exit_continue") || (lang === "pt" ? "Continuar" : "Continue")}
              </button>
              <button
                onClick={() => navigate("/")}
                data-testid="quiz-exit-quit-btn"
                className="px-6 py-3 rounded-full bg-[#E63946] text-white font-bold text-lg flex-1"
              >
                {L("quiz_exit_quit") || (lang === "pt" ? "Desistir" : "Give up")}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Tolerance window: slightly dim the screen but keep the quiz fully playable */}
      {grace && !timeUp && (
        <div className="fixed inset-0 z-30 pointer-events-none bg-[#0B1D3A]/25" data-testid="quiz-grace-overlay">
          <div className="absolute top-16 left-1/2 -translate-x-1/2 inline-flex items-center gap-2 bg-[#0B1D3A]/90 text-white px-4 py-2 rounded-full text-sm font-bold shadow-lg" data-testid="quiz-grace-banner">
            <Clock size={15} /> {lang === "pt" ? "Tempo extra — termina depressa!" : "Extra time — finish quickly!"}
          </div>
        </div>
      )}
    </div>
  );
}
