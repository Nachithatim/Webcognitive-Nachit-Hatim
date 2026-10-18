"""Interface locale : tous les échanges passent par FastAPI."""

import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000/chat"

st.set_page_config(page_title="WebCognitive Engine", page_icon="📚")
st.title("WebCognitive Engine")
st.caption("RGPD et protection des données personnelles")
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
