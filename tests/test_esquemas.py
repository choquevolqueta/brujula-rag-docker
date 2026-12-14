import pytest
from pydantic import ValidationError

from api.esquemas import Cita, Consulta, Metricas, Respuesta


def test_consulta_limpia_espacios_y_acepta_k():
    consulta = Consulta(pregunta="  ¿Puedo viajar?  ", k=4)
    assert consulta.pregunta == "¿Puedo viajar?"
    assert consulta.k == 4


@pytest.mark.parametrize("k", [0, 9])
def test_consulta_rechaza_k_fuera_de_rango(k):
    with pytest.raises(ValidationError):
        Consulta(pregunta="¿Puedo viajar?", k=k)


def test_consulta_rechaza_pregunta_corta():
    with pytest.raises(ValidationError):
        Consulta(pregunta="ab")


def test_respuesta_arma_citas_y_metricas():
    respuesta = Respuesta(
        respuesta="Hola [1]",
        fuentes=["politica.txt"],
        citas=[Cita(numero=1, fuente="politica.txt", fragmento="Hola")],
        metricas=Metricas(
            tiempo_total_ms=10.0,
            version_prompt="rag_v1",
        ),
    )
    assert respuesta.citas[0].numero == 1
    assert respuesta.metricas.tiempo_total_ms == 10.0
