from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Participantes / Check-in
# ---------------------------------------------------------------------------
class ParticipanteBase(BaseModel):
    codigo_empleado: str | None = Field(default=None, max_length=64)
    nombre_completo: str = Field(..., min_length=2, max_length=200)
    departamento: str | None = Field(default=None, max_length=150)
    cargo: str | None = Field(default=None, max_length=150)
    correo: str | None = Field(default=None, max_length=200)
    telefono: str | None = Field(default=None, max_length=50)


class ParticipanteCreate(ParticipanteBase):
    pass


class ParticipanteOut(ParticipanteBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    qr_token: str
    asistio: bool
    fecha_checkin: datetime | None = None
    creado_en: datetime


class CheckinRequest(BaseModel):
    """Petición de check-in desde el móvil al escanear el QR del evento."""

    codigo_empleado: str | None = Field(default=None, max_length=64)
    nombre_completo: str | None = Field(default=None, max_length=200)
    departamento: str | None = Field(default=None, max_length=150)
    qr_token: str | None = Field(default=None, max_length=64)


class CheckinResponse(BaseModel):
    mensaje: str
    ya_registrado: bool
    participante: ParticipanteOut


class AsistenciaStatsOut(BaseModel):
    total_registrados: int
    total_asistentes: int
    pendientes: int


# ---------------------------------------------------------------------------
# Premios
# ---------------------------------------------------------------------------
class PremioBase(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=200)
    descripcion: str | None = None
    imagen_url: str | None = Field(default=None, max_length=500)
    cantidad_disponible: int = Field(default=1, ge=0)
    orden: int = Field(default=0)
    activo: bool = True


class PremioCreate(PremioBase):
    pass


class PremioUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=200)
    descripcion: str | None = None
    imagen_url: str | None = Field(default=None, max_length=500)
    cantidad_disponible: int | None = Field(default=None, ge=0)
    orden: int | None = None
    activo: bool | None = None


class PremioOut(PremioBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    creado_en: datetime


# ---------------------------------------------------------------------------
# Sorteo / Ganadores
# ---------------------------------------------------------------------------
class SorteoRequest(BaseModel):
    premio_id: int
    excluir_ganadores_previos: bool = True


class GanadorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    participante_id: int
    premio_id: int
    fecha_sorteo: datetime
    entregado: bool
    participante: ParticipanteOut
    premio: PremioOut


class SorteoResponse(BaseModel):
    mensaje: str
    ganador: GanadorOut
    elegibles_restantes: int
