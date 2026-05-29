from contextlib import asynccontextmanager
import sqlite3
from datetime import datetime

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from src.agente import executar, inicializar

load_dotenv()

DB_PATH = "registros.db"


def _inicializar_db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS duvidas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            usuario TEXT NOT NULL,
            pergunta TEXT NOT NULL,
            resposta TEXT NOT NULL,
            urgencia TEXT NOT NULL,
            fontes TEXT,
            latencia REAL
        )
    """)
    con.commit()
    con.close()


def _registrar(dados: dict):
    con = sqlite3.connect(DB_PATH)
    con.execute(
        "INSERT INTO duvidas (timestamp, usuario, pergunta, resposta, urgencia, fontes, latencia) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            datetime.now().isoformat(timespec="seconds"),
            dados.get("usuario_id", "anonimo"),
            dados.get("pergunta", ""),
            dados.get("resposta", ""),
            dados.get("urgencia", "baixa"),
            ", ".join(dados.get("fontes", [])),
            dados.get("latencia_s", 0),
        ),
    )
    con.commit()
    con.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    _inicializar_db()
    inicializar()
    yield


app = FastAPI(title="Assistente Fluidnow IA", version="1.0", lifespan=lifespan)


class TicketIn(BaseModel):
    pergunta: str
    usuario_id: str = "anonimo"


class TicketOut(BaseModel):
    resposta: str
    fontes: list[str]
    urgencia: str
    tools_utilizadas: list[str]
    latencia_s: float


@app.post("/perguntar", response_model=TicketOut)
async def perguntar(request: Request):
    try:
        # Accept either JSON body or form-encoded body from n8n HTTP Request node
        try:
            body = await request.json()
        except Exception:
            form = await request.form()
            body = dict(form)

        pergunta = body.get("pergunta")
        usuario_id = body.get("usuario_id", "anonimo")

        if not pergunta:
            raise HTTPException(status_code=400, detail="'pergunta' is required")

        resultado = executar(pergunta, usuario_id)
        _registrar({**resultado, "pergunta": pergunta, "usuario_id": usuario_id})
        return resultado
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/health")
def health():
    return {"status": "ok"}
