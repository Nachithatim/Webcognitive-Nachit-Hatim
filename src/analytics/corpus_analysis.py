"""Analyse locale, en lecture seule, des documents et des chunks existants."""

import json
import re
from pathlib import Path
from statistics import mean


OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"
KEYWORDS = (
    "consentement", "données personnelles", "CNIL", "effacement",
    "rectification", "portabilité", "opposition", "violation", "AIPD",
    "DPO", "responsable du traitement", "sous-traitant",
)


def character_statistics(records):
    """Mesurer le texte réel en caractères, espaces compris."""
    sizes = [len(record["text"]) for record in records]
    return {"mean": mean(sizes) if sizes else 0,
            "min": min(sizes, default=0), "max": max(sizes, default=0)}


def analyze_corpus(documents, chunks):
    """Compter les expressions entières, sans casse, dans chaque document."""
    formats = dict.fromkeys(("pdf", "html", "docx", "txt"), 0)
    counts = {document["id"]: 0 for document in documents}
    if len(counts) != len(documents):
        raise ValueError("Identifiants de documents dupliqués")
    for document in documents:
        formats[document["format"].lower()] += 1
    for chunk in chunks:
        counts[chunk["document_id"]] += 1
    ranking = sorted(
        ({"document_id": document["id"], "filename": document["filename"],
          "chunks": counts[document["id"]]} for document in documents),
        key=lambda item: (-item["chunks"], item["filename"]),
    )
    frequencies = {}
    for keyword in KEYWORDS:
        pattern = re.compile(r"(?<!\w)" + re.escape(keyword) + r"(?!\w)",
                             re.IGNORECASE)
        frequencies[keyword] = sum(
            len(pattern.findall(document["text"])) for document in documents
        )
    return {
        "documents_total": len(documents), "chunks_total": len(chunks),
        "formats": formats,
        "document_characters": character_statistics(documents),
        "chunk_characters": character_statistics(chunks),
        "chunks_per_document": {str(key): value for key, value in counts.items()},
        "top_documents_by_chunks": ranking[:10],
        "keyword_frequencies": frequencies,
    }


def validate_summary(summary):
    """Vérifier les effectifs attendus et toutes les valeurs numériques."""
    if summary["documents_total"] != 30 or summary["chunks_total"] != 6071:
        raise ValueError("Effectifs attendus : 30 documents et 6071 chunks")
    if sum(summary["formats"].values()) != 30:
        raise ValueError("La somme des formats doit être égale à 30")
    if sum(summary["chunks_per_document"].values()) != summary["chunks_total"]:
        raise ValueError("Répartition des chunks incohérente")

    def check_nonnegative(value):
        if isinstance(value, dict):
            for child in value.values():
                check_nonnegative(child)
        elif isinstance(value, list):
            for child in value:
                check_nonnegative(child)
        elif isinstance(value, (int, float)) and value < 0:
            raise ValueError("Valeur négative dans le résumé")

    check_nonnegative(summary)


def main():
    """Écrire uniquement analytics_summary.json après validation."""
    with (OUTPUT_DIR / "corpus_clean.json").open(encoding="utf-8") as stream:
        documents = json.load(stream)["documents"]
    with (OUTPUT_DIR / "corpus_chunks_embeddings.json").open(encoding="utf-8") as stream:
        chunks = json.load(stream)["chunks"]
    summary = analyze_corpus(documents, chunks)
    validate_summary(summary)
    destination = OUTPUT_DIR / "analytics_summary.json"
    with destination.open("w", encoding="utf-8") as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    with destination.open(encoding="utf-8") as stream:
        restored = json.load(stream)
    validate_summary(restored)
    if restored != summary:
        raise ValueError("Le résumé relu diffère du résultat calculé")


if __name__ == "__main__":
    main()
