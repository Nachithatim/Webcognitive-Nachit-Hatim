# WebCognitive Engine

## Présentation

Moteur de recherche sémantique et analytique local appliqué à un corpus RGPD
et protection des données personnelles. Il retrouve des passages documentaires
et produit des réponses contextualisées avec leurs sources.

## Fonctionnalités

- Ingestion multi-formats PDF, HTML, DOCX et TXT.
- Parsing, nettoyage, conservation des métadonnées et des pages PDF.
- Chunking avec chevauchement et embeddings normalisés.
- Recherche vectorielle cosinus Top-K et RAG local.
- API REST FastAPI, interface web Streamlit et dataviz Plotly.

## Architecture

```mermaid
flowchart TD
    A[Corpus PDF / HTML / DOCX / TXT] --> B[Parsing et nettoyage]
    B --> C[Chunking 500 caractères / overlap 100]
    C --> D[Embeddings ONNX Runtime CPU]
    D --> E[(ChromaDB local : rgpd_corpus)]
    Q[Question utilisateur] --> V[Embedding ONNX de la question]
    V --> F[Recherche sémantique Top-K]
    E --> F
    F --> G[Contexte documentaire]
    G --> H[RAG Ollama : llama3.2:3b]
    F --> I[FastAPI : recherche]
    H --> J[FastAPI : chat]
    I --> K[Streamlit : Chat RGPD]
    J --> K
    B --> L[Analyse des documents et des chunks existants]
    C --> L
    L --> M[analytics_summary.json]
    M --> N[Streamlit : Analyse du corpus / Plotly]
```

Le chat appelle FastAPI. Le mode analytique lit directement le résumé JSON.

## Technologies

Python, pypdf, BeautifulSoup (`beautifulsoup4`), python-docx, Transformers,
Hugging Face Hub, ONNX Runtime, NumPy, ChromaDB, FastAPI, Uvicorn, HTTPX,
Requests, Ollama, llama3.2:3b, Streamlit et Plotly.

## Corpus

30 documents : **18 PDF, 5 HTML, 3 DOCX et 4 TXT**, dans `corpus/`.
Textes nettoyés : `src/output/corpus_clean.json`.
Questions de validation : `docs/questions_validation.md`.

## Chunking

`chunk_size = 500` caractères ; `overlap = 100` caractères.
Le découpage privilégie les frontières naturelles, retire les espaces aux
extrémités et conserve les positions d'origine. Le chevauchement peut varier
légèrement pour éviter de commencer au milieu d'un mot. Résultat : 6071 chunks.
Voir `docs/chunking_evaluation.md` pour l'évaluation du découpage.

## Embeddings

Modèle : `sentence-transformers/all-MiniLM-L6-v2`. Dimension : **384**.
Exécution : **ONNX Runtime CPU**, moyenne des tokens hors padding et
normalisation L2. ONNX permet d'exécuter le modèle sur CPU sans charger
PyTorch ni la bibliothèque sentence-transformers.

Le tokenizer et le modèle ONNX doivent être présents dans le cache Hugging
Face : le chargeur utilise `local_files_only=True`. Installer les dépendances
ne télécharge pas ces fichiers. Sur une nouvelle machine connectée, les préparer
une fois avec :

```powershell
python -c "from huggingface_hub import snapshot_download; snapshot_download('sentence-transformers/all-MiniLM-L6-v2', allow_patterns=['onnx/model.onnx', 'onnx/model.onnx_data', 'config.json', 'tokenizer.json', 'tokenizer_config.json', 'special_tokens_map.json', 'vocab.txt', 'added_tokens.json'])"
```

Les embeddings sont générés localement dans
`src/output/corpus_chunks_embeddings.json` (fichier ignoré par Git). Après cette
préparation, la recherche vectorise uniquement les questions.

## Base vectorielle

ChromaDB local persistant : `data/chromadb/`.
Collection : **rgpd_corpus**, distance cosinus, **6071 chunks**.
Le JSON des embeddings et la base sont ignorés par Git. Une nouvelle
installation les reconstruit avec les commandes de préparation ci-dessous.

## RAG

Question → embedding ONNX → ChromaDB Top-K → contexte →
Ollama `llama3.2:3b` → réponse et sources.

Les sources contiennent le fichier, les pages disponibles, la similarité et le
`chunk_id`. Le prompt demande une réponse fondée sur le contexte et le
signalement d'une information absente ; cela ne garantit pas son exactitude.

## API FastAPI

| Méthode | Route | Fonction |
| --- | --- | --- |
| GET | `/` | Présentation et état de l'application |
| GET | `/health` | État de la base, collection et nombre de chunks |
| GET | `/stats` | Collection, effectif, dimension et chemin de la base |
| POST | `/index` | Indexation des embeddings existants ; écrit dans ChromaDB |
| GET | `/search?q=...&top_k=5` | Recherche sémantique et sources classées |
| POST | `/chat` | Réponse RAG et sources, corps JSON ci-dessous |

```json
{"question": "Qu'est-ce qu'une donnée personnelle ?", "top_k": 5}
```

Swagger : <http://127.0.0.1:8000/docs>.
`POST /index` n'est jamais appelé par la validation finale.

## Front-end

- **Chat RGPD** : question, Top-K de 1 à 20, réponse, sources, pages, score de
  similarité, identifiant du chunk et gestion des erreurs HTTP.
- **Analyse du corpus** : indicateurs, graphiques Plotly, statistiques des
  chunks et observations calculées sans LLM.

Un résumé analytique absent ou invalide affiche une erreur dans le mode
analytique ; le chat reste accessible.

## Installation

Windows PowerShell, depuis la racine du projet :

```powershell
git clone https://github.com/Nachithatim/Webcognitive-Nachit-Hatim.git
cd Webcognitive-Nachit-Hatim
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

L'environnement validé utilise Python 3.10. Les dépendances ne sont pas figées ;
les autres versions n'ont pas été validées.

## Préparation sur une nouvelle machine

Après le téléchargement du modèle ONNX décrit dans la section Embeddings,
exécuter depuis la racine, dans l'environnement activé :

```powershell
python -m src.main
python -m src.vectorization.build_embeddings
python -c "from pathlib import Path; from src.vectorstore.vector_store import index_chunks; r = index_chunks(Path('src/output/corpus_chunks_embeddings.json')); print(r); raise SystemExit(1 if r['errors'] else 0)"
python -m src.analytics.corpus_analysis
```

Cette préparation reconstruit les textes nettoyés, les embeddings, la base
ChromaDB et les statistiques à partir du corpus inclus. Elle peut prendre
plusieurs minutes sur CPU. Les embeddings et la base restent locaux.
Ne continuer que si la génération et l'indexation ne signalent aucune erreur.

## Ollama

Ollama doit être installé séparément de Python. Préparer puis vérifier le modèle :

```powershell
ollama pull llama3.2:3b
ollama list
```

Le service doit être accessible sur `http://127.0.0.1:11434`.
Si l'application Ollama ne l'a pas déjà démarré, utiliser `ollama serve`.
`ollama list` vérifie les modèles ; cette commande ne démarre pas le serveur.

## Lancement

Terminal 1 : vérifier Ollama (ou lancer `ollama serve` si nécessaire).

```powershell
ollama list
```

Terminal 2, environnement Python activé :

```powershell
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

Terminal 3, environnement Python activé :

```powershell
python -m streamlit run src/frontend/app.py
```

Interface : <http://localhost:8501> ; Swagger : <http://127.0.0.1:8000/docs>.

## Analyse du corpus

`src/output/analytics_summary.json` contient 30 documents, 6071 chunks,
18 PDF, 5 HTML, 3 DOCX et 4 TXT. Taille moyenne d'un chunk : environ
**409,96 caractères**, minimum 156 et maximum 499.

Graphiques : répartition par format, Top 10 des documents par nombre de chunks
et fréquence décroissante des mots-clés. Les occurrences sont comptées sans
distinction de casse dans les documents complets, pour éviter les doublons
dus au chevauchement des chunks.

## Validation finale

```powershell
python -m src.evaluation.final_validation
```

Le script vérifie les fichiers, les effectifs, les dimensions des embeddings,
le parsing, le nettoyage, le chunking en mémoire, les statistiques et
l'interface Streamlit avec ses graphiques. Il teste les 12 questions de
`docs/questions_validation.md`. Seuls les embeddings des questions sont calculés.

La base est copiée dans un dossier temporaire ; un processus isolé ouvre la
copie avec `get_collection`, sans créer de collection ni réindexer.
Les empreintes du corpus, des trois JSON préparés et de la base d'origine sont
comparées avant et après. Le rapport `src/output/final_validation_report.json`
indique pour chaque question le nombre de résultats, la meilleure source,
son score et le statut technique.

Si FastAPI est disponible, GET `/`, `/health`, `/stats` et `/search` sont testés.
POST `/chat` est testé uniquement si FastAPI et Ollama avec `llama3.2:3b` sont
accessibles. Aucun service n'est démarré automatiquement. Un service absent
est signalé sans être assimilé à une corruption du projet.
Un succès technique ne certifie pas la pertinence juridique des résultats.

## Limites

- La qualité dépend du corpus et de son extraction.
- Le retrieval Top-K peut manquer le passage idéal.
- Les scores de similarité ne sont pas des probabilités.
- Ollama peut produire des réponses variables.
- Le grounding repose sur les instructions et le contexte fourni.
- Une vérification humaine des sources et des réponses est recommandée.
- Application locale ; elle ne remplace pas un avis juridique.

## Structure du projet

```text
WebCognitive/
├── corpus/                 # pdf/, html/, docx/, txt/
├── docs/                   # Questions et évaluation du chunking
├── data/chromadb/          # Base locale ignorée par Git
├── src/
│   ├── main.py             # Ingestion et nettoyage
│   ├── parsers/
│   ├── preprocessing/
│   ├── chunking/
│   ├── embedding/          # Inférence ONNX
│   ├── vectorization/      # Préparation des embeddings
│   ├── vectorstore/        # Stockage ChromaDB
│   ├── search/
│   ├── rag/
│   ├── api/
│   ├── frontend/
│   ├── analytics/
│   ├── evaluation/         # Évaluations et validation finale
│   └── output/             # JSON, statistiques et rapport
├── .gitignore
├── requirements.txt
└── README.md
```
