import json
import os
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from src.chunking.chunker import chunk_text
from src.embedding.onnx_embedder import OnnxEmbedder


SAMPLE = (
    "01_guide_securite_donnees_CNIL_2024.pdf",
    "02_rgpd_reglement_ue_2016_679.pdf",
    "03_guide_rgpd_developpeur_CNIL.html",
)
CONFIGURATIONS = (("A", 300, 50), ("B", 500, 100), ("C", 800, 150))
QUESTIONS = (
    "Dans quel délai une violation de données présentant un risque doit-elle être notifiée à la CNIL ?",
    "Qu'est-ce qu'une donnée à caractère personnel selon le RGPD ?",
    "Quelle approche permet d'intégrer la protection des données dès la conception d'un projet informatique ?",
)


def validate_vector(vector):
    """Vérifier les dimensions, les valeurs finies et la normalisation."""
    vector = np.asarray(vector, dtype=np.float32)
    if vector.shape != (384,) or not np.isfinite(vector).all():
        raise ValueError("Le vecteur doit contenir 384 valeurs finies.")
    if not np.isclose(np.linalg.norm(vector), 1.0, atol=1e-5):
        raise ValueError("Le vecteur doit être normalisé L2.")
    return vector


def evaluate(documents, embedder):
    results = []
    errors = []
    for name, size, overlap in CONFIGURATIONS:
        started = perf_counter()
        chunks = []
        vectors = []
        lengths = []
        for document in documents:
            try:
                pieces = chunk_text(document["text"], size, overlap)
            except Exception as error:
                errors.append(f"{name} / {document['filename']}: {error}")
                continue
            lengths.extend(piece["character_count"] for piece in pieces)
            for piece in pieces:
                try:
                    vector = validate_vector(embedder.embed_text(piece["text"]))
                    chunks.append({**piece, "filename": document["filename"]})
                    vectors.append(vector)
                except Exception as error:
                    errors.append(f"{name} / {document['filename']} / chunk {piece['chunk_id']}: {error}")

        matches = []
        if vectors:
            matrix = np.stack(vectors)
            for question in QUESTIONS:
                try:
                    # Générer une question par configuration et calculer le cosinus.
                    query = validate_vector(embedder.embed_text(question))
                    scores = (matrix @ query) / (
                        np.linalg.norm(matrix, axis=1) * np.linalg.norm(query)
                    )
                    index = int(np.argmax(scores))
                    matches.append({
                        "question": question, "score": float(scores[index]),
                        "chunk": chunks[index],
                    })
                except Exception as error:
                    errors.append(f"{name} / question {question}: {error}")

        results.append({
            "name": name, "size": size, "overlap": overlap,
            "chunk_count": len(lengths),
            "mean": float(np.mean(lengths)) if lengths else 0,
            "min": min(lengths, default=0), "max": max(lengths, default=0),
            "embedding_count": len(vectors), "dimension": 384 if vectors else 0,
            "seconds": perf_counter() - started, "matches": matches,
        })
    return results, errors


def render_report(results, errors, load_seconds):
    lines = [
        "# Évaluation des configurations de chunking", "",
        "Échantillon : les trois documents ci-dessous, dans leur intégralité, "
        "lus depuis `src/output/corpus_clean.json`.", "",
        *[f"- `{filename}`" for filename in SAMPLE], "",
        "Modèle : `sentence-transformers/all-MiniLM-L6-v2`, "
        "ONNX Runtime, `CPUExecutionProvider`. Inférence locale, sans PyTorch.", "",
        "| Configuration | Taille / overlap | Chunks | Moyenne (car.) | Min | Max | Embeddings de chunks | Dimension | Temps (s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for result in results:
        lines.append(
            f"| {result['name']} | {result['size']} / {result['overlap']} "
            f"| {result['chunk_count']} | {result['mean']:.1f} | {result['min']} "
            f"| {result['max']} | {result['embedding_count']} | {result['dimension']} "
            f"| {result['seconds']:.2f} |"
        )
    lines.extend([
        "", "Les temps mesurés incluent le chunking, les embeddings des chunks, "
        "les trois embeddings de questions et la recherche en mémoire. "
        "Ils excluent la lecture du corpus, le chargement initial du modèle et l'export.", "",
        f"Chargement initial du modèle : {load_seconds:.2f} s. Une seule mesure "
        "par configuration, dans l'ordre A, B, C ; les temps restent indicatifs.", "",
        "Le nombre d'embeddings du tableau compte uniquement les chunks ; "
        "trois embeddings de questions sont également générés par configuration.", "",
        "## Résultats des questions", "",
    ])
    for index, question in enumerate(QUESTIONS):
        lines.extend([f"### Question {index + 1}", "", question, ""])
        for result in results:
            match = next((m for m in result["matches"] if m["question"] == question), None)
            if match is None:
                lines.extend([f"Configuration {result['name']} : aucun résultat disponible.", ""])
                continue
            lines.extend([
                f"**Configuration {result['name']} — score {match['score']:.6f}**", "",
                f"Source : `{match['chunk']['filename']}`", "",
                "Meilleur chunk :", "",
                "```text", match["chunk"]["text"], "```", "",
            ])
    lines.extend([
        "## Configuration retenue", "",
        "Nous conservons B : `chunk_size=500`, `overlap=100`. "
        "Cette configuration offre un compromis entre contexte et nombre de vecteurs. "
        "Ces trois questions sur un échantillon restreint ne démontrent pas à elles seules "
        "un avantage net d'une autre configuration. Un score cosinus plus élevé "
        "ne garantit pas que le passage répond mieux à la question.", "",
        "Lecture des résultats : A retrouve explicitement les 72 heures pour la "
        "question 1 ; C retrouve aussi ce délai, tandis que B retourne un passage "
        "général sans délai. Pour la question 2, aucun meilleur chunk ne donne "
        "la définition demandée. Pour la question 3, les trois configurations "
        "retrouvent la protection dès la conception, avec davantage de contexte "
        "pour B et C. A améliore donc la première recherche, sans démontrer "
        "une amélioration globale suffisante pour remplacer B.", "",
        "Le tokenizer existant tronque à 256 tokens : un chunk de 800 caractères "
        "peut dépasser cette limite selon son contenu. Les paramètres du pipeline "
        "et du modèle n'ont pas été modifiés.", "",
        "## Erreurs", "",
        *([f"- {error}" for error in errors] if errors else ["Aucune erreur rencontrée."]), "",
    ])
    return "\n".join(lines)


def main():
    os.environ["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "1"
    with (ROOT / "src/output/corpus_clean.json").open(encoding="utf-8") as stream:
        corpus = json.load(stream)
    by_name = {document["filename"]: document for document in corpus["documents"]}
    documents = [by_name[filename] for filename in SAMPLE]
    started = perf_counter()
    embedder = OnnxEmbedder()
    load_seconds = perf_counter() - started
    results, errors = evaluate(documents, embedder)
    report = render_report(results, errors, load_seconds)
    output = ROOT / "docs/chunking_evaluation.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
