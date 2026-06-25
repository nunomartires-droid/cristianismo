import React from "react";
import { Outlet, NavLink, useNavigate, Navigate } from "react-router-dom";
import { useApp } from "../../contexts/AppContext";
import api from "../../lib/api";
import {
  LayoutDashboard,
  ListChecks,
  Type,
  Settings as Cog,
  Sparkles as SparkleIcon,
  LogOut,
  Sparkles,
  GraduationCap,
  MousePointerClick,
  CreditCard,
  Mail,
  Award,
  FlaskConical,
  Activity,
  DatabaseBackup,
} from "lucide-react";

export default function AdminLayout() {
  const { admin, setAdmin } = useApp();
  const navigate = useNavigate();

  if (admin === null) return <div className="p-10">Loading...</div>;
  if (!admin) return <Navigate to="/admin/login" replace />;

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {}
    localStorage.removeItem("admin_token");
    setAdmin(false);
    navigate("/admin/login");
  };

  const nav = [
    { to: "/admin", label: "Dashboard", icon: LayoutDashboard, end: true },
    { to: "/admin/metrics", label: "Health & Métricas", icon: Activity },
    { to: "/admin/quizzes", label: "Quizzes", icon: ListChecks },
    { to: "/admin/enrollments", label: "Inscrições", icon: GraduationCap },
    { to: "/admin/payments", label: "Pagamentos", icon: CreditCard },
    { to: "/admin/emails", label: "Emails", icon: Mail },
    { to: "/admin/diplomas", label: "Diplomas", icon: Award },
    { to: "/admin/home-buttons", label: "Botões da Home", icon: MousePointerClick },
    { to: "/admin/side-buttons", label: "Botões X", icon: MousePointerClick },
    { to: "/admin/test-zone", label: "Zona de Testes", icon: FlaskConical },
    { to: "/admin/texts", label: "Textos (i18n)", icon: Type },
    { to: "/admin/settings", label: "Definições", icon: Cog },
    { to: "/admin/effects", label: "Efeitos", icon: SparkleIcon },
    { to: "/admin/settings-x", label: "Definições X", icon: Cog },
    { to: "/admin/migration", label: "Migração", icon: DatabaseBackup },
  ];

  return (
    <div className="min-h-screen flex bg-[#F8FAFC] font-manrope" data-testid="admin-layout">
      <aside className="w-64 shrink-0 bg-[#0B1D3A] text-white flex flex-col">
        <div className="px-5 py-6 flex items-center gap-3 border-b border-white/10">
          <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#FF6B6B]">
            <Sparkles size={20} strokeWidth={2.5} />
          </span>
          <div>
            <p className="font-outfit font-bold">NATALMÁTICO</p>
            <p className="text-xs opacity-60">Back Office</p>
          </div>
        </div>
        <nav className="p-3 space-y-1 flex-1">
          {nav.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              data-testid={`nav-${n.label.toLowerCase().replace(/\s/g, "-")}`}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg font-medium transition ${
                  isActive ? "bg-white/10 text-white" : "text-white/70 hover:bg-white/5"
                }`
              }
            >
              <n.icon size={18} />
              {n.label}
            </NavLink>
          ))}
        </nav>
        <button
          onClick={logout}
          data-testid="admin-logout-btn"
          className="m-3 flex items-center gap-2 px-3 py-2.5 rounded-lg text-white/70 hover:bg-white/5 font-medium"
        >
          <LogOut size={18} /> Sair
        </button>
      </aside>
      <main className="flex-1 p-8 overflow-x-auto">
        <Outlet />
      </main>
    </div>
  );
}
