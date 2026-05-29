import time
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from langchain.tools import tool
from langchain_core.prompts import ChatPromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq

from src.config import resolver_modelo_embeddings

load_dotenv()

CHROMA_DIR = "chroma_db"
COLLECTION = "documentacao"
TOP_K = 3

_collection = None
_embeddings = None
_llm: ChatGroq | None = None


def _get_collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=CHROMA_DIR)
        _collection = client.get_or_create_collection(COLLECTION)
    return _collection


def _get_embeddings():
    global _embeddings
    if _embeddings is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name=resolver_modelo_embeddings(),
        )
    return _embeddings


def _buscar_documentos(pergunta: str) -> str:
    col = _get_collection()
    count = col.count()
    if count == 0:
        return "Nenhum documento encontrado. Adicione PDFs em documentos/ e rode: python src/ingestao.py"

    emb = _get_embeddings()
    vec = emb.embed_query(pergunta)
    results = col.query(
        query_embeddings=[vec],
        n_results=min(TOP_K, count),
        include=["documents", "metadatas"],
    )

    trechos = []
    for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
        fonte = Path(meta.get("source", "desconhecido")).name
        pagina = meta.get("page", "?")
        if isinstance(pagina, int):
            pagina += 1
        trechos.append(f"[{fonte} - p. {pagina}]\n{doc}")

    return "\n\n---\n\n".join(trechos) if trechos else "Nenhum documento relevante encontrado."


@tool
def buscar_documentos_internos(pergunta: str) -> str:
    """Busca trechos relevantes da documentacao Fluidnow para responder a pergunta."""
    return _buscar_documentos(pergunta)


def _classificar_urgencia(descricao: str) -> str:
    llm = _get_llm()
    resp = llm.invoke(
        "Classifique a urgencia da duvida abaixo.\n"
        "Responda APENAS com uma palavra: alta ou baixa.\n"
        "Use 'alta' se houver prazo imediato, bloqueio de uso, erro critico, "
        "ambiente parado, entrega urgente ou pedido explicito de urgencia.\n\n"
        f"Duvida: {descricao}"
    )
    valor = resp.content.strip().lower()
    return "alta" if "alta" in valor else "baixa"


@tool
def classificar_urgencia(descricao: str) -> str:
    """Classifica a urgencia da duvida como 'alta' ou 'baixa'."""
    return _classificar_urgencia(descricao)


def _get_llm() -> ChatGroq:
    global _llm
    if _llm is None:
        _llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0)
    return _llm


def inicializar():
    """Inicializa apenas recursos locais leves para manter o health check disponivel."""
    _get_collection()


def _extrair_fontes(contexto: str) -> list[str]:
    fontes = []
    for linha in contexto.split("\n"):
        if linha.startswith("[") and " - p." in linha:
            fontes.append(linha[1:].split("]")[0])
    return list(dict.fromkeys(fontes))


def executar(pergunta: str, usuario_id: str = "anonimo") -> dict:
    inicio = time.time()
    contexto = _buscar_documentos(pergunta)
    urgencia = _classificar_urgencia(pergunta)

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Voce e o Assistente Fluidnow, especializado na documentacao Fluidnow. "
            "Responda em portugues, de forma profissional, direta e objetiva. "
            "Use apenas o contexto recuperado abaixo. "
            "Se o contexto nao trouxer a resposta, diga que nao encontrou essa informacao nos materiais indexados. "
            "Nao inclua observacoes genericas, recomendacoes vagas ou informacoes fora da pergunta. "
            "Nao exiba fontes, nomes de arquivos ou citacoes de pagina na resposta final.\n\n"
            "Contexto recuperado:\n{contexto}",
        ),
        ("human", "{pergunta}"),
    ])
    resposta = (prompt | _get_llm()).invoke({"pergunta": pergunta, "contexto": contexto})
    latencia = round(time.time() - inicio, 2)

    return {
        "resposta": resposta.content,
        "fontes": _extrair_fontes(contexto),
        "urgencia": urgencia,
        "tools_utilizadas": ["buscar_documentos_internos", "classificar_urgencia"],
        "latencia_s": latencia,
        "contexts": [contexto],
    }
