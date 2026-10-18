"""Recherche cosinus avec les embeddings ONNX existants du corpus."""

import json
from functools import lru_cache

import numpy as np

from src.embedding.onnx_embedder import OnnxEmbedder
from src.vectorstore.vector_store import DIMENSION, get_collection


@lru_cache(maxsize=1)
def _get_embedder():
    return OnnxEmbedder()


def _pages(metadata):
    pages = metadata.get("pages", metadata.get("page"))
    if isinstance(pages, str):
        try:
            pages = json.loads(pages)
        except (ValueError, TypeError):
            return []
    if type(pages) is int:
        pages = [pages]
    if not isinstance(pages, list):
        return []
    return list(dict.fromkeys(p for p in pages if type(p) is int and p > 0))


def semantic_search(query, top_k=5):
    """Retourne jusqu'à top_k chunks, classés par distance cosinus croissante.

    similarity_score = 1 - distance : similarité cosinus, théoriquement dans
    [-1, 1]. Ce score n'est ni une probabilité ni une garantie de pertinence.
    Seule la question est vectorisée ; aucun embedding du corpus n'est recalculé.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query doit être une chaîne non vide.")
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("top_k doit être un entier strictement positif.")
    embedding = np.asarray(_get_embedder().embed_text(query.strip()))
    if embedding.shape != (DIMENSION,) or not np.isfinite(embedding).all():
        raise RuntimeError("L'embedding de la question doit contenir 384 valeurs finies.")
    collection = get_collection()
    if collection.configuration.get("hnsw", {}).get("space") != "cosine":
        raise RuntimeError("La collection doit utiliser la distance cosinus.")
    count = collection.count()
    if count == 0:
        return []
    matches = collection.query(
        query_embeddings=[embedding.tolist()],
        n_results=min(top_k, count),
        include=["documents", "metadatas", "distances"],
    )
    results = []
    for identifier, text, metadata, distance in zip(
        matches["ids"][0], matches["documents"][0],
        matches["metadatas"][0], matches["distances"][0],
    ):
        metadata = metadata or {}
        results.append({
            "id": identifier,
            "similarity_score": 1.0 - float(distance),
            "distance": float(distance),
            "text": text,
            "filename": metadata.get("filename"),
            "pages": _pages(metadata),
            "chunk_id": metadata.get("chunk_id"),
            "document_id": metadata.get("document_id"),
        })
    results.sort(key=lambda result: result["distance"])
    for rank, result in enumerate(results, 1):
        result["rank"] = rank
    return results
