import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

# Permettre le lancement depuis la racine avec python src/vectorization/...
ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from src.chunking.chunker import chunk_text
from src.embedding.onnx_embedder import OnnxEmbedder


def pdf_page_ranges(document):
    """Retourne les positions des pages seulement si le texte correspond exactement."""
    if document["format"] != "pdf":
        return []
    pages = document.get("pages", [])
    # Ne pas deviner les pages si le texte global a été transformé autrement.
    if "\n\n".join(page["text"] for page in pages) != document["text"]:
        return []
    ranges = []
    offset = 0
    for page in pages:
        end = offset + len(page["text"])
        ranges.append((offset, end, page["page"]))
        offset = end + 2
    return ranges


def build_embeddings(documents, embedder, theme):
    """Traite les documents sans interrompre le corpus en cas d'erreur isolée."""
    chunks = []
    errors = []
    processed = 0
    generated = 0
    for document in documents:
        context = {
            "document_id": document.get("id"),
            "filename": document.get("filename"),
        }
        try:
            common = {
                "document_id": document["id"],
                "filename": document["filename"],
                "format": document["format"],
                "source_path": document["source_path"],
            }
            document_chunks = chunk_text(document["text"], chunk_size=500, overlap=100)
            page_ranges = pdf_page_ranges(document)
        except Exception as error:
            errors.append({**context, "stage": "document", "error": str(error)})
            continue

        generated += len(document_chunks)
        complete = True
        for chunk in document_chunks:
            try:
                vector = np.asarray(embedder.embed_text(chunk["text"]), dtype=np.float32)
                if vector.shape != (384,) or not np.isfinite(vector).all():
                    raise ValueError("Embedding invalide: 384 valeurs finies sont requises.")
                if not np.isclose(np.linalg.norm(vector), 1.0, atol=1e-5):
                    raise ValueError("L'embedding n'est pas normalisé L2.")
                record = {
                    **chunk,
                    **common,
                    "chunk_id": len(chunks) + 1,
                    "document_chunk_id": chunk["chunk_id"],
                    "embedding": vector.tolist(),
                }
                # Un chunk peut recouvrir plusieurs pages vérifiées.
                pages = [
                    number for start, end, number in page_ranges
                    if start < chunk["end_char"] and end > chunk["start_char"]
                ]
                if pages:
                    record["pages"] = pages
                chunks.append(record)
            except Exception as error:
                complete = False
                errors.append({
                    **context, "stage": "chunk",
                    "document_chunk_id": chunk["chunk_id"], "error": str(error),
                })
        if complete:
            processed += 1

    result = {
        "metadata": {
            "theme": theme,
            "model": embedder.model_name,
            "backend": "ONNX Runtime",
            "provider": "CPUExecutionProvider",
            "embedding_dimension": 384,
            "chunk_size": 500,
            "overlap": 100,
            "document_count": len(documents),
            "chunk_count": len(chunks),
        },
        "chunks": chunks,
        "errors": errors,
    }
    return result, processed, generated


def main():
    parser = argparse.ArgumentParser(description="Vectorisation locale du corpus avec ONNX.")
    parser.add_argument(
        "--test-one", action="store_true",
        help="Tester un seul document en mémoire, sans créer de fichier de sortie.",
    )
    args = parser.parse_args()
    source = ROOT / "src/output/corpus_clean.json"
    output = ROOT / "src/output/corpus_chunks_embeddings.json"
    with source.open(encoding="utf-8") as stream:
        corpus = json.load(stream)
    documents = corpus["documents"]
    if args.test_one:
        documents = documents[:1]
        if not documents:
            raise ValueError("Le corpus ne contient aucun document à tester.")

    # Le tokenizer et le modèle sont chargés exclusivement depuis le cache local.
    os.environ["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "1"
    embedder = OnnxEmbedder()
    result, processed, generated = build_embeddings(
        documents, embedder, corpus["metadata"]["theme"],
    )
    if args.test_one:
        # Vérifier aussi la sérialisation avant d'autoriser le traitement complet.
        result = json.loads(json.dumps(result, ensure_ascii=False, allow_nan=False))
        if result["errors"] or not result["chunks"] or processed != 1:
            raise RuntimeError(f"Échec du test sur un document: {result['errors']}")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")

    print(f"Documents chargés : {len(documents)}")
    print(f"Documents traités : {processed}")
    print(f"Chunks générés : {generated}")
    print(f"Embeddings générés : {len(result['chunks'])}")
    print(f"Erreurs : {len(result['errors'])}")
    print("Dimension embeddings : 384")
    if not args.test_one:
        print("Fichier généré : src/output/corpus_chunks_embeddings.json")


if __name__ == "__main__":
    main()
