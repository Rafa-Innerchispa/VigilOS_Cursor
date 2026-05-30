import datetime
from sqlalchemy import Column, String, Integer, DateTime, Text, Boolean, ForeignKey
from database import Base

class Visita(Base):
    __tablename__ = "visitas"

    id = Column(String(36), primary_key=True, index=True)
    cedula = Column(String(15), index=True, nullable=True)
    visitor_name = Column(String(255), nullable=True)
    empresa_proveedor = Column(String(255), nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    score_riesgo = Column(Integer, default=25)
    nivel_riesgo = Column(String(50), default="bajo")
    decision = Column(String(50), default="acceso")
    reporte_guardia = Column(Text, nullable=True)
    placa = Column(String(50), nullable=True)
    torre = Column(String(50), nullable=True)
    departamento = Column(String(50), nullable=True)
    motivo_visita = Column(String(255), nullable=True)
    foto_cedula = Column(Text, nullable=True)
    foto_rostro = Column(Text, nullable=True)
    detalle_motores = Column(Text, nullable=True)
    
    # Nuevos campos del Control de Acceso extendido
    color_vehiculo = Column(String(100), nullable=True)
    marca_vehiculo = Column(String(100), nullable=True)
    cantidad_personas = Column(Integer, nullable=True, default=1)
    acompanantes = Column(Text, nullable=True) # JSON serializado de acompañantes
    tipo_visitante = Column(String(100), nullable=True)
    tipo_garita = Column(String(100), nullable=True)
    usuario_guardia = Column(String(100), nullable=True)
    tipo_documento = Column(String(50), default="Cedula") # Cedula, Pasaporte, Licencia
    nacionalidad = Column(String(50), default="Nacional") # Nacional, Extranjero
    pais_origen = Column(String(100), default="Ecuador")
    estado = Column(String(50), default="dentro") # dentro, salido, esperado
    fecha_salida = Column(DateTime, nullable=True)
    correo_visitante = Column(String(255), nullable=True, index=True)


class Persona(Base):
    """Identidad única por cédula; historial de roles/visitas en historial_eventos (JSON)."""
    __tablename__ = "personas"

    id = Column(String(36), primary_key=True, index=True)
    cedula = Column(String(15), unique=True, index=True, nullable=False)
    nombre_completo = Column(String(255), nullable=True)
    correo = Column(String(255), nullable=True)
    ultimo_estado = Column(String(50), nullable=True)
    historial_eventos = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow)


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(String(36), primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    nombre_completo = Column(String(255), nullable=False)
    rol = Column(String(50), default="pendiente") # admin, guardia_lobby_principal, ...
    aprobado = Column(Boolean, default=False)
    torre = Column(String(50), nullable=True)
    departamento = Column(String(50), nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)


class SecurityAlert(Base):
    """
    Filas que TriggerWare monitorea vía trigger SQL (polling de deltas).
    VigilOS inserta aquí; no hace POST de ingesta a TriggerWare.
    """

    __tablename__ = "security_alerts"

    id = Column(String(36), primary_key=True, index=True)
    visita_id = Column(String(36), ForeignKey("visitas.id"), nullable=True, index=True)
    visitante = Column(String(255), nullable=False)
    empresa = Column(String(255), nullable=False)
    cedula = Column(String(15), nullable=True)
    placa = Column(String(50), nullable=True)
    score_riesgo = Column(Integer, default=0)
    nivel_riesgo = Column(String(50), default="MEDIO", index=True)
    justificacion = Column(Text, nullable=True)
    procesado_poll = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)


class Acompanante(Base):
    __tablename__ = "acompanantes"

    id = Column(String(36), primary_key=True, index=True)
    visita_id = Column(String(36), ForeignKey("visitas.id"), nullable=False)
    tipo_documento = Column(String(50), default="Cedula")
    cedula = Column(String(50), index=True, nullable=True)
    nombre = Column(String(255), nullable=True)
    empresa_proveedor = Column(String(255), nullable=True)
    nacionalidad = Column(String(50), default="Nacional")
    pais_origen = Column(String(100), default="Ecuador")
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
