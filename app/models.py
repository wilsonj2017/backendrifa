from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

class Participante(Base):
    __tablename__ = "participantes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    numero_padron: Mapped[int | None] = mapped_column(Integer, unique=True, nullable=True)
    nombre_completo: Mapped[str] = mapped_column(String(180), index=True)
    departamento: Mapped[str] = mapped_column(String(120), index=True)
    categoria: Mapped[str | None] = mapped_column(String(20), nullable=True)  # C1, C2, C3 o None
    condicion_habilitacion: Mapped[str] = mapped_column(String(80), default="Aporte Registrado")
    telefono: Mapped[str | None] = mapped_column(String(30), nullable=True)

    checked_in: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_winner: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    ganados: Mapped[list["Ganador"]] = relationship(back_populates="participante")

class Premio(Base):
    __tablename__ = "premios"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(150))
    descripcion: Mapped[str | None] = mapped_column(String(300), nullable=True)
    cantidad_total: Mapped[int] = mapped_column(Integer, default=1)
    cantidad_restante: Mapped[int] = mapped_column(Integer, default=1)
    orden_sorteo: Mapped[int] = mapped_column(Integer, default=1)

    ganadores: Mapped[list["Ganador"]] = relationship(back_populates="premio")

class Ganador(Base):
    __tablename__ = "ganadores"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    participante_id: Mapped[int] = mapped_column(ForeignKey("participantes.id"), unique=True)
    premio_id: Mapped[int] = mapped_column(ForeignKey("premios.id"))
    sorteado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    participante: Mapped["Participante"] = relationship(back_populates="ganados")
    premio: Mapped["Premio"] = relationship(back_populates="ganadores")