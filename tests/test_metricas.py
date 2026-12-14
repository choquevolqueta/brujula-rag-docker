import json
import time

from src import config, metricas


def test_medir_guarda_la_etapa():
    tiempos = {}
    with metricas.medir(tiempos, "busqueda"):
        time.sleep(0.01)
    assert "busqueda" in tiempos
    assert tiempos["busqueda"] >= 0.01


def test_calcular_costo_con_tarifas_explicitas():
    assert metricas.calcular_costo(1_000_000, 1_000_000, 1.0, 2.0) == 3.0


def test_resumir_uso_sin_datos():
    assert metricas.resumir_uso(None) == (None, None)


def test_resumir_uso_con_tokens():
    tokens, costo = metricas.resumir_uso(
        {"input_tokens": 1000, "output_tokens": 500, "total_tokens": 1500}
    )
    assert tokens == {"entrada": 1000, "salida": 500, "total": 1500}
    assert costo is not None and costo > 0


def test_guardar_jsonl(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CARPETA_LOGS", tmp_path)
    ruta = metricas.guardar_jsonl({"pregunta": "hola"}, "test.jsonl")

    lineas = ruta.read_text(encoding="utf-8").splitlines()
    assert len(lineas) == 1
    assert json.loads(lineas[0])["pregunta"] == "hola"
