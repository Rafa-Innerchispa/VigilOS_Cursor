import asyncio
import os
import uuid
import hashlib
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from database import after_mutation_sync, get_db
import models
from services import bright_data
from services.registro_civil import validar_cedula_ecuatoriana

logger = logging.getLogger(__name__)
router = APIRouter(tags=["identity"])

# Almacenamiento temporal de tokens de recuperación en memoria
RECOVERY_TOKENS = {}

def obtener_hash_password(password: str) -> str:
    salt = "vigilos_secret_salt_2026"
    return hashlib.sha256((password + salt).encode()).hexdigest()

def enviar_correo_recuperacion(to_email: str, token: str, base_url: str) -> None:
    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_port = int(os.getenv("SMTP_PORT", "465"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "")
    smtp_from = os.getenv("SMTP_FROM", "")
    
    if not all([smtp_host, smtp_user, smtp_pass]):
        raise ValueError("Servidor SMTP no configurado en variables de entorno")
        
    reset_link = f"{base_url.rstrip('/')}/reset-password?token={token}"
    
    msg = MIMEMultipart()
    msg["From"] = smtp_from
    msg["To"] = to_email
    msg["Subject"] = "Recuperación de contraseña - VigilOS"
    
    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif; background-color: #0f172a; color: #ffffff; padding: 20px;">
        <div style="max-width: 500px; margin: 0 auto; border: 1px solid #334155; border-radius: 12px; padding: 20px; background-color: #1e293b;">
          <h2 style="color: #38bdf8; text-align: center;">VigilOS Intelligence</h2>
          <p style="font-size: 16px;">Hola,</p>
          <p>Hemos recibido una solicitud para restablecer la contraseña de tu cuenta de acceso a garitas/lobby.</p>
          <p style="text-align: center; margin: 25px 0;">
            <a href="{reset_link}" style="background-color: #0ea5e9; color: #ffffff; padding: 12px 24px; text-decoration: none; border-radius: 8px; font-weight: bold; font-size: 15px; display: inline-block;">Restablecer Contraseña</a>
          </p>
          <p style="font-size: 13px; color: #94a3b8;">Si no solicitaste este cambio, puedes ignorar este correo de forma segura.</p>
          <hr style="border: 0; border-top: 1px solid #334155; margin: 20px 0;" />
          <p style="font-size: 11px; color: #64748b; text-align: center;">Torres Bellini · Control de Accesos VigilOS</p>
        </div>
      </body>
    </html>
    """
    msg.attach(MIMEText(html, "html"))
    
    try:
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10) as server:
                server.login(smtp_user, smtp_pass)
                server.sendmail(smtp_from, to_email, msg.as_string())
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.sendmail(smtp_from, to_email, msg.as_string())
        logger.info(f"Correo de recuperación enviado con éxito a: {to_email}")
    except Exception as exc:
        logger.exception(f"Error al enviar correo SMTP a {to_email}")
        raise exc

# Schemas de Autenticación
class RegisterPayload(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=6, max_length=100)
    nombre_completo: str = Field(..., min_length=2, max_length=255)
    torre: str | None = None
    departamento: str | None = None

class LoginPayload(BaseModel):
    email: str
    password: str

class RecoverPayload(BaseModel):
    email: str

class ResetPayload(BaseModel):
    token: str
    password: str

class ApprovePayload(BaseModel):
    user_id: str
    aprobado: bool
    rol: str
    torre: str | None = None
    departamento: str | None = None

class UserResponse(BaseModel):
    id: str
    email: str
    nombre_completo: str
    rol: str
    aprobado: bool
    torre: str | None = None
    departamento: str | None = None


def _user_dict(user: models.Usuario) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "nombre_completo": user.nombre_completo,
        "rol": user.rol,
        "aprobado": user.aprobado,
        "torre": getattr(user, "torre", None),
        "departamento": getattr(user, "departamento", None),
    }

# Endpoints de Autenticación
@router.post("/identity/register")
async def registrar_usuario(body: RegisterPayload, db: Session = Depends(get_db)):
    # Limpiar email
    email_clean = body.email.strip().lower()
    
    # Verificar si el usuario ya existe
    existe = db.query(models.Usuario).filter(models.Usuario.email == email_clean).first()
    if existe:
        raise HTTPException(status_code=400, detail="El correo electrónico ya está registrado")
        
    # Verificar si es el primer usuario de la base de datos
    cantidad_usuarios = db.query(models.Usuario).count()
    
    user_id = str(uuid.uuid4())
    pass_hash = obtener_hash_password(body.password)
    
    if cantidad_usuarios == 0:
        # El primero es automáticamente administrador aprobado
        nuevo_user = models.Usuario(
            id=user_id,
            email=email_clean,
            password_hash=pass_hash,
            nombre_completo=body.nombre_completo,
            rol="admin",
            aprobado=True,
            torre=body.torre,
            departamento=body.departamento,
        )
    else:
        nuevo_user = models.Usuario(
            id=user_id,
            email=email_clean,
            password_hash=pass_hash,
            nombre_completo=body.nombre_completo,
            rol="pendiente",
            aprobado=False,
            torre=body.torre,
            departamento=body.departamento,
        )
        
    try:
        db.add(nuevo_user)
        db.commit()
        after_mutation_sync()
        db.refresh(nuevo_user)
        return {
            "status": "ok",
            "message": "Usuario registrado exitosamente",
            "user": _user_dict(nuevo_user),
        }
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error al registrar usuario: {str(exc)}")

@router.post("/identity/login")
async def iniciar_sesion(body: LoginPayload, db: Session = Depends(get_db)):
    email_clean = body.email.strip().lower()
    user = db.query(models.Usuario).filter(models.Usuario.email == email_clean).first()
    
    if not user:
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
        
    if user.password_hash != obtener_hash_password(body.password):
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
        
    if not user.aprobado:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Tu cuenta aún no ha sido aprobada por el Administrador de VigilOS."
        )
        
    return {
        "status": "ok",
"user": _user_dict(user),
    }

@router.post("/identity/recover")
async def recuperar_contrasena(body: RecoverPayload, request: Request, db: Session = Depends(get_db)):
    email_clean = body.email.strip().lower()
    user = db.query(models.Usuario).filter(models.Usuario.email == email_clean).first()
    
    # Por seguridad, no decimos si el email existe o no, pero si no existe, simplemente respondemos ok
    if not user:
        return {"status": "ok", "message": "Si el correo está registrado, se enviará un enlace de recuperación."}
        
    # Generar token de recuperación
    token = str(uuid.uuid4())
    RECOVERY_TOKENS[token] = email_clean
    
    # Obtener el origen de forma dinámica
    origin = request.headers.get("origin") or request.headers.get("referer")
    if origin:
        parts = origin.split('/')
        base_url = '/'.join(parts[:3])
    else:
        base_url = os.getenv("FRONTEND_URL") or "http://localhost:5175"
        
    try:
        enviar_correo_recuperacion(email_clean, token, base_url)
        return {"status": "ok", "message": "Enlace de recuperación enviado por correo."}
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Error al enviar el correo SMTP de recuperación: {str(exc)}"
        )

@router.post("/identity/reset")
async def restablecer_contrasena(body: ResetPayload, db: Session = Depends(get_db)):
    email = RECOVERY_TOKENS.get(body.token)
    if not email:
        raise HTTPException(status_code=400, detail="Token de recuperación inválido o expirado")
        
    user = db.query(models.Usuario).filter(models.Usuario.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
    try:
        user.password_hash = obtener_hash_password(body.password)
        db.commit()
        after_mutation_sync()
        # Consumir el token
        RECOVERY_TOKENS.pop(body.token, None)
        return {"status": "ok", "message": "Contraseña restablecida exitosamente."}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error al cambiar contraseña: {str(exc)}")

@router.get("/identity/users", response_model=List[UserResponse])
async def obtener_lista_usuarios(db: Session = Depends(get_db)):
    # Endpoint administrativo para aprobaciones
    users = db.query(models.Usuario).order_by(models.Usuario.timestamp.desc()).all()
    return users

@router.post("/identity/approve")
async def aprobar_usuario(body: ApprovePayload, db: Session = Depends(get_db)):
    user = db.query(models.Usuario).filter(models.Usuario.id == body.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
    try:
        user.aprobado = body.aprobado
        user.rol = body.rol
        if body.torre is not None:
            user.torre = body.torre
        if body.departamento is not None:
            user.departamento = body.departamento
        db.commit()
        after_mutation_sync()
        return {"status": "ok", "message": f"Usuario {user.nombre_completo} actualizado (Rol: {user.rol}, Aprobado: {user.aprobado})"}
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error al actualizar usuario: {str(exc)}")


# Endpoint original de verificación de cédula para compatibilidad
class CedulaRequest(BaseModel):
    cedula: str = Field(..., min_length=10, max_length=10, pattern=r"^\d{10}$")

    @model_validator(mode="after")
    def check_cedula_valida(self) -> "CedulaRequest":
        if not validar_cedula_ecuatoriana(self.cedula):
            raise ValueError("Número de cédula inválido (dígito verificador incorrecto)")
        return self

@router.post("/cedula")
async def verificar_cedula(body: CedulaRequest):
    sri, judicatura, ant = await asyncio.gather(
        bright_data.consultar_sri(body.cedula),
        bright_data.consultar_judicatura(body.cedula),
        bright_data.consultar_ant(body.cedula),
        return_exceptions=True,
    )

    def _safe(item: object) -> dict:
        if isinstance(item, Exception):
            return {"error": str(item)}
        return item if isinstance(item, dict) else {"raw": item}

    sri_d = _safe(sri)
    jud_d = _safe(judicatura)
    ant_d = _safe(ant)

    antecedentes = bool(jud_d.get("tiene_antecedentes")) or bool(
        ant_d.get("infracciones_pendientes", 0)
    )

    return {
        "cedula_mascarada": f"******{body.cedula[-4:]}",
        "nombre": sri_d.get("razon_social"),
        "antecedentes": antecedentes,
        "score_parcial": 35 if antecedentes else 15,
        "detalle": {"sri": sri_d, "judicatura": jud_d, "ant": ant_d},
    }
