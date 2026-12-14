# Prototipo RAG de SIHS

Asistente que responde preguntas sobre los documentos del proyecto (PDF en `documentos/`)
usando RAG: busca los fragmentos más parecidos a la pregunta en PostgreSQL (pgvector)
y le pide a Claude que responda **solo** con esos fragmentos, citando la fuente.

```
indexar.py   PDF → fragmentos de ~1000 caracteres → vectores (modelo local) → rag.fragmentos
preguntar.py pregunta → vector → 5 fragmentos más parecidos → Claude → respuesta con [documento, p. N]
```

Es un prototipo aparte del backend (como `db_horarios/`): cuando las respuestas sean buenas
según `evaluacion.md`, se lleva a la API por capas.

## Requisitos

- Docker con el servicio `db` usando la imagen `pgvector/pgvector:pg16` (ver `docker-compose.yml`).
- Python 3.12.
- Una clave de API de Claude (`console.anthropic.com`).

## Puesta en marcha

Desde la raíz del proyecto:

```bash
docker compose up -d db
```

Desde `rag_prototipo/`:

```bash
python -m venv .venv
source .venv/Scripts/activate          # Git Bash  (PowerShell: .\.venv\Scripts\Activate.ps1)
pip install -r requirements.txt        # la primera vez descarga PyTorch: tarda
cp .env.example .env                   # y pon tu ANTHROPIC_API_KEY
python indexar.py
python preguntar.py "¿Cuál es el alcance del proyecto?"
```

La primera ejecución de `indexar.py` descarga el modelo de embeddings (~500 MB) y lo guarda en caché.

## Preguntas sobre los datos de la base

Además de los PDF, el asistente puede responder sobre los datos de SIHS (fichas, horarios,
instructores, ambientes y programas). `indexar_bd.py` convierte cada registro en un texto
legible y lo guarda junto a los PDF:

```bash
python indexar_bd.py
python preguntar.py "¿Qué clases tiene Carlos Pérez en el trimestre 2026-T3?"
```

- Es una **foto** de la base: si cambian los datos, vuelve a ejecutar `indexar_bd.py`.
- Solo se indexan registros activos. Nunca correos, teléfonos, documentos ni contraseñas.
- Sirve para preguntas sobre un registro concreto ("¿qué tiene la ficha X el jueves?").
  Para contar o buscar huecos libres no es la herramienta adecuada: ver `evaluacion_bd.md`.

## Ajustes

| Parámetro | Dónde | Valor |
|---|---|---|
| Tamaño de fragmento y solapamiento | `comun.py` | 1000 / 150 caracteres |
| Fragmentos que recibe el modelo | `preguntar.py` (`CANTIDAD`) | 5 |
| Similitud mínima | `preguntar.py` (`SIMILITUD_MINIMA`) | 0.30 |
| Modelo que responde | `.env` (`CLAUDE_MODEL`) | `claude-haiku-5-5` |

Si ningún fragmento supera la similitud mínima, **no se llama a Claude**: responde
"No encontré esa información en los documentos." sin costo.

## Datos

Los fragmentos y la pregunta se envían a la API de Claude. No indexes documentos con
datos personales sensibles sin revisarlo antes.
