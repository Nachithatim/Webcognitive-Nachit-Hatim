"""Indexation locale, sans calcul d'embeddings ni service externe."""

import json
import math
from pathlib import Path

import chromadb
from chromadb.config import Settings

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "chromadb"
COLLECTION_NAME = "rgpd_corpus"
DIMENSION = 384
BATCH_SIZE = 250
REQUIRED_METADATA = (
    "document_id", "chunk_id", "filename", "format", "source_path",
    "start_char", "end_char", "character_count",
)


def get_client():
    """Ouvre la base persistante locale, avec la télémétrie désactivée."""
    return chromadb.PersistentClient(
        path=str(DB_PATH), settings=Settings(anonymized_telemetry=False)
    )


def get_collection(name=COLLECTION_NAME, client=None):
    """Ouvre ou crée une collection cosinus sans fonction d'embedding."""
    if client is None:
        client = get_client()
    return client.get_or_create_collection(
        name=name,
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}},
    )


def _prepare_chunk(chunk):
    embedding = chunk["embedding"]
    if not isinstance(embedding, list) or len(embedding) != DIMENSION:
        raise ValueError("Embedding attendu : 384 dimensions.")
    if not all(
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        for value in embedding
    ):
        raise ValueError("L'embedding doit contenir des nombres finis.")
    if not isinstance(chunk["text"], str) or not chunk["text"].strip():
        raise ValueError("Texte du chunk absent ou vide.")
    metadata = {
        key: value for key, value in chunk.items()
        if key not in ("embedding", "text")
        and isinstance(value, (str, int, float, bool))
        and (not isinstance(value, float) or math.isfinite(value))
    }
    for key in REQUIRED_METADATA:
        if key not in metadata:
            raise ValueError(f"Métadonnée obligatoire absente ou incompatible : {key}")
    # Préserver les pages connues, y compris les chunks couvrant plusieurs pages.
    # Une chaîne JSON permet de les conserver sans liste dans les métadonnées.
    if isinstance(chunk.get("pages"), list) and chunk["pages"]:
        if not all(type(page) is int and page > 0 for page in chunk["pages"]):
            raise ValueError("Liste de pages invalide.")
        metadata["pages"] = json.dumps(chunk["pages"])
    identifier = f"doc_{metadata['document_id']}_chunk_{metadata['chunk_id']}"
    return identifier, chunk["text"], embedding, metadata


def index_chunks(json_path, *, collection_name=COLLECTION_NAME, limit=None):
    """Upsert par lots ; retourne le bilan et journalise les erreurs localement.

    collection_name et limit permettent un essai isolé avant le corpus complet.
    Les erreurs sont conservées dans data/chromadb/index_errors.json.
    """
    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError("limit doit être un entier positif.")
    with Path(json_path).open(encoding="utf-8") as handle:
        payload = json.load(handle)
    chunks = payload["chunks"] if isinstance(payload, dict) else payload
    if not isinstance(chunks, list):
        raise ValueError("Le JSON doit contenir une liste de chunks.")
    chunks = chunks if limit is None else chunks[:limit]
    collection = get_collection(collection_name)
    errors = []
    seen = set()
    indexed = 0
    for start in range(0, len(chunks), BATCH_SIZE):
        records = []
        for position, chunk in enumerate(chunks[start:start + BATCH_SIZE], start):
            try:
                record = _prepare_chunk(chunk)
                if record[0] in seen:
                    raise ValueError(f"Identifiant dupliqué dans le JSON : {record[0]}")
                seen.add(record[0])
                records.append(record)
            except (KeyError, TypeError, ValueError) as error:
                errors.append({"position": position, "error": str(error)})
        if records:
            try:
                ids, documents, embeddings, metadatas = map(list, zip(*records))
                collection.upsert(
                    ids=ids, documents=documents,
                    embeddings=embeddings, metadatas=metadatas,
                )
                indexed += len(records)
            except Exception as error:
                errors.append({"batch_start": start, "ids": ids, "error": str(error)})
        print(f"{min(start + BATCH_SIZE, len(chunks))}/{len(chunks)} traités ; "
              f"{indexed} indexés ; {len(errors)} erreurs", flush=True)
    # Historique cumulatif : une relance réussie ne masque pas les erreurs passées.
    error_path = DB_PATH / "index_errors.json"
    if errors:
        history = json.loads(error_path.read_text(encoding="utf-8")) if error_path.exists() else []
        history.append({"collection": collection_name, "errors": errors})
        error_path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"json_chunks": len(chunks), "indexed": indexed, "errors": errors}


def count_chunks():
    """Retourne le nombre de chunks de la collection principale."""
    return get_collection().count()
