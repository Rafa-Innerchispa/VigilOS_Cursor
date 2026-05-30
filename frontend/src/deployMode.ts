export type DeployMode = "local" | "cloud";

const MODE_KEY = "vigilos_deploy_mode";
const LOCAL_API =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8001";
/** Misma API local con header cloud hasta tener Cloud Run Cursor desplegado */
const CLOUD_API =
  import.meta.env.VITE_CLOUD_API_URL?.trim() || LOCAL_API;

/** Modo de lectura admin/historial: local = SQLite, cloud = Supabase réplica. */
export function getDeployMode(): DeployMode {
  const stored = localStorage.getItem(MODE_KEY);
  return stored === "cloud" ? "cloud" : "local";
}

export function setDeployMode(mode: DeployMode): void {
  localStorage.setItem(MODE_KEY, mode);
  localStorage.setItem(
    "vigilos_api_url",
    mode === "cloud" ? CLOUD_API : LOCAL_API,
  );
  window.dispatchEvent(new CustomEvent("vigilos-mode-change", { detail: mode }));
}

export function getApiUrlForMode(mode: DeployMode): string {
  return mode === "cloud" ? CLOUD_API : LOCAL_API;
}

export function getActiveApiUrl(): string {
  const localDefault =
    import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8001";
  const mode = getDeployMode();
  const stored = localStorage.getItem("vigilos_api_url")?.trim();

  if (import.meta.env.DEV) {
    if (
      !stored ||
      stored.includes("localhost") ||
      stored.includes("127.0.0.1")
    ) {
      return localDefault;
    }
    if (stored.includes("run.app") || stored.includes("pcdoctor.ai")) {
      return localDefault;
    }
  }

  if (mode === "cloud") {
    return stored || CLOUD_API || localDefault;
  }
  return stored || localDefault;
}

export function deployModeLabel(mode: DeployMode): string {
  if (mode === "cloud") {
    return "EN LÍNEA · lectura Supabase (réplica nube)";
  }
  return "LOCAL · SQLite en tu PC (datos de garita, persisten al cerrar)";
}

export async function triggerSync(): Promise<Record<string, unknown>> {
  const paths = ["/api/v1/sync/run", "/api/sync/run"];
  let lastErr = "Sync no disponible";
  for (const path of paths) {
    try {
      const res = await fetch(`${LOCAL_API}${path}`, {
        method: "POST",
        headers: { "X-VigilOS-Mode": getDeployMode() },
      });
      const text = await res.text();
      if (res.ok) {
        return text ? JSON.parse(text) : { ok: true };
      }
      try {
        const j = JSON.parse(text);
        lastErr = j.detail || text;
      } catch {
        lastErr = text || `HTTP ${res.status}`;
      }
    } catch (e) {
      lastErr = e instanceof Error ? e.message : String(e);
    }
  }
  return { ok: false, error: lastErr };
}

export async function checkCloudAvailable(): Promise<boolean> {
  try {
    const res = await fetch(`${LOCAL_API}/health`, {
      headers: { "X-VigilOS-Mode": "cloud" },
    });
    if (!res.ok) return false;
    const data = await res.json();
    const sync = data?.sync as { remote_configured?: boolean } | undefined;
    return Boolean(sync?.remote_configured);
  } catch {
    return false;
  }
}

export async function switchDeployMode(next: DeployMode): Promise<void> {
  if (next === "cloud") {
    await triggerSync();
    const ok = await checkCloudAvailable();
    if (!ok) {
      setDeployMode("local");
      throw new Error(
        "Sin conexión a Supabase. Se mantiene modo LOCAL. Revisa REMOTE_DATABASE_URL.",
      );
    }
  }
  setDeployMode(next);
}
