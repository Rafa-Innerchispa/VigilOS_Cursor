import { useEffect, useState } from "react";
import {
  listarUsuarios,
  aprobarUsuario,
  buscarHistorialGlobal,
  getPersonaTimeline,
} from "../api";
import { formatFechaGuayaquil } from "../lib/vigilShared";

interface AdminDashboardProps {
  user: any;
  onLogout: () => void;
}

export default function AdminDashboard({ user, onLogout }: AdminDashboardProps) {
  const [usuarios, setUsuarios] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [busqueda, setBusqueda] = useState("");
  const [filtroEstado, setFiltroEstado] = useState("");
  const [resultados, setResultados] = useState<any[]>([]);
  const [buscando, setBuscando] = useState(false);
  const [timeline, setTimeline] = useState<any | null>(null);
  const [busquedaSugerencia, setBusquedaSugerencia] = useState<string | null>(null);

  const cargarUsuarios = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listarUsuarios();
      setUsuarios(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al cargar usuarios");
    } finally {
      setLoading(false);
    }
  };

  const cargarRecientes = async () => {
    setBuscando(true);
    setError(null);
    setTimeline(null);
    setBusquedaSugerencia(null);
    try {
      const data = await buscarHistorialGlobal("", filtroEstado || undefined);
      const rows = data.resultados || [];
      setResultados(rows);
      if (!filtroEstado && rows.length === 1 && rows[0]?.cedula) {
        await verTimeline(rows[0].cedula);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al cargar visitas recientes");
      setResultados([]);
    } finally {
      setBuscando(false);
    }
  };

  useEffect(() => {
    cargarUsuarios();
    void cargarRecientes();
  }, []);

  const handleUpdateUser = async (userId: string, aprobado: boolean, rol: string) => {
    setSuccess(null);
    setError(null);
    try {
      await aprobarUsuario({ user_id: userId, aprobado, rol });
      setSuccess("Usuario actualizado correctamente");
      cargarUsuarios(); // recargar
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al actualizar usuario");
    }
  };

  const ejecutarBusqueda = async () => {
    const q = busqueda.trim();
    if (q.length < 2) {
      await cargarRecientes();
      return;
    }
    setBuscando(true);
    setError(null);
    setTimeline(null);
    setBusquedaSugerencia(null);
    try {
      const data = await buscarHistorialGlobal(q, filtroEstado || undefined);
      const rows = data.resultados || [];
      setResultados(rows);
      if (!filtroEstado) {
        await cargarTimelineDesdeResultados(rows);
      } else {
        setTimeline(null);
      }
      if (!rows.length && data.sugerencia) {
        setBusquedaSugerencia(data.sugerencia);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error en búsqueda");
      setResultados([]);
      setBusquedaSugerencia(null);
    } finally {
      setBuscando(false);
    }
  };

  const verTimeline = async (cedula: string) => {
    if (!cedula) return;
    try {
      const data = await getPersonaTimeline(cedula);
      setTimeline(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al cargar historial de persona");
    }
  };

  const estadoBadgeClass = (estado: string) => {
    switch (estado) {
      case "dentro":
        return "bg-emerald-500/15 text-emerald-300";
      case "salido":
        return "bg-slate-500/15 text-slate-300";
      case "esperado":
        return "bg-sky-500/15 text-sky-300";
      case "expirado":
      case "cancelado":
        return "bg-amber-500/15 text-amber-300";
      default:
        return "bg-white/10 text-slate-400";
    }
  };

  const cargarTimelineDesdeResultados = async (rows: any[]) => {
    const cedulas = [
      ...new Set(
        rows.map((r) => (r.cedula || "").trim()).filter((c: string) => c.length >= 5),
      ),
    ] as string[];
    if (cedulas.length === 1) {
      await verTimeline(cedulas[0]);
    } else {
      setTimeline(null);
    }
  };

  const getRolLabel = (rol: string) => {
    switch (rol) {
      case "admin": return "Administrador";
      case "guardia_lobby_principal": return "Lobby Principal (Peatonal)";
      case "guardia_lobby_estudios": return "Estudios Bellini (Peatonal)";
      case "guardia_garita_entrada": return "Garita de Entrada (Vehicular)";
      case "guardia_garita_salida": return "Garita de Salida (Vehicular)";
      case "residente": return "Residente";
      case "pendiente": return "Pendiente de Asignación";
      default: return rol;
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-white">
      <header className="border-b border-white/10 px-4 py-4 flex items-center justify-between max-w-5xl mx-auto">
        <div>
          <p className="text-xs uppercase tracking-widest text-sky-400">Panel de Control</p>
          <h1 className="text-xl font-bold">Administrador: {user.nombre_completo}</h1>
        </div>
        <button
          type="button"
          onClick={onLogout}
          className="rounded-lg border border-white/15 px-3 py-1.5 text-sm text-slate-300 hover:bg-white/5 transition-colors"
        >
          Cerrar Sesión
        </button>
      </header>

      <main className="max-w-5xl mx-auto p-4 space-y-6">
        <div className="bg-slate-900 border border-white/10 rounded-2xl p-6 space-y-4">
          <h2 className="text-lg font-semibold text-white">Historial de visitas</h2>
          <p className="text-xs text-slate-500">
            Sin texto de búsqueda se listan las más recientes (todas las que registró la garita, incluidas
            salidas). «Activos» en garita solo muestra dentro/esperado; aquí ve todo. Base:{" "}
            <strong className="text-amber-200/90">vigilos_cursor.db</strong> (no Antigravity).
          </p>
          <div className="flex flex-wrap gap-2">
            <input
              type="text"
              value={busqueda}
              onChange={(e) => setBusqueda(e.target.value)}
              placeholder="Cédula, nombre, placa, torre, correo…"
              className="flex-1 min-w-[200px] rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm text-white"
              onKeyDown={(e) => e.key === "Enter" && void ejecutarBusqueda()}
            />
            <select
              value={filtroEstado}
              onChange={(e) => setFiltroEstado(e.target.value)}
              className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-sm text-white"
            >
              <option value="">Todos los estados</option>
              <option value="esperado">Esperado</option>
              <option value="dentro">Dentro</option>
              <option value="salido">Salido</option>
              <option value="expirado">Expirado</option>
              <option value="cancelado">Cancelado</option>
            </select>
            <button
              type="button"
              onClick={() => void cargarRecientes()}
              disabled={buscando}
              className="rounded-xl border border-white/15 px-4 py-2 text-sm font-semibold hover:bg-white/5 disabled:opacity-50"
            >
              {buscando ? "…" : "Ver recientes"}
            </button>
            <button
              type="button"
              onClick={() => void ejecutarBusqueda()}
              disabled={buscando}
              className="rounded-xl bg-sky-600 px-4 py-2 text-sm font-semibold hover:bg-sky-500 disabled:opacity-50"
            >
              {buscando ? "Buscando…" : "Buscar"}
            </button>
          </div>
          {busquedaSugerencia && resultados.length === 0 && !buscando && (
            <p className="text-sm text-amber-300/90 bg-amber-500/10 border border-amber-500/30 rounded-lg px-3 py-2">
              {busquedaSugerencia}
            </p>
          )}
          {resultados.length > 0 && (
            <div className="overflow-x-auto max-h-64 overflow-y-auto">
              <table className="w-full text-xs text-left text-slate-300">
                <thead className="bg-white/5 text-slate-400 uppercase">
                  <tr>
                    <th className="px-2 py-2">Nombre</th>
                    <th className="px-2 py-2">Cédula</th>
                    <th className="px-2 py-2">Estado</th>
                    <th className="px-2 py-2">Destino</th>
                    <th className="px-2 py-2"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {resultados.map((r) => (
                    <tr key={r.id} className="hover:bg-white/5">
                      <td className="px-2 py-2 text-white">{r.visitor_name}</td>
                      <td className="px-2 py-2 font-mono">{r.cedula}</td>
                      <td className="px-2 py-2">
                        <span
                          className={`text-[10px] font-bold uppercase px-1.5 py-0.5 rounded ${estadoBadgeClass(r.estado)}`}
                        >
                          {r.estado}
                        </span>
                      </td>
                      <td className="px-2 py-2">
                        {r.torre} / {r.departamento}
                      </td>
                      <td className="px-2 py-2 text-right">
                        <button
                          type="button"
                          onClick={() => void verTimeline(r.cedula)}
                          className="text-sky-400 hover:underline"
                        >
                          Historial
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {filtroEstado && resultados.length > 0 && (
            <p className="text-xs text-amber-300/90">
              Filtro «{filtroEstado}» activo: la tabla no muestra otros estados. Pulse Historial para ver
              todo el recorrido de la persona.
            </p>
          )}
          {timeline && (
            <div className="rounded-xl border border-white/10 bg-slate-950 p-4 text-xs space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-bold text-sky-400">
                  Historial completo: {timeline.persona?.nombre_completo || "—"} (
                  {timeline.persona?.cedula})
                </p>
                {timeline.resumen && (
                  <p className="text-[10px] text-slate-500">
                    {timeline.resumen.total} visitas · {timeline.resumen.dentro} dentro ·{" "}
                    {timeline.resumen.salido} salido
                  </p>
                )}
              </div>
              {(timeline.visitas || []).length === 0 ? (
                <p className="text-slate-500">Sin visitas registradas para esta cédula.</p>
              ) : (
                <ul className="space-y-2 max-h-56 overflow-y-auto">
                  {(timeline.visitas || []).map((v: any) => (
                    <li
                      key={`${v.id}-${v.rol_en_visita || "t"}`}
                      className="flex flex-wrap gap-2 items-center border-b border-white/5 pb-2 text-slate-300"
                    >
                      <span
                        className={`text-[10px] font-bold uppercase px-1.5 py-0.5 rounded shrink-0 ${estadoBadgeClass(v.estado)}`}
                      >
                        {v.estado}
                      </span>
                      <span className="text-slate-500 shrink-0">
                        {formatFechaGuayaquil(v.timestamp)}
                        {v.fecha_salida ? ` → salida ${formatFechaGuayaquil(v.fecha_salida)}` : ""}
                      </span>
                      <span>
                        {v.torre}/{v.departamento} — {v.motivo_visita || v.tipo_visitante}
                        {v.placa ? ` · ${v.placa}` : ""}
                        {v.rol_en_visita === "acompanante" ? " (acompañante)" : ""}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        <div className="bg-slate-900 border border-white/10 rounded-2xl p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-semibold text-white">Aprobación y Asignación de Garitas</h2>
            <button
              type="button"
              onClick={cargarUsuarios}
              className="text-xs text-sky-400 border border-sky-500/20 bg-sky-500/5 px-2.5 py-1.5 rounded-lg hover:bg-sky-500/10 transition-colors"
            >
              Recargar Lista
            </button>
          </div>

          {error && (
            <p className="text-sm text-rose-400 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2 mb-4">
              {error}
            </p>
          )}
          {success && (
            <p className="text-sm text-emerald-400 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-3 py-2 mb-4">
              {success}
            </p>
          )}

          {loading ? (
            <p className="text-sm text-slate-400 animate-pulse text-center py-10">Cargando usuarios...</p>
          ) : usuarios.length === 0 ? (
            <p className="text-sm text-slate-400 text-center py-10">No hay otros usuarios registrados en el sistema.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left text-slate-300">
                <thead className="text-xs uppercase bg-white/5 text-slate-400">
                  <tr>
                    <th scope="col" className="px-4 py-3">Nombre</th>
                    <th scope="col" className="px-4 py-3">Correo</th>
                    <th scope="col" className="px-4 py-3">Estado actual</th>
                    <th scope="col" className="px-4 py-3">Garita / Rol asignado</th>
                    <th scope="col" className="px-4 py-3 text-right">Acciones</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {usuarios.map((u) => {
                    const isCurrentUser = u.id === user.id;
                    return (
                      <tr key={u.id} className="hover:bg-white/5 transition-colors">
                        <td className="px-4 py-4 font-medium text-white">{u.nombre_completo}</td>
                        <td className="px-4 py-4 font-mono text-xs">{u.email}</td>
                        <td className="px-4 py-4">
                          <span
                            className={`text-xs px-2 py-0.5 rounded font-bold uppercase ${
                              u.aprobado
                                ? "bg-emerald-500/10 text-emerald-400"
                                : "bg-rose-500/10 text-rose-400"
                            }`}
                          >
                            {u.aprobado ? "Aprobado" : "Pendiente"}
                          </span>
                        </td>
                        <td className="px-4 py-4 text-xs font-semibold text-sky-300">
                          {getRolLabel(u.rol)}
                        </td>
                        <td className="px-4 py-4 text-right">
                          {isCurrentUser ? (
                            <span className="text-xs text-slate-500 italic">Eres tú</span>
                          ) : (
                            <div className="flex items-center justify-end gap-2">
                              {/* Selector de rol */}
                              <select
                                defaultValue={u.rol}
                                id={`rol-${u.id}`}
                                className="bg-slate-950 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none focus:border-sky-500 h-8"
                              >
                                <option value="pendiente">Pendiente</option>
                                <option value="guardia_lobby_principal">Lobby Principal (Peatonal)</option>
                                <option value="guardia_lobby_estudios">Estudios Bellini (Peatonal)</option>
                                <option value="guardia_garita_entrada">Garita Entrada (Vehicular)</option>
                                <option value="guardia_garita_salida">Garita Salida (Vehicular)</option>
                                <option value="residente">Residente</option>
                                <option value="admin">Administrador</option>
                              </select>

                              {/* Botón aprobar/desaprobar */}
                              <button
                                type="button"
                                onClick={() => {
                                  const select = document.getElementById(`rol-${u.id}`) as HTMLSelectElement;
                                  const selectedRol = select?.value || "pendiente";
                                  const nextAprobado = selectedRol !== "pendiente";
                                  handleUpdateUser(u.id, nextAprobado, selectedRol);
                                }}
                                className="h-8 rounded bg-sky-600 px-3 text-xs font-semibold hover:bg-sky-500 transition-colors text-white"
                              >
                                Guardar
                              </button>
                            </div>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
