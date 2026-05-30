import { FormEvent, useEffect, useState } from "react";
import {
  loginUsuario,
  registrarUsuario,
  recuperarPassword,
  resetPassword,
  API_BASE_URL,
  cambiarBaseUrl,
} from "../api";

interface RoleSelectorProps {
  onLoginSuccess: (user: any) => void;
}

const translations = {
  es: {
    title: "Control de Accesos",
    subtitle: "Ingresa al sistema para registrar visitas y monitorear garitas",
    loginTab: "Iniciar Sesión",
    registerTab: "Registrarse",
    emailLabel: "Correo Electrónico",
    passwordLabel: "Contraseña",
    forgotPassword: "¿Olvidaste tu contraseña?",
    loginBtn: "Ingresar",
    loggingIn: "Iniciando sesión...",
    fullNameLabel: "Nombre Completo",
    registerBtn: "Crear cuenta",
    registering: "Creando cuenta...",
    recoverTitle: "Recuperación de Contraseña",
    recoverSubtitle: "Ingresa tu correo registrado y te enviaremos un enlace de recuperación.",
    recoverBtn: "Enviar enlace de recuperación",
    recovering: "Enviando...",
    backToLogin: "Volver al inicio de sesión",
    showPassword: "Ver contraseñas",
    resetTitle: "Restablecer Contraseña",
    resetSubtitle: "Ingresa tu nueva contraseña para VigilOS",
    newPasswordLabel: "Nueva Contraseña",
    savePassword: "Guardar contraseña",
    savingPassword: "Guardando...",
    minChar: "Mínimo 6 caracteres",
    successRegisterAdmin: "¡Registro exitoso! Eres el primer usuario, por lo que has sido asignado como Administrador. Ya puedes iniciar sesión.",
    successRegisterGuard: "Registro exitoso. Tu cuenta está en espera de aprobación por el Administrador.",
    successReset: "Tu contraseña ha sido restablecida. Ya puedes iniciar sesión.",
  },
  en: {
    title: "Access Control",
    subtitle: "Log in to register visits and monitor gates",
    loginTab: "Login",
    registerTab: "Register",
    emailLabel: "Email Address",
    passwordLabel: "Password",
    forgotPassword: "Forgot your password?",
    loginBtn: "Log In",
    loggingIn: "Logging in...",
    fullNameLabel: "Full Name",
    registerBtn: "Create Account",
    registering: "Creating account...",
    recoverTitle: "Password Recovery",
    recoverSubtitle: "Enter your registered email and we'll send you a recovery link.",
    recoverBtn: "Send Recovery Link",
    recovering: "Sending...",
    backToLogin: "Back to login",
    showPassword: "Show passwords",
    resetTitle: "Reset Password",
    resetSubtitle: "Enter your new password for VigilOS",
    newPasswordLabel: "New Password",
    savePassword: "Save password",
    savingPassword: "Saving...",
    minChar: "Minimum 6 characters",
    successRegisterAdmin: "Registration successful! You are the first user, so you have been assigned as Admin. You can now log in.",
    successRegisterGuard: "Registration successful. Your account is pending approval by the Admin.",
    successReset: "Your password has been reset. You can now log in.",
  }
};

export default function RoleSelector({ onLoginSuccess }: RoleSelectorProps) {
  const [tab, setTab] = useState<"login" | "register" | "recover">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [nombreCompleto, setNombreCompleto] = useState("");
  
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState<{ text: string; type: "success" | "error" } | null>(null);
  const [resetToken, setResetToken] = useState<string | null>(null);
  const [newPassword, setNewPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [lang, setLang] = useState<"es" | "en">("es");

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get("token");
    if (token) {
      setResetToken(token);
    }
  }, []);

  const t = translations[lang];

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault();
    if (!email || !password) return;
    setLoading(true);
    setMsg(null);
    try {
      const data = await loginUsuario({ email, password });
      onLoginSuccess(data.user);
    } catch (err) {
      setMsg({
        text: err instanceof Error ? err.message : (lang === "es" ? "Error al iniciar sesión" : "Error logging in"),
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e: FormEvent) => {
    e.preventDefault();
    if (!email || !password || !nombreCompleto) return;
    setLoading(true);
    setMsg(null);
    try {
      const data = await registrarUsuario({
        email,
        password,
        nombre_completo: nombreCompleto,
      });
      setMsg({
        text:
          data.user.rol === "admin"
            ? t.successRegisterAdmin
            : t.successRegisterGuard,
        type: "success",
      });
      setTab("login");
      setPassword("");
    } catch (err) {
      setMsg({
        text: err instanceof Error ? err.message : (lang === "es" ? "Error al registrarse" : "Error registering"),
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleRecover = async (e: FormEvent) => {
    e.preventDefault();
    if (!email) return;
    setLoading(true);
    setMsg(null);
    try {
      await recuperarPassword(email);
      setMsg({
        text: lang === "es" 
          ? `Enlace de recuperación enviado. Revisa tu correo electrónico (${email}).`
          : `Recovery link sent. Check your email (${email}).`,
        type: "success",
      });
    } catch (err) {
      setMsg({
        text: err instanceof Error ? err.message : (lang === "es" ? "Error al solicitar recuperación" : "Error requesting recovery"),
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async (e: FormEvent) => {
    e.preventDefault();
    if (!newPassword || !resetToken) return;
    setLoading(true);
    setMsg(null);
    try {
      await resetPassword({ token: resetToken, password: newPassword });
      setMsg({
        text: t.successReset,
        type: "success",
      });
      setResetToken(null);
      setTab("login");
      window.history.replaceState({}, document.title, window.location.pathname); // clean url
    } catch (err) {
      setMsg({
        text: err instanceof Error ? err.message : (lang === "es" ? "Error al restablecer contraseña" : "Error resetting password"),
        type: "error",
      });
    } finally {
      setLoading(false);
    }
  };

  if (resetToken) {
    return (
      <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center px-6 py-12 text-white relative">
        {/* Backend API switch at top left */}
        <div className="absolute top-4 left-4 flex items-center gap-1.5 bg-slate-900/80 border border-white/10 rounded-full p-1 text-[11px] font-semibold z-50">
          <span className="px-2 text-slate-400">Backend:</span>
          <button
            type="button"
            onClick={() => {
              cambiarBaseUrl("http://localhost:8001");
              window.location.reload();
            }}
            className={`px-2.5 py-1 rounded-full transition-all ${
              API_BASE_URL.includes("localhost") || API_BASE_URL.includes("127.0.0.1")
                ? "bg-amber-600 text-white font-bold"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Local 💻
          </button>
          <button
            type="button"
            onClick={() => {
              cambiarBaseUrl("https://vigilos-backend-818041355855.us-central1.run.app");
              window.location.reload();
            }}
            className={`px-2.5 py-1 rounded-full transition-all ${
              !API_BASE_URL.includes("localhost") && !API_BASE_URL.includes("127.0.0.1")
                ? "bg-sky-600 text-white font-bold"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            Cloud ☁️
          </button>
        </div>

        {/* Language switch at top right */}
        <div className="absolute top-4 right-4 flex items-center gap-1.5 bg-slate-900/80 border border-white/10 rounded-full p-1">
          <button
            type="button"
            onClick={() => setLang("es")}
            className={`px-2.5 py-1 text-xs font-bold rounded-full transition-colors ${lang === "es" ? "bg-sky-600 text-white" : "text-slate-400 hover:text-slate-200"}`}
          >
            ES
          </button>
          <button
            type="button"
            onClick={() => setLang("en")}
            className={`px-2.5 py-1 text-xs font-bold rounded-full transition-colors ${lang === "en" ? "bg-sky-600 text-white" : "text-slate-400 hover:text-slate-200"}`}
          >
            EN
          </button>
        </div>

        <div className="w-full max-w-md bg-slate-900 border border-white/10 rounded-2xl p-6 space-y-6">
          <div className="text-center">
            <h1 className="text-2xl font-bold text-sky-400">{t.resetTitle}</h1>
            <p className="text-slate-400 text-sm mt-1">{t.resetSubtitle}</p>
          </div>
          <form onSubmit={handleReset} className="space-y-4">
            <div>
              <label className="block text-sm text-slate-300 mb-1">{t.newPasswordLabel}</label>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder={t.minChar}
                  className="w-full rounded-xl border border-white/10 bg-slate-950 pl-3 pr-10 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200 text-xs"
                >
                  {showPassword ? "👁️" : "👁️‍🗨️"}
                </button>
              </div>
            </div>
            {msg && (
              <p
                className={`text-xs p-3 rounded-lg border ${
                  msg.type === "success"
                    ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400"
                    : "bg-rose-500/10 border-rose-500/30 text-rose-400"
                }`}
              >
                {msg.text}
              </p>
            )}
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-sky-600 py-3 font-bold hover:bg-sky-500 disabled:opacity-50 transition-colors"
            >
              {loading ? t.savingPassword : t.savePassword}
            </button>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center px-6 py-12 text-white relative">
      {/* Backend API switch at top left */}
      <div className="absolute top-4 left-4 flex items-center gap-1.5 bg-slate-900/80 border border-white/10 rounded-full p-1 text-[11px] font-semibold z-50">
        <span className="px-2 text-slate-400">Backend:</span>
        <button
          type="button"
          onClick={() => {
            cambiarBaseUrl("http://localhost:8001");
            window.location.reload();
          }}
          className={`px-2.5 py-1 rounded-full transition-all ${
            API_BASE_URL.includes("localhost") || API_BASE_URL.includes("127.0.0.1")
              ? "bg-amber-600 text-white font-bold"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          Local 💻
        </button>
        <button
          type="button"
          onClick={() => {
            cambiarBaseUrl("https://vigilos-backend-818041355855.us-central1.run.app");
            window.location.reload();
          }}
          className={`px-2.5 py-1 rounded-full transition-all ${
            !API_BASE_URL.includes("localhost") && !API_BASE_URL.includes("127.0.0.1")
              ? "bg-sky-600 text-white font-bold"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          Cloud ☁️
        </button>
      </div>

      {/* Language switch at top right */}
      <div className="absolute top-4 right-4 flex items-center gap-1.5 bg-slate-900/80 border border-white/10 rounded-full p-1">
        <button
          type="button"
          onClick={() => setLang("es")}
          className={`px-2.5 py-1 text-xs font-bold rounded-full transition-colors ${lang === "es" ? "bg-sky-600 text-white" : "text-slate-400 hover:text-slate-200"}`}
        >
          ES
        </button>
        <button
          type="button"
          onClick={() => setLang("en")}
          className={`px-2.5 py-1 text-xs font-bold rounded-full transition-colors ${lang === "en" ? "bg-sky-600 text-white" : "text-slate-400 hover:text-slate-200"}`}
        >
          EN
        </button>
      </div>

      <div className="text-center mb-8 max-w-lg">
        <p className="text-sky-400 text-sm font-semibold tracking-widest uppercase mb-2">
          VigilOS Intelligence
        </p>
        <h1 className="text-4xl font-bold text-white mb-2">{t.title}</h1>
        <p className="text-slate-400 text-sm">
          {t.subtitle}
        </p>
      </div>

      <div className="w-full max-w-md bg-slate-900 border border-white/10 rounded-2xl p-6 space-y-6">
        {/* Selector de Tabs */}
        {tab !== "recover" && (
          <div className="flex border-b border-white/5 pb-3">
            <button
              type="button"
              onClick={() => {
                setTab("login");
                setMsg(null);
              }}
              className={`flex-1 text-center py-2 text-sm font-bold border-b-2 transition-colors ${
                tab === "login"
                  ? "border-sky-500 text-sky-400"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              {t.loginTab}
            </button>
            <button
              type="button"
              onClick={() => {
                setTab("register");
                setMsg(null);
              }}
              className={`flex-1 text-center py-2 text-sm font-bold border-b-2 transition-colors ${
                tab === "register"
                  ? "border-sky-500 text-sky-400"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              {t.registerTab}
            </button>
          </div>
        )}

        {/* Mensaje de feedback */}
        {msg && (
          <div
            className={`text-xs p-3 rounded-lg border ${
              msg.type === "success"
                ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-400"
                : "bg-rose-500/10 border-rose-500/30 text-rose-400"
            }`}
          >
            {msg.text}
          </div>
        )}

        {tab === "login" && (
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-sm text-slate-300 mb-1">{t.emailLabel}</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="guardia@pcdoctor.ai"
                className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
              />
            </div>
            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="block text-sm text-slate-300">{t.passwordLabel}</label>
                <button
                  type="button"
                  onClick={() => {
                    setTab("recover");
                    setMsg(null);
                  }}
                  className="text-xs text-sky-400 hover:underline"
                >
                  {t.forgotPassword}
                </button>
              </div>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••"
                  className="w-full rounded-xl border border-white/10 bg-slate-950 pl-3 pr-10 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200 text-xs"
                >
                  {showPassword ? "👁️" : "👁️‍🗨️"}
                </button>
              </div>
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-sky-600 py-3 font-bold hover:bg-sky-500 disabled:opacity-50 transition-colors"
            >
              {loading ? t.loggingIn : t.loginBtn}
            </button>
          </form>
        )}

        {tab === "register" && (
          <form onSubmit={handleRegister} className="space-y-4">
            <div>
              <label className="block text-sm text-slate-300 mb-1">{t.fullNameLabel}</label>
              <input
                type="text"
                required
                value={nombreCompleto}
                onChange={(e) => setNombreCompleto(e.target.value)}
                placeholder="Carlos Andrade"
                className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
              />
            </div>
            <div>
              <label className="block text-sm text-slate-300 mb-1">{t.emailLabel}</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="carlos@pcdoctor.ai"
                className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
              />
            </div>
            <div>
              <label className="block text-sm text-slate-300 mb-1">{t.passwordLabel}</label>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={t.minChar}
                  className="w-full rounded-xl border border-white/10 bg-slate-950 pl-3 pr-10 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200 text-xs"
                >
                  {showPassword ? "👁️" : "👁️‍🗨️"}
                </button>
              </div>
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-emerald-600 py-3 font-bold hover:bg-emerald-500 disabled:opacity-50 transition-colors"
            >
              {loading ? t.registering : t.registerBtn}
            </button>
          </form>
        )}

        {tab === "recover" && (
          <form onSubmit={handleRecover} className="space-y-4">
            <div className="text-center">
              <h2 className="text-lg font-bold text-sky-400">{t.recoverTitle}</h2>
              <p className="text-xs text-slate-400 mt-1">
                {t.recoverSubtitle}
              </p>
            </div>
            <div>
              <label className="block text-sm text-slate-300 mb-1">{t.emailLabel}</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="tu-correo@pcdoctor.ai"
                className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-sky-600 py-3 font-bold hover:bg-sky-500 disabled:opacity-50 transition-colors"
            >
              {loading ? t.recovering : t.recoverBtn}
            </button>
            <button
              type="button"
              onClick={() => {
                setTab("login");
                setMsg(null);
              }}
              className="w-full text-center text-xs text-slate-400 hover:text-slate-200"
            >
              {t.backToLogin}
            </button>
          </form>
        )}
      </div>

      <p className="mt-8 text-xs text-slate-600">
        VigilOS Access Control · PCDoctor · 2026
      </p>
    </div>
  );
}
