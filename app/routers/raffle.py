# backend/app/routers/raffle.py
import secrets
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload
from ..database import get_db
from ..models import Ganador, Participante, Premio

router = APIRouter(prefix="/api/raffle", tags=["Rifa de Regalos"])

class PremioCreate(BaseModel):
    nombre: str
    descripcion: str | None = None
    cantidad_total: int = 1
    orden_sorteo: int = 1

@router.get("/premios")
async def listar_premios(db: AsyncSession = Depends(get_db)):
    stmt = select(Premio).order_by(Premio.orden_sorteo, Premio.id)
    premios = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": pr.id,
            "nombre": pr.nombre,
            "descripcion": pr.descripcion,
            "cantidad_total": pr.cantidad_total,
            "cantidad_restante": pr.cantidad_restante,
            "orden_sorteo": pr.orden_sorteo,
        }
        for pr in premios
    ]

@router.post("/premios")
async def crear_premio(payload: PremioCreate, db: AsyncSession = Depends(get_db)):
    premio = Premio(
        nombre=payload.nombre,
        descripcion=payload.descripcion,
        cantidad_total=payload.cantidad_total,
        cantidad_restante=payload.cantidad_total,
        orden_sorteo=payload.orden_sorteo,
    )
    db.add(premio)
    await db.commit()
    await db.refresh(premio)
    return {"id": premio.id, "nombre": premio.nombre, "cantidad_restante": premio.cantidad_restante}

@router.post("/sortear/{premio_id}")
async def sortear_ganador(premio_id: int, db: AsyncSession = Depends(get_db)):
    premio = await db.get(Premio, premio_id)
    if not premio:
        raise HTTPException(status_code=404, detail="Premio no encontrado")
    if premio.cantidad_restante <= 0:
        raise HTTPException(status_code=400, detail="Este premio ya no tiene unidades disponibles")

    # Solo asistentes confirmados que aún no han ganado en esta rifa (una sola vez)
    ya_ganaron_subq = select(Ganador.participante_id)
    elegibles_stmt = select(Participante).where(
        Participante.checked_in.is_(True),
        Participante.is_winner.is_(False),
        Participante.id.not_in(ya_ganaron_subq),
    )
    elegibles = (await db.execute(elegibles_stmt)).scalars().all()
    if not elegibles:
        raise HTTPException(status_code=400, detail="No hay más asistentes elegibles disponibles")

    ganador_obj = secrets.choice(elegibles)
    ganador_obj.is_winner = True
    premio.cantidad_restante -= 1

    registro_ganador = Ganador(participante_id=ganador_obj.id, premio_id=premio.id)
    db.add(registro_ganador)
    await db.commit()

    return {
        "premio": premio.nombre,
        "cantidad_restante": premio.cantidad_restante,
        "ganador": {
            "id": ganador_obj.id,
            "numero_padron": ganador_obj.numero_padron,
            "nombre_completo": ganador_obj.nombre_completo,
            "departamento": ganador_obj.departamento,
            "categoria": ganador_obj.categoria,
        },
    }

@router.get("/ganadores")
async def listar_ganadores(db: AsyncSession = Depends(get_db)):
    stmt = (
        select(Ganador)
        .options(joinedload(Ganador.participante), joinedload(Ganador.premio))
        .order_by(Ganador.id.desc())
    )
    registros = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": g.id,
            "premio": g.premio.nombre,
            "ganador": g.participante.nombre_completo,
            "departamento": g.participante.departamento,
            "sorteado_en": g.sorteado_en,
        }
        for g in registros
    ]


@router.post("/reiniciar")
async def reiniciar_rifa(db: AsyncSession = Depends(get_db)):
    """Reinicia check-in y ganador en participantes y limpia premios y ganadores."""
    await db.execute(delete(Ganador))
    await db.execute(delete(Premio))
    await db.execute(
        update(Participante).values(
            checked_in=False,
            checked_in_at=None,
            is_winner=False,
        )
    )
    await db.commit()

    total = (await db.execute(select(func.count(Participante.id)))).scalar_one()
    return {
        "mensaje": "Rifa reiniciada: check-in y ganador en No, premios y ganadores limpiados.",
        "participantes_reiniciados": total,
    }