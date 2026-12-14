# Docker: API + frontend Gradio

## Servicios

- `api`: FastAPI + RAG + Chroma, puerto **8000**.
- `frontend`: Gradio, puerto **8080** en el host (7860 dentro del contenedor).
- Volumen `chroma_data`: persiste el índice de Chroma.
- `./logs`: se monta en `/app/logs` para ver los JSONL desde el host.

El frontend llama a `http://api:8000` por la red interna de Docker. La API key
vive solo en el contenedor de la API; el navegador nunca la ve.

## Correcciones importantes de esta versión

El `rag_indexer.py` es el de la profe, sin cambios. El problema estaba en el
Dockerfile de la API:

- Usaba `python:3.11-slim`. El indexador tiene una f-string con `"\n"` dentro
  de una expresión, que requiere **Python 3.12+** (PEP 701). La imagen ahora
  usa `python:3.13-slim`.
- El comando era `uvicorn main:app`, pero la app está en `api/main.py`. Ahora
  es `uvicorn api.main:app`.
- La API arranca indexando el corpus (`python -m src.rag_indexer && uvicorn ...`).
  Si querés que arranque sin indexar, quitá esa parte del `CMD`.
- `src/rag_cadena.py` ahora acepta `k` opcional y usa `K_POR_DEFECTO` si no se
  envía. Antes, `/consulta` sin `k` terminaba en `n_results=None` y daba 500.

## Antes de arrancar

1. Tener `.env` con `GEMINI_API_KEY` (y, si hace falta, `MODELO_CHAT` /
   `MODELO_EMBEDDINGS`).
2. Revisar `MODELO_CHAT`. El `.env` actual usa `gemini-3.6-flash`; si la API
   responde con error de modelo bloqueado, cambiarlo a `gemini-3.8-flash`.
3. Docker Desktop corriendo.

## Comandos

```bash
cd ~/Desktop/frial-skillnest

# 1. Construir y levantar (la API indexa el corpus al arrancar)
docker compose up --build

# Opcional: forzar la indexación manualmente
docker compose run --rm api python -m src.rag_indexer
```

Abrir:

- Frontend: <http://localhost:8080>
- Swagger de la API: <http://localhost:8000/docs>

## Comandos útiles

```bash
# Ver logs
docker compose logs -f api
docker compose logs -f frontend

# Reconstruir después de cambiar código
docker compose up --build

# Bajar los contenedores (conserva el índice)
docker compose down

# Bajar y borrar el índice (para reindexar de cero)
docker compose down -v
docker compose run --rm api python -m src.rag_indexer
```

## Notas

- Si `docker compose up` falla porque el puerto 8000 u 8080 está ocupado,
  cerrá el proceso que los usa o cambiá los puertos en `compose.yml`.
- El indexador de este repo solo lee `.txt` y no tiene `--sincronizar` ni
  `--reiniciar`. Para reindexar limpio: `docker compose down -v` y volver a
  correr el indexador.
- La API del repo de la profe tiene un bug conocido: `consultar()` exige `k`.
  El frontend siempre manda `k: 4`, así que la demo funciona; si probás Swagger
  sin `k`, puede fallar.
