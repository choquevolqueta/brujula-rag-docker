# Brújula · Asistente RAG (API + Gradio + Docker)

Proyecto de clase basado en la plantilla **Brújula** de la profesora
(`cindychateau/brujula-viajes`). Es un asistente RAG que responde preguntas
sobre las políticas de viajes y viáticos de **Nexo Consultores** (empresa
ficticia), usando **Gemini**, **Chroma** y **FastAPI**, con un frontend
**Gradio** y despliegue con **Docker Compose**.

## Arquitectura

```
Navegador :8080
      │
      ▼
Frontend Gradio  ──HTTP──►  API FastAPI :8000
                                  │
                                  ▼
                         Cadena RAG (seguridad → retriever → prompt → Gemini)
                                  │
                                  ▼
                         Chroma (chroma_db) + corpus .txt
```

- El navegador habla solo con Gradio.
- Gradio llama a la API por la red interna de Docker (`http://api:8000`).
- La API key vive **solo** en el contenedor de la API; el navegador nunca la ve.
- Chroma persiste en el volumen `chroma_data`.

## Estructura

```
frial-skillnest/
├─ api/
│  ├─ Dockerfile          # imagen de la API (Python 3.13)
│  ├─ main.py             # FastAPI: /, /salud, /consulta
│  ├─ esquemas.py         # modelos Pydantic
│  └─ errores.py          # manejadores de error
├─ src/
│  ├─ config.py           # configuración y .env
│  ├─ llm.py              # clientes Gemini (Singleton)
│  ├─ prompts.py          # system/human + reglas
│  ├─ prevencion_...py    # detección de prompt injection
│  ├─ rag_indexer.py      # indexación del corpus en Chroma
│  ├─ rag_cadena.py       # seguridad → búsqueda → prompt → Gemini → métricas
│  ├─ utilidades.py       # texto, contexto y citas
│  └─ metricas.py         # latencia, tokens, costo y JSONL
├─ frontend/
│  ├─ Dockerfile          # imagen Gradio (Python 3.13)
│  ├─ main.py             # chat Gradio → API
│  └─ requirements.txt    # gradio + httpx
├─ docs/corpus/           # documentos .txt que alimentan el RAG
├─ tests/                 # tests simples de API, RAG y utilidades
├─ compose.yml            # API + frontend + volumen
├─ .env.example           # plantilla de variables (sin secretos)
├─ .dockerignore          # contexto de build de la API
├─ .gitignore             # exclusiones del repositorio
├─ DOCKER.md              # notas detalladas de Docker
└─ requirements.txt
```

## Requisitos

- **Docker Desktop** (recomendado para la demo).
- Una **API key de Gemini** (Google AI Studio).
- Para ejecución local sin Docker: **Python 3.13**.
  - El `rag_indexer` de la plantilla usa una f-string con `"\n"` dentro de una
    expresión, que requiere Python **3.12+** (PEP 701).

## Configuración

1. Copiá el ejemplo:

   ```bash
   cp .env.example .env      # Git Bash / macOS / Linux
   copy .env.example .env    # Windows CMD
   ```

2. Completá la clave:

   ```env
   GEMINI_API_KEY=tu_clave_aqui
   ```

3. Opcionalmente ajustá el modelo:

   ```env
   MODELO_CHAT=gemini-3.8-flash
   MODELO_EMBEDDINGS=models/gemini-embedding-001
   ```

   El `.env` de ejemplo usa `gemini-3.8-flash`; si tu proyecto tiene acceso a
   `gemini-3.6-flash`, podés usarlo. El ID de embeddings correcto es
   `models/gemini-embedding-001` (singular).

## Demo con Docker (recomendado)

```bash
cd ~/Desktop/frial-skillnest
docker compose up --build
```

La API indexa el corpus automáticamente al arrancar. Abrir:

- **Frontend Gradio:** <http://localhost:8080>
- **Swagger de la API:** <http://localhost:8000/docs>

Preguntas de ejemplo:

- ¿Cuánto es el viático para la Zona A?
- ¿Puedo pedir clase ejecutiva si el vuelo tiene escalas?
- ¿Qué hago si pierdo un comprobante?
- ¿Quién aprueba un anticipo?

### Comandos útiles

```bash
# Ver logs
docker compose logs -f api
docker compose logs -f frontend

# Forzar indexación manual (opcional; la API ya indexa al arrancar)
docker compose run --rm api python -m src.rag_indexer

# Bajar los contenedores (conserva el índice)
docker compose down

# Bajar y borrar el índice para reindexar de cero
docker compose down -v
docker compose up --build
```

## Ejecución local (sin Docker)

### API

```bash
py -3.13 -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS / Linux / Git Bash

pip install -r requirements.txt
cp .env.example .env           # completar GEMINI_API_KEY

python -m src.rag_indexer
uvicorn api.main:app --port 8000
```

### Frontend (opcional, sin Docker)

El `venv` de la API **no** incluye Gradio. Si querés correr el frontend en el
host, creá un entorno aparte:

```bash
py -3.13 -m venv frontend/.venv
frontend\.venv\Scripts\activate
pip install -r frontend/requirements.txt

# Con la API corriendo en :8000
set API_URL=http://127.0.0.1:8000
python frontend/main.py
```

Esto es normal: Docker aísla las dependencias de cada servicio. El frontend
del contenedor sí tiene Gradio instalado.

## API

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/` | Bienvenida |
| `GET` | `/salud` | Estado y modelos configurados |
| `POST` | `/consulta` | Pregunta al RAG |

Ejemplo:

```bash
curl -X POST http://127.0.0.1:8000/consulta \
  -H "Content-Type: application/json" \
  -d '{"pregunta": "Cuanto es el viatico para la Zona A?", "k": 4}'
```

Respuesta (resumida):

```json
{
  "respuesta": "Para la Zona A: 85 USD/día para alimentos...",
  "fuentes": ["politica_viaticos.txt"],
  "citas": [{"numero": 1, "fuente": "politica_viaticos.txt", "fragmento": "..."}],
  "metricas": {"tiempo_total_ms": 11161.15, "tokens": {"total": 1649}, "costo_estimado_usd": 0.002178}
}
```

`k` es opcional; si se omite se usa `K_POR_DEFECTO` (4). El frontend siempre
manda `k: 4`.

## Cómo funciona el RAG

1. **Ingesta:** `rag_indexer` lee `docs/corpus/*.txt`, divide en chunks
   (`CHUNK_SIZE=600`, `CHUNK_OVERLAP=80`) y calcula embeddings con Gemini.
2. **Almacenamiento:** Chroma guarda los chunks y sus vectores. Los IDs son
   deterministas, así que reindexar no duplica lo ya indexado.
3. **Consulta:** `rag_cadena` valida la pregunta contra prompt injection, busca
   los `k` chunks más similares, arma el contexto numerado y llama a Gemini.
4. **Respuesta:** devuelve texto, fuentes, citas y métricas. Si no hay chunks,
   responde `SIN_INFORMACION` sin gastar tokens de generación.

## Corpus

- La plantilla solo lee archivos `.txt` en `docs/corpus/`.
- Para agregar conocimiento: creá un `.txt` y ejecutá
  `python -m src.rag_indexer` (o reiniciá el contenedor).
- El indexador de la plantilla **no** tiene `--reiniciar` ni `--sincronizar`.
  Para reindexar limpio: `docker compose down -v` y volver a levantar.
- Precios, stock, horarios y datos que cambian todos los días **no** van al
  corpus; esos datos se confirman con el equipo.

## Tests

Hay tests simples que no llaman a Gemini ni necesitan API key: usan stubs para
el vector store y el modelo. Cubren utilidades, métricas, seguridad, prompts,
esquemas, cadena RAG, indexador y endpoints de la API.

```bash
pytest -q
```

El frontend Gradio no se testea desde el host porque Gradio está instalado solo
en el contenedor `frontend`; para probarlo, usá Docker o un venv aparte.

## Limitaciones y notas de la plantilla

- `src/config.py` trae defaults antiguos (`gemini-3.6-flash` y
  `models/gemini-embeddings-001`). El `.env` debe sobrescribirlos; el ejemplo
  ya usa los valores correctos.
- `rag_indexer.py` requiere Python 3.12+ por la f-string de la línea 135; el
  Dockerfile usa Python 3.13.
- `api/main.py` debe ejecutarse como `uvicorn api.main:app` (no `main:app`).
- En esta copia, `rag_cadena.py` acepta `k` opcional y usa `K_POR_DEFECTO`.
  También se corrigió `invoke()` para que pase `k`.
- `rag_indexer.py` ahora ignora archivos `.txt` vacíos o con solo espacios.
- `api/errores.py` usa `logger.error("...: %s", exc)` para no romper el logging
  cuando falta el índice.
- No hay `agente.py`, `servicios.py` ni frontend web clásico; el frontend de
  este trabajo es Gradio.

## Solución de problemas

**Gradio aparece como faltante en VS Code o en el host**
Es normal: Gradio está instalado dentro del contenedor `frontend`, no en el
`venv` del host. La app funciona con `docker compose up`. Si querés correrla
localmente, instalá `frontend/requirements.txt` en un venv aparte.

**La API responde 503 `indice_no_disponible`**
Falta indexar. La API indexa al arrancar; si el volumen quedó vacío:
`docker compose run --rm api python -m src.rag_indexer`.

**Error de modelo bloqueado o inexistente**
Cambiá en `.env`:

```env
MODELO_CHAT=gemini-3.8-flash
```

y recreá:

```bash
docker compose up -d --force-recreate
```

**Puerto 8000 u 8080 ocupado**
Cerrá el proceso que los usa o cambiá los puertos en `compose.yml`.

**`curl` devuelve 400 “error parsing the body” con acentos**
Es un problema de codificación de la terminal, no de la API. Probá con Swagger
(`/docs`) o con `httpx`, que envía UTF-8 correctamente.

**`docker compose config` muestra secretos**
Compose expande el `.env` y puede imprimir la API key. No compartas esa salida
ni la subas al repositorio. `.env` está en `.gitignore` y `.dockerignore`.

## Seguridad

- `.env` no se versiona ni se copia a las imágenes.
- La API key queda en el contenedor de la API; el frontend no la recibe.
- Las preguntas pasan por detección de prompt injection antes de llegar al LLM.
- Los documentos sospechosos se descartan antes de armar el contexto.
- Si una clave se filtró (por ejemplo, en un log o chat), **rotala**.

## Créditos

- Plantilla base: [`cindychateau/brujula-viajes`](https://github.com/cindychateau/brujula-viajes).
- Docker, Gradio y ajustes de integración: trabajo de clase sobre esa base.
