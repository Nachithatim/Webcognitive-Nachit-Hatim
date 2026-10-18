"""API locale de pilotage du corpus vectoriel déjà préparé."""

import logging

from fastapi import FastAPI, HTTPException

from src.vectorstore.vector_store import (
    COLLECTION_NAME,
    DIMENSION,
    ROOT,
    get_collection,
    index_chunks,
)

app = FastAPI(title="WebCognitive Engine")
logger = logging.getLogger(__name__)
JSON_PATH = ROOT / "src" / "output" / "corpus_chunks_embeddings.json"


def _stored_chunks():
    try:
        return get_collection().count()
    except Exception as error:
        logger.exception("Impossible d'accéder à ChromaDB")
        raise HTTPException(
            status_code=503,
            detail="Base ChromaDB ou collection rgpd_corpus inaccessible.",
        ) from error


@app.get("/")
def root():
    return {
        "application": "WebCognitive Engine",
        "status": "ok",
        "theme": "RGPD et protection des données personnelles",
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "database": "connected",
        "collection": COLLECTION_NAME,
        "chunks": _stored_chunks(),
    }


@app.post("/index")
def index():
    if not JSON_PATH.is_file():
        raise HTTPException(
            status_code=404, detail="Fichier JSON des embeddings introuvable."
        )
    _stored_chunks()
    try:
        report = index_chunks(JSON_PATH)
    except Exception as error:
        logger.exception("Échec de l'indexation")
        raise HTTPException(
            status_code=500, detail="Impossible d'indexer le fichier JSON des embeddings."
        ) from error
    result = {
        "status": "success" if not report["errors"] else "error",
        "json_chunks": report["json_chunks"],
        "indexed": report["indexed"],
        "stored_chunks": _stored_chunks(),
        "errors": len(report["errors"]),
        "collection": COLLECTION_NAME,
        "embedding_dimension": DIMENSION,
    }
    if report["errors"]:
        raise HTTPException(
            status_code=500,
            detail={
                "message": "Indexation incomplète. Consulter data/chromadb/index_errors.json.",
                **result,
            },
        )
    return result


@app.get("/stats")
def stats():
    return {
        "collection": COLLECTION_NAME,
        "stored_chunks": _stored_chunks(),
        "embedding_dimension": DIMENSION,
        "database_path": "data/chromadb/",
    }
