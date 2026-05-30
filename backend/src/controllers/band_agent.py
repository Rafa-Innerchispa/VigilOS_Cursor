"""Endpoints BAND / LabLab — lectura priorizando BD en línea (Supabase)."""

import logging
import os

logger = logging.getLogger(__name__)

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import _running_on_cloud_run, get_db
import models
from deps.band_auth import require_band_access
from deps.band_session import (
    COOKIE_NAME,
    create_session_token,
    hash_password,
    role_may_view_band,
    session_from_request,
)
from services.band_agent_service import (
    executive_summary_for_judges,
    list_alerts_for_band,
    query_for_judges,
)

router = APIRouter(tags=["band-agent"])

_BAND_PORTAL_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>VigilOS — Informe de seguridad (BAND)</title>
  <style>
    :root{--bg:#0b1120;--card:#151d2e;--border:#2a3650;--text:#e8eef7;--muted:#94a3b8;--accent:#2dd4bf;--warn:#fbbf24;--danger:#f87171;--ok:#4ade80}
    *{box-sizing:border-box}
    body{margin:0;font-family:"Segoe UI",system-ui,sans-serif;background:var(--bg);color:var(--text);line-height:1.45}
    .wrap{max-width:1100px;margin:0 auto;padding:1.25rem 1.5rem 3rem}
    header.report-head{border-bottom:1px solid var(--border);padding-bottom:1rem;margin-bottom:1.25rem}
    header h1{margin:0;font-size:1.55rem;font-weight:700;letter-spacing:-.02em}
    header .sub{color:var(--muted);font-size:.9rem;margin-top:.35rem}
    .meta{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.75rem}
    .badge{font-size:.72rem;padding:.25rem .55rem;border-radius:999px;border:1px solid var(--border);background:var(--card)}
    .badge.live{border-color:var(--ok);color:var(--ok)}
    .badge.warn{border-color:var(--warn);color:var(--warn)}
    .login-wrap{min-height:70vh;display:flex;align-items:center;justify-content:center}
    .login-card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:2rem;max-width:400px;width:100%;box-shadow:0 20px 50px #0006}
    .login-card h2{margin:0 0 .25rem;font-size:1.35rem}
    .login-card p{color:var(--muted);font-size:.85rem;margin:0 0 1.25rem}
    .field{margin-bottom:1rem}
    .field label{font-size:.75rem;color:var(--muted);display:block;margin-bottom:.35rem}
    .field input{width:100%;padding:.65rem .75rem;border-radius:8px;border:1px solid var(--border);background:#0f172a;color:var(--text)}
    .toolbar{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;margin-bottom:1rem;justify-content:space-between}
    .toolbar .user{font-size:.85rem;color:var(--muted)}
    .hidden{display:none!important}
    button{padding:.55rem 1rem;border-radius:8px;border:0;background:var(--accent);color:#042f2e;font-weight:700;cursor:pointer}
    button.secondary{background:#334155;color:#e2e8f0}
    button:disabled{opacity:.5;cursor:not-allowed}
    .kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:.75rem;margin-bottom:1.25rem}
    .kpi .card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:1rem}
    .kpi .val{font-size:1.75rem;font-weight:800;color:var(--accent)}
    .kpi .lbl{font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-top:.2rem}
    section{margin-bottom:1.5rem}
    section h2{font-size:1rem;margin:0 0 .65rem;color:var(--accent);font-weight:600}
    table{width:100%;border-collapse:collapse;font-size:.82rem;background:var(--card);border-radius:12px;overflow:hidden;border:1px solid var(--border)}
    th,td{padding:.55rem .65rem;text-align:left;border-bottom:1px solid var(--border)}
    th{background:#1e293b;color:var(--muted);font-weight:600;font-size:.7rem;text-transform:uppercase}
    tr:last-child td{border-bottom:0}
    .risk{display:inline-block;padding:.15rem .45rem;border-radius:6px;font-size:.68rem;font-weight:700;text-transform:uppercase}
    .risk.alto{background:#7f1d1d;color:#fecaca}
    .risk.medio{background:#78350f;color:#fde68a}
    .risk.bajo{background:#14532d;color:#bbf7d0}
    .ia-box{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:1rem}
    .ia-box textarea{width:100%;min-height:72px;padding:.6rem;border-radius:8px;border:1px solid var(--border);background:#0f172a;color:var(--text);resize:vertical}
    .ia-answer{margin-top:.75rem;padding:1rem;background:#0f172a;border-radius:8px;border-left:3px solid var(--accent);white-space:pre-wrap;font-size:.9rem}
    .empty{color:var(--muted);font-style:italic;padding:1rem;text-align:center}
    .aviso{background:#422006;border:1px solid #b45309;color:#fde68a;padding:.75rem 1rem;border-radius:8px;margin-bottom:1rem;font-size:.85rem}
    footer{margin-top:2rem;font-size:.75rem;color:var(--muted);text-align:center}
    @media print{body{background:#fff;color:#111}.auth,.no-print{display:none!important}.card,table{border-color:#ccc}}
  </style>
</head>
<body>
  <div id="login-screen" class="wrap login-wrap">
    <div class="login-card">
      <h2>Acceso evaluadores</h2>
      <p>Informe VigilOS · Torres Bellini. Use su cuenta aprobada (admin o evaluador).</p>
      <div class="field">
        <label>Correo</label>
        <input type="email" id="login-email" placeholder="evaluador@ejemplo.com" autocomplete="username"/>
      </div>
      <div class="field">
        <label>Contraseña</label>
        <input type="password" id="login-pass" placeholder="••••••••" autocomplete="current-password"/>
      </div>
      <p id="login-err" class="aviso" style="display:none"></p>
      <button type="button" style="width:100%;margin-top:.5rem" onclick="doLogin()">Ver informe de seguridad</button>
    </div>
  </div>

  <div id="report-screen" class="wrap hidden">
    <header class="report-head">
      <h1>VigilOS — Informe operativo de seguridad</h1>
      <p class="sub">Agente externo BAND · Datos en tiempo casi real desde Supabase (réplica garita)</p>
      <div class="meta">
        <span class="badge" id="b-source">Fuente: —</span>
        <span class="badge" id="b-sync">Sync: —</span>
        <span class="badge" id="b-gemini">IA: —</span>
        <span class="badge live no-print" id="b-live">Auto-actualización: ON</span>
        <span class="badge" id="b-updated">Generado: —</span>
      </div>
    </header>

    <div class="toolbar no-print">
      <span class="user" id="user-label">Evaluador</span>
      <div>
        <button type="button" onclick="refreshReport(true)">Actualizar</button>
        <button type="button" class="secondary" onclick="window.print()">Imprimir / PDF</button>
        <button type="button" class="secondary" onclick="doLogout()">Salir</button>
      </div>
    </div>

    <div id="aviso" class="aviso" style="display:none"></div>

    <div class="kpi" id="kpi"></div>

    <section>
      <h2>Últimos accesos registrados</h2>
      <div id="tbl-visitas"></div>
    </section>

    <section>
      <h2>Alertas de seguridad</h2>
      <div id="tbl-alertas"></div>
    </section>

    <section class="no-print">
      <h2>Consulta al agente (lenguaje natural)</h2>
      <div class="ia-box">
        <textarea id="q">Resuma el estado de seguridad del edificio y las alertas pendientes.</textarea>
        <button type="button" style="margin-top:.5rem" onclick="askAgent()">Analizar con IA</button>
        <div id="ia-out" class="ia-answer" style="display:none"></div>
      </div>
    </section>

    <footer>VigilOS Hackathon · TriggerWare · Gemini · Réplica Supabase Oregon</footer>
  </div>
  <script>
    const base = location.origin;
    const fetchOpts = { credentials: "include" };
    let autoTimer = null;

    function showLogin(){
      document.getElementById("login-screen").classList.remove("hidden");
      document.getElementById("report-screen").classList.add("hidden");
      if(autoTimer) clearInterval(autoTimer);
    }
    function showReport(){
      document.getElementById("login-screen").classList.add("hidden");
      document.getElementById("report-screen").classList.remove("hidden");
    }
    function fmtDate(iso){
      if(!iso) return "—";
      try{return new Date(iso).toLocaleString("es-EC",{dateStyle:"short",timeStyle:"short"})}catch(e){return iso}
    }
    function riskClass(n){const x=(n||"").toLowerCase();if(x.includes("alto"))return "alto";if(x.includes("medio"))return "medio";return "bajo"}
    function esc(s){return String(s??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")}

    function renderKpi(m){
      const items = [
        ["Total visitas", m.total_visitas],
        ["Últimos 7 días", m.visitas_ultimos_7_dias],
        ["Dentro / esperados", m.personas_dentro_o_esperadas],
        ["Riesgo alto", m.visitas_riesgo_alto],
        ["Riesgo medio", m.visitas_riesgo_medio],
        ["Alertas", m.total_alertas_seguridad],
        ["Pend. TriggerWare", m.alertas_pendientes_triggerware],
      ];
      document.getElementById("kpi").innerHTML = items.map(([lbl,val]) =>
        `<div class="card"><div class="val">${esc(val??0)}</div><div class="lbl">${esc(lbl)}</div></div>`
      ).join("");
    }
    function renderTable(rows, cols, emptyMsg){
      if(!rows||!rows.length) return `<p class="empty">${emptyMsg}</p>`;
      const th = cols.map(c=>`<th>${esc(c.label)}</th>`).join("");
      const tr = rows.map(r=>"<tr>"+cols.map(c=>`<td>${c.render(r)}</td>`).join("")+"</tr>").join("");
      return `<table><thead><tr>${th}</tr></thead><tbody>${tr}</tbody></table>`;
    }

    function renderReport(data){
      const m = data.metricas || {};
      renderKpi(m);
      document.getElementById("b-source").textContent = "Fuente: " + (data.source === "cloud" ? "Supabase (nube)" : "SQLite local");
      const sync = data.sync || {};
      const syncOk = sync.last_sync && !sync.last_error;
      document.getElementById("b-sync").textContent = syncOk
        ? "Sync OK · " + fmtDate(sync.last_sync)
        : "Sync: " + (sync.last_error ? "revisar" : "pendiente");
      document.getElementById("b-sync").className = "badge " + (syncOk ? "live" : "warn");
      document.getElementById("b-gemini").textContent = data.gemini_configurado ? "Gemini: activo" : "Gemini: no config.";
      document.getElementById("b-updated").textContent = "Generado: " + fmtDate(new Date().toISOString());

      const av = document.getElementById("aviso");
      if(data.aviso_datos){ av.style.display="block"; av.textContent=data.aviso_datos; }
      else{ av.style.display="none"; }

      const vcols = [
        {label:"Fecha", render:r=>esc(fmtDate(r.timestamp))},
        {label:"Visitante", render:r=>esc(r.visitante||"—")},
        {label:"Empresa", render:r=>esc(r.empresa||"—")},
        {label:"Placa", render:r=>esc(r.placa||"—")},
        {label:"Riesgo", render:r=>`<span class="risk ${riskClass(r.nivel_riesgo)}">${esc(r.nivel_riesgo)}</span> <small>${esc(r.score_riesgo)}</small>`},
        {label:"Estado", render:r=>esc(r.estado||"—")},
      ];
      document.getElementById("tbl-visitas").innerHTML = renderTable(
        data.ultimas_visitas, vcols, "Sin visitas en la base aún.");

      const acols = [
        {label:"Fecha", render:r=>esc(fmtDate(r.created_at))},
        {label:"Visitante", render:r=>esc(r.visitante||"—")},
        {label:"Empresa", render:r=>esc(r.empresa||"—")},
        {label:"Nivel", render:r=>`<span class="risk ${riskClass(r.nivel_riesgo)}">${esc(r.nivel_riesgo)}</span>`},
        {label:"Detalle", render:r=>esc((r.justificacion||"").slice(0,120))},
      ];
      document.getElementById("tbl-alertas").innerHTML = renderTable(
        data.ultimas_alertas, acols, "Sin alertas registradas.");
    }

    async function refreshReport(manual){
      try{
        const r = await fetch(base+"/agent/v1/summary", fetchOpts);
        if(r.status===401){ showLogin(); return; }
        if(!r.ok){
          const t = await r.text();
          throw new Error(r.status + " — " + t.slice(0,200));
        }
        renderReport(await r.json());
        showReport();
        if(manual) document.getElementById("b-live").textContent = "Actualizado manualmente";
      }catch(e){
        document.getElementById("aviso").style.display="block";
        document.getElementById("aviso").textContent = "Error al cargar: " + e.message;
      }
    }

    async function askAgent(){
      const out = document.getElementById("ia-out");
      out.style.display="block";
      out.textContent="Analizando…";
      try{
        const r = await fetch(base+"/agent/v1/query",{
          method:"POST",
          credentials:"include",
          headers:{"Content-Type":"application/json"},
          body: JSON.stringify({question: document.getElementById("q").value})
        });
        const j = await r.json();
        if(r.status===401){ showLogin(); return; }
        if(!r.ok) throw new Error(j.detail || JSON.stringify(j));
        out.textContent = j.respuesta || j.aviso_ia || JSON.stringify(j, null, 2);
      }catch(e){ out.textContent = "Error: " + e.message; }
    }

    function parseApiDetail(j, fallback){
      const d = j && j.detail;
      if(typeof d === "string") return d;
      if(Array.isArray(d)) return d.map(x => (x && x.msg) ? x.msg : String(x)).join(" ");
      if(d && typeof d === "object") return JSON.stringify(d);
      return fallback;
    }

    async function doLogin(){
      const err = document.getElementById("login-err");
      const btn = document.querySelector("#login-screen button");
      err.style.display="block";
      err.textContent = "Verificando credenciales…";
      if(btn) btn.disabled = true;
      try{
        const r = await fetch(base+"/agent/v1/judge-login",{
          method:"POST",
          credentials:"include",
          headers:{"Content-Type":"application/json"},
          body: JSON.stringify({
            email: document.getElementById("login-email").value.trim(),
            password: document.getElementById("login-pass").value
          })
        });
        const raw = await r.text();
        let j = {};
        try { j = raw ? JSON.parse(raw) : {}; } catch { j = {detail: raw}; }
        if(!r.ok) throw new Error(parseApiDetail(j, "Acceso denegado ("+r.status+")"));
        document.getElementById("user-label").textContent = j.user?.nombre || j.user?.email || "Evaluador";
        showReport();
        document.getElementById("aviso").style.display="block";
        document.getElementById("aviso").textContent = "Cargando informe…";
        await refreshReport(true);
        startAutoPing();
        err.style.display="none";
      }catch(e){
        err.style.display="block";
        err.textContent = e.message || String(e);
      }finally{
        if(btn) btn.disabled = false;
      }
    }

    async function doLogout(){
      await fetch(base+"/agent/v1/logout",{method:"POST",credentials:"include"});
      showLogin();
    }

    function startAutoPing(){
      if(autoTimer) clearInterval(autoTimer);
      autoTimer = setInterval(()=>refreshReport(false), 45000);
    }

    async function init(){
      try{
        const r = await fetch(base+"/agent/v1/session", fetchOpts);
        const j = await r.json();
        if(j.authenticated){
          document.getElementById("user-label").textContent = j.user?.nombre || j.user?.email || "";
          await refreshReport(false);
          startAutoPing();
          return;
        }
      }catch(e){}
      showLogin();
    }
    init();
  </script>
</body>
</html>"""


@router.get("/portal", response_class=HTMLResponse, include_in_schema=False)
async def band_portal():
    """Informe ejecutivo para jueces (auto-refresh cada 45 s)."""
    return HTMLResponse(_BAND_PORTAL_HTML)


class JudgeLoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=6, max_length=100)


def _cookie_secure(request: Request) -> bool:
    if os.getenv("BAND_COOKIE_SECURE", "").strip().lower() in ("1", "true", "yes"):
        return True
    return request.url.scheme == "https"


@router.get("/session")
async def band_session_check(request: Request):
    """Estado de sesión del evaluador (portal)."""
    sess = session_from_request(request)
    if not sess:
        return {"authenticated": False}
    return {
        "authenticated": True,
        "user": {
            "email": sess.get("email"),
            "nombre": sess.get("nombre"),
            "rol": sess.get("rol"),
        },
    }


@router.post("/judge-login")
async def band_judge_login(
    body: JudgeLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    email_clean = body.email.strip().lower()
    try:
        user = db.query(models.Usuario).filter(models.Usuario.email == email_clean).first()
    except Exception as exc:
        logger.exception("judge-login: error de BD")
        raise HTTPException(
            status_code=503,
            detail=(
                "Base de datos en nube no disponible desde el servidor. "
                "Contacte al administrador (conexión Supabase / pooler)."
            ),
        ) from exc
    if not user:
        hint = (
            "Correo no está en la base en nube (Supabase). "
            "Encienda la garita con internet 1–2 minutos para replicar usuarios, "
            "o use el mismo correo con el que entró en VigilOS (ej. admin de garita)."
        )
        if _running_on_cloud_run():
            raise HTTPException(status_code=401, detail=hint)
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
    if user.password_hash != hash_password(body.password):
        raise HTTPException(status_code=401, detail="Contraseña incorrecta")
    if not user.aprobado:
        raise HTTPException(status_code=403, detail="Cuenta pendiente de aprobación.")
    if not role_may_view_band(user.rol):
        raise HTTPException(
            status_code=403,
            detail="Su rol no tiene acceso al informe BAND. Contacte al administrador.",
        )
    token = create_session_token(
        user_id=user.id,
        email=user.email,
        nombre=user.nombre_completo,
        rol=user.rol,
    )
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        max_age=int(os.getenv("BAND_SESSION_HOURS", "12")) * 3600,
        samesite="lax",
        secure=_cookie_secure(request),
        path="/",
    )
    return {
        "status": "ok",
        "user": {
            "email": user.email,
            "nombre": user.nombre_completo,
            "rol": user.rol,
        },
    }


@router.post("/logout")
async def band_logout(response: Response):
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"status": "ok"}


@router.get("/ping")
async def band_ping(_: None = Depends(require_band_access)):
    """Latido ligero para monitoreo / auto-refresh del portal."""
    data = executive_summary_for_judges()
    m = data.get("metricas") or {}
    return {
        "ok": True,
        "ts": data.get("sync", {}).get("last_sync"),
        "source": data.get("source"),
        "total_visitas": m.get("total_visitas", 0),
        "alertas": m.get("total_alertas_seguridad", 0),
    }


class BandQueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)


@router.get("/summary")
async def band_summary(_: None = Depends(require_band_access)):
    """Resumen ejecutivo (métricas + últimas filas) desde BD en línea."""
    return executive_summary_for_judges()


@router.post("/query")
async def band_query(
    body: BandQueryRequest,
    _: None = Depends(require_band_access),
):
    """Pregunta en lenguaje natural: contexto Supabase + respuesta Gemini."""
    return await query_for_judges(body.question)


@router.get("/alerts")
async def band_alerts(
    limit: int = 50,
    _: None = Depends(require_band_access),
):
    """Alertas estructuradas + estado de sincronización / Jira (vía TriggerWare)."""
    return list_alerts_for_band(limit=limit)
