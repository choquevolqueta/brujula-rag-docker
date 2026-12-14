#Encargado de indexar nuestros documentos/chunks del corpues hacia Chroma
import argparse #lee las opciones que se escriben en la terminal. python3 src/rag_indexer.py --reiniciar
import hashlib #"huellas" -> IDs
import os
from langchain_text_splitters import RecursiveCharacterTextSplitter #función dividir chunks
from langchain_google_genai import GoogleGenerativeAIEmbeddings #Embeddings de Gemini
from langchain_chroma import Chroma #Vector Store
from langchain_core.documents import Document #Documento

from src import config # carga .env (load_dotenv)

CARPETA_CORPUS = str(config.CARPETA_CORPUS)
CARPETA_DB = str(config.CARPETA_VECTORSTORE)
MODELO_EMBEDDINGS = config.MODELO_EMBEDDINGS
CHUNK_SIZE = int(config.CHUNK_SIZE)
CHUNK_OVERLAP = int(config.CHUNK_OVERLAP)

class VectorStoreVacio(Exception):
    """
    Crea una excepción para avisar que todavía no hay nada en el corpus
    """

def cargar_documentos(carpeta=CARPETA_CORPUS):
    documentos = []

    for nombre in sorted(os.listdir(carpeta)):
        if not nombre.endswith(".txt"):
            continue # Ignoro cualquier archivo que no sea txt
        
        ruta = os.path.join(carpeta, nombre) #"docs/corpus" + "politica_viajes.txt"
        with open(ruta, "r", encoding="utf-8") as f:
            contenido = f.read()

        if not contenido.strip():
            continue  # Ignoro archivos vacíos o con solo espacios

        documentos.append(Document(page_content=contenido, metadata={"fuente": nombre}))
        print(f"Cargado: {nombre} ({len(contenido)} caracteres)")
    
    return documentos

def verificar_integridad(chunks, corpus_original):
    vacios = [i for i, c in enumerate(chunks) if not c.page_content.strip()] #guarda los indices de los chunks vacíos

    textos = [c.page_content for c in chunks] #guarda la lista de textos

    hay_duplicados = len(textos) != len(set(textos))

    if vacios:
        raise ValueError(f"Se detectaron chunks vacíos en los índices: {vacios}")
    
    if hay_duplicados:
        print("Advertencia: Se detectaron chunks duplicados.")
    
    #Total de caracteres de chunks vs corpus original
    total_chars_chunks = sum(len(c.page_content) for c in chunks)
    total_chars_corpus = sum(len(d) for d in corpus_original)

    print(f"Integridad | Chunks: {len(chunks)} | Caracteres (corpus/chunks): {total_chars_corpus} / {total_chars_chunks}")

def generar_ids(chunk):
    """
    chunk = Document(page_content="Este es el contenido del chunk", metadata={"fuente": "politica_viaticos"})
    -> politica_viaticos_231212dsdsd12
    """
    fuente = chunk.metadata.get("fuente", "desconocida")

    #Incluimos la fuente para que si acaso tenemos el mismo texto en dos archivos distintos, estos tengan ids diferentes
    texto = f"{fuente}|{chunk.page_content}".encode("utf-8")
    huella = hashlib.sha256(texto).hexdigest()[:16]

    return f"{fuente}_{huella}"

def indexar_corpus(corpus, persist_directory=CARPETA_DB, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP, es_documento=False):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    if not es_documento:
        chunks = splitter.create_documents(corpus) #Recibe textos (strings)
        textos_originales = corpus
    else:
        chunks = splitter.split_documents(corpus) #Recibe Documents y CONSERVA la metadata (fuente)
        textos_originales = [d.page_content for d in corpus]
    
    verificar_integridad(chunks, textos_originales)

    #Diccionario de ids. 
    #{"politica_viaticos_231212dsdsd12": Document(page_content="Este el contenido", metadata={"fuente": "politica_viaticos"})
    #,"politica_viaticos_2222111111212": Document(page_content="este es otro contenido", metada={"fuente": "politica_viaticos"})}
    chunks_por_id = {generar_ids(chunk): chunk for chunk in chunks}

    embeddings = GoogleGenerativeAIEmbeddings(model=MODELO_EMBEDDINGS)
    vector_store = Chroma(persist_directory=persist_directory, embedding_function=embeddings)
    guardados = vector_store.get()
    ids_guardados = set(guardados["ids"])

    #Nuevos: están en el corpus pero no en Chroma, si hay que calcular el embedding
    ids_nuevos = [id_ for id_ in chunks_por_id if id_ not in ids_guardados]

    #Todo: Chunks obsoletos -> Borrarlos de Chroma

    sin_cambios = len(chunks_por_id) - len(ids_nuevos)
    print(f"Chunks nuevos: {len(ids_nuevos)} | Sin cambios: {sin_cambios}") #Agregar obsoletos

    if ids_nuevos:
        vector_store.add_documents(
            documents=[chunks_por_id[id_] for id_ in ids_nuevos], #Enviando la lista de todos los Document
            ids = ids_nuevos #El listado de los ids
        )
    else:
        print("No hay chunks nuevos: no se gastaron tokens")
    
    print(f"Chunks indexados: {vector_store._collection.count()}")
    return vector_store

def cargar_vectorstore(persist_directory=CARPETA_DB):
    if not os.path.exists(persist_directory): #Si no existe la carpeta
        raise VectorStoreVacio("No existe la base vectorial. Ejecuta primero: python -m src.rag_indexer")
    
    embeddings = GoogleGenerativeAIEmbeddings(model=MODELO_EMBEDDINGS)
    vector_store = Chroma(persist_directory=persist_directory, embedding_function=embeddings)

    if vector_store._collection.count() == 0: #SI no hay nada en Chroma
        raise VectorStoreVacio("La base vectorial está vacía. Ejecuta primero: python -m src.rag_indexer")
    
    return vector_store

def inspeccionar_chunks(vector_store):
    datos = vector_store.get() #datos["ids"], datos["documents"], datos["metadatas"]
    total = len(datos["ids"])
    print(f"-- INVENTARIO DE CHUNKS EN CHROMA (Total: {total}) --")

    for i, (chunk_id, texto, meta) in enumerate(zip(datos["ids"], datos["documents"], datos["metadatas"]), start=1):
        print(f"[{i}] ID: {chunk_id}")
        print(f"Fuente/Metadata: {meta}")
        print(f"Contenido: {texto.replace("\n", " ")[:100]} \n")

if __name__ == "__main__":
    #Opciones en la terminal: argparse
    parser = argparse.ArgumentParser(
        description="Indexa el corpus de Brújula en Chroma"
    )

    parser.add_argument("--inspeccionar", action="store_true", help="Listas todos los chunks guardados")

    opciones = parser.parse_args() #identificar las opciones que agregamos en terminal. python3 -m src.rag_indexer --inspeccionar

    if opciones.inspeccionar:
        vs = cargar_vectorstore(CARPETA_DB)
        inspeccionar_chunks(vs)
    else:
        documentos = cargar_documentos(CARPETA_CORPUS)
        indexar_corpus(
            corpus= documentos,
            persist_directory=CARPETA_DB,
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            es_documento=True
        )


#Todo: eliminar_por_ids
#Todo: buscar_similares
#Todo: reiniciar
#Todo: Agregar ejemplos de lectura de otro tipo de archivos