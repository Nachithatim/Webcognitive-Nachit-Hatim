"""Interface locale : tous les échanges passent par FastAPI."""

import json
import math
from html import escape
from pathlib import Path
from textwrap import wrap

import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000/chat"

st.set_page_config(page_title="WebCognitive Engine", page_icon="📚", layout="wide")


def inject_custom_css():
    st.markdown("""
    <style>
    :root { --ink: #0f172a; --muted: #475569; --line: #e2e8f0; --blue: #2563eb; }
    .stApp { background: #f8fafc; color: var(--ink); }
    [data-testid="stHeader"] { background: transparent; }
    .block-container { max-width: 1360px; padding: 2rem 2rem .75rem; }
    h1, h2, h3, p, label, input, textarea, button {
        font-family: "Segoe UI", Arial, sans-serif;
    }
    h2, h3 { color: var(--ink); letter-spacing: -.025em; }
    .stApp h3 { font-size: 1.15rem; font-weight: 700; }
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
        color: var(--muted); font-size: .85rem; line-height: 1.5;
    }
    [data-testid="stWidgetLabel"] p { color: var(--ink); font-weight: 600; }
    [data-testid="stSidebar"] { background: #fff; border-right: 1px solid var(--line); }
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] { padding-top: 1rem; }
    .sidebar-brand { color: #1d4ed8; font-size: 1.08rem; font-weight: 750; }
    .sidebar-subtitle { color: var(--muted); font-size: .85rem; margin: .35rem 0 1.3rem; }
    [data-testid="stSidebar"] [role="radiogroup"] { gap: .5rem; }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        background: #f8fafc; border: 1px solid var(--line); border-radius: 12px;
        padding: .65rem .8rem; width: 100%; color: var(--ink);
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
        background: #eff6ff; border-color: #2563eb; color: #1d4ed8;
    }
    [data-testid="stRadioOption"][data-selected="true"] > div > div:first-child {
        background-color: #2563eb; border-color: #2563eb;
    }
    .hero { background: linear-gradient(120deg, #1d4ed8 0%, #4f46e5 55%, #7c3aed 100%);
        color: #fff; border-radius: 22px; padding: 1.2rem 1.5rem;
        box-shadow: 0 5px 16px #1d4ed814; }
    .hero h1 { color: #fff; font-size: clamp(1.5rem, 2.5vw, 2rem);
        font-weight: 750; letter-spacing: -.035em; line-height: 1.2; margin: 0; padding: 0; }
    .hero p { color: #fff; font-size: .95rem; margin: .4rem 0; line-height: 1.5; }
    .hero-stack { color: #fff; font-size: .8rem; line-height: 1.5; }
    .badges { display: flex; flex-wrap: wrap; gap: .45rem; margin-top: .8rem; }
    .badge { color: #fff; border: 1px solid #ffffff66; background: #ffffff12;
        border-radius: 999px; padding: .2rem .65rem; font-size: .78rem; font-weight: 600; }
    .section-intro { margin: .3rem 0 .4rem; }
    .section-intro h2 { font-size: 1.35rem; font-weight: 750; margin: 0 0 .25rem; padding: 0; }
    .section-intro p { color: var(--ink); font-size: .95rem; margin: 0; line-height: 1.5; }
    .section-intro .intro-note { color: var(--muted); font-size: .82rem; margin-top: .2rem; }
    .st-key-question_card, .st-key-answer_card, .st-key-observations_card {
        background: #fff; border: 1px solid var(--line); border-radius: 18px;
        padding: 1.1rem 1.25rem; box-shadow: 0 2px 8px #0f172a06;
    }
    .st-key-question_card [data-testid="stVerticalBlock"] { gap: .65rem; }
    .st-key-answer_card { border-left: 4px solid #4f46e5; }
    [data-testid="stTextArea"] textarea {
        background: #fff; color: var(--ink); border-radius: 10px;
        min-height: 90px; line-height: 1.6; font-size: .95rem;
    }
    [data-testid="stTextArea"] textarea::placeholder { color: #475569; opacity: 1; }
    [data-testid="stNumberInput"] input { color: var(--ink); background: #fff; }
    textarea:focus-visible, input:focus-visible, button:focus-visible,
    [role="radiogroup"] label:focus-within {
        outline: 3px solid #2563eb !important; outline-offset: 3px;
    }
    [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
        background: linear-gradient(120deg, #1d4ed8, #6d28d9); color: #fff;
        border: 0; border-radius: 10px; min-height: 2.8rem; padding: .55rem 1.5rem;
        font-weight: 650; box-shadow: 0 3px 8px #1d4ed818;
    }
    [data-testid="stBaseButton-primary"]:hover,
    [data-testid="stBaseButton-primaryFormSubmit"]:hover {
        background: linear-gradient(120deg, #1e40af, #5b21b6); color: #fff;
    }
    .topk-hint { color: #1d4ed8; background: #eff6ff; border: 1px solid #dbeafe;
        border-radius: 8px; padding: .35rem .65rem; display: inline-block;
        font-size: .8rem; font-weight: 650; }
    .topk-description { color: var(--muted); font-size: .83rem; margin: 0 0 .4rem; line-height: 1.5; }
    .suggestion-grid { display: grid; grid-template-columns: 1fr 1fr; gap: .6rem; }
    .suggestion { background: #fff; color: var(--ink); border: 1px solid var(--line);
        border-radius: 16px; padding: .75rem 1rem; font-size: .88rem; line-height: 1.5;
        box-shadow: 0 2px 6px #0f172a04; transition: border-color .15s, box-shadow .15s; }
    .suggestion:hover { border-color: #a5b4fc; box-shadow: 0 3px 10px #4f46e510; }
    .suggestion span { color: #6d28d9; margin-right: .5rem; font-weight: 700; }
    [data-testid="stMetric"] { background: #fff; border: 1px solid var(--line);
        border-top: 3px solid #4f46e5; border-radius: 16px; padding: .85rem 1rem;
        box-shadow: 0 2px 6px #0f172a04; height: 100%; }
    [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {
        white-space: normal !important; overflow: visible !important;
        color: var(--muted); font-size: .85rem;
    }
    [data-testid="stMetricValue"] { color: var(--ink); font-size: clamp(1.4rem, 2.3vw, 1.85rem);
        white-space: normal; overflow-wrap: anywhere; }
    [data-testid="stPlotlyChart"] { background: #fff; border: 1px solid var(--line);
        border-radius: 18px; padding: .4rem; overflow: hidden; }
    [data-testid="stExpander"] { background: #fff; border: 1px solid var(--line); border-radius: 16px; }
    [data-testid="stExpander"] summary { color: var(--ink); font-weight: 600; }
    [data-testid="stText"] { color: var(--ink); font-family: "Segoe UI", Arial, sans-serif;
        white-space: pre-wrap; overflow-wrap: anywhere; }
    .score-badge { display: inline-block; color: #5b21b6; background: #f5f3ff;
        border: 1px solid #ddd6fe; border-radius: 8px; padding: .25rem .65rem;
        font-size: 1rem; font-weight: 700; }
    .format-badges { display: flex; flex-wrap: wrap; gap: .5rem; }
    .format-badge { color: #1e40af; background: #eff6ff; border: 1px solid #dbeafe;
        border-radius: 999px; padding: .25rem .7rem; font-size: .82rem; font-weight: 650; }
    .observation { border-top: 1px solid var(--line); padding: .7rem 0; }
    .observation:last-child { padding-bottom: 0; }
    .observation h4 { color: #1d4ed8; font-size: .85rem; font-weight: 700; margin: 0 0 .25rem; }
    .observation p { color: var(--ink); font-size: .9rem; line-height: 1.6; margin: 0; overflow-wrap: anywhere; }
    .footer { color: var(--muted); text-align: center; font-size: .78rem;
        line-height: 1.6; margin-top: 1.2rem; padding: .8rem 0 .2rem; border-top: 1px solid var(--line); }
    @media (min-width: 1600px) { .block-container { padding-top: 2.5rem; } }
    @media (max-width: 1100px) {
        .block-container { padding-left: 1.25rem; padding-right: 1.25rem; }
        .hero { padding: 1rem 1.2rem; }
    }
    @media (max-width: 700px) {
        .block-container { padding: 2.5rem .8rem .5rem; }
        .hero { padding: 1rem; border-radius: 20px; }
        .hero p { font-size: .88rem; }
        .hero-stack { font-size: .78rem; }
        .st-key-question_card, .st-key-answer_card, .st-key-observations_card { padding: 1rem; }
        .suggestion-grid { grid-template-columns: 1fr; }
        [data-testid="stHorizontalBlock"] { flex-wrap: wrap; }
        [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
            min-width: 100% !important; flex: 1 1 100% !important;
        }
    }
    @media (prefers-reduced-motion: reduce) { .suggestion { transition: none; } }
    </style>
    """, unsafe_allow_html=True)


def render_header():
    st.markdown("""
    <div class="hero">
        <h1>WebCognitive Engine</h1>
        <p>Moteur de recherche sémantique et analytique dédié au RGPD</p>
        <div class="hero-stack">Recherche sémantique • RAG local • ChromaDB • Ollama</div>
        <div class="badges"><span class="badge">100 % Local</span>
        <span class="badge">30 documents</span>
        <span class="badge">6 071 chunks</span>
        <span class="badge">384 dimensions</span></div>
    </div>
    """, unsafe_allow_html=True)


def render_sidebar():
    st.sidebar.markdown(
        '<div class="sidebar-brand">◈ WebCognitive Engine</div>'
        '<div class="sidebar-subtitle">Assistant documentaire RGPD</div>',
        unsafe_allow_html=True,
    )
    return st.sidebar.radio("Mode", ["Chat RGPD", "Analyse du corpus"])


def render_source_card(index, source):
    with st.expander(f"Source {index} — {source.get('filename') or 'Fichier non renseigné'}"):
        st.caption("DOCUMENT")
        st.text(f"Fichier : {source.get('filename') or 'non renseigné'}")
        pages = source.get("pages", [])
        pages = [p for p in pages if type(p) is int and p > 0] if isinstance(pages, list) else []
        columns = st.columns(3)
        with columns[0]:
            st.caption("PAGE(S)")
            st.text("Pages : " + (", ".join(map(str, pages)) if pages else "indisponibles"))
        with columns[1]:
            st.caption("SIMILARITÉ")
            score = source.get("similarity_score")
            if type(score) in (int, float) and math.isfinite(score):
                st.markdown(f'<span class="score-badge">{score:.4f}</span>', unsafe_allow_html=True)
            else:
                st.text("Similarité : indisponible")
        with columns[2]:
            st.caption("CHUNK ID")
            st.text(f"Chunk ID : {source.get('chunk_id', 'non renseigné')}")


def style_chart(figure):
    figure.update_layout(
        template="plotly_white", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Segoe UI, sans-serif", color="#475569", size=12),
        title=dict(text="<br>".join(wrap(figure.layout.title.text, 34)),
                   font=dict(size=16, color="#0f172a"), x=0.02, xanchor="left"),
        margin=dict(l=25, r=25, t=75, b=65), showlegend=False,
        hoverlabel=dict(bgcolor="#172544", font_color="white", bordercolor="#172544"),
        bargap=0.35,
    )
    figure.update_xaxes(showgrid=False, zeroline=False, automargin=True)
    figure.update_yaxes(gridcolor="#e2e8f0", zeroline=False, automargin=True)
    figure.update_traces(marker_color="#4f46e5", marker_line_width=0)
    return figure


def show_chat():
    st.markdown("""
    <div class="section-intro">
        <h2>Assistant documentaire RGPD</h2>
        <p>Interrogez votre corpus réglementaire en langage naturel.</p>
        <p class="intro-note">Les réponses sont générées à partir des passages récupérés dans le corpus.</p>
    </div>
    """, unsafe_allow_html=True)

    with st.container(key="question_card"):
        # Ces champs actualisent l'aide Top-K sans déclencher de requête.
        question = st.text_area(
            "Votre question", key="question_input", height=90,
            placeholder="Exemple : Quels sont les droits d'une personne concernant ses données personnelles ?",
        )
        controls, explanation = st.columns([1, 2], vertical_alignment="bottom")
        with controls:
            top_k = st.number_input(
                "Nombre de passages recherchés", min_value=1, max_value=20,
                value=5, step=1, key="top_k_input",
            )
        with explanation:
            context_label = (
                "Contexte ciblé" if top_k <= 3 else
                "Équilibre recommandé" if top_k <= 7 else "Contexte plus large"
            )
            st.markdown(
                '<p class="topk-description">Top-K correspond au nombre de passages documentaires '
                'récupérés avant la génération de la réponse.</p>'
                f'<span class="topk-hint">{context_label}</span>',
                unsafe_allow_html=True,
            )
        with st.form("question_form", border=False):
            submitted = st.form_submit_button("Poser la question", type="primary")

    if submitted:
        st.session_state.pop("rag_result", None)
        if not question.strip():
            st.warning("Saisissez une question non vide.")
        elif type(top_k) is not int or not 1 <= top_k <= 20:
            st.error("Le nombre de passages doit être un entier entre 1 et 20.")
        else:
            try:
                with st.spinner("Recherche dans le corpus… Sélection des passages pertinents… Génération locale de la réponse…"):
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
        with st.container(key="answer_card"):
            st.subheader("Réponse de l'assistant")
            st.write(result["answer"])
            details = []
            if isinstance(result.get("model"), str) and result["model"].strip():
                details.append(f"Modèle : {result['model']}")
            details.append(f"Sources utilisées : {len(result['sources'])}")
            st.caption(" · ".join(details))
        st.subheader("Sources utilisées")
        st.caption("Le score mesure uniquement la proximité sémantique entre la question et le passage.")
        st.caption("Ces passages ont été fournis au modèle pour construire sa réponse.")
        if not result["sources"]:
            st.info("Aucune source retournée par l'API.")
        for index, source in enumerate(result["sources"], 1):
            render_source_card(index, source)

    st.subheader("Questions suggérées")
    suggestions = (
        "Qu'est-ce qu'une donnée personnelle ?", "Quel est le rôle du DPO ?",
        "Quels sont les droits d'une personne selon le RGPD ?",
        "Dans quel délai une violation de données doit-elle être notifiée ?",
    )
    cards = "".join(
        f'<div class="suggestion"><span aria-hidden="true">↗</span>{escape(text)}</div>'
        for text in suggestions
    )
    st.markdown(f'<div class="suggestion-grid">{cards}</div>', unsafe_allow_html=True)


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

    st.header("Tableau de bord du corpus")
    st.caption("Vue statistique et exploratoire des documents RGPD indexés.")
    format_badges = "".join(
        f'<span class="format-badge">{count} {escape(name.upper())}</span>'
        for name, count in summary["formats"].items()
    )
    st.markdown(f'<div class="format-badges">{format_badges}</div>', unsafe_allow_html=True)
    columns = st.columns(2)
    columns[0].metric("Documents", summary["documents_total"])
    columns[1].metric("Chunks", summary["chunks_total"])
    columns = st.columns(2)
    columns[0].metric("Taille moyenne document · caractères", format_number(summary["document_characters"]["mean"], 0))
    columns[1].metric("Taille moyenne chunk · caractères", format_number(summary["chunk_characters"]["mean"], 2))

    formats = summary["formats"]
    figure = go.Figure(go.Bar(x=[name.upper() for name in formats], y=list(formats.values())))
    figure.update_layout(title="Répartition des documents par format",
                         xaxis_title="Format", yaxis_title="Nombre de documents")
    style_chart(figure)
    figure.update_traces(marker_color=["#2563eb", "#4f46e5", "#7c3aed", "#6d28d9"],
                         hovertemplate="%{x} · %{y} documents<extra></extra>")
    st.plotly_chart(figure, width="stretch")

    documents = sorted(summary["top_documents_by_chunks"], key=lambda item: item["chunks"], reverse=True)[:10]
    figure = go.Figure(go.Bar(x=[item["chunks"] for item in documents],
                             y=[item["filename"] for item in documents], orientation="h"))
    figure.update_layout(title="Documents contenant le plus de chunks",
                         xaxis_title="Nombre de chunks", yaxis_title="Document",
                         yaxis=dict(autorange="reversed"), height=620)
    style_chart(figure)
    figure.update_yaxes(tickmode="array", tickvals=[item["filename"] for item in documents],
                       ticktext=["<br>".join(wrap(item["filename"], 26)) for item in documents],
                       tickfont=dict(size=11), showgrid=False)
    figure.update_xaxes(showgrid=True, gridcolor="#e2e8f0")
    figure.update_traces(marker_color=["#1d4ed8"] + ["#7c3aed"] * (len(documents) - 1),
                         hovertemplate="%{y}<br>%{x} chunks<extra></extra>")
    st.plotly_chart(figure, width="stretch")

    keywords = sorted(summary["keyword_frequencies"].items(), key=lambda item: item[1], reverse=True)
    figure = go.Figure(go.Bar(x=[word for word, count in keywords], y=[count for word, count in keywords]))
    figure.update_layout(title="Fréquence des mots-clés dans le corpus",
                         xaxis_title="Mot-clé", yaxis_title="Fréquence")
    style_chart(figure)
    figure.update_xaxes(tickangle=-30)
    figure.update_traces(hovertemplate="%{x}<br>%{y} occurrences<extra></extra>")
    st.plotly_chart(figure, width="stretch")

    st.subheader("Statistiques des chunks")
    sizes = summary["chunk_characters"]
    columns = st.columns(3)
    for column, label, key in zip(columns, ("Taille minimale", "Taille maximale", "Taille moyenne"), ("min", "max", "mean")):
        column.metric(label, format_number(sizes[key], 2 if key == "mean" else 0), help="En caractères")

    dominant = max(formats, key=formats.get)
    share = formats[dominant] / summary["documents_total"]
    description = "majoritaire" if share > 0.5 else "le plus représenté"
    observations = [
        ("Format dominant",
         f"Le format {dominant.upper()} est {description} : {formats[dominant]} documents "
         f"({format_number(share * 100, 1)} % du corpus)."),
    ]
    if documents:
        first = documents[0]
        observations.append(("Document contenant le plus de chunks",
                             f"{first['filename']} — {first['chunks']} chunks."))
    if keywords:
        observations.append(("Expressions dominantes", "; ".join(
            f"« {word} » ({count})" for word, count in keywords[:2]
        ) + "."))
    with st.container(key="observations_card"):
        st.subheader("Observations principales")
        for title, text in observations:
            st.markdown(
                f'<div class="observation"><h4>{escape(title)}</h4><p>{escape(text)}</p></div>',
                unsafe_allow_html=True,
            )


def format_number(value, decimals):
    return f"{value:,.{decimals}f}".replace(",", " ").replace(".", ",")


def render_footer():
    st.markdown("""
    <div class="footer">WebCognitive Engine — M2 Technologies de l'Hypermédia<br>
    RGPD • Recherche sémantique • RAG local</div>
    """, unsafe_allow_html=True)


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


inject_custom_css()
render_header()
mode = render_sidebar()
if mode == "Chat RGPD":
    show_chat()
else:
    show_analysis()
render_footer()
