"""Piezas compartidas por indexar.py y preguntar.py."""

import os
import re
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

TAMANO_FRAGMENTO = 1000   # caracteres por fragmento (aprox.)
SOLAPAMIENTO = 150        # caracteres que se repiten entre fragmentos seguidos


@dataclass
class Fragmento:
    documento: str
    pagina: int
    orden: int
    contenido: str


def variable(nombre: str) -> str:
    valor = os.getenv(nombre, "").strip()
    if not valor:
        raise SystemExit(f"Falta la variable {nombre} en rag_prototipo/.env (ver .env.example)")
    return valor


def limpiar(texto: str) -> str:
    """Quita viñetas raras de Word/Canva y espacios repetidos, conservando párrafos."""

    texto = re.sub(r"[-]", " ", texto)          # caracteres de uso privado (viñetas)
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r" *\n *", "\n", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


def partir(texto: str, tamano: int = TAMANO_FRAGMENTO, solapamiento: int = SOLAPAMIENTO) -> list[str]:
    """Parte el texto en fragmentos de ~`tamano` caracteres, cortando entre palabras.

    Cada fragmento empieza repitiendo el final del anterior (`solapamiento`),
    para que una idea partida en dos no se pierda.
    """

    texto = re.sub(r"\s+", " ", texto).strip()
    if not texto:
        return []

    fragmentos: list[str] = []
    inicio = 0

    while inicio < len(texto):
        fin = min(inicio + tamano, len(texto))

        if fin < len(texto):
            corte = texto.rfind(" ", inicio + tamano // 2, fin)   # no cortar una palabra
            if corte != -1:
                fin = corte

        fragmentos.append(texto[inicio:fin].strip())

        if fin >= len(texto):
            break

        siguiente = fin - solapamiento
        espacio = texto.find(" ", siguiente, fin)                    # empezar en una palabra completa
        inicio = espacio + 1 if espacio != -1 else siguiente

    return fragmentos


@lru_cache(maxsize=1)
def modelo_embeddings():
    # Se importa aquí porque tarda unos segundos en cargar
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(variable("EMBEDDING_MODEL"))


def vectorizar(textos: list[str]):
    """Convierte textos en vectores normalizados (para comparar por coseno)."""

    return modelo_embeddings().encode(textos, normalize_embeddings=True, show_progress_bar=False)


def conectar():
    import psycopg
    from pgvector.psycopg import register_vector

    conexion = psycopg.connect(variable("RAG_DATABASE_URL"))
    conexion.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conexion)
    return conexion
