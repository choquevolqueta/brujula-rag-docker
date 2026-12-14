import pytest
from langchain_core.documents import Document

from src.rag_indexer import (
    VectorStoreVacio,
    cargar_documentos,
    cargar_vectorstore,
    generar_ids,
    verificar_integridad,
)


def test_cargar_documentos_solo_lee_txt(tmp_path):
    (tmp_path / "a.txt").write_text("Texto A", encoding="utf-8")
    (tmp_path / "b.md").write_text("Texto B", encoding="utf-8")
    (tmp_path / "vacio.txt").write_text("   ", encoding="utf-8")

    documentos = cargar_documentos(tmp_path)

    assert len(documentos) == 1
    assert documentos[0].metadata["fuente"] == "a.txt"


def test_generar_ids_es_determinista_y_distingue_fuente():
    chunk = Document(page_content="mismo texto", metadata={"fuente": "a.txt"})
    otro = Document(page_content="mismo texto", metadata={"fuente": "b.txt"})

    assert generar_ids(chunk) == generar_ids(chunk)
    assert generar_ids(chunk) != generar_ids(otro)


def test_verificar_integridad_falla_con_chunk_vacio():
    with pytest.raises(ValueError):
        verificar_integridad(
            [Document(page_content="   ", metadata={"fuente": "x"})],
            ["texto"],
        )


def test_verificar_integridad_advierte_duplicados(capsys):
    documento = Document(page_content="repetido", metadata={"fuente": "x"})
    verificar_integridad([documento, documento], ["repetido"])
    assert "duplicados" in capsys.readouterr().out


def test_cargar_vectorstore_inexistente(tmp_path):
    with pytest.raises(VectorStoreVacio):
        cargar_vectorstore(tmp_path / "no-existe")
