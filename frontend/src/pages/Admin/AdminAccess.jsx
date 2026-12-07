import React, { useEffect, useState } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { ShieldCheck, Save, Eye, EyeOff } from "lucide-react";
import { useApp } from "../../contexts/AppContext";

const inputCls =
  "mt-1 w-full rounded-xl border border-[#0B1D3A]/15 px-3 py-2 text-sm font-normal text-[#0B1D3A] focus:outline-none focus:border-[#1B5E3A]";

export default function AdminAccess() {
  const { setAdmin } = useApp();
  const [info, setInfo] = useState(null);
  const [email, setEmail] = useState("");
  const [current, setCurrent] = useState("");
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [show, setShow] = useState(false);
  const [saving, setSaving] = useState(false);

  const load = () =>
    api.get("/admin/access").then((r) => {
      setInfo(r.data);
      setEmail(r.data.email || "");
    }).catch(() => {});

  useEffect(() => { load(); }, []);

  const save = async (e) => {
    e.preventDefault();
    if (!current) return toast.error("Escreva a palavra-passe atual.");
    if (pw && pw !== pw2) return toast.error("As duas palavras-passe novas não são iguais.");
    const newEmail = email.trim().toLowerCase();
    const changingEmail = info && newEmail && newEmail !== info.email;
    if (!changingEmail && !pw) return toast.error("Não há nada para alterar.");
    setSaving(true);
    try {
      const { data } = await api.put("/admin/access", {
        current_password: current,
        new_email: changingEmail ? newEmail : null,
        new_password: pw || null,
      });
      if (data.token) localStorage.setItem("admin_token", data.token);
      setAdmin((a) => ({ ...(a || {}), email: data.email }));
      toast.success("Acesso atualizado. Use os dados novos no próximo login.");
      setCurrent(""); setPw(""); setPw2("");
      load();
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Não foi possível guardar");
    } finally {
      setSaving(false);
    }
  };

  const type = show ? "text" : "password";

  return (
    <div data-testid="admin-access-page" className="max-w-2xl">
      <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A] mb-2">O meu acesso</h1>
      <p className="text-[#0B1D3A]/60 mb-6">Mude o email e a palavra-passe com que entra no Back Office.</p>

      <form onSubmit={save} className="rounded-2xl bg-white p-6 border border-[#0B1D3A]/5 space-y-4">
        <div className="flex items-center gap-2 text-sm text-[#0B1D3A]/70">
          <ShieldCheck size={18} className="text-[#1B5E3A]" />
          Email atual: <b data-testid="access-current-email">{info?.email || "…"}</b>
        </div>

        <label className="block text-xs font-semibold text-[#0B1D3A]/70">
          Email de login
          <input data-testid="access-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} className={inputCls} autoComplete="username" />
        </label>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <label className="block text-xs font-semibold text-[#0B1D3A]/70">
            Nova palavra-passe <span className="font-normal">(deixe vazio para manter)</span>
            <input data-testid="access-new-password" type={type} value={pw} onChange={(e) => setPw(e.target.value)} className={inputCls} autoComplete="new-password" />
          </label>
          <label className="block text-xs font-semibold text-[#0B1D3A]/70">
            Repetir nova palavra-passe
            <input data-testid="access-new-password2" type={type} value={pw2} onChange={(e) => setPw2(e.target.value)} className={inputCls} autoComplete="new-password" />
          </label>
        </div>
        <p className="text-xs text-[#0B1D3A]/50 -mt-2">Mínimo 8 caracteres, com letras e números.</p>

        <label className="block text-xs font-semibold text-[#0B1D3A]/70 pt-2 border-t border-[#0B1D3A]/5">
          Palavra-passe atual (para confirmar)
          <input data-testid="access-current-password" type={type} value={current} onChange={(e) => setCurrent(e.target.value)} className={inputCls} autoComplete="current-password" />
        </label>

        <div className="flex items-center gap-3">
          <button data-testid="access-save" type="submit" disabled={saving}
            className="inline-flex items-center gap-2 rounded-full bg-[#1B5E3A] text-white px-5 py-2 text-sm font-semibold hover:bg-[#164d30] disabled:opacity-60">
            <Save size={16} /> {saving ? "A guardar…" : "Guardar"}
          </button>
          <button type="button" onClick={() => setShow((s) => !s)} className="inline-flex items-center gap-1 text-xs text-[#0B1D3A]/60 hover:text-[#0B1D3A]">
            {show ? <EyeOff size={14} /> : <Eye size={14} />} {show ? "Esconder" : "Mostrar"} palavras-passe
          </button>
        </div>

        <p className="text-xs text-[#0B1D3A]/50">
          Este acesso é só deste ambiente: o site publicado tem a sua própria base de dados, por isso faça a mesma alteração no admin do site publicado.
        </p>
      </form>
    </div>
  );
}
