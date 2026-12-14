from src.prompts import (
    PROMPT_RAG,
    SIN_INFORMACION,
    SISTEMA_RAG,
    VERSION_PROMPT_RAG,
)


def test_prompt_tiene_roles_system_y_human():
    mensajes = PROMPT_RAG.format_messages(
        contexto="[1] (politica.txt) Texto de prueba.",
        pregunta="¿Puedo viajar?",
    )
    assert [mensaje.type for mensaje in mensajes] == ["system", "human"]
    assert "<contexto>" in mensajes[1].content
    assert "¿Puedo viajar?" in mensajes[1].content


def test_system_menciona_reglas_basicas():
    assert "Brújula" in SISTEMA_RAG
    assert "SOLO con la información del CONTEXTO" in SISTEMA_RAG
    assert "Nunca inventes montos" in SISTEMA_RAG


def test_respuesta_sin_informacion_y_version():
    assert SIN_INFORMACION
    assert VERSION_PROMPT_RAG == "rag_v1"
