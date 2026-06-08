import React from "react";
import { useApp } from "../contexts/AppContext";

export default function EnrollTeacher() {
  const { lang } = useApp();
  return (
    <div className="max-w-2xl mx-auto px-6 md:px-10 pt-10 pb-20 text-center" data-testid="enroll-page">
      <h1 className="font-fredoka text-4xl md:text-5xl font-bold text-[#0B1D3A] mb-4">
        {lang === "pt" ? "Inscrever Turma" : "Enroll Class"}
      </h1>
      <div className="rounded-3xl bg-white p-8 border border-[#0B1D3A]/5 shadow-[0_12px_40px_-10px_rgba(11,29,58,0.1)]">
        <p className="font-nunito text-lg text-[#0B1D3A]/70">
          {lang === "pt"
            ? "Esta secção estará disponível em breve. Entretanto, contacta-nos diretamente para inscrever a tua turma no concurso."
            : "This section will be available soon. In the meantime, please contact us directly to enroll your class."}
        </p>
      </div>
    </div>
  );
}
