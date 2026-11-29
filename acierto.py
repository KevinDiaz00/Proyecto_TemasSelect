from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent

COLUMNAS = [
    "matricula",
    "necesidad_id",
    "etapa",
    "iteracion",
    "prompt",
    "respuesta_esperada",
    "respuesta_obtenida",
    "acierto",
    "cambio_aplicado",
]

NECESIDADES = [1, 2, 3, 4, 5]
ETAPAS = ["inicial", "few-shot", "rag", "harness"]
NOMBRES_ETAPAS = {
    "inicial": "Inicial",
    "few-shot": "Few-shot",
    "rag": "RAG",
    "harness": "Harness",
}


def cargar_necesidad(num_necesidad: int) -> pd.DataFrame | None:
    ruta = BASE_DIR / f"necesidad_{num_necesidad}.csv"
    if not ruta.exists():
        print(f"[AVISO] No se encontró {ruta.name}")
        return None

    # Lee el CSV sin encabezado; si ya tuviera encabezado con 'etapa', reintenta con header=0
    df = pd.read_csv(ruta, names=COLUMNAS, header=None)
    if len(df) > 0 and str(df.iloc[0]["etapa"]).strip().lower() == "etapa":
        df = pd.read_csv(ruta, header=0)

    df["etapa"] = df["etapa"].astype(str).str.strip().str.lower()
    df["acierto_num"] = pd.to_numeric(df["acierto"], errors="coerce").fillna(0)
    return df


def calcular_tabla() -> pd.DataFrame:
    filas = []

    for n in NECESIDADES:
        df = cargar_necesidad(n)
        fila = {"Necesidad": f"N{n}"}

        for etapa in ETAPAS:
            col_nombre = NOMBRES_ETAPAS[etapa]
            if df is None:
                fila[col_nombre] = "—"
                continue

            sub = df[df["etapa"] == etapa]
            if len(sub) == 0:
                fila[col_nombre] = "—"
            else:
                aciertos = sub["acierto_num"].sum()
                porcentaje = (aciertos / 10) * 100
                fila[col_nombre] = f"{porcentaje:.0f} %"

        filas.append(fila)

    return pd.DataFrame(filas)


if __name__ == "__main__":
    tabla = calcular_tabla()
    print("\n=== Resumen de resultados (10 iteraciones por celda) ===\n")
    print(tabla.to_string(index=False))

    salida_csv = BASE_DIR / "resumen_porcentajes.csv"
    tabla.to_csv(salida_csv, index=False, encoding="utf-8")
    print(f"\nGuardado en: {salida_csv}")