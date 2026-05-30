import { ReactNode, useState } from "react";
import {
  deployModeLabel,
  getDeployMode,
  setDeployMode,
  type DeployMode,
} from "../deployMode";
import { refreshApiBaseUrl } from "../api";

interface Props {
  children: ReactNode;
}

export default function DeployModeGate({ children }: Props) {
  const [chosen, setChosen] = useState(() => !!localStorage.getItem("vigilos_deploy_mode"));

  const pick = (mode: DeployMode) => {
    setDeployMode(mode);
    refreshApiBaseUrl();
    setChosen(true);
  };

  if (chosen) {
    return <>{children}</>;
  }

  return (
    <div className="min-h-screen bg-slate-950 text-white flex flex-col items-center justify-center p-6">
      <div className="max-w-lg w-full bg-slate-900 border border-white/10 rounded-2xl p-8 space-y-6">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-sky-400">VigilOS Cursor</h1>
          <p className="text-slate-400 text-sm mt-2">
            Elige cómo quieres trabajar. En ambos modos la base local y Supabase
            se replican (botón Sincronizar en la barra superior).
          </p>
        </div>
        <button
          type="button"
          onClick={() => pick("local")}
          className="w-full text-left p-4 rounded-xl border border-amber-500/30 bg-amber-500/10 hover:bg-amber-500/20 transition-colors"
        >
          <div className="font-bold text-amber-300">Modo local</div>
          <div className="text-xs text-slate-300 mt-1">{deployModeLabel("local")}</div>
          <div className="text-[11px] text-slate-500 mt-2">
            Recomendado en tu PC. Datos en backend/vigilos_cursor.db y copia en
            Supabase.
          </div>
        </button>
        <button
          type="button"
          onClick={() => pick("cloud")}
          className="w-full text-left p-4 rounded-xl border border-sky-500/30 bg-sky-500/10 hover:bg-sky-500/20 transition-colors"
        >
          <div className="font-bold text-sky-300">Modo nube</div>
          <div className="text-xs text-slate-300 mt-1">{deployModeLabel("cloud")}</div>
          <div className="text-[11px] text-slate-500 mt-2">
            Lectura/escritura principal en Supabase. Requiere REMOTE_DATABASE_URL
            en .env del backend.
          </div>
        </button>
      </div>
    </div>
  );
}
