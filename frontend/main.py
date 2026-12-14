"""Frontend Gradio para la API RAG de Brújula.

El navegador habla solo con Gradio; Gradio llama a la API por la red interna
de Docker (API_URL=http://api:8000). Así la API key nunca llega al navegador.
"""

import os

import gradio as gr
import httpx

API_URL = os.getenv("API_URL", "http://api:8000").rstrip("/")
TIMEOUT = float(os.getenv("API_TIMEOUT", "120"))


def _formatear_respuesta(datos: dict) -> str:
    lineas = [str(datos.get("respuesta", "")).strip()]

    fuentes = datos.get("fuentes") or []
    if fuentes:
        lineas.append("\n**Fuentes:** " + ", ".join(f"`{fuente}`" for fuente in fuentes))

    citas = datos.get("citas") or []
    if citas:
        lineas.append("\n**Citas:**")
        for cita in citas:
            lineas.append(
                f"- [{cita.get('numero')}] `{cita.get('fuente')}` — "
                f"{cita.get('fragmento', '')}"
            )

    metricas = datos.get("metricas") or {}
    tokens = metricas.get("tokens") or {}
    if metricas:
        lineas.append(
            "\n*Latencia: "
            f"{metricas.get('tiempo_total_ms', '?')} ms · "
            f"Tokens: {tokens.get('total', '?')} · "
            f"Costo: {metricas.get('costo_estimado_usd', '?')} USD*"
        )

    return "\n".join(lineas)


def _formatear_error(respuesta: httpx.Response) -> str:
    try:
        datos = respuesta.json()
    except ValueError:
        return f"⚠️ Error {respuesta.status_code} de la API."

    codigo = datos.get("codigo", "error")
    mensaje = datos.get("mensaje", "No se pudo completar la consulta.")
    texto = f"⚠️ **{codigo}**: {mensaje}"

    if codigo == "indice_no_disponible":
        texto += (
            "\n\nFalta indexar el corpus. Ejecutá:\n"
            "`docker compose run --rm api python -m src.rag_indexer`"
        )
    return texto


def responder(mensaje: str, _historial) -> str:
    if not mensaje or not mensaje.strip():
        return "Escribí una pregunta sobre las políticas de viaje."

    try:
        with httpx.Client(timeout=TIMEOUT) as cliente:
            respuesta = cliente.post(
                f"{API_URL}/consulta",
                json={"pregunta": mensaje.strip(), "k": 4},
            )
    except httpx.RequestError:
        return (
            "⚠️ No se pudo contactar la API. "
            "Revisá que el contenedor `api` esté corriendo."
        )

    if respuesta.status_code >= 400:
        return _formatear_error(respuesta)

    try:
        return _formatear_respuesta(respuesta.json())
    except ValueError:
        return "⚠️ La API devolvió una respuesta que no es JSON."


def main() -> None:
    demo = gr.ChatInterface(
        fn=responder,
        title="Brújula · Asistente de viajes",
        description=(
            "Demo RAG sobre las políticas de viajes y viáticos de "
            "Nexo Consultores. Las respuestas se basan solo en el corpus."
        ),
        examples=[
            "¿Cuánto es el viático para la Zona A?",
            "¿Puedo pedir clase ejecutiva si el vuelo tiene escalas?",
            "¿Qué hago si pierdo un comprobante?",
            "¿Quién aprueba un anticipo?",
        ],
    )
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
    )


if __name__ == "__main__":
    main()
