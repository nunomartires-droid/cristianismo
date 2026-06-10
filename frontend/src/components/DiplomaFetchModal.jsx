import React, { useState } from "react";
import { X, Award, Loader2 } from "lucide-react";
import { API_BASE } from "../lib/api";

export default function DiplomaFetchModal({ mode, lang, onClose }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const isStudent = mode === "student";
  const title = isStudent
    ? (lang === "pt" ? "Obter o meu diploma" : "Get my diploma")
    : (lang === "pt" ? "Diplomas dos meus alunos" : "My students' diplomas");

  const messageFor = (status) => {
    const pt = lang === "pt";
    if (isStudent) {
      if (status === 401) return pt ? "Credenciais inválidas." : "Invalid credentials.";
      if (status === 404) return pt ? "Ainda não concluíste nenhum concurso." : "You have not completed any contest yet.";
    } else {
      if (status === 400) return pt ? "Email inválido." : "Invalid email.";
      if (status === 404) return pt ? "Não foram encontrados diplomas para este email." : "No diplomas found for this email.";
    }
    return pt ? "Ocorreu um erro. Tenta novamente." : "An error occurred. Please try again.";
  };

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const url = isStudent
        ? `${API_BASE}/diploma/student?lang=${lang}`
        : `${API_BASE}/diploma/teacher?lang=${lang}`;
      const payload = isStudent
        ? { username: username.trim(), password: password.trim() }
        : { email: email.trim() };
      const resp = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(payload),
      });
      if (!resp.ok) {
        setError(messageFor(resp.status));
        setLoading(false);
        return;
      }
      const blob = await resp.blob();
      const objectUrl = window.URL.createObjectURL(blob);
      window.open(objectUrl, "_blank", "noopener");
      setTimeout(() => window.URL.revokeObjectURL(objectUrl), 60000);
      onClose();
    } catch (_) {
      setError(lang === "pt" ? "Não foi possível obter o diploma." : "Could not fetch the diploma.");
      setLoading(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#0B1D3A]/60 backdrop-blur-sm px-4"
      data-testid="diploma-fetch-modal"
      onClick={onClose}
    >
      <div className="bg-white rounded-3xl p-6 md:p-8 max-w-md w-full shadow-2xl relative" onClick={(e) => e.stopPropagation()}>
        <button
          onClick={onClose}
          data-testid="diploma-modal-close"
          className="absolute top-4 right-4 inline-flex h-9 w-9 items-center justify-center rounded-full bg-[#0B1D3A]/5 hover:bg-[#0B1D3A]/10 text-[#0B1D3A]"
        >
          <X size={18} />
        </button>
        <div className="flex items-center gap-3 mb-5 pr-10">
          <span className="inline-flex h-10 w-10 items-center justify-center rounded-2xl bg-[#FFD93D] text-[#0B1D3A]">
            <Award size={20} />
          </span>
          <h2 className="font-fredoka text-2xl font-bold text-[#0B1D3A]">{title}</h2>
        </div>

        <form onSubmit={submit} className="space-y-4">
          {isStudent ? (
            <>
              <div>
                <label className="block font-nunito font-bold text-sm text-[#0B1D3A] mb-1">
                  {lang === "pt" ? "Nome de utilizador" : "Username"}
                </label>
                <input
                  data-testid="diploma-student-username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  required
                  className="w-full rounded-2xl border-2 border-[#0B1D3A]/15 px-4 py-2.5 font-nunito focus:border-[#FF6B6B] outline-none"
                  placeholder="00000000"
                />
              </div>
              <div>
                <label className="block font-nunito font-bold text-sm text-[#0B1D3A] mb-1">
                  {lang === "pt" ? "Palavra-passe" : "Password"}
                </label>
                <input
                  data-testid="diploma-student-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  className="w-full rounded-2xl border-2 border-[#0B1D3A]/15 px-4 py-2.5 font-nunito focus:border-[#FF6B6B] outline-none"
                  placeholder="0000"
                />
              </div>
            </>
          ) : (
            <div>
              <label className="block font-nunito font-bold text-sm text-[#0B1D3A] mb-1">
                {lang === "pt" ? "Email do professor" : "Teacher email"}
              </label>
              <input
                data-testid="diploma-teacher-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full rounded-2xl border-2 border-[#0B1D3A]/15 px-4 py-2.5 font-nunito focus:border-[#FF6B6B] outline-none"
                placeholder="professor@escola.pt"
              />
            </div>
          )}

          {error && (
            <p data-testid="diploma-modal-error" className="font-nunito text-sm text-[#FF6B6B] font-semibold">
              {error}
            </p>
          )}

          <button
            type="submit"
            data-testid="diploma-modal-submit"
            disabled={loading}
            className="w-full inline-flex items-center justify-center gap-2 rounded-2xl bg-[#FF6B6B] text-white font-fredoka font-bold py-3 text-lg shadow-lg hover:bg-[#ff5252] transition-colors disabled:opacity-60"
          >
            {loading && <Loader2 size={18} className="animate-spin" />}
            {isStudent
              ? (lang === "pt" ? "Obter diploma" : "Get diploma")
              : (lang === "pt" ? "Obter diplomas" : "Get diplomas")}
          </button>
        </form>
      </div>
    </div>
  );
}
