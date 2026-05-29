from pathlib import Path

import chromadb
from dotenv import load_dotenv
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from src.config import resolver_modelo_embeddings

load_dotenv()

DOCS_DIR = Path("documentos")
CHROMA_DIR = "chroma_db"
COLLECTION = "documentacao"
CHUNK_SIZE = 512
CHUNK_OVERLAP = 50


def _listar_arquivos_fluidnow() -> list[Path]:
    return [
        p
        for p in DOCS_DIR.iterdir()
        if p.is_file()
        and p.suffix.lower() in {".pdf", ".md", ".txt"}
        and "fluidnow" in p.name.lower()
    ]


def _carregar_documentos(arquivos: list[Path]) -> list[Document]:
    docs = []
    for arquivo in arquivos:
        if arquivo.suffix.lower() == ".pdf":
            loader = PyMuPDFLoader(str(arquivo))
            docs.extend(loader.load())
        else:
            docs.append(
                Document(
                    page_content=arquivo.read_text(encoding="utf-8"),
                    metadata={"source": str(arquivo), "page": 1},
                )
            )
    return docs


def indexar():
    arquivos = _listar_arquivos_fluidnow()
    if not arquivos:
        print(
            "Nenhum documento Fluidnow encontrado em documentos/. "
            "Adicione arquivos .pdf, .md ou .txt com 'fluidnow' no nome e rode novamente."
        )
        return

    print(f"Carregando {len(arquivos)} documento(s)...")
    docs = _carregar_documentos(arquivos)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    chunks = splitter.split_documents(docs)
    print(f"{len(chunks)} chunks gerados de {len(docs)} documento(s)/pagina(s)")

    embeddings = HuggingFaceEmbeddings(
        model_name=resolver_modelo_embeddings(),
    )
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    try:
        client.delete_collection(COLLECTION)
        print(f"Collection antiga '{COLLECTION}' removida.")
    except Exception:
        pass
    collection = client.get_or_create_collection(COLLECTION)

    batch = 100
    for i in range(0, len(chunks), batch):
        fatia = chunks[i : i + batch]
        vecs = embeddings.embed_documents([c.page_content for c in fatia])
        collection.add(
            embeddings=vecs,
            documents=[c.page_content for c in fatia],
            metadatas=[c.metadata for c in fatia],
            ids=[f"chunk_{i + j}" for j in range(len(fatia))],
        )
        print(f"  {min(i + batch, len(chunks))}/{len(chunks)} indexados")

    print("Indexacao concluida.")


if __name__ == "__main__":
    indexar()
