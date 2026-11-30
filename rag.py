import json
from pathlib import Path
import numpy as np
import ollama

BASE_DIR = Path(__file__).resolve().parent
RUTA_CONOCIMIENTO = BASE_DIR / "conocimiento_rag.json"
RUTA_CACHE = BASE_DIR / "rag_embeddings_cache.json"
MODELO_EMBED = "nomic-embed-text"


def _obtener_embedding(texto: str) -> list[float]:
    resp = ollama.embeddings(model=MODELO_EMBED, prompt=texto)
    return resp["embedding"]


def cargar_indice_rag() -> list[dict]:
    with open(RUTA_CONOCIMIENTO, "r", encoding="utf-8") as f:
        items = json.load(f)

    textos_actuales = [item["texto"] for item in items]

    if RUTA_CACHE.exists():
        with open(RUTA_CACHE, "r", encoding="utf-8") as f:
            cache = json.load(f)
        if cache.get("modelo") == MODELO_EMBED and cache.get("textos") == textos_actuales:
            for item, vec in zip(items, cache["embeddings"]):
                item["embedding"] = np.array(vec, dtype=np.float32)
            return items

    embeddings = []
    for item in items:
        vec = _obtener_embedding(item["texto"])
        item["embedding"] = np.array(vec, dtype=np.float32)
        embeddings.append(vec)

    with open(RUTA_CACHE, "w", encoding="utf-8") as f:
        json.dump(
            {
                "modelo": MODELO_EMBED,
                "textos": textos_actuales,
                "embeddings": embeddings,
            },
            f,
            ensure_ascii=False,
        )

    return items


def recuperar_contexto_rag(pregunta: str, top_k: int = 3) -> str:
    indice = cargar_indice_rag()
    q_vec = np.array(_obtener_embedding(pregunta), dtype=np.float32)
    q_norm = np.linalg.norm(q_vec)

    if q_norm == 0:
        return ""

    puntuaciones = []
    for item in indice:
        d_vec = item["embedding"]
        d_norm = np.linalg.norm(d_vec)
        similitud = float(np.dot(q_vec, d_vec) / (q_norm * d_norm)) if d_norm > 0 else 0.0
        puntuaciones.append((similitud, item))

    puntuaciones.sort(key=lambda x: x[0], reverse=True)
    top_items = [item["texto"] for _, item in puntuaciones[:top_k]]

    return "\n".join(f"- {texto}" for texto in top_items)