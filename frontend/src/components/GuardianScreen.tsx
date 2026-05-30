import { FormEvent, useRef, useState, useEffect } from "react";
import Webcam from "react-webcam";
import {
  API_BASE_URL,
  analizarVisionCompleto,
  apiFetch,
  crearVisita,
  decisionBadgeClass,
  getHistorialVisitante,
  getVisitasActivas,
  waitForBackendReady,
  guardarVisitaLocal,
  NuevaVisitaResponse,
  scraperCedula,
  AnalisisVisionResponse,
  registrarSalida,
  buscarVisitaActivaPorCedula,
  buscarInvitacionPorCedula,
  validarCedulaEcuatoriana,
  getVisitaPorId,
  scraperPlaca,
  analisisHackathonCompleto,
  pollTriggerWare,
  probarTriggerWare,
  guardarReporteJira,
} from "../api";
import {
  filtrarPaises,
  formatFechaGuayaquil,
  loadLang,
  saveLang,
  type AppLang,
} from "../lib/vigilShared";
import { useWebcams } from "../lib/useWebcams";
import { BRIDGE_URL } from "../lib/hikvisionBridge";
import HikvisionPanel from "./HikvisionPanel";
import IntelligenceBadge from "./IntelligenceBadge";
import IntelligenceModeToggle, {
  GatewayUsedBadge,
  VisionVerificationPanel,
} from "./IntelligenceModeToggle";
import VoiceMotivoInput from "./VoiceMotivoInput";
import { Html5Qrcode, Html5QrcodeScanner } from "html5-qrcode";

interface GuardianScreenProps {
  user: any;
  onBack: () => void;
}

const initialForm = {
  cedula: "",
  nombre_visitante: "",
  empresa_proveedor: "",
  torre: "",
  departamento: "",
  placa: "",
  color_vehiculo: "",
  marca_vehiculo: "",
  motivo_visita: "",
};

const translations = {
  es: {
    title: "Control Lobby",
    logout: "Cerrar Sesión",
    visitorTab: "Registrar Ingreso",
    activeTab: "Visitantes Activos (Dentro)",
    visitorType: "Tipo de Visitante",
    docType: "Tipo de Documento",
    docPlaceholder: "Número de documento",
    nationality: "Nacionalidad",
    national: "Nacional",
    foreigner: "Extranjero",
    countryOrigin: "País de Origen",
    documentLabel: "Número de Cédula / Pasaporte / Licencia",
    nameLabel: "Nombre / Visitante",
    companyLabel: "Empresa / Proveedor",
    towerLabel: "Torre",
    deptLabel: "Departamento",
    motiveLabel: "Motivo de visita",
    motivePlaceholder: "Describe el motivo de la visita o usa los accesos rápidos...",
    hasVehicle: "¿Viene en Vehículo?",
    plateLabel: "Placa",
    colorLabel: "Color",
    brandLabel: "Marca",
    companionsLabel: "Acompañantes",
    addCompanion: "Agregar Acompañante",
    historyTitle: "🕒 Historial de Visitas Previas",
    historyHelp: "Auto-completar haciendo clic en una fila",
    faceCam: "📷 Cámara Rostro",
    idCam: "🪪 Cámara Cédula",
    captureFace: "Capturar Rostro",
    captureId: "Capturar Cédula",
    analyzeBtn: "Analizar",
    analyzing: "Analizando...",
    riskAnalysisTitle: "Análisis visual (Gemini)",
    submitBtn: "Registrar ingreso y generar Risk Card",
    submitting: "Evaluando riesgo...",
    activeVisitorsTitle: "Visitantes Activos Actualmente Dentro",
    noActiveVisitors: "No hay visitantes registrados dentro en este momento.",
    markExitBtn: "Registrar Salida",
    offlineBanner: "Modo Offline",
    offlineDesc: "Guardando en SQLite. Réplica automática a Supabase cada ~60 s.",
    pendingSync: "registros pendientes de sincronizar",
    invalidChecksum: "Número de cédula inválido (dígito verificador incorrecto)",
    passbackError: "⚠️ El visitante ya se encuentra dentro y no puede registrar un doble ingreso (Anti-passback)",
    vehicleYes: "Sí",
    vehicleNo: "No",
    searchPlaceholder: "Buscar por cédula o nombre...",
    sriTitle: "Datos SRI / Registro Civil",
    activeStatus: "DENTRO",
    checkoutSuccess: "Salida registrada con éxito.",
    networkSuccess: "Sincronizado correctamente.",
    invalidCompanionChecksum: "Cédula de acompañante inválida",
    scanQr: "Escanear Pase QR de Invitado",
    docCedula: "Cédula",
    docPassport: "Pasaporte",
    docLicense: "Licencia",
    needBothPhotos: "Capture rostro y documento antes de analizar",
    queryingRegistry: "Consultando Registro Civil / SRI...",
    bridgeOffline: "Bridge Hikvision no disponible (puerto 8081). Usa webcam.",
    loadingVisitors: "Cargando visitantes...",
    colVisitor: "Visitante",
    colDocument: "Documento",
    colCompany: "Empresa",
    colDestination: "Destino",
    colEntry: "Ingreso (GMT-5)",
    colStatus: "Estado",
    colAction: "Acción",
    companionTag: "Acompañante",
    visitorTypes: ["Visitante", "Proveedor", "Airbnb", "Empleado de Servicio", "Residente"],
    matchOk: "Coincidencia facial",
    matchFail: "Revisar identidad",
    insideBannerTitle: "Visitante ya está DENTRO",
    insideBannerBody: "Registró ingreso y aún no tiene salida. ¿Desea registrar la salida ahora?",
    confirmExitBtn: "Sí, registrar salida",
    continueEntryBtn: "No, es otro trámite",
    cameraError: "No se pudo usar la cámara",
    cameraRetry: "Permitir cámara de nuevo",
    singleCameraHint: "Una sola cámara: capture rostro y luego el documento con los botones.",
  },
  en: {
    title: "Lobby Control",
    logout: "Log Out",
    visitorTab: "Register Entry",
    activeTab: "Active Visitors (Inside)",
    visitorType: "Visitor Type",
    docType: "Document Type",
    docPlaceholder: "Document number",
    nationality: "Nationality",
    national: "National",
    foreigner: "Foreigner",
    countryOrigin: "Country of Origin",
    documentLabel: "ID / Passport / License Number",
    nameLabel: "Visitor Name",
    companyLabel: "Company / Provider",
    towerLabel: "Tower",
    deptLabel: "Department",
    motiveLabel: "Reason for visit",
    motivePlaceholder: "Describe the reason for the visit or use quick links...",
    hasVehicle: "Has Vehicle?",
    plateLabel: "Plate",
    colorLabel: "Color",
    brandLabel: "Brand",
    companionsLabel: "Companions",
    addCompanion: "Add Companion",
    historyTitle: "🕒 Recent Visit History",
    historyHelp: "Auto-fill by clicking on a row",
    faceCam: "📷 Face Camera",
    idCam: "🪪 ID Camera",
    captureFace: "Capture Face",
    captureId: "Capture ID",
    analyzeBtn: "Analyze",
    analyzing: "Analyzing...",
    riskAnalysisTitle: "Visual Analysis (Gemini)",
    submitBtn: "Register entry and generate Risk Card",
    submitting: "Evaluating risk...",
    activeVisitorsTitle: "Active Visitors Currently Inside",
    noActiveVisitors: "No visitors inside at the moment.",
    markExitBtn: "Register Checkout",
    offlineBanner: "Offline Mode",
    offlineDesc: "Saving records locally. Auto-sync is active.",
    pendingSync: "records pending sync",
    invalidChecksum: "Invalid ID number (incorrect verification digit)",
    passbackError: "⚠️ Visitor is already inside and cannot register a double entry (Anti-passback)",
    vehicleYes: "Yes",
    vehicleNo: "No",
    searchPlaceholder: "Search by ID or name...",
    sriTitle: "SRI / Civil Registry Data",
    activeStatus: "INSIDE",
    checkoutSuccess: "Checkout registered successfully.",
    networkSuccess: "Synchronized successfully.",
    invalidCompanionChecksum: "Invalid companion ID number",
    scanQr: "Scan Guest QR Pass",
    docCedula: "National ID",
    docPassport: "Passport",
    docLicense: "License",
    needBothPhotos: "Capture face and ID before analyzing",
    queryingRegistry: "Querying Civil Registry / SRI...",
    bridgeOffline: "Hikvision bridge unavailable (port 8081). Use webcam.",
    loadingVisitors: "Loading visitors...",
    colVisitor: "Visitor",
    colDocument: "Document",
    colCompany: "Company",
    colDestination: "Destination",
    colEntry: "Entry (GMT-5)",
    colStatus: "Status",
    colAction: "Action",
    companionTag: "Companion",
    visitorTypes: ["Visitor", "Provider", "Airbnb", "Service Staff", "Resident"],
    matchOk: "Facial match",
    matchFail: "Review identity",
    insideBannerTitle: "Visitor is already INSIDE",
    insideBannerBody: "Entry was recorded without checkout. Register exit now?",
    confirmExitBtn: "Yes, register exit",
    continueEntryBtn: "No, different procedure",
    cameraError: "Could not access camera",
    cameraRetry: "Allow camera again",
    singleCameraHint: "Single camera: capture face then ID with the buttons below.",
  }
};

const motivosPredefinidos = [
  "Entrega / Courier",
  "Visita Social",
  "Mantenimiento Técnico",
  "Servicio de Limpieza",
  "Mudanza / Carga",
];

export default function GuardianScreen({ user, onBack }: GuardianScreenProps) {
  const webcamRostroRef = useRef<Webcam>(null);
  const webcamCedulaRef = useRef<Webcam>(null);

  const [lang, setLangState] = useState<AppLang>(loadLang);
  const t = translations[lang];
  const setLang = (l: AppLang) => {
    saveLang(l);
    setLangState(l);
  };

  const [activeScreen, setActiveScreen] = useState<"registro" | "activos">("registro");
  
  // Offline states
  const [online, setOnline] = useState<boolean>(navigator.onLine);
  const [pendingSync, setPendingSync] = useState<any[]>([]);

  // Main Form state
  const [form, setForm] = useState(initialForm);
  const [tipoDocumento, setTipoDocumento] = useState<string>("Cedula");
  const [nacionalidad, setNacionalidad] = useState<string>("Nacional");
  const [paisOrigen, setPaisOrigen] = useState<string>("Ecuador");
  const [tieneVehiculo, setTieneVehiculo] = useState<boolean>(false);

  const [fotoRostro, setFotoRostro] = useState<string | null>(null);
  const [fotoCedula, setFotoCedula] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [analizando, setAnalizando] = useState(false);
  const [buscandoCedula, setBuscandoCedula] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [invitacionAviso, setInvitacionAviso] = useState<string | null>(null);
  const [resultado, setResultado] = useState<NuevaVisitaResponse | null>(null);
  const [hackathonResult, setHackathonResult] = useState<any | null>(null);
  const [hackathonLoading, setHackathonLoading] = useState(false);
  const [twNivel, setTwNivel] = useState("ALTO");
  const [twConector, setTwConector] = useState("bizfile_search");
  const [twLoading, setTwLoading] = useState(false);
  const [twSyncLoading, setTwSyncLoading] = useState(false);
  const [twResult, setTwResult] = useState<any | null>(null);
  const [visionResult, setVisionResult] = useState<AnalisisVisionResponse | null>(null);
  const [showPaisList, setShowPaisList] = useState(false);

  const {
    devices,
    deviceIdRostro,
    setDeviceIdRostro,
    deviceIdCedula,
    setDeviceIdCedula,
    cameraReady,
    cameraError,
    refreshDevices,
    videoConstraintsRostro,
    videoConstraintsCedula,
    samePhysicalCamera,
    showDualPanels,
  } = useWebcams();

  const [visitaActivaDentro, setVisitaActivaDentro] = useState<any | null>(null);
  const [checkoutOk, setCheckoutOk] = useState<string | null>(null);

  // History & Active visitors
  const [historialPrevio, setHistorialPrevio] = useState<any[]>([]);
  const [cargandoHistorial, setCargandoHistorial] = useState(false);
  const [activeVisitors, setActiveVisitors] = useState<any[]>([]);
  const [cargandoActivos, setCargandoActivos] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  // Companions state with rich fields
  const [acompanantesList, setAcompanantesList] = useState<any[]>([]);

  // Hikvision live preview state

  const [tipoVisitante, setTipoVisitante] = useState<string>("Visitante");

  // QR Scanning and Discrepancy Verification States
  const scannerRef = useRef<Html5QrcodeScanner | null>(null);
  const [showScanner, setShowScanner] = useState(false);
  const [buscandoVisita, setBuscandoVisita] = useState(false);
  const [visitaRegistradaOriginal, setVisitaRegistradaOriginal] = useState<any | null>(null);
  const [novedadesText, setNovedadesText] = useState("");
  const [buscandoPlaca, setBuscandoPlaca] = useState(false);
  const [placaAviso, setPlacaAviso] = useState<string | null>(null);

  // Auto discrepancy checker
  useEffect(() => {
    if (visitaRegistradaOriginal) {
      let disc = [];
      if (visitaRegistradaOriginal.placa && form.placa && visitaRegistradaOriginal.placa.toUpperCase() !== form.placa.toUpperCase()) {
        disc.push(`Placa discrepante (Registrada: ${visitaRegistradaOriginal.placa}, Observada: ${form.placa})`);
      }
      if (visitaRegistradaOriginal.color_vehiculo && form.color_vehiculo && visitaRegistradaOriginal.color_vehiculo.toLowerCase() !== form.color_vehiculo.toLowerCase()) {
        disc.push(`Color discrepante (Registrado: ${visitaRegistradaOriginal.color_vehiculo}, Observado: ${form.color_vehiculo})`);
      }
      // Ocupantes (lobby peatonal is always 1 unless we register companions)
      const numPersonas = 1 + (acompanantesList?.length || 0);
      if (visitaRegistradaOriginal.cantidad_personas && visitaRegistradaOriginal.cantidad_personas !== numPersonas) {
        disc.push(`Ocupantes discrepantes (Registrados: ${visitaRegistradaOriginal.cantidad_personas}, Observados: ${numPersonas})`);
      }
      setNovedadesText(disc.join(". "));
    } else {
      setNovedadesText("");
    }
  }, [visitaRegistradaOriginal, form.placa, form.color_vehiculo, acompanantesList]);

  // Scanner initialization
  useEffect(() => {
    if (showScanner) {
      const timer = setTimeout(() => {
        const scanner = new Html5QrcodeScanner(
          "qr-reader",
          {
            fps: 12,
            qrbox: (viewfinderWidth: number, viewfinderHeight: number) => {
              const side = Math.min(viewfinderWidth, viewfinderHeight, 320) * 0.85;
              return { width: side, height: side };
            },
            formatsToSupport: [0],
          },
          false,
        );
        scannerRef.current = scanner;
        scanner.render(
          async (decodedText) => {
            try {
              scanner.clear();
            } catch (err) {
              console.error(err);
            }
            scannerRef.current = null;
            setShowScanner(false);
            await handleQrScanned(parseQrVisitaId(decodedText));
          },
          () => {}
        );
      }, 200);
      return () => clearTimeout(timer);
    } else {
      if (scannerRef.current) {
        try {
          scannerRef.current.clear();
        } catch (err) {
          console.error(err);
        }
        scannerRef.current = null;
      }
    }
  }, [showScanner]);

  const parseQrVisitaId = (decodedText: string): string => {
    const raw = decodedText.trim();
    if (raw.toUpperCase().startsWith("VIGILOS:")) {
      return raw.slice(7).trim();
    }
    return raw;
  };

  const handleQrImageUpload = async (file: File) => {
    setError(null);
    setBuscandoVisita(true);
    if (scannerRef.current) {
      try {
        scannerRef.current.clear();
      } catch {
        /* ignore */
      }
      scannerRef.current = null;
    }
    try {
      const reader = new Html5Qrcode("qr-reader");
      const decoded = await reader.scanFile(file, false);
      await reader.clear();
      setShowScanner(false);
      await handleQrScanned(parseQrVisitaId(decoded));
    } catch (err) {
      setError(
        "No se pudo leer el QR de la imagen. Acérquelo más, mejore la luz o use el escaneo en vivo. " +
          (err instanceof Error ? err.message : ""),
      );
    } finally {
      setBuscandoVisita(false);
    }
  };

  const handleQrScanned = async (visitaId: string) => {
    setBuscandoVisita(true);
    setError(null);
    try {
      const data = await getVisitaPorId(visitaId);
      if (data) {
        setForm({
          cedula: data.cedula || "",
          nombre_visitante: data.visitor_name || "",
          empresa_proveedor: data.empresa_proveedor || "",
          torre: data.torre || "",
          departamento: data.departamento || "",
          placa: data.placa || "",
          color_vehiculo: data.color_vehiculo || "",
          marca_vehiculo: data.marca_vehiculo || "",
          motivo_visita: data.motivo_visita || "",
        });
        if (data.tipo_visitante) {
          setTipoVisitante(data.tipo_visitante);
        }
        if (data.placa || data.color_vehiculo) {
          setTieneVehiculo(true);
        }
        setVisitaRegistradaOriginal(data);
      }
    } catch (err) {
      setError("Error al buscar visita por código QR: " + (err instanceof Error ? err.message : "Código no encontrado"));
    } finally {
      setBuscandoVisita(false);
    }
  };

  const consultarPlacaClick = async () => {
    const plc = form.placa.trim();
    if (!plc || plc.length < 3) return;
    setBuscandoPlaca(true);
    setError(null);
    setPlacaAviso(null);
    try {
      const data = await scraperPlaca(plc);
      if (data) {
        if (data.es_demo || data.mock) {
          setPlacaAviso(
            data.aviso ||
              "Consulta en modo demostración: no son datos oficiales ANT/SRI en vivo.",
          );
        }
        if (data.propietario) {
          setForm((prev) => ({
            ...prev,
            nombre_visitante: prev.nombre_visitante || data.propietario || "",
            marca_vehiculo: prev.marca_vehiculo || data.marca || "",
          }));
        }
        if (data.color) {
          setForm((prev) => ({ ...prev, color_vehiculo: data.color }));
        }
      }
    } catch (err) {
      console.error(err);
      setPlacaAviso(null);
    } finally {
      setBuscandoPlaca(false);
    }
  };

  const enviarIngresoConNovedades = async (motivoPersonalizado: string, nextEstado: string) => {
    setLoading(true);
    setError(null);
    setResultado(null);

    const payload: any = {
      cedula: form.cedula || undefined,
      nombre_visitante: form.nombre_visitante || undefined,
      empresa_proveedor: form.empresa_proveedor || "Invitado",
      torre: form.torre || undefined,
      departamento: form.departamento || undefined,
      placa: form.placa || undefined,
      color_vehiculo: form.color_vehiculo || undefined,
      marca_vehiculo: form.marca_vehiculo || undefined,
      motivo_visita: motivoPersonalizado,
      foto_rostro: fotoRostro ?? undefined,
      foto_cedula: fotoCedula ?? undefined,
      tipo_visitante: tipoVisitante,
      cantidad_personas: 1 + (acompanantesList?.length || 0),
      acompanantes: acompanantesList.length > 0 ? JSON.stringify(acompanantesList) : undefined,
      tipo_garita: getGateLabel(user.rol),
      usuario_guardia: user.nombre_completo,
      tipo_documento: tipoDocumento,
      nacionalidad: nacionalidad,
      pais_origen: paisOrigen,
      estado: nextEstado,
    };

    try {
      const response = await crearVisita(payload);
      guardarVisitaLocal(response, {
        nombre: form.nombre_visitante || form.empresa_proveedor,
      });
      setResultado(response);
      resetFormFields();
      setVisitaRegistradaOriginal(null);
      setNovedadesText("");
      cargarActiveVisitors();
    } catch (err: any) {
      setError(err instanceof Error ? err.message : "Error");
    } finally {
      setLoading(false);
    }
  };

  const handleAprobarVerificacion = async () => {
    const finalMotivo = form.motivo_visita + (novedadesText ? ` [Novedades: ${novedadesText}]` : "");
    await enviarIngresoConNovedades(finalMotivo, "dentro");
  };

  const handleSolicitarAutorizacion = async () => {
    alert(`⚠️ INGRESO EN ESPERA: Se ha enviado una solicitud de autorización de ingreso a la Torre ${form.torre} Depto ${form.departamento} debido a discrepancias. Novedad registrada: "${novedadesText || 'Ninguna'}"`);
    await enviarIngresoConNovedades(form.motivo_visita + ` [RECHAZADO/ESCALADO: ${novedadesText}]`, "esperado");
  };

  const getGateLabel = (rol: string) => {
    if (rol === "guardia_lobby_principal") return "Lobby Principal";
    if (rol === "guardia_lobby_estudios") return "Estudios Bellini";
    return "Lobby";
  };

  // Sync effect
  useEffect(() => {
    const handleOnline = () => {
      setOnline(true);
      syncPendingVisits();
      cargarActiveVisitors();
    };
    const handleOffline = () => setOnline(false);

    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);

    const saved = localStorage.getItem("vigilos_pending_sync");
    if (saved) {
      try {
        setPendingSync(JSON.parse(saved));
      } catch {
        // ignore
      }
    }

    void (async () => {
      await waitForBackendReady();
      await cargarActiveVisitors();
    })();

    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  const syncPendingVisits = async () => {
    const saved = localStorage.getItem("vigilos_pending_sync");
    if (!saved) return;
    try {
      const list = JSON.parse(saved);
      if (!Array.isArray(list) || list.length === 0) return;
      const remaining = [];
      for (const item of list) {
        try {
          await crearVisita(item.payload);
        } catch {
          remaining.push(item);
        }
      }
      localStorage.setItem("vigilos_pending_sync", JSON.stringify(remaining));
      setPendingSync(remaining);
      cargarActiveVisitors();
    } catch (e) {
      console.error(e);
    }
  };

  const cargarActiveVisitors = async () => {
    setCargandoActivos(true);
    setError(null);
    try {
      const data = await getVisitasActivas("dentro");
      setActiveVisitors(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error("Error al cargar visitantes activos:", err);
      setError(
        err instanceof Error
          ? err.message
          : "No se pudo cargar activos. ¿Backend en :8001 encendido?",
      );
      setActiveVisitors([]);
    } finally {
      setCargandoActivos(false);
    }
  };

  const revisarVisitaDentro = async (cedulaVal: string) => {
    const ced = cedulaVal.trim();
    if (!ced || ced.length < 5) {
      setVisitaActivaDentro(null);
      return;
    }
    const enLista = activeVisitors.find(
      (v) => v.cedula === ced && v.estado === "dentro",
    );
    if (enLista) {
      setVisitaActivaDentro(enLista);
      return;
    }
    try {
      const activa = await buscarVisitaActivaPorCedula(ced);
      setVisitaActivaDentro(activa);
      if (activa && !activeVisitors.some((v) => v.id === activa.id)) {
        void cargarActiveVisitors();
      }
    } catch {
      /* búsqueda por cédula opcional */
    }
  };

  const handleConfirmarSalida = async () => {
    if (!visitaActivaDentro) return;
    setLoading(true);
    setError(null);
    setCheckoutOk(null);
    try {
      await registrarSalida(
        visitaActivaDentro.visita_padre_id || visitaActivaDentro.id,
      );
      setCheckoutOk(t.checkoutSuccess);
      setVisitaActivaDentro(null);
      resetFormFields();
      cargarActiveVisitors();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al registrar salida");
    } finally {
      setLoading(false);
    }
  };

  const handleMarcarSalida = async (visitaId: string, _visitaPadreId?: string) => {
    setError(null);
    setCheckoutOk(null);
    try {
      await registrarSalida(visitaId);
      setCheckoutOk(t.checkoutSuccess);
      cargarActiveVisitors();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al registrar salida");
    }
  };

  useEffect(() => {
    const ced = form.cedula.trim();
    if (ced.length < 5) {
      setVisitaActivaDentro(null);
      return;
    }
    const timer = window.setTimeout(() => {
      void revisarVisitaDentro(ced);
    }, 500);
    return () => window.clearTimeout(timer);
  }, [form.cedula, activeVisitors]);

  const fetchHistorial = async (cedulaVal: string) => {
    if (!cedulaVal || cedulaVal.length < 5) return;
    setCargandoHistorial(true);
    try {
      const data = await getHistorialVisitante(cedulaVal);
      setHistorialPrevio(data);
    } catch (err) {
      console.error("Error al obtener historial del visitante:", err);
    } finally {
      setCargandoHistorial(false);
    }
  };

  const capturarRostro = () => {
    const shot = webcamRostroRef.current?.getScreenshot();
    if (shot) setFotoRostro(shot);
  };

  const capturarCedula = () => {
    const ref = showDualPanels ? webcamCedulaRef : webcamRostroRef;
    const shot = ref.current?.getScreenshot();
    if (shot) setFotoCedula(shot);
  };

  const analizarCaptura = async () => {
    if (!fotoRostro || !fotoCedula) {
      setError(t.needBothPhotos);
      return;
    }
    setAnalizando(true);
    setError(null);
    try {
      const data = await analizarVisionCompleto({
        foto_rostro: fotoRostro,
        foto_cedula: fotoCedula,
        cedula: form.cedula || undefined,
        empresa_proveedor: form.empresa_proveedor,
      });
      setVisionResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error");
    } finally {
      setAnalizando(false);
    }
  };

  const handleRepetirVisita = (h: any) => {
    setForm((prev) => ({
      ...prev,
      torre: h.torre || "",
      departamento: h.departamento || "",
      motivo_visita: h.motivo_visita || "",
    }));
  };

  const addCompanionRow = () => {
    setAcompanantesList([
      ...acompanantesList,
      { nombre: "", cedula: "", tipo_documento: "Cedula", nacionalidad: "Nacional", pais_origen: "Ecuador" }
    ]);
  };

  const removeCompanionRow = (idx: number) => {
    setAcompanantesList(acompanantesList.filter((_, i) => i !== idx));
  };

  const handleCompanionChange = (idx: number, field: string, val: string) => {
    const updated = [...acompanantesList];
    updated[idx][field] = val;
    setAcompanantesList(updated);
  };

  const lookupCompanionCedula = async (idx: number, cedula: string) => {
    const ced = cedula.trim();
    if (ced.length < 10) return;
    if (!validarCedulaEcuatoriana(ced)) {
      setError(t.invalidCompanionChecksum);
      return;
    }
    try {
      const data = await scraperCedula(ced);
      const updated = [...acompanantesList];
      updated[idx] = {
        ...updated[idx],
        cedula: ced,
        nombre: data.visitor_name || updated[idx].nombre || "",
      };
      setAcompanantesList(updated);
    } catch {
      /* historial opcional */
    }
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setResultado(null);
    setCheckoutOk(null);

    if (visitaActivaDentro) {
      setError(
        lang === "es"
          ? "Este visitante ya está dentro. Use «Sí, registrar salida» en el panel amarillo."
          : "This visitor is already inside. Use «Yes, register exit» in the yellow panel.",
      );
      setLoading(false);
      return;
    }

    // 1. Verify Ecuadorian Checksum
    const isEcuatoriano = tipoDocumento === "Cedula" || (tipoDocumento === "Licencia" && nacionalidad === "Nacional");
    if (isEcuatoriano && form.cedula) {
      if (!validarCedulaEcuatoriana(form.cedula)) {
        setError(t.invalidChecksum);
        setLoading(false);
        return;
      }
    }

    // Verify Companions Checksum
    for (const acomp of acompanantesList) {
      const aEcu = acomp.tipo_documento === "Cedula" || (acomp.tipo_documento === "Licencia" && acomp.nacionalidad === "Nacional");
      if (aEcu && acomp.cedula) {
        if (!validarCedulaEcuatoriana(acomp.cedula)) {
          setError(`${t.invalidCompanionChecksum}: ${acomp.nombre || acomp.cedula}`);
          setLoading(false);
          return;
        }
      }
    }

    // 2. Fetch snaps from hardware bridge locally
    let snapsPayload = null;
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 2000);
      const snapResp = await fetch(`${BRIDGE_URL}/snapshots`, { signal: controller.signal });
      clearTimeout(timeoutId);
      if (snapResp.ok) {
        snapsPayload = await snapResp.json();
      }
    } catch {
      // fallback silently
    }

    const payload: any = {
      cedula: form.cedula || undefined,
      nombre_visitante: form.nombre_visitante || undefined,
      empresa_proveedor: form.empresa_proveedor,
      torre: form.torre || undefined,
      departamento: form.departamento || undefined,
      placa: tieneVehiculo ? form.placa : undefined,
      color_vehiculo: tieneVehiculo ? form.color_vehiculo : undefined,
      marca_vehiculo: tieneVehiculo ? form.marca_vehiculo : undefined,
      motivo_visita: form.motivo_visita || undefined,
      foto_rostro: fotoRostro ?? undefined,
      foto_cedula: fotoCedula ?? undefined,

      tipo_visitante: tipoVisitante,
      acompanantes: acompanantesList.length > 0 ? JSON.stringify(acompanantesList) : undefined,
      tipo_garita: getGateLabel(user.rol),
      usuario_guardia: user.nombre_completo,
      hardware_snapshots: snapsPayload || undefined,
      tipo_documento: tipoDocumento,
      nacionalidad: nacionalidad,
      pais_origen: paisOrigen,
    };

    // Offline block
    if (!online) {
      const localId = crypto.randomUUID();
      const payloadOffline: any = {
        cedula: form.cedula,
        empresa_proveedor: form.empresa_proveedor,
        score: 0,
        decision: "acceso",
        reporte_guardia: lang === "es" ? "Ingreso registrado en modo Offline (Persistencia local)." : "Entry registered in Offline Mode (Local persistence).",
        tipo_visitante: tipoVisitante,
        tipo_garita: getGateLabel(user.rol),
        usuario_guardia: user.nombre_completo,
        acompanantes: payload.acompanantes,
        risk_card: {
          visita_id: localId,
          timestamp: new Date().toISOString(),
          score_riesgo: 0,
          nivel: "bajo",
          color: "verde",
          decision: "acceso",
          reporte_guardia: lang === "es" ? "Ingreso registrado en modo Offline. Pendiente de sincronización." : "Entry registered in Offline Mode. Pending sync.",
          visitante: {
            cedula_mascarada: form.cedula ? `******${form.cedula.slice(-4)}` : null,
            empresa_proveedor: form.empresa_proveedor,
            torre: form.torre,
            departamento: form.departamento,
            placa: tieneVehiculo ? form.placa : null,
            motivo_visita: form.motivo_visita,
          },
          supervision_humana_requerida: false,
        },
        detalle: {
          sri: { visitor_name: form.nombre_visitante || "Desconocido (Offline)", company: form.empresa_proveedor, estado_contribuyente: "OFFLINE" }
        }
      };

      const newQueue = [...pendingSync, { id: localId, payload }];
      localStorage.setItem("vigilos_pending_sync", JSON.stringify(newQueue));
      setPendingSync(newQueue);

      guardarVisitaLocal(payloadOffline, { nombre: form.nombre_visitante || form.empresa_proveedor });
      setResultado(payloadOffline);
      resetFormFields();
      setLoading(false);
      return;
    }

    try {
      const response = await crearVisita(payload);
      guardarVisitaLocal(response, {
        nombre: form.nombre_visitante || form.empresa_proveedor,
      });
      setResultado(response);
      resetFormFields();
      cargarActiveVisitors();
    } catch (err: any) {
      if (err.message && err.message.includes("ya se encuentra dentro")) {
        const activa = await buscarVisitaActivaPorCedula(form.cedula);
        if (activa) {
          setVisitaActivaDentro(activa);
          setError(null);
        } else {
          setError(t.passbackError);
        }
      } else {
        setError(err instanceof Error ? err.message : "Error");
      }
    } finally {
      setLoading(false);
    }
  };

  const resetFormFields = () => {
    setForm(initialForm);
    setFotoRostro(null);
    setFotoCedula(null);
    setVisionResult(null);
    setHistorialPrevio([]);
    setAcompanantesList([]);
    setTipoVisitante("Visitante");
    setTieneVehiculo(false);
    setVisitaActivaDentro(null);
  };

  const cargarInvitacionPorCedula = async (cedulaVal: string) => {
    const ced = cedulaVal.trim();
    if (ced.length < 10) return;
    try {
      const r = await buscarInvitacionPorCedula(ced);
      if (r.encontrada && r.visita) {
        const v = r.visita;
        setForm((prev) => ({
          ...prev,
          cedula: v.cedula || ced,
          nombre_visitante: v.visitor_name || prev.nombre_visitante,
          torre: v.torre || "",
          departamento: v.departamento || "",
          placa: v.placa || prev.placa,
          color_vehiculo: v.color_vehiculo || prev.color_vehiculo,
          marca_vehiculo: v.marca_vehiculo || prev.marca_vehiculo,
          motivo_visita: v.motivo_visita || prev.motivo_visita,
        }));
        if (v.placa) setTieneVehiculo(true);
        setVisitaRegistradaOriginal(v);
        const invitador =
          v.residente_nombre || v.residente_email || "residente del complejo";
        const validez = v.valido_hasta
          ? ` Válida hasta ${new Date(v.valido_hasta).toLocaleString("es-EC")}.`
          : "";
        setInvitacionAviso(
          `Invitación vigente de ${invitador} — Torre ${v.torre || "?"} Depto ${v.departamento || "?"}.${validez}`,
        );
      } else {
        setInvitacionAviso(null);
      }
    } catch {
      setInvitacionAviso(null);
    }
  };

  const ejecutarPruebaTriggerWare = async () => {
    const empresa = form.empresa_proveedor.trim();
    if (!empresa) {
      setError("Indique empresa proveedora para probar TriggerWare");
      return;
    }
    setTwLoading(true);
    setError(null);
    try {
      const data = await probarTriggerWare({
        empresa,
        visitante: form.nombre_visitante || "Visitante prueba",
        nivel: twNivel,
        conector_sugerido: twConector,
        cedula: form.cedula || undefined,
        placa: form.placa || undefined,
      });
      setTwResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error TriggerWare");
      setTwResult(null);
    } finally {
      setTwLoading(false);
    }
  };

  const ejecutarSyncTriggerWare = async () => {
    setTwSyncLoading(true);
    setError(null);
    try {
      const data = await pollTriggerWare();
      setTwResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error sincronizando TriggerWare");
    } finally {
      setTwSyncLoading(false);
    }
  };

  const ejecutarAnalisisHackathon = async () => {
    if (!form.nombre_visitante.trim()) {
      setError("Indique nombre del visitante antes del análisis IA.");
      return;
    }
    setHackathonLoading(true);
    setError(null);
    try {
      const data = await analisisHackathonCompleto({
        nombre_visitante: form.nombre_visitante,
        empresa: form.empresa_proveedor || "Invitado",
        cedula: form.cedula || undefined,
        rostro_b64: fotoRostro,
        cedula_b64: fotoCedula,
        usar_snapshots_bridge: true,
      });
      setHackathonResult(data);
    } catch (err) {
      setError(
        "Análisis hackathon: " + (err instanceof Error ? err.message : "Error"),
      );
    } finally {
      setHackathonLoading(false);
    }
  };

  const consultarCedulaClick = async () => {
    const ced = form.cedula.trim();
    if (!ced || ced.length < 5) return;
    setBuscandoCedula(true);
    setError(null);
    setInvitacionAviso(null);
    setCheckoutOk(null);
    try {
      const data = await scraperCedula(ced);
      setForm((prev) => ({
        ...prev,
        nombre_visitante: data.visitor_name || "",
        empresa_proveedor: data.company || prev.empresa_proveedor || "",
      }));
      await fetchHistorial(ced);
      await revisarVisitaDentro(ced);
      await cargarInvitacionPorCedula(ced);
    } catch {
      await fetchHistorial(ced);
      await revisarVisitaDentro(ced);
      await cargarInvitacionPorCedula(ced);
    } finally {
      setBuscandoCedula(false);
    }
  };

  const detectarComportamientoAnomalo = () => {
    if (historialPrevio.length === 0) return null;
    const visitasFechas = historialPrevio.map(h => new Date(h.timestamp));
    const ahora = new Date();
    const visitasUltimas24h = visitasFechas.filter(d => (ahora.getTime() - d.getTime()) < 24 * 60 * 60 * 1000);
    const visitasUltimaSemana = visitasFechas.filter(d => (ahora.getTime() - d.getTime()) < 7 * 24 * 60 * 60 * 1000);
    if (visitasUltimas24h.length >= 1) {
      return {
        tipo: "warning",
        mensaje: lang === "es"
          ? `⚠️ Comportamiento Anómalo: Este visitante ya ingresó hoy (última visita: ${visitasFechas[0].toLocaleDateString("es-EC")} a las ${visitasFechas[0].toLocaleTimeString("es-EC", { hour: '2-digit', minute: '2-digit' })}).`
          : `⚠️ Anomalous Behavior: This visitor already entered today (last visit: ${visitasFechas[0].toLocaleDateString("en-US")} at ${visitasFechas[0].toLocaleTimeString("en-US", { hour: '2-digit', minute: '2-digit' })}).`
      };
    }
    if (visitasUltimaSemana.length >= 3) {
      return {
        tipo: "info",
        mensaje: lang === "es"
          ? `ℹ️ Frecuencia Alta: ${visitasUltimaSemana.length} visitas registradas en la última semana.`
          : `ℹ️ High Frequency: ${visitasUltimaSemana.length} visits registered in the last week.`
      };
    }
    return null;
  };

  const handleDepartamentoChange = (val: string) => {
    const prefix = form.torre === "Bellini I" ? "T1" : form.torre === "Bellini II" ? "T2" : "";
    if (prefix) {
      let digits = val;
      if (val.toUpperCase().startsWith(prefix)) {
        digits = val.slice(prefix.length);
      } else if (val.toUpperCase().startsWith("T")) {
        digits = val.slice(1);
        if (digits.startsWith("1") || digits.startsWith("2")) {
          digits = digits.slice(1);
        }
      }
      digits = digits.replace(/[^\d]/g, "");
      setForm((prev) => ({ ...prev, departamento: prefix + digits }));
    } else {
      let cleaned = val.toUpperCase().replace(/[^A-Z0-9]/g, "");
      if (cleaned.startsWith("T1") || cleaned.startsWith("T2")) {
        const pref = cleaned.slice(0, 2);
        const digits = cleaned.slice(2).replace(/[^\d]/g, "");
        setForm((prev) => ({
          ...prev,
          torre: pref === "T1" ? "Bellini I" : "Bellini II",
          departamento: pref + digits
        }));
      } else {
        setForm((prev) => ({ ...prev, departamento: cleaned }));
      }
    }
  };

  const handleQuickMotive = (motivo: string) => {
    const prev = form.motivo_visita ? form.motivo_visita.trim() : "";
    const updated = prev ? `${prev}, ${motivo}` : motivo;
    setForm({ ...form, motivo_visita: updated });
  };

  const appendMotivoVoz = (texto: string) => {
    const prev = form.motivo_visita ? form.motivo_visita.trim() : "";
    const updated = prev ? `${prev}. ${texto}` : texto;
    setForm({ ...form, motivo_visita: updated });
  };

  const tipoVisitantesVals = [
    "Visitante",
    "Proveedor",
    "Airbnb",
    "Empleado de Servicio",
    "Residente",
  ];
  const tipoVisitantesOpts = tipoVisitantesVals.map((val, i) => ({
    val,
    label: t.visitorTypes[i] || val,
  }));

  const matchesActivosSearch = (v: any, q: string) => {
    if (!q) return true;
    const hay = [
      v.cedula,
      v.visitor_name,
      v.empresa_proveedor,
      v.torre,
      v.departamento,
      v.placa,
    ]
      .filter(Boolean)
      .map((s: string) => String(s).toLowerCase());
    return hay.some((s) => s.includes(q));
  };

  const filteredActiveVisitors = activeVisitors.filter((v) =>
    matchesActivosSearch(v, searchQuery.trim().toLowerCase()),
  );

  return (
    <div className="min-h-screen bg-slate-950 text-white flex flex-col">
      {/* Offline Banner */}
      {!online && (
        <div className="bg-rose-600 px-4 py-2 text-center text-xs font-bold flex items-center justify-center gap-2 animate-pulse z-40">
          <span>⚠️ {t.offlineBanner}</span>
          <span>·</span>
          <span>{t.offlineDesc}</span>
          {pendingSync.length > 0 && (
            <span className="bg-black/30 px-2 py-0.5 rounded text-[10px]">
              {pendingSync.length} {t.pendingSync}
            </span>
          )}
        </div>
      )}

      <div className="bg-sky-500/15 border-b border-sky-500/30 px-4 py-2 text-center text-xs text-sky-100 max-w-5xl mx-auto w-full">
        <strong>Lobby / recepción:</strong> aquí se recopilan datos, fotos y riesgo.
        La garita vehicular solo escaneará el QR que se genera tras este registro.
      </div>

      <header className="border-b border-white/10 px-4 py-4 flex flex-wrap items-center justify-between max-w-5xl w-full mx-auto gap-4">
        <div>
          <p className="text-[10px] uppercase tracking-widest text-sky-400 font-semibold">
            Modo: {getGateLabel(user.rol)} · {online ? "LOCKED (SSL)" : "OFFLINE PERSISTENCE"}
          </p>
          <h1 className="text-xl font-bold">{t.title}: {user.nombre_completo}</h1>
        </div>
        
        <div className="flex items-center gap-3">
          {/* Switch language */}
          <div className="flex items-center gap-1 bg-slate-900 border border-white/10 rounded-full p-0.5">
            <button
              onClick={() => setLang("es")}
              className={`px-2 py-0.5 rounded-full text-xs font-bold transition-all ${lang === "es" ? "bg-sky-600 text-white" : "text-slate-400"}`}
            >
              ES
            </button>
            <button
              onClick={() => setLang("en")}
              className={`px-2 py-0.5 rounded-full text-xs font-bold transition-all ${lang === "en" ? "bg-sky-600 text-white" : "text-slate-400"}`}
            >
              EN
            </button>
          </div>

          <button
            type="button"
            onClick={onBack}
            className="rounded-lg border border-white/15 px-3 py-1.5 text-xs text-slate-300 hover:bg-white/5 transition-colors"
          >
            {t.logout}
          </button>
        </div>
      </header>

      {/* Tabs */}
      <div className="max-w-5xl w-full mx-auto px-4 mt-4">
        <div className="flex border-b border-white/10">
          <button
            onClick={() => setActiveScreen("registro")}
            className={`py-2 px-4 font-bold text-sm border-b-2 transition-all ${activeScreen === "registro" ? "border-sky-500 text-sky-400" : "border-transparent text-slate-400 hover:text-slate-200"}`}
          >
            {t.visitorTab}
          </button>
          <button
            onClick={() => {
              setActiveScreen("activos");
              setSearchQuery("");
              void cargarActiveVisitors();
            }}
            className={`py-2 px-4 font-bold text-sm border-b-2 transition-all flex items-center gap-2 ${activeScreen === "activos" ? "border-sky-500 text-sky-400" : "border-transparent text-slate-400 hover:text-slate-200"}`}
          >
            <span>{t.activeTab}</span>
            {activeVisitors.length > 0 && (
              <span className="bg-sky-500/25 border border-sky-500/40 text-sky-300 text-[10px] px-1.5 py-0.5 rounded-full font-extrabold">
                {activeVisitors.length}
              </span>
            )}
          </button>
        </div>
      </div>

      <main className="max-w-5xl w-full mx-auto p-4 space-y-6 flex-1">
        {activeScreen === "registro" ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Form column */}
            <div className="lg:col-span-2 space-y-6">
              <form onSubmit={handleSubmit} className="space-y-5 rounded-2xl border border-white/10 bg-white/5 p-5">
                {/* QR Scanner button */}
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => setShowScanner(true)}
                    className="flex-1 py-3 px-4 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white shadow-lg flex items-center justify-center gap-2 border border-indigo-500/25 cursor-pointer transition-all animate-pulse"
                  >
                    <span>📷</span> {t.scanQr}
                  </button>
                </div>

                <div className="rounded-xl border border-indigo-500/35 bg-indigo-950/50 p-4 space-y-2">
                  <p className="text-[10px] font-bold uppercase tracking-wider text-indigo-300">
                    {lang === "es" ? "Buscar visitante / traer ticket" : "Find visitor / load ticket"}
                  </p>
                  <p className="text-[10px] text-slate-400">
                    {lang === "es"
                      ? "Cédula de la invitación previa o del visitante esperado en garita."
                      : "ID from a prior invitation or expected visitor at the gate."}
                  </p>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={form.cedula}
                      onChange={(e) =>
                        setForm({ ...form, cedula: e.target.value.replace(/[^\w]/g, "") })
                      }
                      placeholder={t.docPlaceholder}
                      className="flex-1 rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white outline-none focus:border-indigo-500"
                    />
                    <button
                      type="button"
                      disabled={buscandoCedula || form.cedula.trim().length < 5}
                      onClick={consultarCedulaClick}
                      className="shrink-0 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 px-4 py-2 text-xs font-bold text-white whitespace-nowrap"
                    >
                      {buscandoCedula
                        ? "…"
                        : lang === "es"
                          ? "Buscar ticket"
                          : "Find ticket"}
                    </button>
                  </div>
                  {invitacionAviso && (
                    <p className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-3 py-2">
                      {invitacionAviso}
                    </p>
                  )}
                </div>

                {checkoutOk && (
                  <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
                    ✓ {checkoutOk}
                  </div>
                )}

                {visitaActivaDentro && (
                  <div className="rounded-xl border border-amber-500/50 bg-amber-500/10 px-4 py-4 space-y-3">
                    <p className="text-sm font-bold text-amber-200">{t.insideBannerTitle}</p>
                    <p className="text-xs text-amber-100/90">
                      <strong>{visitaActivaDentro.visitor_name || form.nombre_visitante}</strong>
                      {visitaActivaDentro.timestamp && (
                        <>
                          {" "}
                          — ingreso{" "}
                          {formatFechaGuayaquil(visitaActivaDentro.timestamp)}
                        </>
                      )}
                      {visitaActivaDentro.torre && (
                        <> · {visitaActivaDentro.torre} {visitaActivaDentro.departamento}</>
                      )}
                    </p>
                    <p className="text-xs text-slate-300">{t.insideBannerBody}</p>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        disabled={loading}
                        onClick={handleConfirmarSalida}
                        className="rounded-lg bg-rose-600 hover:bg-rose-500 px-4 py-2 text-xs font-bold text-white"
                      >
                        {t.confirmExitBtn}
                      </button>
                      <button
                        type="button"
                        onClick={() => setVisitaActivaDentro(null)}
                        className="rounded-lg border border-white/20 px-4 py-2 text-xs text-slate-300 hover:bg-white/5"
                      >
                        {t.continueEntryBtn}
                      </button>
                    </div>
                  </div>
                )}

                {/* Visitor Type */}
                <div>
                  <label className="block text-xs uppercase tracking-wider text-slate-400 mb-2 font-bold">{t.visitorType}</label>
                  <div className="grid grid-cols-3 sm:grid-cols-5 gap-2">
                    {tipoVisitantesOpts.map((opt) => (
                      <button
                        key={opt.val}
                        type="button"
                        onClick={() => setTipoVisitante(opt.val)}
                        className={`py-2 px-1.5 rounded-xl text-[11px] font-bold transition-all border ${
                          tipoVisitante === opt.val
                            ? "bg-sky-600 border-sky-500 text-white shadow-lg shadow-sky-500/10"
                            : "bg-slate-900 border-white/10 text-slate-400 hover:bg-slate-800"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Doc Verification Panel */}
                <div className="grid gap-4 sm:grid-cols-3 bg-slate-900/60 p-4 rounded-xl border border-white/10">
                  <div>
                    <label className="block text-xs text-slate-400 mb-1 font-semibold">{t.docType}</label>
                    <select
                      value={tipoDocumento}
                      onChange={(e) => setTipoDocumento(e.target.value)}
                      className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-xs outline-none focus:border-sky-500 text-white"
                    >
                      <option value="Cedula">{t.docCedula}</option>
                      <option value="Pasaporte">{t.docPassport}</option>
                      <option value="Licencia">{t.docLicense}</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs text-slate-400 mb-1 font-semibold">{t.nationality}</label>
                    <div className="flex items-center gap-3 mt-2">
                      <label className="flex items-center gap-1.5 text-xs cursor-pointer text-slate-200">
                        <input
                          type="radio"
                          name="nac_main"
                          checked={nacionalidad === "Nacional"}
                          onChange={() => {
                            setNacionalidad("Nacional");
                            setPaisOrigen("Ecuador");
                          }}
                          className="accent-sky-500"
                        />
                        {t.national}
                      </label>
                      <label className="flex items-center gap-1.5 text-xs cursor-pointer text-slate-200">
                        <input
                          type="radio"
                          name="nac_main"
                          checked={nacionalidad === "Extranjero"}
                          onChange={() => setNacionalidad("Extranjero")}
                          className="accent-sky-500"
                        />
                        {t.foreigner}
                      </label>
                    </div>
                  </div>

                  {nacionalidad === "Extranjero" ? (
                    <div className="relative">
                      <label className="block text-xs text-slate-400 mb-1 font-semibold">{t.countryOrigin}</label>
                      <input
                        type="text"
                        list="paises-list"
                        value={paisOrigen}
                        onChange={(e) => {
                          setPaisOrigen(e.target.value);
                          setShowPaisList(true);
                        }}
                        onFocus={() => setShowPaisList(true)}
                        onBlur={() => window.setTimeout(() => setShowPaisList(false), 200)}
                        placeholder={lang === "es" ? "Escribe: Col…" : "Type: Col…"}
                        className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white"
                      />
                      <datalist id="paises-list">
                        {filtrarPaises(paisOrigen).map((p) => (
                          <option key={p} value={p} />
                        ))}
                      </datalist>
                      {showPaisList && filtrarPaises(paisOrigen).length > 0 && (
                        <ul className="absolute z-20 mt-1 w-full max-h-32 overflow-auto rounded-lg border border-white/10 bg-slate-900 text-xs shadow-xl">
                          {filtrarPaises(paisOrigen).map((p) => (
                            <li
                              key={p}
                              className="px-3 py-1.5 hover:bg-sky-600 cursor-pointer"
                              onMouseDown={() => {
                                setPaisOrigen(p);
                                setShowPaisList(false);
                              }}
                            >
                              {p}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ) : (
                    <div className="opacity-40">
                      <label className="block text-xs text-slate-400 mb-1 font-semibold">{t.countryOrigin}</label>
                      <input
                        type="text"
                        disabled
                        value="Ecuador"
                        className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs outline-none text-slate-400"
                      />
                    </div>
                  )}
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs text-slate-400 mb-1 font-semibold">{t.documentLabel}</label>
                    <div className="flex gap-2">
                      <input
                        type="text"
                        value={form.cedula}
                        onChange={(e) => setForm({ ...form, cedula: e.target.value.replace(/[^\w]/g, "") })}
                        placeholder={t.docPlaceholder}
                        className="flex-1 rounded-xl border border-white/10 bg-slate-900 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white"
                      />
                      <button
                        type="button"
                        onClick={consultarCedulaClick}
                        className="bg-sky-600 hover:bg-sky-500 px-3 rounded-xl text-xs font-bold transition-all text-white border border-sky-500"
                      >
                        🔍
                      </button>
                    </div>
                  </div>

                  <Field
                    label={t.nameLabel}
                    value={form.nombre_visitante}
                    onChange={(v) => setForm({ ...form, nombre_visitante: v })}
                    placeholder="Carlos Andrade"
                  />

                  <Field
                    label={t.companyLabel}
                    value={form.empresa_proveedor}
                    onChange={(v) => setForm({ ...form, empresa_proveedor: v })}
                    placeholder="ACME S.A."
                    required
                  />

                  {/* Torre y Dept */}
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="block text-xs text-slate-400 mb-1 font-semibold">{t.towerLabel}</label>
                      <select
                        value={form.torre}
                        onChange={(e) => {
                          const newTorre = e.target.value;
                          const prefix = newTorre === "Bellini I" ? "T1" : newTorre === "Bellini II" ? "T2" : "";
                          const currentDigits = form.departamento.replace(/^(T1|T2)/i, "").replace(/[^\d]/g, "");
                          setForm({
                            ...form,
                            torre: newTorre,
                            departamento: prefix ? (prefix + currentDigits) : currentDigits
                          });
                        }}
                        className="w-full rounded-xl border border-white/10 bg-slate-900 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white h-[38px]"
                      >
                        <option value="">...</option>
                        <option value="Bellini I">Bellini I</option>
                        <option value="Bellini II">Bellini II</option>
                      </select>
                    </div>
                    <Field
                      label={t.deptLabel}
                      value={form.departamento}
                      onChange={handleDepartamentoChange}
                      placeholder={form.torre === "Bellini I" ? "T1204" : form.torre === "Bellini II" ? "T2302" : "Depto"}
                    />
                  </div>
                </div>

                {/* Has Vehicle Toggle */}
                <div className="bg-slate-900/60 p-4 rounded-xl border border-white/10 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-200">{t.hasVehicle}</span>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => setTieneVehiculo(true)}
                        className={`px-4 py-1.5 rounded-lg text-xs font-bold border transition-all ${tieneVehiculo ? "bg-sky-600 border-sky-500 text-white" : "bg-slate-950 border-white/10 text-slate-400"}`}
                      >
                        {t.vehicleYes}
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setTieneVehiculo(false);
                          setForm({ ...form, placa: "", color_vehiculo: "", marca_vehiculo: "" });
                        }}
                        className={`px-4 py-1.5 rounded-lg text-xs font-bold border transition-all ${!tieneVehiculo ? "bg-sky-600 border-sky-500 text-white" : "bg-slate-950 border-white/10 text-slate-400"}`}
                      >
                        {t.vehicleNo}
                      </button>
                    </div>
                  </div>

                  {tieneVehiculo && (
                    <div className="grid grid-cols-3 gap-2 animate-fadeIn">
                      <div>
                        <label className="block text-xs text-slate-400 mb-1 font-semibold">
                          {t.plateLabel}
                        </label>
                        <div className="flex gap-1">
                          <input
                            type="text"
                            value={form.placa}
                            onChange={(e) => setForm({ ...form, placa: e.target.value.toUpperCase() })}
                            placeholder="GYE-1234"
                            className="flex-1 rounded-xl border border-white/10 bg-slate-900 px-2 py-1.5 text-xs outline-none text-white min-w-0"
                          />
                          <button
                            type="button"
                            onClick={consultarPlacaClick}
                            disabled={buscandoPlaca}
                            className="bg-sky-600 hover:bg-sky-500 px-2 rounded-xl text-xs font-bold text-white border border-sky-500 disabled:opacity-50 h-[38px] flex items-center justify-center"
                          >
                            {buscandoPlaca ? "..." : "🔍"}
                          </button>
                        </div>
                        {placaAviso && (
                          <p className="text-[9px] text-amber-300/90 mt-1 leading-snug">
                            {placaAviso}
                          </p>
                        )}
                      </div>
                      <Field
                        label={t.colorLabel}
                        value={form.color_vehiculo}
                        onChange={(v) => setForm({ ...form, color_vehiculo: v })}
                        placeholder="Plomo"
                      />
                      <Field
                        label={t.brandLabel}
                        value={form.marca_vehiculo}
                        onChange={(v) => setForm({ ...form, marca_vehiculo: v })}
                        placeholder="Chevrolet"
                      />
                    </div>
                  )}
                </div>

                {/* Motive & Predefined Motives */}
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                    <label className="block text-xs text-slate-400 font-semibold">{t.motiveLabel}</label>
                    <VoiceMotivoInput lang={lang} onText={appendMotivoVoz} disabled={loading} />
                  </div>
                  <textarea
                    value={form.motivo_visita}
                    onChange={(e) => setForm({ ...form, motivo_visita: e.target.value })}
                    rows={2}
                    className="w-full rounded-xl border border-white/10 bg-slate-900 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white"
                    placeholder={t.motivePlaceholder}
                  />
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {motivosPredefinidos.map((motivo) => (
                      <button
                        key={motivo}
                        type="button"
                        onClick={() => handleQuickMotive(motivo)}
                        className="text-[10px] bg-slate-900 hover:bg-slate-800 text-slate-400 border border-white/5 rounded-full px-2.5 py-1 transition-colors"
                      >
                        + {motivo}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Rich Companions form */}
                <div className="rounded-xl border border-white/15 bg-slate-900/40 p-4 space-y-4">
                  <div className="flex items-center justify-between border-b border-white/5 pb-2">
                    <span className="text-xs font-bold uppercase tracking-wider text-slate-200">{t.companionsLabel}</span>
                    <button
                      type="button"
                      onClick={addCompanionRow}
                      className="text-xs bg-slate-950 hover:bg-slate-900 border border-white/10 px-2.5 py-1.5 rounded-lg text-sky-400 font-semibold"
                    >
                      + {t.addCompanion}
                    </button>
                  </div>

                  {acompanantesList.length === 0 ? (
                    <p className="text-xs text-slate-500 italic">No hay acompañantes adicionales registrados.</p>
                  ) : (
                    <div className="space-y-3">
                      {acompanantesList.map((acomp, idx) => (
                        <div key={idx} className="bg-slate-950/60 p-3 rounded-xl border border-white/5 space-y-3 relative">
                          <button
                            type="button"
                            onClick={() => removeCompanionRow(idx)}
                            className="absolute top-2 right-2 text-xs text-rose-500 hover:text-rose-400 font-bold"
                          >
                            ✕
                          </button>
                          
                          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                            <div>
                              <label className="block text-[9px] text-slate-400 mb-0.5">Tipo Doc</label>
                              <select
                                value={acomp.tipo_documento}
                                onChange={(e) => handleCompanionChange(idx, "tipo_documento", e.target.value)}
                                className="w-full rounded bg-slate-900 border border-white/10 px-1.5 py-1 text-[11px] text-white"
                              >
                                <option value="Cedula">Cédula</option>
                                <option value="Pasaporte">Pasaporte</option>
                                <option value="Licencia">Licencia</option>
                              </select>
                            </div>

                            <div>
                              <label className="block text-[9px] text-slate-400 mb-0.5">Nacionalidad</label>
                              <select
                                value={acomp.nacionalidad}
                                onChange={(e) => {
                                  const n = e.target.value;
                                  handleCompanionChange(idx, "nacionalidad", n);
                                  if (n === "Nacional") {
                                    handleCompanionChange(idx, "pais_origen", "Ecuador");
                                  }
                                }}
                                className="w-full rounded bg-slate-900 border border-white/10 px-1.5 py-1 text-[11px] text-white"
                              >
                                <option value="Nacional">{t.national}</option>
                                <option value="Extranjero">{t.foreigner}</option>
                              </select>
                            </div>

                            {acomp.nacionalidad === "Extranjero" && (
                              <div>
                                <label className="block text-[9px] text-slate-400 mb-0.5">País Origen</label>
                                <input
                                  type="text"
                                  value={acomp.pais_origen}
                                  onChange={(e) => handleCompanionChange(idx, "pais_origen", e.target.value)}
                                  placeholder="Ej. Venezuela"
                                  className="w-full rounded bg-slate-900 border border-white/10 px-1.5 py-1 text-[11px] text-white"
                                />
                              </div>
                            )}
                          </div>

                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                            <div>
                              <label className="block text-[9px] text-slate-400 mb-0.5">Documento</label>
                              <input
                                type="text"
                                required
                                value={acomp.cedula}
                                onChange={(e) => handleCompanionChange(idx, "cedula", e.target.value.replace(/[^\w]/g, ""))}
                                onBlur={(e) => lookupCompanionCedula(idx, e.target.value)}
                                placeholder="0912345678"
                                className="w-full rounded bg-slate-900 border border-white/10 px-1.5 py-1 text-[11px] text-white"
                              />
                            </div>
                            <div>
                              <label className="block text-[9px] text-slate-400 mb-0.5">Nombre Completo</label>
                              <input
                                type="text"
                                required
                                value={acomp.nombre}
                                onChange={(e) => handleCompanionChange(idx, "nombre", e.target.value)}
                                placeholder="Ej. Pedro Meza"
                                className="w-full rounded bg-slate-900 border border-white/10 px-1.5 py-1 text-[11px] text-white"
                              />
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* History list */}
                {cargandoHistorial && (
                  <p className="text-xs text-sky-400 bg-sky-500/10 border border-sky-500/20 rounded-xl px-3 py-2 animate-pulse">
                    Cargando historial...
                  </p>
                )}

                {historialPrevio.length > 0 && (
                  <div className="rounded-xl border border-sky-500/25 bg-sky-950/20 p-4 space-y-3">
                    <div className="flex items-center justify-between border-b border-white/5 pb-2">
                      <div>
                        <h3 className="text-xs font-bold text-sky-300">{t.historyTitle}</h3>
                        <p className="text-[9px] text-slate-400 mt-0.5">{t.historyHelp}</p>
                      </div>
                    </div>
                    
                    {(() => {
                      const alerta = detectarComportamientoAnomalo();
                      if (!alerta) return null;
                      return (
                        <div className={`p-2 rounded-lg text-[10px] flex items-center gap-1.5 border ${
                          alerta.tipo === "warning"
                            ? "bg-rose-500/10 border-rose-500/30 text-rose-300"
                            : "bg-amber-500/10 border-amber-500/30 text-amber-300"
                        }`}>
                          <p className="font-semibold">{alerta.mensaje}</p>
                        </div>
                      );
                    })()}

                    <div className="grid gap-2 sm:grid-cols-3">
                      {historialPrevio.slice(0, 3).map((h, idx) => {
                        const dateStr = formatFechaGuayaquil(h.timestamp);
                        return (
                          <button
                            key={idx}
                            type="button"
                            onClick={() => handleRepetirVisita(h)}
                            className="text-left rounded-lg bg-slate-900/60 p-2 border border-white/5 space-y-1 text-[10px] hover:border-sky-500 transition-all"
                          >
                            <div className="flex items-center justify-between font-bold">
                              <span>T: {h.torre} · Dept: {h.departamento}</span>
                              <span className={`text-[8px] px-1 rounded uppercase ${h.decision === "acceso" ? "bg-emerald-500/10 text-emerald-400" : "bg-rose-500/10 text-rose-400"}`}>
                                {h.decision}
                              </span>
                            </div>
                            <p className="text-slate-400 line-clamp-1">{h.motivo_visita || "S/M"}</p>
                            <div className="text-[8px] text-slate-500 pt-1 border-t border-white/5">{dateStr}</div>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}

                {/* Webcam Panel */}
                {cameraError && (
                  <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200 space-y-2">
                    <p>{t.cameraError}: {cameraError}</p>
                    <button
                      type="button"
                      onClick={() => refreshDevices()}
                      className="rounded-lg bg-rose-600 px-3 py-1.5 font-bold text-white"
                    >
                      {t.cameraRetry}
                    </button>
                  </div>
                )}
                <div
                  className={`grid grid-cols-1 gap-4 ${showDualPanels ? "md:grid-cols-2" : ""}`}
                >
                  <div className="rounded-xl overflow-hidden border border-white/10 bg-black p-3 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-bold uppercase tracking-wider text-sky-400">
                        {showDualPanels ? t.faceCam : "📷 Cámara"}
                      </span>
                      {devices.length > 1 && (
                        <select
                          value={deviceIdRostro}
                          onChange={(e) => setDeviceIdRostro(e.target.value)}
                          className="text-[9px] bg-slate-900 border border-white/10 rounded px-1 py-0.5 text-white max-w-[110px]"
                        >
                          {devices.map((device, i) => (
                            <option key={device.deviceId} value={device.deviceId}>
                              {device.label || `Cam ${i + 1}`}
                            </option>
                          ))}
                        </select>
                      )}
                    </div>
                    <div className="relative aspect-video bg-slate-950 rounded-lg overflow-hidden border border-white/5">
                      {cameraReady && (
                        <Webcam
                          key={`rostro-${deviceIdRostro}`}
                          ref={webcamRostroRef}
                          audio={false}
                          screenshotFormat="image/jpeg"
                          videoConstraints={videoConstraintsRostro}
                          mirrored
                          className="w-full h-full object-cover"
                        />
                      )}
                    </div>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={capturarRostro}
                        className="flex-1 rounded-lg bg-sky-600 py-1.5 text-xs font-semibold hover:bg-sky-500 text-white"
                      >
                        {t.captureFace}
                      </button>
                      {!showDualPanels && (
                        <button
                          type="button"
                          onClick={capturarCedula}
                          className="flex-1 rounded-lg bg-teal-600 py-1.5 text-xs font-semibold hover:bg-teal-500 text-white"
                        >
                          {t.captureId}
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={analizarCaptura}
                        disabled={analizando || !fotoRostro || !fotoCedula}
                        className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold hover:bg-indigo-500 text-white"
                      >
                        {analizando ? t.analyzing : t.analyzeBtn}
                      </button>
                    </div>
                    {!showDualPanels && (
                      <p className="text-[10px] text-slate-500">{t.singleCameraHint}</p>
                    )}
                    {showDualPanels && samePhysicalCamera && (
                      <p className="text-[10px] text-amber-400">
                        Elija cámaras distintas en cada selector para ver dos vistas en vivo.
                      </p>
                    )}
                  </div>

                  {showDualPanels && (
                    <div className="rounded-xl overflow-hidden border border-white/10 bg-black p-3 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-teal-400">
                          {t.idCam}
                        </span>
                        {devices.length > 1 && (
                          <select
                            value={deviceIdCedula}
                            onChange={(e) => setDeviceIdCedula(e.target.value)}
                            className="text-[9px] bg-slate-900 border border-white/10 rounded px-1 py-0.5 text-white max-w-[110px]"
                          >
                            {devices.map((device, i) => (
                              <option key={device.deviceId} value={device.deviceId}>
                                {device.label || `Cam ${i + 1}`}
                              </option>
                            ))}
                          </select>
                        )}
                      </div>
                      <div className="relative aspect-video bg-slate-950 rounded-lg overflow-hidden border border-white/5">
                        {cameraReady && (
                          <Webcam
                            key={`cedula-${deviceIdCedula}`}
                            ref={webcamCedulaRef}
                            audio={false}
                            screenshotFormat="image/jpeg"
                            videoConstraints={videoConstraintsCedula}
                            className="w-full h-full object-cover"
                          />
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={capturarCedula}
                        className="w-full rounded-lg bg-teal-600 py-1.5 text-xs font-semibold hover:bg-teal-500 text-white"
                      >
                        {t.captureId}
                      </button>
                    </div>
                  )}
                </div>

                {/* Image Previews */}
                {(fotoRostro || fotoCedula) && (
                  <div className="grid grid-cols-2 gap-2">
                    {fotoRostro && (
                      <div className="space-y-1">
                        <p className="text-[10px] text-slate-500">👤 Rostro</p>
                        <img src={fotoRostro} className="w-full max-h-32 object-cover rounded-xl border border-white/10" />
                      </div>
                    )}
                    {fotoCedula && (
                      <div className="space-y-1">
                        <p className="text-[10px] text-slate-500">🪪 Documento</p>
                        <img src={fotoCedula} className="w-full max-h-32 object-cover rounded-xl border border-white/10" />
                      </div>
                    )}
                  </div>
                )}

                {visionResult && (
                  <div className={`rounded-xl border p-3 text-xs ${
                    visionResult.veredicto === "acceso"
                      ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
                      : "border-amber-500/30 bg-amber-500/10 text-amber-100"
                  }`}>
                    <p className="font-bold mb-1">{t.riskAnalysisTitle}</p>
                    <GatewayUsedBadge
                      gateway={visionResult.gateway_inteligencia}
                      fuentes={visionResult.fuentes}
                    />
                    <p className="mt-2">{visionResult.resumen}</p>
                    <p className="mt-1">
                      {visionResult.match_facial?.mismo_individuo !== false ? t.matchOk : t.matchFail}
                      {" · "}
                      {lang === "es" ? "Confianza" : "Confidence"}: {visionResult.match_facial?.confianza ?? 0}%
                    </p>
                    {visionResult.match_facial?.observaciones && (
                      <p className="text-slate-400 mt-1">{visionResult.match_facial.observaciones}</p>
                    )}
                    <VisionVerificationPanel
                      verificacion={visionResult.verificacion}
                      serpFlags={visionResult.serp_flags}
                    />
                  </div>
                )}

                {invitacionAviso && (
                  <p className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-3 py-2">
                    {invitacionAviso}
                  </p>
                )}

                {error && (
                  <p className="text-xs text-rose-400 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2">
                    {error}
                  </p>
                )}

                {buscandoCedula && (
                  <p className="text-xs text-sky-300 bg-sky-500/10 border border-sky-500/30 rounded-lg px-3 py-2">
                    {t.queryingRegistry}
                  </p>
                )}

                {visitaRegistradaOriginal ? (
                  /* Validation Card instead of normal submit */
                  <div className="border border-white/10 rounded-2xl p-5 bg-slate-900 shadow-xl space-y-4 text-white">
                    <div className="flex items-center justify-between border-b border-white/5 pb-2">
                      <h3 className="text-xs font-bold text-amber-400 flex items-center gap-1.5 uppercase tracking-wider">
                        <span>🛡️</span> Validación de Pase de Invitado
                      </h3>
                      <button
                        type="button"
                        onClick={() => setVisitaRegistradaOriginal(null)}
                        className="text-[10px] text-slate-500 hover:text-slate-300"
                      >
                        Limpiar validación
                      </button>
                    </div>

                    <div className="space-y-2 text-xs">
                      {/* Placa match */}
                      <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-white/5">
                        <div className="text-left">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Placa Registrada:</span>
                          <strong>{visitaRegistradaOriginal.placa || "Peatonal / Sin placa"}</strong>
                        </div>
                        <div className="text-right">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Placa Observada:</span>
                          <strong>{form.placa || "—"}</strong>
                        </div>
                        <div>
                          {(!visitaRegistradaOriginal.placa && !form.placa) || (visitaRegistradaOriginal.placa?.toUpperCase() === form.placa?.toUpperCase()) ? (
                            <span className="bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Coincide</span>
                          ) : (
                            <span className="bg-rose-500/10 text-rose-400 border border-rose-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Diferencia</span>
                          )}
                        </div>
                      </div>

                      {/* Color match */}
                      <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-white/5">
                        <div className="text-left">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Color Registrado:</span>
                          <strong>{visitaRegistradaOriginal.color_vehiculo || "S/R"}</strong>
                        </div>
                        <div className="text-right">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Color Observado:</span>
                          <strong>{form.color_vehiculo || "—"}</strong>
                        </div>
                        <div>
                          {(!visitaRegistradaOriginal.color_vehiculo && !form.color_vehiculo) || (visitaRegistradaOriginal.color_vehiculo?.toLowerCase() === form.color_vehiculo?.toLowerCase()) ? (
                            <span className="bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Coincide</span>
                          ) : (
                            <span className="bg-rose-500/10 text-rose-400 border border-rose-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Diferencia</span>
                          )}
                        </div>
                      </div>

                      {/* Personas match */}
                      <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-white/5">
                        <div className="text-left">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Ocupantes Registrados:</span>
                          <strong>{visitaRegistradaOriginal.cantidad_personas || 1}</strong>
                        </div>
                        <div className="text-right">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Ocupantes Observados:</span>
                          <strong>{1 + (acompanantesList?.length || 0)}</strong>
                        </div>
                        <div>
                          {visitaRegistradaOriginal.cantidad_personas === (1 + (acompanantesList?.length || 0)) ? (
                            <span className="bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Coincide</span>
                          ) : (
                            <span className="bg-rose-500/10 text-rose-400 border border-rose-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Diferencia</span>
                          )}
                        </div>
                      </div>
                    </div>

                    {/* Novedades box */}
                    <div>
                      <label className="block text-[10px] uppercase font-bold text-slate-400 mb-1">Registro de Novedades (Discrepancias)</label>
                      <textarea
                        value={novedadesText}
                        onChange={(e) => setNovedadesText(e.target.value)}
                        rows={2}
                        className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white"
                        placeholder="Describe novedades observadas aquí..."
                      />
                    </div>

                    {/* Verification buttons */}
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={handleAprobarVerificacion}
                        disabled={loading}
                        className="flex-1 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white py-3 text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-1.5"
                      >
                        Aprobar Ingreso ✓
                      </button>
                      <button
                        type="button"
                        onClick={handleSolicitarAutorizacion}
                        disabled={loading}
                        className="flex-1 rounded-xl bg-rose-600/20 hover:bg-rose-600 text-rose-300 hover:text-white border border-rose-500/30 py-3 text-xs font-bold transition-all flex items-center justify-center gap-1.5"
                      >
                        Solicitar Autorización ⚠️
                      </button>
                    </div>
                  </div>
                ) : (
                  <>
                    <button
                      type="button"
                      disabled={hackathonLoading}
                      onClick={() => void ejecutarAnalisisHackathon()}
                      className="w-full rounded-xl bg-indigo-600/90 py-3 font-bold hover:bg-indigo-500 disabled:opacity-50 text-white text-xs tracking-wider uppercase mb-2"
                    >
                      {hackathonLoading
                        ? "Analizando vía AIML…"
                        : "Demo hackathon (gasta créditos AIML)"}
                    </button>
                    <div className="rounded-xl border border-violet-500/30 bg-violet-500/5 p-3 space-y-2 mb-2">
                      <p className="text-[10px] font-bold text-violet-300 uppercase tracking-wider">
                        Prueba TriggerWare (workflows)
                      </p>
                      <p className="text-[9px] text-slate-500 leading-snug">
                        Local: guarda alertas en SQLite. Cloudflare (opcional): expone solo API :8001
                        para el custom connector — las cámaras Hikvision siguen en :8081 local.
                        «Probar» inserta + poll; «Sincronizar» solo poll con TriggerWare.
                      </p>
                      <div className="grid grid-cols-2 gap-2">
                        <select
                          value={twNivel}
                          onChange={(e) => setTwNivel(e.target.value)}
                          className="rounded-lg border border-white/10 bg-slate-950 px-2 py-1.5 text-[10px] text-white"
                        >
                          <option value="BAJO">Riesgo BAJO</option>
                          <option value="MEDIO">Riesgo MEDIO</option>
                          <option value="ALTO">Riesgo ALTO</option>
                        </select>
                        <select
                          value={twConector}
                          onChange={(e) => setTwConector(e.target.value)}
                          className="rounded-lg border border-white/10 bg-slate-950 px-2 py-1.5 text-[10px] text-white"
                        >
                          <option value="bizfile_search">bizfile_search</option>
                          <option value="sec_filings">sec_filings</option>
                          <option value="jira_issues">jira_issues</option>
                          <option value="github_issues">github_issues</option>
                          <option value="salesforce_opportunities">salesforce_opportunities</option>
                        </select>
                      </div>
                      <div className="grid grid-cols-2 gap-2">
                        <button
                          type="button"
                          disabled={twLoading || !form.empresa_proveedor.trim()}
                          onClick={() => void ejecutarPruebaTriggerWare()}
                          className="rounded-lg bg-violet-600 py-2 text-[10px] font-bold text-white hover:bg-violet-500 disabled:opacity-50"
                        >
                          {twLoading ? "Probando…" : "⚡ Probar"}
                        </button>
                        <button
                          type="button"
                          disabled={twSyncLoading}
                          onClick={() => void ejecutarSyncTriggerWare()}
                          className="rounded-lg bg-indigo-600 py-2 text-[10px] font-bold text-white hover:bg-indigo-500 disabled:opacity-50"
                        >
                          {twSyncLoading ? "Sync…" : "🔄 Sincronizar"}
                        </button>
                      </div>
                    </div>
                    <button
                      type="submit"
                      disabled={loading || !form.empresa_proveedor.trim()}
                      className="w-full rounded-xl bg-emerald-600 py-3.5 font-bold hover:bg-emerald-500 disabled:opacity-50 text-white shadow-lg text-xs tracking-wider uppercase cursor-pointer"
                    >
                      {loading ? t.submitting : t.submitBtn}
                    </button>
                  </>
                )}
              </form>

              {twResult && (
                <div className="rounded-xl border border-violet-500/40 bg-violet-500/10 p-4 text-xs space-y-2">
                  <p className="font-bold text-violet-300">
                    TriggerWare — {twResult.modo === "poll" ? "sincronización" : "prueba"}
                  </p>
                  {twResult.resumen_ejecutivo ? (
                    <>
                      <p className="text-violet-100">{twResult.resumen_ejecutivo.mensaje_corto}</p>
                      <ul className="space-y-1.5 text-slate-300">
                        {(twResult.resumen_ejecutivo.pasos || []).map(
                          (p: { paso: number; titulo: string; ok: boolean; detalle: string }) => (
                            <li key={p.paso} className="flex gap-2">
                              <span>{p.ok ? "✅" : "⚠️"}</span>
                              <span>
                                <strong>{p.titulo}:</strong> {p.detalle}
                              </span>
                            </li>
                          ),
                        )}
                      </ul>
                      <p className="text-slate-500 border-t border-white/10 pt-2">
                        Jira: {twResult.resumen_ejecutivo.donde_ver_jira}
                      </p>
                    </>
                  ) : (
                    <>
                      {twResult.mensaje && <p className="text-slate-300">{twResult.mensaje}</p>}
                      <p className={twResult.poll?.ok ? "text-emerald-400" : "text-amber-300"}>
                        Alerta local: {twResult.alerta_local?.ok ? "OK" : "—"} · Poll:{" "}
                        {twResult.poll?.ok
                          ? twResult.poll.hay_novedades
                            ? `${twResult.poll.added?.length} delta(s)`
                            : "sin novedades"
                          : "error"}
                      </p>
                    </>
                  )}
                </div>
              )}

              {hackathonResult?.risk_card && (
                <div className="rounded-xl border border-indigo-500/40 bg-indigo-500/10 p-4 text-xs space-y-2">
                  <p className="font-bold text-indigo-300 uppercase tracking-wider">
                    AI/ML API — {hackathonResult.powered_by}
                  </p>
                  {hackathonResult.plan_orquestacion?.plan && (
                    <p className="text-[10px] text-slate-400">
                      Orquestador ({hackathonResult.plan_orquestacion.orquestador}):{" "}
                      {(hackathonResult.plan_orquestacion.plan as any[])
                        .map((s) => `${s.fase}→${s.modelo}`)
                        .join(" · ")}
                    </p>
                  )}
                  <p>
                    Score: {hackathonResult.risk_card.score_riesgo} ·{" "}
                    {hackathonResult.risk_card.nivel} ·{" "}
                    {hackathonResult.risk_card.recomendacion}
                  </p>
                  <p className="text-slate-300">{hackathonResult.risk_card.justificacion}</p>
                  {hackathonResult.validacion_visual?.alerta && (
                    <p className="text-amber-300">Visión: {hackathonResult.validacion_visual.alerta}</p>
                  )}
                </div>
              )}

              {resultado && <RiskCardPanel resultado={resultado} lang={lang} />}
            </div>

            <div className="space-y-6">
              <IntelligenceModeToggle compact />
              <HikvisionPanel pollMs={5000} />
            </div>
          </div>
        ) : (
          /* Active Visitors Tab */
          <div className="bg-slate-900 border border-white/10 rounded-2xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/5 pb-3">
              <div>
                <h2 className="text-lg font-bold text-white">{t.activeVisitorsTitle}</h2>
                <p className="text-xs text-slate-400 mt-0.5">Control de salidas y anti-passback en tiempo real.</p>
              </div>

              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={t.searchPlaceholder}
                className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white min-w-[200px]"
              />
            </div>

            {cargandoActivos ? (
              <p className="text-xs text-slate-400 animate-pulse text-center py-8">{t.loadingVisitors}</p>
            ) : filteredActiveVisitors.length === 0 ? (
              <div className="text-center py-8 space-y-2">
                {activeVisitors.length > 0 && searchQuery.trim() ? (
                  <>
                    <p className="text-xs text-amber-300">
                      Hay {activeVisitors.length} visitante(s) dentro, pero el filtro de búsqueda no coincide.
                    </p>
                    <button
                      type="button"
                      onClick={() => setSearchQuery("")}
                      className="text-xs text-sky-400 underline"
                    >
                      Mostrar todos
                    </button>
                  </>
                ) : (
                  <p className="text-xs text-slate-500 italic">{t.noActiveVisitors}</p>
                )}
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left text-slate-300">
                  <thead className="text-[10px] uppercase bg-white/5 text-slate-400">
                    <tr>
                      <th scope="col" className="px-4 py-2.5">{t.colVisitor}</th>
                      <th scope="col" className="px-4 py-2.5">{t.colDocument}</th>
                      <th scope="col" className="px-4 py-2.5">{t.colCompany}</th>
                      <th scope="col" className="px-4 py-2.5">{t.colDestination}</th>
                      <th scope="col" className="px-4 py-2.5">{t.colEntry}</th>
                      <th scope="col" className="px-4 py-2.5">{t.colStatus}</th>
                      <th scope="col" className="px-4 py-2.5 text-right">{t.colAction}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {filteredActiveVisitors.map((v) => {
                      const dateStr = formatFechaGuayaquil(v.timestamp);
                      return (
                        <tr key={v.id} className="hover:bg-white/5 transition-colors">
                          <td className="px-4 py-3 font-semibold text-white">
                            {v.visitor_name || "S/N"}
                            {v.es_acompanante && (
                              <span className="ml-1 text-[9px] text-amber-400">({t.companionTag})</span>
                            )}
                          </td>
                          <td className="px-4 py-3 font-mono text-slate-400">{v.cedula || "—"}</td>
                          <td className="px-4 py-3">{v.empresa_proveedor}</td>
                          <td className="px-4 py-3 font-medium text-sky-400">{v.torre ? `${v.torre} - ${v.departamento}` : v.departamento || "—"}</td>
                          <td className="px-4 py-3 text-slate-400">{dateStr}</td>
                          <td className="px-4 py-3">
                            <span className="bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-2 py-0.5 rounded text-[9px] font-bold">
                              {t.activeStatus}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-right">
                            <button
                              onClick={() => handleMarcarSalida(v.id, v.visita_padre_id)}
                              className="bg-rose-600/15 border border-rose-500/30 hover:bg-rose-600 hover:text-white px-2.5 py-1 rounded text-[10px] font-bold transition-all text-rose-400"
                            >
                              {t.markExitBtn}
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      {showScanner && (
        <div className="fixed inset-0 bg-slate-950/90 backdrop-blur-md flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-white/10 rounded-2xl p-6 max-w-sm w-full space-y-4 shadow-2xl relative text-white">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider">Escanear Pase QR</h3>
              <button
                type="button"
                onClick={() => setShowScanner(false)}
                className="text-slate-400 hover:text-white text-xs font-bold bg-white/5 border border-white/10 rounded-lg px-2.5 py-1"
              >
                ✕ Cerrar
              </button>
            </div>
            {buscandoVisita ? (
              <div className="text-center py-10 animate-pulse text-xs text-sky-400">
                Buscando detalles de la visita...
              </div>
            ) : (
              <div id="qr-reader" className="bg-slate-950 rounded-xl overflow-hidden border border-white/5"></div>
            )}
            <label className="block text-center">
              <span className="inline-block cursor-pointer text-xs font-semibold text-sky-400 hover:text-sky-300 border border-sky-500/30 rounded-lg px-3 py-2">
                Subir foto del QR
              </span>
              <input
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) void handleQrImageUpload(f);
                  e.target.value = "";
                }}
              />
            </label>
            <p className="text-[10px] text-slate-500 text-center leading-relaxed">
              Use la cámara en buena luz o suba una captura nítida del correo. El código incluye el prefijo VIGILOS.
            </p>
          </div>
        </div>
      )}
      </main>
    </div>
  );
}

function Field({
  label,
  value,
  onChange,
  onBlur,
  placeholder,
  required,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  onBlur?: () => void;
  placeholder?: string;
  required?: boolean;
}) {
  return (
    <div>
      <label className="block text-xs text-slate-400 mb-1 font-semibold">{label}</label>
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onBlur={onBlur}
        placeholder={placeholder}
        required={required}
        className="w-full rounded-xl border border-white/10 bg-slate-900 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white"
      />
    </div>
  );
}

function RiskCardPanel({ resultado, lang }: { resultado: NuevaVisitaResponse; lang: "es" | "en" }) {
  const [jiraLoading, setJiraLoading] = useState(false);
  const [jiraMsg, setJiraMsg] = useState<string | null>(null);
  const card = resultado.risk_card;
  const sri = resultado.detalle?.sri;
  const vehiculo = resultado.detalle?.vehiculo;

  let acompList = [];
  if (resultado.acompanantes) {
    try {
      acompList = JSON.parse(resultado.acompanantes);
    } catch {
      acompList = [];
    }
  }

  return (
    <section className="rounded-2xl border border-white/10 bg-gradient-to-br from-slate-900 to-slate-800 p-5 space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-[10px] uppercase tracking-widest text-slate-400">Risk Card</p>
          <h2 className="text-xl font-bold">{resultado.empresa_proveedor}</h2>
        </div>
        <span className={`rounded-full border px-2.5 py-0.5 text-[10px] font-bold uppercase ${decisionBadgeClass(resultado.decision)}`}>
          {resultado.decision}
        </span>
      </div>

      <div className="flex items-end gap-2">
        <p className="text-4xl font-black text-white">{resultado.score}</p>
        <p className="text-xs text-slate-400 pb-1">/ 100 {lang === "es" ? "riesgo" : "risk"}</p>
        <span className="ml-auto rounded-lg bg-white/10 px-2 py-0.5 text-[10px] capitalize">
          {lang === "es" ? "nivel" : "level"} {card?.nivel ?? "—"}
        </span>
      </div>

      {/* SRI Data cleaned of accounting/taxes */}
      {sri && sri.visitor_name && (
        <div className="rounded-xl border border-white/5 bg-black/20 p-3.5 space-y-1 text-xs text-slate-300">
          <p className="font-semibold text-slate-200 border-b border-white/5 pb-1">{lang === "es" ? "Identidad Verificada" : "Verified Identity"}</p>
          <p className="text-slate-400 mt-1">{lang === "es" ? "Nombre" : "Name"}: <span className="text-white font-medium">{sri.visitor_name}</span></p>
          <p className="text-slate-400">{lang === "es" ? "Empresa Registrada" : "Registered Company"}: <span className="text-white font-medium">{sri.company}</span></p>
          <p className="text-slate-400">{lang === "es" ? "Contribuyente Fantasma" : "Ghost Company"}: <span className={sri.contribuyente_fantasma === "SI" ? "text-rose-400 font-bold" : "text-emerald-400 font-medium"}>{sri.contribuyente_fantasma || "NO"}</span></p>
        </div>
      )}

      {/* Companions */}
      {acompList.length > 0 && (
        <div className="rounded-xl border border-white/5 bg-black/20 p-3.5 space-y-1.5 text-xs text-slate-300">
          <p className="font-semibold text-slate-200 border-b border-white/5 pb-1">{lang === "es" ? "Acompañantes" : "Companions"}</p>
          <div className="space-y-1">
            {acompList.map((acomp: any, i: number) => (
              <p key={i} className="text-slate-200">
                👤 {acomp.nombre} <span className="text-slate-400 font-mono">({acomp.tipo_documento}: {acomp.cedula})</span>
              </p>
            ))}
          </div>
        </div>
      )}

      {/* Vehicle details */}
      {vehiculo && vehiculo.placa && (
        <div className="rounded-xl border border-white/5 bg-black/20 p-3.5 space-y-1 text-xs text-slate-300">
          <p className="font-semibold text-slate-200 border-b border-white/5 pb-1">{lang === "es" ? "Detalles de Vehículo" : "Vehicle Details"}</p>
          <p className="text-slate-400 mt-1">{lang === "es" ? "Vehículo" : "Vehicle"}: <span className="text-white font-medium">{vehiculo.marca} {vehiculo.modelo}</span></p>
          <p className="text-slate-400">Color: <span className="text-white font-medium">{vehiculo.color}</span></p>
          <p className="text-slate-400">{lang === "es" ? "Propietario" : "Owner"}: <span className="text-white font-medium">{vehiculo.propietario}</span></p>
          <p className="text-slate-400">{lang === "es" ? "Multas ANT" : "ANT Fines"}: <span className={vehiculo.multas_pendientes > 0 ? "text-rose-400 font-bold" : "text-emerald-400 font-medium"}>${vehiculo.multas_pendientes || "0.00"}</span></p>
        </div>
      )}

      <p className="text-xs leading-relaxed text-slate-200 bg-black/30 rounded-xl p-3 border border-white/5">
        {resultado.reporte_guardia}
      </p>

      <button
        type="button"
        disabled={jiraLoading || !resultado.reporte_guardia}
        onClick={() => {
          void (async () => {
            setJiraLoading(true);
            setJiraMsg(null);
            try {
              const r = await guardarReporteJira({
                visitante: sri?.visitor_name || "Visitante",
                empresa: resultado.empresa_proveedor,
                reporte: resultado.reporte_guardia || "",
                score: resultado.score,
                nivel: card?.nivel,
                decision: resultado.decision,
                visita_id: card?.visita_id,
              });
              const link = r.jira_directo?.issue_url;
              setJiraMsg(
                r.mensaje +
                  (link ? ` Abrir: ${link}` : ""),
              );
            } catch (e) {
              setJiraMsg(e instanceof Error ? e.message : "Error Jira");
            } finally {
              setJiraLoading(false);
            }
          })();
        }}
        className="w-full rounded-xl bg-violet-700/80 py-2.5 text-xs font-bold text-white hover:bg-violet-600 disabled:opacity-50"
      >
        {jiraLoading
          ? "Enviando a TriggerWare…"
          : "📋 Guardar reporte en Jira vía TriggerWare"}
      </button>
      {jiraMsg && (
        <p className="text-[10px] text-violet-200/90 leading-snug">{jiraMsg}</p>
      )}

      <IntelligenceBadge
        fuente={card?.reporte_fuente}
        gateway={
          resultado.gateway_inteligencia === "direct"
            ? "direct"
            : card?.reporte_fuente === "aiml_api"
              ? "api.aimlapi.com"
              : undefined
        }
      />

      <p className="text-[10px] text-slate-500">
        ID: {card?.visita_id} · {resultado.tipo_garita}
      </p>
    </section>
  );
}
