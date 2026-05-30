import { useEffect, useState } from "react";
import {
  checkCloudAvailable,
  deployModeLabel,
  getDeployMode,
  setDeployMode,
  switchDeployMode,
  triggerSync,
  type DeployMode,
} from "../deployMode";
import { API_BASE_URL, refreshApiBaseUrl } from "../api";

type LocalStats = {
  total: number;
  dentro: number;
  esperado: number;
  salido: number;
  usuarios: number;
};

export default function VigilModeBanner() {
  const [mode, setMode] = useState<DeployMode>(getDeployMode());
  const [syncing, setSyncing] = useState(false);
  const [syncMsg, setSyncMsg] = useState<string | null>(null);
  const [cloudOk, setCloudOk] = useState<boolean | null>(null);
  const [localStats, setLocalStats] = useState<LocalStats | null>(null);

  useEffect(() => {
    const onChange = () => {
      setMode(getDeployMode());
      refreshApiBaseUrl();
    };
    window.addEventListener("vigilos-mode-change", onChange);
    return () => window.removeEventListener("vigilos-mode-change", onChange);
  }, []);

  const loadStats = async () => {
    try {
      const res = await fetch(`${API_BASE_URL}/health`, {
        headers: { "X-VigilOS-Mode": "local" },
      });
      if (!res.ok) return;
      const data = await res.json();
      if (data.visitas_local) setLocalStats(data.visitas_local);
    } catch {
      /* backend arrancando */
    }
  };

  useEffect(() => {
    const tick = async () => {
      setCloudOk(await checkCloudAvailable());
      await loadStats();
    };
    tick();
    const id = window.setInterval(tick, 30000);
    return () => window.clearInterval(id);
  }, []);

  const formatSyncError = (raw: string) => {
    const low = raw.toLowerCase();
    if (low.includes("could not translate host name") || low.includes("unknown server error")) {
      return (
        "Supabase no alcanzable (DNS/red). La garita sigue en SQLite local."
      );
    }
    return raw.length > 200 ? `${raw.slice(0, 200)}…` : raw;
  };

  useEffect(() => {
    const autoSync = async () => {
      const r = await triggerSync();
      if (r.ok === false && r.error) {
        setSyncMsg(`Auto-sync: ${formatSyncError(String(r.error))}`);
      } else if (r.ok !== false) {
        setSyncMsg("Réplica automática local ↔ Supabase");
      }
      await loadStats();
    };
    const t0 = window.setTimeout(autoSync, 20000);
    const id = window.setInterval(autoSync, 60000);
    return () => {
      window.clearTimeout(t0);
      window.clearInterval(id);
    };
  }, []);

  const onSync = async () => {
    setSyncing(true);
    setSyncMsg(null);
    try {
      const r = await triggerSync();
      setSyncMsg(
        r.ok === false ? `Error: ${r.error}` : "Sincronizado: SQLite ↔ Supabase",
      );
      await loadStats();
    } catch (e) {
      setSyncMsg(e instanceof Error ? e.message : "Error de sincronización");
    } finally {
      setSyncing(false);
    }
  };

  const goLocal = () => {
    setDeployMode("local");
    refreshApiBaseUrl();
    setMode("local");
    setSyncMsg("Vista LOCAL (SQLite en tu PC)");
  };

  const goOnline = async () => {
    setSyncing(true);
    setSyncMsg(null);
    try {
      await switchDeployMode("cloud");
      refreshApiBaseUrl();
      setMode("cloud");
      setSyncMsg("Vista EN LÍNEA (Supabase). Garita sigue guardando en SQLite.");
    } catch (e) {
      setSyncMsg(e instanceof Error ? e.message : "No se pudo cambiar a en línea");
      goLocal();
    } finally {
      setSyncing(false);
    }
  };

  const isLocalApi =
    API_BASE_URL.includes("localhost") || API_BASE_URL.includes("127.0.0.1");

  return (
    <div className="sticky top-0 z-[100] border-b px-3 py-2 text-xs flex flex-wrap items-center justify-between gap-2 bg-amber-950/90 border-amber-500/40">
      <div className="flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-2 font-semibold">
        <div className="flex items-center gap-2">
          <span
            className={`w-2 h-2 rounded-full ${mode === "local" ? "bg-emerald-400" : "bg-sky-400"}`}
          />
          <span>{deployModeLabel(mode)}</span>
        </div>
        {localStats && (
          <span className="text-[10px] text-amber-100/90 font-normal">
            BD local: {localStats.total} visitas · {localStats.dentro} dentro ·{" "}
            {localStats.salido} salidos · {localStats.usuarios} usuario(s)
          </span>
        )}
        <span className="text-slate-400 font-normal text-[10px]">
          Archivo: backend/vigilos_cursor.db
          {!isLocalApi ? " · API remota" : ""}
          {cloudOk === false ? " · Supabase no disponible" : ""}
        </span>
      </div>
      <div className="flex items-center gap-2 flex-wrap">
        <button
          type="button"
          disabled={syncing || mode === "local"}
          onClick={goLocal}
          className={`px-2.5 py-1 rounded-lg border disabled:opacity-50 ${
            mode === "local"
              ? "border-emerald-500/60 bg-emerald-500/20 text-emerald-200"
              : "border-white/20 text-slate-300 hover:bg-white/5"
          }`}
        >
          Local
        </button>
        <button
          type="button"
          disabled={syncing || mode === "cloud"}
          onClick={() => void goOnline()}
          className={`px-2.5 py-1 rounded-lg border disabled:opacity-50 ${
            mode === "cloud"
              ? "border-sky-500/60 bg-sky-500/20 text-sky-200"
              : "border-white/20 text-slate-300 hover:bg-white/5"
          }`}
        >
          En línea
        </button>
        <button
          type="button"
          disabled={syncing}
          onClick={() => void onSync()}
          className="px-2.5 py-1 rounded-lg border border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/10 disabled:opacity-50"
          title="Copia SQLite → Supabase (jueces / portal)"
        >
          {syncing ? "…" : "Sincronizar"}
        </button>
        {syncMsg && (
          <span className="text-[10px] text-slate-300 max-w-[280px]">{syncMsg}</span>
        )}
      </div>
    </div>
  );
}
