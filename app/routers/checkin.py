# backend/app/routers/checkin.py
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..models import Participante

router = APIRouter(prefix="/api/checkin", tags=["Check-in QR"])

class CheckinRequest(BaseModel):
    participante_id: int | None = None
    nombre_completo: str | None = None
    departamento: str | None = None
    telefono: str | None = None

@router.get("/buscar")
async def buscar_participante(q: str = Query(..., min_length=2), db: AsyncSession = Depends(get_db)):
    stmt = (
        select(Participante)
        .where(Participante.nombre_completo.ilike(f"%{q.strip()}%"))
        .order_by(Participante.nombre_completo)
        .limit(15)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": p.id,
            "numero_padron": p.numero_padron,
            "nombre_completo": p.nombre_completo,
            "departamento": p.departamento,
            "categoria": p.categoria,
            "checked_in": p.checked_in,
        }
        for p in rows
    ]

@router.post("/confirmar")
async def confirmar_asistencia(payload: CheckinRequest, db: AsyncSession = Depends(get_db)):
    ahora = datetime.now(timezone.utc)

    if payload.participante_id:
        participante = await db.get(Participante, payload.participante_id)
        if not participante:
            raise HTTPException(status_code=404, detail="Participante no encontrado")
        participante.checked_in = True
        participante.checked_in_at = participante.checked_in_at or ahora
        if payload.telefono:
            participante.telefono = payload.telefono
    else:
        if not payload.nombre_completo or not payload.departamento:
            raise HTTPException(status_code=400, detail="Indique nombre y departamento")
        nombre_norm = payload.nombre_completo.strip()
        existente_stmt = select(Participante).where(
            func.lower(Participante.nombre_completo) == nombre_norm.lower()
        )
        participante = (await db.execute(existente_stmt)).scalar_one_or_none()
        if participante:
            participante.checked_in = True
            participante.checked_in_at = participante.checked_in_at or ahora
            if payload.telefono:
                participante.telefono = payload.telefono
        else:
            participante = Participante(
                nombre_completo=nombre_norm.upper(),
                departamento=payload.departamento.strip().upper(),
                condicion_habilitacion="Invitado / Registro QR",
                telefono=payload.telefono,
                checked_in=True,
                checked_in_at=ahora,
            )
            db.add(participante)

    await db.commit()
    await db.refresh(participante)
    return {
        "mensaje": "¡Asistencia confirmada! Ya estás participando en la rifa.",
        "participante": {
            "id": participante.id,
            "nombre_completo": participante.nombre_completo,
            "departamento": participante.departamento,
            "checked_in_at": participante.checked_in_at,
        },
    }

@router.get("/estadisticas")
async def estadisticas_asistencia(db: AsyncSession = Depends(get_db)):
    total = (await db.execute(select(func.count(Participante.id)))).scalar_one()
    presentes = (
        await db.execute(select(func.count(Participante.id)).where(Participante.checked_in.is_(True)))
    ).scalar_one()
    return {"total_padron": total, "presentes": presentes, "faltan": total - presentes}