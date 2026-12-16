import argparse
import asyncio
from pathlib import Path
import pandas as pd
from sqlalchemy import select
from .database import AsyncSessionLocal, Base, engine
from .models import Participante

EXCEL_FILENAME = "Registro_Asistencia_DRCN_2026_20261216_1255.xlsx"


def resolve_excel_path(explicit_path: str | None = None) -> Path:
    if explicit_path:
        p = Path(explicit_path).expanduser().resolve()
        if p.exists():
            return p
        raise FileNotFoundError(f"No se encontró el archivo indicado: {p}")

    base_dir = Path(__file__).resolve().parent.parent
    candidates = [
        Path.cwd() / EXCEL_FILENAME,
        base_dir / EXCEL_FILENAME,
        base_dir.parent / EXCEL_FILENAME,
        Path.home() / "Desktop" / EXCEL_FILENAME,
        Path.home() / "Downloads" / EXCEL_FILENAME,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate

    searched = "\n  - ".join(str(c) for c in candidates)
    raise FileNotFoundError(
        f"No se encontró '{EXCEL_FILENAME}' en ninguna de estas rutas:\n  - {searched}\n"
        f"Copia el archivo a {base_dir} o ejecuta:\n"
        f'  python -m app.seed_excel --file "C:\\ruta\\completa\\{EXCEL_FILENAME}"'
    )


async def importar_padron(excel_path: Path):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    df = pd.read_excel(excel_path, sheet_name="Registro_Asistencia", header=3)
    df = df.dropna(subset=["Nombres del/la Empleado/a"])

    async with AsyncSessionLocal() as db:
        for _, row in df.iterrows():
            num = int(row["No."]) if pd.notna(row["No."]) else None
            nombre = str(row["Nombres del/la Empleado/a"]).strip()
            depto = str(row["Departamento"]).strip() if pd.notna(row["Departamento"]) else "SIN DEPARTAMENTO"
            categoria = str(row["Categoría"]).strip() if pd.notna(row["Categoría"]) else None
            condicion = (
                str(row["Condición de Habilitación"]).strip()
                if pd.notna(row["Condición de Habilitación"])
                else "Aporte Registrado"
            )

            stmt = select(Participante).where(Participante.numero_padron == num)
            existente = (await db.execute(stmt)).scalar_one_or_none()

            if not existente:
                db.add(
                    Participante(
                        numero_padron=num,
                        nombre_completo=nombre,
                        departamento=depto,
                        categoria=categoria,
                        condicion_habilitacion=condicion,
                    )
                )

        await db.commit()
    print("Importación completada.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Importa el padrón desde Excel.")
    parser.add_argument("--file", default=None, help="Ruta al archivo Excel (.xlsx)")
    args = parser.parse_args()
    path = resolve_excel_path(args.file)
    print(f"Usando archivo: {path}")
    asyncio.run(importar_padron(path))