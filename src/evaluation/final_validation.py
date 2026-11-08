"""Validation non destructive : python -m src.evaluation.final_validation."""

import hashlib
import importlib
import json
import math
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import requests

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "src/output"
DB = ROOT / "data/chromadb"
REPORT = OUTPUT / "final_validation_report.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def fingerprints():
    paths = list((ROOT / "corpus").rglob("*")) + list(DB.rglob("*"))
    paths += [OUTPUT / name for name in (
        "corpus_clean.json", "corpus_chunks_embeddings.json", "analytics_summary.json")]
    result = {}
    for path in paths:
        if path.is_file():
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            result[str(path.relative_to(ROOT))] = digest.hexdigest()
    return result


def valid_results(results):
    require(isinstance(results, list) and bool(results), "Aucun résultat")
    for source in results:
        score = source.get("similarity_score")
        require(type(score) in (int, float) and math.isfinite(score)
                and -1.000001 <= score <= 1.000001, "Score invalide")
        require(bool(source.get("filename")), "Source sans fichier")


def search_snapshot(database, destination):
    """Processus isolé : seule la copie temporaire est ouverte par ChromaDB."""
    import chromadb
    from chromadb.config import Settings

    search = importlib.import_module("src.search.semantic_search")
    client = chromadb.PersistentClient(
        path=str(database), settings=Settings(anonymized_telemetry=False))
    collection = client.get_collection("rgpd_corpus", embedding_function=None)
    require(collection.count() == 6071, "Effectif ChromaDB incorrect")
    require(collection.configuration.get("hnsw", {}).get("space") == "cosine",
            "Distance ChromaDB incorrecte")
    questions = re.findall(r"^\*\*Question :\*\*\s*(.+)$",
                          (ROOT / "docs/questions_validation.md").read_text(encoding="utf-8"), re.M)
    require(bool(questions), "Aucune question de validation")
    results = []
    with patch.object(search, "get_collection", return_value=collection):
        for question in questions:
            item = {"question": question, "results_count": 0,
                    "best_source": None, "best_score": None, "status": "ERREUR"}
            try:
                matches = search.semantic_search(question, top_k=5)
                item["results_count"] = len(matches)
                valid_results(matches)
                item.update(best_source=matches[0]["filename"],
                            best_score=matches[0]["similarity_score"], status="OK")
            except Exception as exc:
                item["error"] = str(exc)
            results.append(item)
    destination.write_text(json.dumps({"collection": collection.name,
        "chunks": collection.count(), "questions": results}, ensure_ascii=False, indent=2), encoding="utf-8")


def services(question):
    """Tester les services présents, sans démarrer de serveur ni appeler /index."""
    result = {"fastapi": "SERVICE NON DÉMARRÉ", "ollama": "NON DÉMARRÉ",
              "rag": "NON TESTÉ", "endpoints": {}}
    with requests.Session() as session:
        session.trust_env = False
        try:
            response = session.get("http://127.0.0.1:8000/", timeout=5)
        except requests.ConnectionError:
            response = None
        except requests.RequestException as exc:
            result.update(fastapi="ERREUR", api_error=str(exc))
            response = None
        if response is not None:
            result["fastapi"] = "OK"
            for route in ("/", "/health", "/stats", "/search"):
                try:
                    response = session.get("http://127.0.0.1:8000" + route,
                        params={"q": question, "top_k": 5} if route == "/search" else None,
                        timeout=(5, 60), allow_redirects=False)
                    response.raise_for_status()
                    payload = response.json()
                    if route == "/":
                        require(payload["status"] == "ok", "Accueil invalide")
                    elif route in ("/health", "/stats"):
                        require(payload["collection"] == "rgpd_corpus", "Collection API incorrecte")
                        require(payload.get("chunks", payload.get("stored_chunks")) == 6071,
                                "Effectif API incorrect")
                    else:
                        valid_results(payload["results"])
                    result["endpoints"][route] = "OK"
                except Exception as exc:
                    result["endpoints"][route] = str(exc)
                    result["fastapi"] = "ERREUR"
        try:
            response = session.get("http://127.0.0.1:11434/api/tags", timeout=5)
            response.raise_for_status()
            require(any(model.get("name") == "llama3.2:3b"
                        for model in response.json()["models"]), "Modèle llama3.2:3b absent")
            result["ollama"] = "OK"
        except requests.ConnectionError:
            pass
        except Exception as exc:
            result.update(ollama="ERREUR", ollama_error=str(exc))
        if result["fastapi"] == "OK" and result["ollama"] == "OK":
            try:
                response = session.post("http://127.0.0.1:8000/chat",
                    json={"question": question, "top_k": 5}, timeout=(5, 210), allow_redirects=False)
                response.raise_for_status()
                payload = response.json()
                require(isinstance(payload["answer"], str) and payload["answer"].strip(), "Réponse vide")
                require(payload["model"] == "llama3.2:3b", "Modèle RAG incorrect")
                valid_results(payload["sources"])
                result.update(rag="OK", chat_response=payload)
            except Exception as exc:
                result.update(rag="ERREUR", rag_error=str(exc))
    return result


def main():
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "checks": {},
              "questions": [], "errors": [], "scope": "Technique ; pertinence et réponses à vérifier humainement"}

    def check(name, operation):
        try:
            operation()
            report["checks"][name] = "OK"
        except Exception as exc:
            report["checks"][name] = "ERREUR"
            report["errors"].append(f"{name}: {type(exc).__name__}: {exc}")

    before = fingerprints()

    def artifacts():
        documents = load(OUTPUT / "corpus_clean.json")
        chunks = load(OUTPUT / "corpus_chunks_embeddings.json")
        require(len(documents["documents"]) == 30 and not documents["errors"], "Documents invalides")
        require(len(chunks["chunks"]) == 6071 and not chunks["errors"], "Chunks invalides")
        for chunk in chunks["chunks"]:
            vector = chunk["embedding"]
            require(len(vector) == 384 and all(type(v) in (int, float) and math.isfinite(v)
                    for v in vector), "Embedding invalide")
        report.update(documents=30, chunks=6071, embedding_dimension=384)
        from src.analytics.corpus_analysis import analyze_corpus, validate_summary
        summary = load(OUTPUT / "analytics_summary.json")
        validate_summary(summary)
        require(summary == analyze_corpus(documents["documents"], chunks["chunks"]), "Résumé incohérent")

    check("artifacts_and_analytics", artifacts)

    def structure():
        files = ["README.md", "requirements.txt", ".gitignore", "docs/questions_validation.md",
                 "docs/chunking_evaluation.md", "src/main.py", "src/preprocessing/cleaner.py",
                 "src/chunking/chunker.py", "src/embedding/onnx_embedder.py",
                 "src/vectorization/build_embeddings.py", "src/vectorstore/vector_store.py",
                 "src/api/main.py", "src/search/semantic_search.py", "src/rag/rag_pipeline.py",
                 "src/frontend/app.py", "src/analytics/corpus_analysis.py"]
        require(all((ROOT / path).is_file() for path in files), "Fichier essentiel absent")
        for folder in ("corpus", "docs", "data", "src/output"):
            require((ROOT / folder).is_dir(), f"Dossier absent : {folder}")
        for path in (ROOT / "src").rglob("*.py"):
            compile(path.read_text(encoding="utf-8"), str(path), "exec")

    check("structure_and_syntax", structure)

    def parsing():
        for document in load(OUTPUT / "corpus_clean.json")["documents"]:
            fmt = document["format"]
            parser = importlib.import_module(f"src.parsers.{fmt}_parser")
            parsed = getattr(parser, f"parse_{fmt}")(ROOT / document["source_path"])
            require(bool(parsed["text"].strip()), f"Parsing vide : {document['filename']}")
        from src.preprocessing.cleaner import clean_text
        require(clean_text("  Données\t personnelles  ") == "Données personnelles", "Nettoyage incorrect")
        from src.chunking.chunker import chunk_text
        for document in load(OUTPUT / "corpus_clean.json")["documents"]:
            chunks = chunk_text(document["text"], 500, 100)
            require(bool(chunks) and all(c["text"] == document["text"][c["start_char"]:c["end_char"]]
                    and 0 < len(c["text"]) <= 500 for c in chunks), "Découpage invalide")

    check("parsing_preprocessing_chunking_in_memory", parsing)

    def retrieval():
        require((DB / "chroma.sqlite3").is_file(), "Base ChromaDB absente")
        with tempfile.TemporaryDirectory(prefix="webcognitive_validation_") as temporary:
            directory = Path(temporary)
            snapshot = directory / "chromadb"
            shutil.copytree(DB, snapshot)
            with closing(sqlite3.connect((DB / "chroma.sqlite3").as_uri() + "?mode=ro", uri=True)) as source:
                with closing(sqlite3.connect(snapshot / "chroma.sqlite3")) as target:
                    source.backup(target)
            result = directory / "search.json"
            worker = subprocess.run([sys.executable, "-m", "src.evaluation.final_validation",
                "--snapshot", str(snapshot), str(result)], cwd=ROOT, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=240)
            require(worker.returncode == 0, worker.stderr[-3000:])
            report.update(load(result))
            require(all(q["status"] == "OK" for q in report["questions"]), "Recherche en échec")

    check("chromadb_and_semantic_search", retrieval)

    def frontend():
        from streamlit.testing.v1 import AppTest
        test = AppTest.from_file(str(ROOT / "src/frontend/app.py")).run(timeout=30)
        require(not test.exception and bool(test.text_area), "Mode chat inaccessible")
        test.sidebar.radio[0].set_value("Analyse du corpus").run(timeout=30)
        require(not test.exception and not test.error, "Mode analyse en échec")
        require([metric.value for metric in test.metric[:2]] == ["30", "6071"], "Indicateurs incorrects")
        figures = [json.loads(chart.proto.spec) for chart in test.get("plotly_chart")]
        summary = load(OUTPUT / "analytics_summary.json")
        require(len(figures) == 3, "Graphiques manquants")
        require(figures[0]["data"][0]["y"] == list(summary["formats"].values()), "Formats incorrects")
        require(figures[1]["data"][0]["x"] == [d["chunks"] for d in summary["top_documents_by_chunks"]], "Top 10 incorrect")
        require(figures[2]["data"][0]["y"] == sorted(summary["keyword_frequencies"].values(), reverse=True), "Mots-clés incorrects")
        with patch("json.load", side_effect=ValueError("JSON invalide (test)")):
            test.run()
            require(bool(test.error) and not test.exception, "Erreur JSON non gérée")
            test.sidebar.radio[0].set_value("Chat RGPD").run()
            require(not test.exception and bool(test.text_area), "Chat dépendant des statistiques")

    check("streamlit_and_dataviz", frontend)
    question = report["questions"][0]["question"] if report["questions"] else "Qu'est-ce qu'une donnée personnelle ?"
    report["services"] = services(question)
    check("protected_files_unchanged", lambda: require(before == fingerprints(), "Fichiers protégés modifiés"))
    report["questions_passed"] = sum(q["status"] == "OK" for q in report["questions"])
    report["questions_total"] = len(report["questions"])
    report["status"] = "OK" if not report["errors"] and "ERREUR" not in (
        report["services"][key] for key in ("fastapi", "ollama", "rag")) else "ERREUR"
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    require(load(REPORT) == report, "Rapport JSON illisible")
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0 if report["status"] == "OK" else 1


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--snapshot":
        search_snapshot(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        sys.exit(main())
