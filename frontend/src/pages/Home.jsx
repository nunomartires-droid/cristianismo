import React from "react";
import { useNavigate } from "react-router-dom";
import { useApp } from "../contexts/AppContext";
import ClayCard from "../components/ClayCard";
import { GraduationCap, Trophy, Users, BookOpen, Medal, Sparkles, Star } from "lucide-react";

function ChristmasBackdrop({ bgUrl }) {
  return (
    <div className="absolute inset-0 -z-10 overflow-hidden pointer-events-none" aria-hidden>
      {bgUrl ? (
        <>
          <img src={bgUrl} alt="" className="absolute inset-0 w-full h-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-b from-white/70 via-white/50 to-white/80" />
        </>
      ) : (
        <>
          {/* Soft aurora */}
          <div className="absolute -top-32 -left-32 w-[640px] h-[640px] rounded-full opacity-40 blur-3xl" style={{ background: "radial-gradient(circle, #FF6B6B 0%, transparent 70%)" }} />
          <div className="absolute -top-24 right-0 w-[560px] h-[560px] rounded-full opacity-30 blur-3xl" style={{ background: "radial-gradient(circle, #005F73 0%, transparent 70%)" }} />
          <div className="absolute bottom-0 left-1/3 w-[480px] h-[480px] rounded-full opacity-30 blur-3xl" style={{ background: "radial-gradient(circle, #FFD93D 0%, transparent 70%)" }} />

          {/* Pine trees silhouette bottom */}
          <svg className="absolute bottom-0 left-0 w-full" viewBox="0 0 1200 220" preserveAspectRatio="none">
            <path d="M0,220 L0,160 L60,160 L40,110 L80,110 L60,70 L100,70 L80,30 L120,30 L100,0 L140,30 L180,30 L160,70 L200,70 L180,110 L220,110 L200,160 L260,160 L260,220 Z" fill="#2D6A4F" opacity="0.85"/>
            <path d="M300,220 L300,170 L340,170 L320,130 L360,130 L340,90 L380,90 L360,50 L400,50 L420,90 L460,90 L440,130 L480,130 L460,170 L500,170 L500,220 Z" fill="#1B4332" opacity="0.9"/>
            <path d="M620,220 L620,160 L680,160 L660,110 L700,110 L680,70 L720,70 L700,30 L740,30 L720,0 L760,30 L800,30 L780,70 L820,70 L800,110 L840,110 L820,160 L880,160 L880,220 Z" fill="#2D6A4F" opacity="0.85"/>
            <path d="M920,220 L920,170 L960,170 L940,130 L980,130 L960,90 L1000,90 L980,50 L1020,50 L1040,90 L1080,90 L1060,130 L1100,130 L1080,170 L1120,170 L1120,220 Z" fill="#1B4332" opacity="0.9"/>
          </svg>

          {/* Twinkle stars */}
          {Array.from({ length: 14 }).map((_, i) => (
            <Star
              key={i}
              size={10 + (i % 4) * 4}
              className="absolute text-[#FFD93D]"
              style={{
                top: `${(i * 53) % 65}%`,
                left: `${(i * 37) % 95}%`,
                opacity: 0.55,
                animation: `float-light ${4 + (i % 5)}s ease-in-out ${(i * 0.3)}s infinite`,
                fill: "#FFD93D",
              }}
            />
          ))}

          {/* Hanging baubles top */}
          <svg className="absolute top-0 left-0 w-full h-24" viewBox="0 0 1200 100" preserveAspectRatio="none">
            <line x1="0" y1="0" x2="1200" y2="0" stroke="#0B1D3A" strokeWidth="2" opacity="0.4"/>
            {[120, 280, 420, 560, 720, 880, 1040].map((x, i) => (
              <g key={i}>
                <line x1={x} y1="0" x2={x} y2={40 + (i % 3) * 10} stroke="#0B1D3A" strokeWidth="1.5" opacity="0.5"/>
                <circle cx={x} cy={55 + (i % 3) * 10} r="10" fill={i % 3 === 0 ? "#FF6B6B" : i % 3 === 1 ? "#FFD93D" : "#005F73"}/>
                <circle cx={x - 3} cy={52 + (i % 3) * 10} r="2.5" fill="white" opacity="0.7"/>
              </g>
            ))}
          </svg>
        </>
      )}
    </div>
  );
}

export default function Home() {
  const navigate = useNavigate();
  const { t, lang, settings } = useApp();

  const backendUrl = process.env.REACT_APP_BACKEND_URL;
  const bgPath = lang === "en" ? (settings.background_image_path_en || settings.background_image_path) : settings.background_image_path;
  const bgUrl = bgPath ? `${backendUrl}/api/files/${bgPath}` : null;

  const ctas = [
    { key: "home_cta_train", to: "/train", color: "coral", icon: GraduationCap, testId: "student-train-cta", sub: lang === "pt" ? "Pratica quizzes para te divertires" : "Practice quizzes for fun" },
    { key: "home_cta_compete", to: "/compete", color: "teal", icon: Trophy, testId: "student-compete-cta", sub: lang === "pt" ? "Entra com a tua credencial" : "Log in with your credential" },
    { key: "home_cta_enroll", to: "/enroll", color: "pine", icon: Users, testId: "teacher-enroll-cta", sub: lang === "pt" ? "Inscreve a turma no concurso" : "Enroll your class in the contest" },
    { key: "home_cta_rules", to: "/rules", color: "gold", icon: BookOpen, testId: "teacher-rules-cta", sub: lang === "pt" ? "Lê as regras do concurso" : "Read the contest rules" },
    { key: "home_cta_results", to: "/results", color: "midnight", icon: Medal, testId: "view-results-cta", sub: lang === "pt" ? "Vê o ranking dos melhores" : "See the top rankings" },
  ];

  return (
    <div className="relative px-6 md:px-10 pt-10 pb-10 max-w-7xl mx-auto" data-testid="home-page">
      <ChristmasBackdrop bgUrl={bgUrl} />

      <div className="text-center mb-12 md:mb-16 relative">
        <span className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-[#FFD93D]/60 border border-[#FFD93D] text-[#0B1D3A] font-nunito font-bold text-sm shadow-sm">
          <Sparkles size={16} /> {lang === "pt" ? "Edição 2026" : "2026 Edition"}
        </span>
        <h1 className="font-fredoka text-4xl sm:text-5xl lg:text-6xl font-bold mt-5 tracking-tight text-[#0B1D3A] drop-shadow-sm">
          {t("app_name", lang === "pt" ? "NATALMÁTICO" : "X-MATHS Challenge")}
        </h1>
        <p className="font-nunito text-base md:text-lg mt-3 text-[#0B1D3A]/75 max-w-2xl mx-auto">
          {t("tagline")}
        </p>
      </div>

      {/* Auto-centered buttons: flex-wrap with justify-center; fixed width on md+ */}
      <div className="flex flex-wrap justify-center gap-5 md:gap-7">
        {ctas.map((c) => (
          <div key={c.key} className="w-full sm:w-[calc(50%-1rem)] lg:w-[calc(33.333%-1.2rem)]">
            <ClayCard
              color={c.color}
              icon={c.icon}
              title={t(c.key)}
              subtitle={c.sub}
              onClick={() => navigate(c.to)}
              testId={c.testId}
            />
          </div>
        ))}
      </div>
    </div>
  );
}
