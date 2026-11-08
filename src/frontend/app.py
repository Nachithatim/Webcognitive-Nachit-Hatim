"""Interface locale : tous les échanges passent par FastAPI."""

import json
import math
from pathlib import Path

import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000/chat"

st.set_page_config(page_title="WebCognitive Engine", page_icon="📚")
st.title("WebCognitive Engine")
st.caption("RGPD et protection des données personnelles")


def show_chat():
    st.write("Posez une question aux documents du corpus RGPD.")

    with st.form("question_form"):
        question = st.text_area("Votre question", placeholder="Qu'est-ce qu'une donnée personnelle ?")
        top_k = st.number_input("Nombre de passages recherchés", min_value=1, max_value=20, value=5, step=1)
        submitted = st.form_submit_button("Poser la question", type="primary")

    if submitted:
        st.session_state.pop("rag_result", None)
        if not question.strip():
            st.warning("Saisissez une question non vide.")
        elif type(top_k) is not int or not 1 <= top_k <= 20:
            st.error("Le nombre de passages doit être un entier entre 1 et 20.")
        else:
            try:
                with st.spinner("Recherche et rédaction de la réponse locale…"):
                    with requests.Session() as session:
                        session.trust_env = False
                        response = session.post(
                            API_URL,
                            json={"question": question.strip(), "top_k": top_k},
                            timeout=(5, 200), allow_redirects=False,
                        )
                    if response.status_code != 200:
                        try:
                            detail = response.json().get("detail", "")
                        except ValueError:
                            detail = ""
                        message = detail if isinstance(detail, str) else "La requête a été refusée."
                        st.error(f"Erreur HTTP {response.status_code} : {message or 'Service indisponible.'}")
                    else:
                        result = response.json()
                        if (
                            not isinstance(result, dict)
                            or not isinstance(result.get("answer"), str)
                            or not result["answer"].strip()
                            or not isinstance(result.get("sources"), list)
                            or not all(isinstance(source, dict) for source in result["sources"])
                        ):
                            raise ValueError("Réponse API invalide.")
                        st.session_state["rag_result"] = result
            except requests.Timeout:
                st.error("Délai dépassé : FastAPI ou Ollama met trop de temps à répondre.")
            except requests.ConnectionError:
                st.error("FastAPI est indisponible. Vérifiez son lancement sur 127.0.0.1:8000.")
            except requests.RequestException:
                st.error("Impossible de communiquer avec FastAPI.")
            except (ValueError, TypeError):
                st.error("FastAPI a retourné une réponse invalide.")

    if "rag_result" in st.session_state:
        result = st.session_state["rag_result"]
        st.subheader("Réponse")
        st.write(result["answer"])
        st.subheader("Sources fournies au modèle")
        st.caption("Les scores mesurent la proximité sémantique, sans garantir la justesse de la réponse.")
        if not result["sources"]:
            st.info("Aucune source retournée par l'API.")
        for index, source in enumerate(result["sources"], 1):
            with st.expander(f"Source {index} — {source.get('filename') or 'Fichier non renseigné'}"):
                st.text(f"Fichier : {source.get('filename') or 'non renseigné'}")
                pages = source.get("pages", [])
                pages = [p for p in pages if type(p) is int and p > 0] if isinstance(pages, list) else []
                st.text("Pages : " + (", ".join(map(str, pages)) if pages else "indisponibles"))
                score = source.get("similarity_score")
                st.text(f"Similarité : {score:.4f}" if type(score) in (int, float) else "Similarité : indisponible")
                st.text(f"Chunk ID : {source.get('chunk_id', 'non renseigné')}")


def show_analysis():
    """Afficher les statistiques existantes sans appeler le service RAG."""
    path = Path(__file__).resolve().parents[1] / "output" / "analytics_summary.json"
    try:
        with path.open(encoding="utf-8") as stream:
            summary = json.load(stream)
        validate_analytics(summary)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        st.error(f"Analyse du corpus indisponible : fichier analytics_summary.json absent ou invalide. {exc}")
        return

    import plotly.graph_objects as go

    st.header("Analyse du corpus")
    columns = st.columns(4)
    columns[0].metric("Documents", summary["documents_total"])
    columns[1].metric("Chunks", summary["chunks_total"])
    columns[2].metric("Taille moyenne d'un document", f"{summary['document_characters']['mean']:,.2f} caractères")
    columns[3].metric("Taille moyenne d'un chunk", f"{summary['chunk_characters']['mean']:,.2f} caractères")

    formats = summary["formats"]
    figure = go.Figure(go.Bar(x=[name.upper() for name in formats], y=list(formats.values())))
    figure.update_layout(title="Répartition des documents par format",
                         xaxis_title="Format", yaxis_title="Nombre de documents")
    st.plotly_chart(figure, width="stretch")

    documents = sorted(summary["top_documents_by_chunks"], key=lambda item: item["chunks"], reverse=True)[:10]
    figure = go.Figure(go.Bar(x=[item["chunks"] for item in documents],
                             y=[item["filename"] for item in documents], orientation="h"))
    figure.update_layout(title="Documents contenant le plus de chunks",
                         xaxis_title="Nombre de chunks", yaxis_title="Document",
                         yaxis=dict(autorange="reversed"), height=550)
    st.plotly_chart(figure, width="stretch")

    keywords = sorted(summary["keyword_frequencies"].items(), key=lambda item: item[1], reverse=True)
    figure = go.Figure(go.Bar(x=[word for word, count in keywords], y=[count for word, count in keywords]))
    figure.update_layout(title="Fréquence des mots-clés dans le corpus",
                         xaxis_title="Mot-clé", yaxis_title="Fréquence")
    st.plotly_chart(figure, width="stretch")

    st.subheader("Statistiques des chunks")
    sizes = summary["chunk_characters"]
    st.write(f"Taille minimale : {sizes['min']} caractères")
    st.write(f"Taille maximale : {sizes['max']} caractères")
    st.write(f"Taille moyenne : {sizes['mean']:.2f} caractères")

    st.subheader("Observations")
    dominant = max(formats, key=formats.get)
    share = formats[dominant] / summary["documents_total"]
    description = "majoritaire" if share > 0.5 else "le plus représenté"
    st.write(f"Le format {dominant.upper()} est {description} : {formats[dominant]} documents ({share:.1%} du corpus).")
    if documents:
        first = documents[0]
        st.write(f"Le document {first['filename']} contient le plus de chunks : {first['chunks']}.")
    if keywords:
        st.write("Expressions les plus fréquentes : " + "; ".join(f'« {word} » ({count})' for word, count in keywords[:2]) + ".")


def validate_analytics(summary):
    """Rejeter les données manquantes ou incohérentes avant l'affichage."""
    def number(value):
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError("Statistique numérique invalide")

    for key in ("documents_total", "chunks_total"):
        number(summary[key])
        if type(summary[key]) is not int:
            raise ValueError("Effectif non entier")
    if summary["documents_total"] == 0:
        raise ValueError("Corpus vide")
    formats = summary["formats"]
    if not isinstance(formats, dict) or set(formats) != {"pdf", "html", "docx", "txt"}:
        raise ValueError("Formats invalides")
    for value in formats.values():
        number(value)
        if type(value) is not int:
            raise ValueError("Effectif de format non entier")
    if sum(formats.values()) != summary["documents_total"]:
        raise ValueError("Répartition des formats incohérente")
    for key in ("document_characters", "chunk_characters"):
        sizes = summary[key]
        for field in ("mean", "min", "max"):
            number(sizes[field])
        if not sizes["min"] <= sizes["mean"] <= sizes["max"]:
            raise ValueError("Tailles incohérentes")
    if not isinstance(summary["top_documents_by_chunks"], list):
        raise ValueError("Classement invalide")
    for document in summary["top_documents_by_chunks"]:
        if not isinstance(document["filename"], str):
            raise ValueError("Nom de document invalide")
        number(document["chunks"])
    if not isinstance(summary["keyword_frequencies"], dict):
        raise ValueError("Fréquences invalides")
    for word, count in summary["keyword_frequencies"].items():
        if not isinstance(word, str):
            raise ValueError("Mot-clé invalide")
        number(count)


mode = st.sidebar.radio("Mode", ["Chat RGPD", "Analyse du corpus"])
if mode == "Chat RGPD":
    show_chat()
else:
    show_analysis()
