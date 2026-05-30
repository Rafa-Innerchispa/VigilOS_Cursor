import { useState, useEffect } from "react";
import RoleSelector from "./components/RoleSelector";
import GuardianScreen from "./components/GuardianScreen";
import LobbyScreen from "./components/LobbyScreen";
import AdminDashboard from "./components/AdminDashboard";
import ResidentPortal from "./components/ResidentPortal";
import DeployModeGate from "./components/DeployModeGate";
import VigilModeBanner from "./components/VigilModeBanner";
import { refreshApiBaseUrl } from "./api";

export default function App() {
  const [user, setUser] = useState<any>(null);
  const [simulatedRol, setSimulatedRol] = useState<string | null>(null);

  useEffect(() => {
    refreshApiBaseUrl();
  }, []);

  useEffect(() => {
    // Restaurar sesión desde localStorage
    const saved = localStorage.getItem("vigilos_user");
    if (saved) {
      try {
        setUser(JSON.parse(saved));
      } catch {
        localStorage.removeItem("vigilos_user");
      }
    }
  }, []);

  const handleLogout = () => {
    localStorage.removeItem("vigilos_user");
    setUser(null);
    setSimulatedRol(null);
  };

  if (!user) {
    return (
      <DeployModeGate>
        <VigilModeBanner />
        <RoleSelector
          onLoginSuccess={(u) => {
            localStorage.setItem("vigilos_user", JSON.stringify(u));
            setUser(u);
          }}
        />
      </DeployModeGate>
    );
  }

  const activeRol = (user.rol === "admin" && simulatedRol) ? simulatedRol : user.rol;

  const rolEtiqueta = (rol: string) => {
    switch (rol) {
      case "admin":
        return "Administrador";
      case "guardia_lobby_principal":
        return "Lobby principal (peatonal)";
      case "guardia_lobby_estudios":
        return "Estudios Bellini (peatonal)";
      case "guardia_garita_entrada":
        return "Garita entrada (vehicular)";
      case "guardia_garita_salida":
        return "Garita salida (vehicular)";
      case "residente":
        return "Residente";
      default:
        return rol;
    }
  };

  const renderActiveScreen = () => {
    if (activeRol === "admin") {
      return <AdminDashboard user={user} onLogout={handleLogout} />;
    }
    if (activeRol === "residente") {
      return <ResidentPortal user={user} onLogout={handleLogout} />;
    }
    if (activeRol === "guardia_lobby_principal" || activeRol === "guardia_lobby_estudios") {
      return <GuardianScreen user={{ ...user, rol: activeRol }} onBack={handleLogout} />;
    }
    return <LobbyScreen user={{ ...user, rol: activeRol }} onBack={handleLogout} />;
  };

  return (
    <DeployModeGate>
    <div className="min-h-screen bg-slate-950 text-white flex flex-col">
      <VigilModeBanner />
      {user.rol === "admin" && (
        <div className="bg-slate-900 border-b border-sky-500/20 px-4 py-2 flex flex-wrap items-center justify-between gap-4 text-xs font-semibold z-50">
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-sky-500 animate-ping"></span>
            <span className="text-sky-400">Modo de usuario:</span>
            <span className="text-white">{rolEtiqueta(activeRol)}</span>
            {simulatedRol && simulatedRol !== "admin" && (
              <span className="text-slate-500 font-normal">
                (sesión admin · vista de garita)
              </span>
            )}
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => setSimulatedRol("admin")}
              className={`px-3 py-1.5 rounded-lg border transition-all ${
                (!simulatedRol || simulatedRol === "admin")
                  ? "bg-sky-600 border-sky-500 text-white"
                  : "bg-slate-950 border-white/10 text-slate-400 hover:text-slate-200"
              }`}
            >
              Panel Admin
            </button>
            <button
              onClick={() => setSimulatedRol("guardia_lobby_principal")}
              className={`px-3 py-1.5 rounded-lg border transition-all ${
                simulatedRol === "guardia_lobby_principal"
                  ? "bg-sky-600 border-sky-500 text-white"
                  : "bg-slate-950 border-white/10 text-slate-400 hover:text-slate-200"
              }`}
            >
              Lobby (Peatonal)
            </button>
            <button
              onClick={() => setSimulatedRol("guardia_garita_entrada")}
              className={`px-3 py-1.5 rounded-lg border transition-all ${
                simulatedRol === "guardia_garita_entrada"
                  ? "bg-sky-600 border-sky-500 text-white"
                  : "bg-slate-950 border-white/10 text-slate-400 hover:text-slate-200"
              }`}
            >
              Garita (Vehicular)
            </button>
            <button
              onClick={() => setSimulatedRol("residente")}
              className={`px-3 py-1.5 rounded-lg border transition-all ${
                simulatedRol === "residente"
                  ? "bg-sky-600 border-sky-500 text-white"
                  : "bg-slate-950 border-white/10 text-slate-400 hover:text-slate-200"
              }`}
            >
              Residente
            </button>
          </div>
        </div>
      )}
      <div className="flex-1 flex flex-col">
        {renderActiveScreen()}
      </div>
    </div>
    </DeployModeGate>
  );
}
