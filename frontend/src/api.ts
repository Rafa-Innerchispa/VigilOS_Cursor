import { getActiveApiUrl, getDeployMode, triggerSync } from "./deployMode";
import { intelligenceGatewayHeader } from "./lib/intelligenceGateway";

export let API_BASE_URL = getActiveApiUrl();

export function refreshApiBaseUrl(): void {
  API_BASE_URL = getActiveApiUrl();
}

export function cambiarBaseUrl(nuevaUrl: string) {
  API_BASE_URL = nuevaUrl;
  localStorage.setItem("vigilos_api_url", nuevaUrl);
}

/** Espera a que el backend local responda (arranque del .bat). */
export async function waitForBackendReady(
  maxMs = 20000,
  intervalMs = 400,
): Promise<boolean> {
  const deadline = Date.now() + maxMs;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(`${API_BASE_URL}/health`, {
        headers: { "X-VigilOS-Mode": "local" },
      });
      if (res.ok) return true;
    } catch {
      /* backend aún no levanta */
    }
    await new Promise((r) => setTimeout(r, intervalMs));
  }
  return false;
}

async function fetchWithRetry(
  input: RequestInfo | URL,
  init?: RequestInit,
  attempts = 4,
  delayMs = 350,
): Promise<Response> {
  let lastErr: unknown;
  for (let i = 0; i < attempts; i += 1) {
    try {
      const res = await apiFetch(input, init);
      if (res.ok || res.status < 500) return res;
      lastErr = new Error(`HTTP ${res.status}`);
    } catch (e) {
      lastErr = e;
    }
    if (i < attempts - 1) {
      await new Promise((r) => setTimeout(r, delayMs));
    }
  }
  throw lastErr instanceof Error ? lastErr : new Error(String(lastErr));
}

export async function apiFetch(
  input: RequestInfo | URL,
  init?: RequestInit,
): Promise<Response> {
  const headers = new Headers(init?.headers);
  if (!headers.has("X-VigilOS-Mode")) {
    headers.set("X-VigilOS-Mode", getDeployMode());
  }
  for (const [k, v] of Object.entries(intelligenceGatewayHeader())) {
    headers.set(k, v);
  }
  return fetch(input, { ...init, headers });
}

export interface NuevaVisitaPayload {
  cedula?: string;
  empresa_proveedor: string;
  nombre_visitante?: string;
  foto_cedula?: string;
  foto_rostro?: string;
  torre?: string;
  departamento?: string;
  placa?: string;
  motivo_visita?: string;
  color_vehiculo?: string;
  cantidad_personas?: number;
  acompanantes?: string; // JSON string
  tipo_visitante?: string;
  tipo_garita?: string;
  usuario_guardia?: string;
  hardware_snapshots?: any;
  tipo_documento?: string;
  nacionalidad?: string;
  pais_origen?: string;
  estado?: string;
  correo_visitante?: string;
  marca_vehiculo?: string;
  residente_id?: string;
  residente_nombre?: string;
  residente_email?: string;
}

export interface AnalisisRiesgo {
  score_riesgo: number;
  nivel: string;
  alerta_visual: boolean;
  confianza_identificacion: number;
  personas_detectadas: number;
  vehiculo_detectado: boolean;
  placa_visible: string | null;
  objetos_sospechosos: boolean;
  iluminacion_adecuada: boolean;
  observaciones: string;
  recomendacion: string;
}

export interface RiskCard {
  visita_id: string;
  timestamp: string;
  score_riesgo: number;
  nivel: string;
  color: string;
  decision: string;
  reporte_guardia: string;
  reporte_openai?: string;
  reporte_fuente?: string;
  visitante: {
    cedula_mascarada?: string | null;
    empresa_proveedor?: string;
    torre?: string | null;
    departamento?: string | null;
    placa?: string | null;
    motivo_visita?: string | null;
  };
  supervision_humana_requerida: boolean;
}

export interface NuevaVisitaResponse {
  cedula?: string;
  empresa_proveedor: string;
  score: number;
  decision: string;
  reporte_guardia: string;
  gateway_inteligencia?: string;
  risk_card: RiskCard;
  detalle?: any;
  historial_visitante?: any[];
  color_vehiculo?: string;
  cantidad_personas?: number;
  acompanantes?: string;
  tipo_visitante?: string;
  tipo_garita?: string;
  usuario_guardia?: string;
  placa?: string;
}

export interface UploadSnapshotResponse {
  status: string;
  origen?: string | null;
  analisis_riesgo: AnalisisRiesgo;
  fuente: string;
}

export interface CedulaScraperResponse {
  cedula: string;
  visitor_name: string;
  company: string;
  fuente: string;
  status: string;
  mock: boolean;
  detalle?: Record<string, unknown>;
}

export interface VisitaRegistro extends NuevaVisitaResponse {
  id: string;
  registrado_en: string;
  nombre_visitante?: string;
}

const STORAGE_KEY = "vigilos_visitas";

export async function checkHealth(): Promise<{
  ok: boolean;
  data?: Record<string, unknown>;
}> {
  try {
    const response = await apiFetch(`${API_BASE_URL}/health`);
    const data = response.ok
      ? ((await response.json()) as Record<string, unknown>)
      : undefined;
    return { ok: response.ok, data };
  } catch {
    return { ok: false };
  }
}

export async function crearVisita(
  payload: NuevaVisitaPayload,
): Promise<NuevaVisitaResponse> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/visita/nueva`, {
    method: "POST",
    headers: {
      "X-VigilOS-Mode": "local",
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al crear la visita");
  }

  const data = (await response.json()) as NuevaVisitaResponse;
  triggerSync().catch(() => undefined);
  return data;
}

export async function uploadSnapshot(
  snapshot: string,
  origen = "bridge",
): Promise<UploadSnapshotResponse> {
  const endpoints = [
    `${API_BASE_URL}/api/v1/visita/upload-snapshot`,
    `${API_BASE_URL}/api/visita/upload-snapshot`,
  ];
  let response: Response | null = null;
  for (const endpoint of endpoints) {
    response = await apiFetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ snapshot, image_base64: snapshot, origen }),
    });
    if (response.status !== 404) {
      break;
    }
  }

  if (!response) {
    throw new Error("No se pudo contactar endpoint de snapshot");
  }

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al analizar el snapshot");
  }

  return (await response.json()) as UploadSnapshotResponse;
}

export async function scraperCedula(
  cedula: string,
): Promise<CedulaScraperResponse> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/scraper/cedula/${cedula}`);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al consultar scraper de cédula");
  }
  return (await response.json()) as CedulaScraperResponse;
}

/** Activos en SQLite local (rápido; no espera sync con nube). */
export async function getVisitasActivas(estado?: "dentro" | "esperado"): Promise<any[]> {
  const q = estado ? `?estado=${encodeURIComponent(estado)}` : "";
  const response = await fetchWithRetry(
    `${API_BASE_URL}/api/v1/visita/activos${q}`,
  );
  if (!response.ok) {
    throw new Error((await response.text()) || "Error al cargar visitas activas");
  }
  return (await response.json()) as any[];
}

export async function getHistorialVisitante(cedula: string): Promise<any[]> {
  const response = await apiFetch(
    `${API_BASE_URL}/api/v1/visita/historial?cedula=${encodeURIComponent(cedula)}`,
    { headers: { "X-VigilOS-Mode": "local" } },
  );
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al obtener historial del visitante");
  }
  return (await response.json()) as any[];
}

/** Visita con estado `dentro` para la cédula (ingreso sin salida registrada). */
export function qrPayloadFromVisitaId(visitaId: string): string {
  return `VIGILOS:${visitaId}`;
}

export function qrImageUrl(visitaId: string): string {
  const data = encodeURIComponent(qrPayloadFromVisitaId(visitaId));
  return `https://api.qrserver.com/v1/create-qr-code/?size=400x400&data=${data}&ecc=H&margin=2`;
}

export async function buscarInvitacionPorCedula(cedula: string): Promise<any> {
  const response = await apiFetch(
    `${API_BASE_URL}/api/v1/visita/invitacion-por-cedula?cedula=${encodeURIComponent(cedula)}`,
  );
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al buscar invitación");
  }
  return response.json();
}

export async function listarVisitasRecientes(
  estado?: string,
  limit = 80,
): Promise<{ total: number; resultados: any[] }> {
  const params = new URLSearchParams({ limit: String(limit) });
  if (estado) params.set("estado", estado);
  const response = await apiFetch(
    `${API_BASE_URL}/api/v1/visita/historial/recientes?${params}`,
    { headers: { "X-VigilOS-Mode": "local" } },
  );
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json();
}

export async function buscarHistorialGlobal(
  q: string,
  estado?: string,
): Promise<{ total: number; resultados: any[]; sugerencia?: string; tokens?: string[] }> {
  const trimmed = q.trim();
  if (trimmed.length < 2) {
    return listarVisitasRecientes(estado);
  }
  const params = new URLSearchParams({ q: trimmed });
  if (estado) params.set("estado", estado);
  const response = await apiFetch(
    `${API_BASE_URL}/api/v1/visita/historial/buscar?${params}`,
    { headers: { "X-VigilOS-Mode": "local" } },
  );
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json();
}

export async function getPersonaTimeline(cedula: string): Promise<any> {
  const response = await apiFetch(
    `${API_BASE_URL}/api/v1/visita/persona/${encodeURIComponent(cedula.trim())}`,
  );
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json();
}

export async function analisisHackathonCompleto(payload: {
  nombre_visitante: string;
  empresa?: string;
  cedula?: string;
  rostro_b64?: string | null;
  cedula_b64?: string | null;
  usar_snapshots_bridge?: boolean;
}): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/hackathon/analisis-completo`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json();
}

export async function getHackathonStatus(): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/hackathon/status`);
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export async function getTriggerWareInfo(): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/triggerware/info`);
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export async function guardarReporteJira(payload: {
  visitante: string;
  empresa: string;
  reporte: string;
  score?: number;
  nivel?: string;
  decision?: string;
  cedula?: string;
  placa?: string;
  visita_id?: string;
}): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/triggerware/guardar-reporte-jira`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error((await response.text()) || "Error al guardar en Jira");
  }
  return response.json();
}

export async function getTriggerWareEstado(): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/triggerware/estado`);
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export async function pollTriggerWare(): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/triggerware/poll`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error((await response.text()) || "Error al sincronizar TriggerWare");
  }
  return response.json();
}

export async function probarTriggerWare(payload: {
  empresa: string;
  visitante?: string;
  nivel?: string;
  evento?: string;
  conector_sugerido?: string;
  cedula?: string;
  placa?: string;
}): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/triggerware/probar`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al probar TriggerWare");
  }
  return response.json();
}

export async function cancelarInvitacion(visitaId: string): Promise<void> {
  const response = await apiFetch(
    `${API_BASE_URL}/api/v1/visita/invitacion/${visitaId}/cancelar`,
    { method: "POST" },
  );
  if (!response.ok) {
    throw new Error(await response.text());
  }
}

/** Misma fuente que la pestaña Activos (SQLite local, estado dentro). */
export async function buscarVisitaActivaPorCedula(
  cedula: string,
): Promise<any | null> {
  const ced = cedula.trim();
  if (!ced || ced.length < 4) return null;
  try {
    const activos = await getVisitasActivas("dentro");
    const norm = (x: string) => x.replace(/\D/g, "");
    const exact = activos.find(
      (v: any) => (v.cedula || "").trim() === ced,
    );
    if (exact) return exact;
    const byDigits = activos.find(
      (v: any) => norm(String(v.cedula || "")) === norm(ced),
    );
    if (byDigits) return byDigits;
    const hist = await getHistorialVisitante(ced);
    const activa = hist.find(
      (v: any) => String(v.estado || "").toLowerCase() === "dentro",
    );
    return activa ?? null;
  } catch {
    return null;
  }
}

export function guardarVisitaLocal(
  visita: NuevaVisitaResponse,
  meta?: { nombre?: string },
): VisitaRegistro {
  const registro: VisitaRegistro = {
    ...visita,
    id: visita.risk_card?.visita_id ?? crypto.randomUUID(),
    registrado_en: new Date().toISOString(),
    nombre_visitante: meta?.nombre,
  };

  const anteriores = getVisitasLocales();
  localStorage.setItem(
    STORAGE_KEY,
    JSON.stringify([registro, ...anteriores].slice(0, 50)),
  );
  return registro;
}

export function getVisitasLocales(): VisitaRegistro[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    return JSON.parse(raw) as VisitaRegistro[];
  } catch {
    return [];
  }
}

export function decisionBadgeClass(decision: string): string {
  if (decision === "acceso") {
    return "border-emerald-500/50 bg-emerald-500/15 text-emerald-300";
  }
  if (decision === "revision") {
    return "border-amber-500/50 bg-amber-500/15 text-amber-300";
  }
  return "border-rose-500/50 bg-rose-500/15 text-rose-300";
}

export function nivelDotClass(nivel: string): string {
  if (nivel === "bajo") return "bg-emerald-500";
  if (nivel === "medio") return "bg-amber-500";
  return "bg-rose-500";
}

export async function registrarUsuario(payload: any): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/identity/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al registrar usuario");
  }
  return response.json();
}

export async function loginUsuario(payload: any): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/identity/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al iniciar sesión");
  }
  return response.json();
}

export async function recuperarPassword(email: string): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/identity/recover`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email }),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al enviar correo de recuperación");
  }
  return response.json();
}

export async function resetPassword(payload: any): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/identity/reset`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al restablecer contraseña");
  }
  return response.json();
}

export async function listarUsuarios(): Promise<any[]> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/identity/users`);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al obtener lista de usuarios");
  }
  return response.json() as Promise<any[]>;
}

export async function aprobarUsuario(payload: any): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/identity/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al actualizar usuario");
  }
  return response.json();
}

export function validarPlacaEcuatoriana(placa: string): boolean {
  const limpia = placa.trim().toUpperCase().replace(/[^A-Z0-9]/g, "");
  if (limpia.length < 6 || limpia.length > 8) return false;
  return /^[A-Z]{2,3}\d{3,4}$/.test(limpia);
}

export async function getHistorialVehicular(
  estado?: string,
): Promise<any[]> {
  const q = estado ? `?estado=${encodeURIComponent(estado)}` : "";
  const response = await apiFetch(
    `${API_BASE_URL}/api/v1/visita/historial/vehicular${q}`,
  );
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json();
}

export async function verificarPlacaSalida(payload: {
  foto_placa: string;
  placa_registrada: string;
  color_registrado?: string;
}): Promise<any> {
  const urls = [
    `${API_BASE_URL}/api/v1/vision/verificar-placa`,
    `${API_BASE_URL}/api/vision/verificar-placa`,
  ];
  let response: Response | null = null;
  for (const url of urls) {
    response = await apiFetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (response.status !== 404) break;
  }
  if (!response?.ok) {
    throw new Error((await response?.text()) || "Error verificando placa");
  }
  return response.json();
}

export async function registrarSalidaVehicular(payload: {
  visita_id: string;
  novedades?: string;
  personas_salida?: number;
  foto_placa_salida?: string;
  color_observado?: string;
  veredicto_visual?: string;
}): Promise<any> {
  const response = await apiFetch(
    `${API_BASE_URL}/api/v1/visita/registrar-salida-vehicular`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json();
}

export async function registrarSalida(visitaId: string): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/visita/registrar-salida`, {
    method: "POST",
    headers: {
      "X-VigilOS-Mode": "local",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ visita_id: visitaId }),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al registrar la salida");
  }
  return response.json();
}

export function validarCedulaEcuatoriana(cedula: string): boolean {
  const c = cedula.trim().replace(/\D/g, "");
  if (c.length !== 10) return false;
  
  const provincia = parseInt(c.substring(0, 2), 10);
  if (provincia < 1 || provincia > 24) return false;
  
  const tercerDigito = parseInt(c.charAt(2), 10);
  if (tercerDigito < 0 || tercerDigito > 6) return false;
  
  const coeficientes = [2, 1, 2, 1, 2, 1, 2, 1, 2];
  let suma = 0;
  for (let i = 0; i < 9; i++) {
    let valor = parseInt(c.charAt(i), 10) * coeficientes[i];
    if (valor > 9) valor -= 9;
    suma += valor;
  }
  
  const verificadorCalculado = (10 - (suma % 10)) % 10;
  const verificadorReal = parseInt(c.charAt(9), 10);
  return verificadorCalculado === verificadorReal;
}

export async function scraperPlaca(placa: string): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/scraper/placa/${placa}`);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al consultar la placa");
  }
  return response.json();
}

export interface AnalisisVisionResponse {
  veredicto: string;
  resumen: string;
  gateway_inteligencia?: string;
  fuentes?: {
    ocr?: string | null;
    match_facial?: string | null;
    analisis_visual?: string | null;
    serp?: string | null;
  };
  match_facial: {
    mismo_individuo?: boolean;
    confianza?: number;
    observaciones?: string;
  };
  analisis_visual?: Record<string, unknown>;
  serp_flags?: string[];
  datos_extraidos?: Record<string, unknown>;
  verificacion?: {
    modelo_vision?: string;
    proveedor?: string;
    match_llm_real?: boolean;
    ocr_llm_real?: boolean;
    visual_llm_real?: boolean;
    osint_motor?: string;
    osint_resultados_google?: number;
    como_validar?: string;
  };
}

export async function analizarVisionCompleto(payload: {
  foto_cedula: string;
  foto_rostro: string;
  cedula?: string;
  empresa_proveedor?: string;
}): Promise<AnalisisVisionResponse> {
  const endpoints = [
    `${API_BASE_URL}/api/v1/vision/analizar`,
    `${API_BASE_URL}/api/vision/analizar`,
  ];
  let response: Response | null = null;
  for (const url of endpoints) {
    response = await apiFetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (response.status !== 404) break;
  }
  if (!response || !response.ok) {
    const detail = response ? await response.text() : "Sin respuesta";
    throw new Error(detail || "Error en análisis visual");
  }
  return (await response.json()) as AnalisisVisionResponse;
}

export async function getVisitaPorId(visitaId: string): Promise<any> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/visita/${visitaId}`);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al obtener la visita");
  }
  return response.json();
}

export async function confirmarIngresoGarita(
  visitaId: string,
  payload: {
    placa_observada?: string;
    color_observado?: string;
    cantidad_personas_observada?: number;
    novedades?: string;
    foto_placa_observada?: string;
    usuario_guardia?: string;
  },
): Promise<{ status: string; message: string; visita_id: string; estado: string }> {
  const response = await apiFetch(
    `${API_BASE_URL}/api/v1/visita/${encodeURIComponent(visitaId)}/confirmar-ingreso-garita`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al confirmar ingreso en garita");
  }
  return response.json();
}

export interface DiagnosticoSistema {
  supabase: { configurada?: boolean; conectada?: boolean; error?: string };
  bridge: { url?: string; activo?: boolean; error?: string; lpr_mock?: boolean; puerta_mock?: boolean };
  aiml: Record<string, unknown>;
  recomendaciones: string[];
  listo?: boolean;
}

export async function fetchDiagnosticoSistema(): Promise<DiagnosticoSistema> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/sistema/diagnostico`);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Diagnóstico no disponible");
  }
  return response.json();
}

export async function syncSupabaseAhora(): Promise<unknown> {
  const response = await apiFetch(`${API_BASE_URL}/api/v1/sistema/sync-supabase`, {
    method: "POST",
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Sync Supabase falló");
  }
  return response.json();
}

export async function transcribirVozMotivo(
  audioBlob: Blob,
  filename = "motivo.webm",
): Promise<{ texto: string; fuente?: string }> {
  const form = new FormData();
  form.append("audio", audioBlob, filename);
  const response = await apiFetch(`${API_BASE_URL}/api/v1/speech/transcribir`, {
    method: "POST",
    body: form,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || "Error al transcribir voz");
  }
  return response.json();
}
