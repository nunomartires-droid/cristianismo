import React from "react";
import { useApp } from "../contexts/AppContext";
import { useAccount } from "../contexts/AccountContext";
import { useNavigate, Navigate, Link } from "react-router-dom";
import { LogOut, GraduationCap, UserCircle } from "lucide-react";

export default function AccountDashboard() {
  const { lang } = useApp();
  const { account, ready, logout } = useAccount();
  const navigate = useNavigate();
  const tr = (pt, en) => (lang === "pt" ? pt : en);

  if (ready && !account) return <Navigate to="/account" replace />;
  if (!ready || !account) {
    return <div className="text-center pt-20 font-fredoka text-2xl text-[#0B1D3A]">{tr("A carregar...", "Loading...")}</div>;
  }

  const doLogout = () => {
    logout();
    navigate("/account");
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-12" data-testid="account-dashboard">
      <div className="bg-white rounded-3xl shadow-xl border border-[#0B1D3A]/5 p-8">
        <div className="flex items-center gap-4 mb-6">
          <span className="inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-[#FF6B6B]/15 text-[#FF6B6B]">
            <UserCircle size={30} />
          </span>
          <div>
            <h1 className="font-fredoka text-2xl font-bold text-[#0B1D3A]">{tr("Olá", "Hi")}, {account.name || account.email}!</h1>
            <p className="text-sm text-[#0B1D3A]/60 font-nunito">
              {account.email} · {account.role === "parent" ? tr("Encarregado(a)", "Parent") : tr("Professor(a)", "Teacher")}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Link to="/enroll" data-testid="account-enroll-link"
            className="rounded-2xl border-2 border-[#0B1D3A]/10 hover:border-[#005F73] p-5 transition-colors">
            <GraduationCap className="text-[#005F73]" />
            <p className="font-outfit font-bold mt-3 text-[#0B1D3A]">{tr("Inscrever turma", "Enroll a class")}</p>
            <p className="text-sm text-[#0B1D3A]/60">{tr("Inscreva a sua turma no concurso", "Register your class in the contest")}</p>
          </Link>
          <Link to="/" data-testid="account-home-link"
            className="rounded-2xl border-2 border-[#0B1D3A]/10 hover:border-[#FF6B6B] p-5 transition-colors">
            <UserCircle className="text-[#FF6B6B]" />
            <p className="font-outfit font-bold mt-3 text-[#0B1D3A]">{tr("Página inicial", "Home")}</p>
            <p className="text-sm text-[#0B1D3A]/60">{tr("Voltar ao NATALMÁTICO", "Back to NATALMÁTICO")}</p>
          </Link>
        </div>

        <button onClick={doLogout} data-testid="account-logout"
          className="mt-6 inline-flex items-center gap-2 text-sm font-semibold text-[#0B1D3A]/60 hover:text-[#FF6B6B] transition-colors">
          <LogOut size={16} /> {tr("Terminar sessão", "Sign out")}
        </button>
      </div>
    </div>
  );
}
