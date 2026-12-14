from types import SimpleNamespace

from src.utilidades import (
    extraer_texto,
    formatear_contexto,
    fuentes_unicas,
    recortar,
)


def test_extraer_texto_none_y_string():
    assert extraer_texto(None) == ""
    assert extraer_texto("  hola  ") == "hola"


def test_extraer_texto_lista_de_bloques():
    bloques = [
        {"type": "thinking", "text": "no mostrar"},
        {"type": "text", "text": "hola"},
    ]
    assert extraer_texto(bloques) == "hola"


def test_formatear_contexto_arma_citas():
    documento = SimpleNamespace(
        page_content="La política permite viajar.",
        metadata={"fuente": "politica_viajes.txt"},
    )
    contexto, citas = formatear_contexto([documento])

    assert contexto.startswith("[1] (politica_viajes.txt)")
    assert citas[0]["numero"] == 1
    assert citas[0]["fuente"] == "politica_viajes.txt"
    assert citas[0]["fragmento"] == "La política permite viajar."


def test_recortar_texto_corto_y_largo():
    assert recortar("corto", 10) == "corto"
    largo = recortar("a" * 20, 10)
    assert largo.endswith("...")
    assert largo.startswith("aaaa")


def test_fuentes_unicas_conserva_orden():
    citas = [
        {"fuente": "a.txt"},
        {"fuente": "b.txt"},
        {"fuente": "a.txt"},
    ]
    assert fuentes_unicas(citas) == ["a.txt", "b.txt"]
