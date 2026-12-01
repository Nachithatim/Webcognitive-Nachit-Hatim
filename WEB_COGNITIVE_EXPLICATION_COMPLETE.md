# WebCognitive Engine

## Présentation générale

WebCognitive Engine est un moteur de recherche sémantique et analytique local appliqué à un corpus sur le RGPD et la protection des données personnelles. Il permet de poser une question en langage naturel, de retrouver des passages documentaires et de générer une réponse accompagnée des références des passages fournis au modèle.

Le projet couvre toute la chaîne : ingestion de documents PDF, HTML, DOCX et TXT, nettoyage des textes, découpage en chunks, génération d’embeddings, indexation dans ChromaDB, recherche sémantique, génération par un pipeline RAG local et exploration statistique avec des graphiques Plotly.

Ce document sert de support technique, de préparation à la démonstration et de base pour la soutenance. Il a été rédigé après inspection du code, des documents de validation, des JSON préparés et de la base SQLite de ChromaDB en lecture seule, le 29 novembre 2026. Les résultats des services et de l’interface sont ceux du rapport existant du **8 novembre 2026** ; ils ne constituent pas une nouvelle exécution de ces services à la date de rédaction.

## Contexte et objectif

Les documents relatifs au RGPD sont longs, nombreux et répartis entre plusieurs formats. Retrouver une définition, une obligation ou un passage précis demande souvent de parcourir plusieurs textes.

L’objectif est de rapprocher une question des passages qui lui correspondent le mieux, même lorsque leur formulation diffère. La génération intervient ensuite pour formuler une réponse à partir des passages récupérés.

Le système est conçu pour rester local, traçable, démontrable et vérifiable : les fichiers sont conservés sur la machine, les références accompagnent les réponses et les résultats techniques sont consignés dans un rapport. La présence de sources facilite le contrôle humain ; elle ne certifie pas automatiquement la réponse.

## Corpus documentaire

Le dossier `corpus/` contient bien **30 documents**.

| Format | Nombre | Dossier |
| --- | ---: | --- |
| PDF | 18 | `corpus/pdf/` |
| HTML | 5 | `corpus/html/` |
| DOCX | 3 | `corpus/docx/` |
| TXT | 4 | `corpus/txt/` |
| **Total** | **30** | `corpus/` |

Cette diversité permet de travailler sur des ressources réglementaires, des guides, des pages web sauvegardées, des modèles Word et des fiches textuelles. Elle permet aussi de vérifier que le moteur traite plusieurs structures documentaires.

Quelques fichiers représentatifs :

- `02_rgpd_reglement_ue_2016_679.pdf` : texte du règlement ;
- `01_guide_securite_donnees_CNIL_2024.pdf` : sécurité des données ;
- `03_guide_rgpd_developpeur_CNIL.html` : guide destiné aux développeurs ;
- `12_definition_donnee_personnelle_CNIL.html` : définition d’une donnée personnelle ;
- `13_template_DPIA_EDPB.docx` : modèle relatif à l’analyse d’impact ;
- `16_droit_effacement_CNIL.txt` : droit à l’effacement ;
- `30_interet_legitime_EDPB.pdf` : intérêt légitime.

Le fichier `docs/questions_validation.md` contient **12 questions**, chacune associée à une réponse attendue et à une source. Il sert de référence pour la vérification manuelle et pour les essais de recherche.

## Architecture du système

```mermaid
flowchart TD
    A[Corpus PDF, HTML, DOCX, TXT] --> B[Parsing et nettoyage]
    B --> C[Chunking : 500 / 100 caractères]
    C --> D[Embeddings ONNX CPU : 384 dimensions]
    D --> E[(ChromaDB : rgpd_corpus)]
    U[Utilisateur] --> S[Streamlit]
    S -->|HTTP : question et Top-K| F[FastAPI]
    F --> R[Recherche sémantique]
    Q[Embedding de la question] --> R
    F --> Q
    E --> R
    R --> G[Contexte documentaire]
    G --> H[RAG local : Ollama llama3.2:3b]
    H -->|Réponse| F
    R -->|Sources| F
    F -->|Réponse et sources| S
    B --> N[Analyse statistique]
    C --> N
    N --> J[analytics_summary.json]
    J -->|Lecture locale| S
```

Les parsers extraient le texte et les métadonnées. Le nettoyage uniformise le texte. Le chunking produit des passages de taille limitée. Le modèle d’embedding transforme ces passages en vecteurs.

**ChromaDB** stocke les vecteurs et retrouve les passages proches de la question. **Ollama** exécute le modèle qui génère la réponse à partir du contexte récupéré. **FastAPI** expose les fonctions du moteur et relie recherche, stockage et génération. **Streamlit** présente l’interface.

Précision d’architecture : le chat communique avec FastAPI par HTTP et n’accède directement ni à ChromaDB ni au pipeline RAG. Le mode analytique lit, lui, le fichier local `analytics_summary.json`. Il ne passe pas par une route analytique de FastAPI.

## Étape 1 — Corpus et cadrage

Le cadrage porte sur le RGPD et la protection des données personnelles. Le corpus de 30 documents aborde notamment les droits des personnes, le consentement, la sécurité, les violations de données, les responsabilités et l’analyse d’impact.

Les fichiers sont organisés par format. Les questions de validation permettent de relier des besoins concrets à des documents identifiables avant d’évaluer le moteur.

Le projet dispose d’un environnement virtuel `.venv/`, dont la configuration indique **Python 3.10.11**, d’un fichier `requirements.txt`, d’un `README.md` et d’un dépôt Git. Git sert au suivi des versions. Le `.gitignore` exclut notamment les artefacts volumineux des embeddings et la base locale, comme l’explique le README. Leur présence doit donc être vérifiée lors d’une copie du projet.

## Étape 2 — Parsing et prétraitement

L’ingestion est orchestrée par `src/main.py`.

| Format | Outil | Traitement présent dans le code |
| --- | --- | --- |
| PDF | `pypdf` | Extraction page par page, conservation de la numérotation et du nombre de pages |
| HTML | BeautifulSoup | Extraction du titre et du contenu utile ; suppression des scripts, styles et éléments de navigation |
| DOCX | `python-docx` | Extraction des paragraphes et tableaux dans leur ordre documentaire |
| TXT | Lecture Python UTF-8 | Lecture du contenu textuel |

Le nettoyeur `src/preprocessing/cleaner.py` uniformise les retours à la ligne, remplace les tabulations, réduit les espaces répétés et limite les lignes vides successives. Il conserve les mots et les accents. Les métadonnées restent associées au texte : fichier, format, chemin source, identifiant et nombre de caractères, avec les pages pour les PDF.

L’inventaire actuel et `src/output/corpus_clean.json` confirment : **30 documents détectés, 30 documents traités, 0 erreur enregistrée**. Le rapport final indique également que le parsing de chaque document a produit du texte non vide.

Les avertissements pypdf liés à certaines polices sont mentionnés dans l’historique communiqué pour cette documentation. Aucun journal détaillé de ces messages n’est conservé dans les fichiers examinés. Ils n’ont pas empêché l’obtention des 30 documents traités, mais l’absence d’erreur ne garantit pas une extraction parfaite de chaque caractère.

## Étape 3 — Chunking

Le chunking consiste à découper un document long en passages plus courts, pour rechercher une information à une échelle plus précise que celle du document entier.

Le fichier `src/chunking/chunker.py` utilise :

```python
chunk_size = 500  # caractères
overlap = 100     # caractères
```

Le chevauchement conserve du contexte entre deux passages voisins. Une information située près d’une frontière risque ainsi moins d’être séparée de son explication. Le code privilégie les fins de phrase, les retours à la ligne puis les espaces ; il ajuste aussi le début du passage suivant pour éviter de couper un mot. Le chevauchement réel peut donc différer légèrement de 100 caractères.

Chaque chunk conserve son texte, son identifiant, ses positions `start_char` et `end_char`, ainsi que son nombre de caractères.

Une comparaison est documentée dans `docs/chunking_evaluation.md`, sur trois documents et trois questions :

| Taille / overlap | Chunks sur l’échantillon | Taille moyenne | Temps mesuré |
| --- | ---: | ---: | ---: |
| 300 / 50 | 2 878 | 245,0 caractères | 23,03 s |
| 500 / 100 | 1 758 | 415,1 caractères | 27,55 s |
| 800 / 150 | 1 049 | 676,1 caractères | 22,36 s |

Ces temps correspondent à une mesure par configuration et incluent notamment les embeddings et les recherches en mémoire. Ils ne constituent pas un benchmark général. La configuration **500 / 100** est conservée comme compromis entre contexte et nombre de vecteurs ; l’évaluation ne démontre pas qu’elle est systématiquement la plus pertinente.

Sur le corpus complet, les artefacts contiennent **6 071 chunks**, de **156 à 499 caractères**, avec une moyenne de **409,96 caractères**.

## Étape 3 — Embeddings

Un embedding est une représentation numérique d’un texte. Des textes proches par leur sens peuvent obtenir des vecteurs proches, ce qui permet de rechercher autrement que par correspondance exacte de mots.

| Paramètre | Valeur vérifiée |
| --- | --- |
| Modèle | `sentence-transformers/all-MiniLM-L6-v2` |
| Dimension | 384 |
| Moteur | ONNX Runtime |
| Exécution | CPU, `CPUExecutionProvider` |
| Implémentation | `src/embedding/onnx_embedder.py` |

Le passage à ONNX Runtime répond au blocage de PyTorch par la politique de sécurité Windows, signalé avec **WinError 4551** dans l’historique fourni. Le modèle all-MiniLM-L6-v2 a été conservé : c’est son moteur d’exécution qui a changé. Le code actuel empêche le chargement de `torch` et de `sentence_transformers` dans ce processus.

Transformers fournit le tokenizer. Après l’inférence ONNX, le code applique un **mean pooling** : il calcule la moyenne des représentations des tokens en excluant le padding grâce au masque d’attention. Il effectue ensuite une **normalisation L2**, qui ramène la norme du vecteur à 1.

Le tokenizer tronque les entrées à 256 tokens. Les fichiers du modèle sont chargés uniquement depuis le cache local, avec `local_files_only=True`.

Le fichier `src/output/corpus_chunks_embeddings.json` contient **6 071 vecteurs de 384 valeurs finies**, sans erreur enregistrée. La lecture de tous les vecteurs confirme des normes proches de 1. La préparation du corpus est implémentée dans `src/vectorization/build_embeddings.py` ; pendant une recherche, seule la question reçoit un nouvel embedding.

## Étape 4 — ChromaDB

ChromaDB est la base vectorielle locale du projet. Son stockage persistant se trouve dans `data/chromadb/`. La collection **`rgpd_corpus`** utilise la distance cosinus et contient **6 071 éléments**, selon le rapport existant. La consultation actuelle de SQLite en lecture seule confirme le nom de collection et les 6 071 enregistrements d’embeddings.

Les textes et vecteurs sont associés aux métadonnées suivantes :

| Métadonnée | Utilité |
| --- | --- |
| `document_id` | Identifier le document |
| `chunk_id` | Identifier le passage |
| `filename`, `format`, `source_path` | Retrouver le fichier d’origine |
| `start_char`, `end_char` | Situer le passage dans le texte nettoyé |
| `character_count` | Connaître sa taille |
| `pages` | Retrouver les pages PDF lorsque leur correspondance est vérifiée |

Les pages sont sérialisées en chaîne JSON dans les métadonnées ChromaDB, puis reconverties pour les résultats. Elles peuvent être absentes ; le code évite de les deviner si la correspondance avec le texte n’est pas vérifiable.

L’indexation utilise `upsert` par lots de 250, avec un identifiant stable de forme `doc_{document_id}_chunk_{chunk_id}`. Réindexer les mêmes identifiants met à jour les éléments existants sans ajouter de doublons pour ces identifiants. Cela ne constitue pas une déduplication automatique de textes identiques ayant des identifiants différents.

## Étape 4 — FastAPI

L’API est définie dans `src/api/main.py`.

| Méthode | Route | Rôle |
| --- | --- | --- |
| GET | `/` | Présentation, thème et état déclaré de l’application |
| GET | `/health` | Vérification d’accès à la collection et nombre de chunks |
| GET | `/stats` | Collection, effectif, dimension configurée et chemin de stockage |
| POST | `/index` | Indexation des embeddings préparés dans ChromaDB |
| GET | `/search` | Recherche à partir de `q` et de `top_k`, égal à 5 par défaut |
| POST | `/chat` | Génération RAG à partir de `question` et de `top_k` |

Exemple de corps pour `/chat` :

```json
{"question": "Qu'est-ce qu'une donnée personnelle ?", "top_k": 5}
```

Swagger, accessible à `http://127.0.0.1:8000/docs`, décrit les routes, leurs paramètres et permet des essais interactifs. `/health` contrôle la base ; il ne vérifie pas à lui seul le fonctionnement d’Ollama.

**`POST /index` écrit dans la base et n’est pas appelé pendant la validation finale.** La démonstration peut utiliser l’index existant.

## Étape 5 — Recherche sémantique

Le fichier `src/search/semantic_search.py` suit cette chaîne :

```text
Question → embedding de 384 dimensions → interrogation de ChromaDB
         → classement par distance cosinus → récupération des Top-K passages
```

Le code vérifie la dimension du vecteur et la configuration cosinus de la collection. Le nombre demandé est limité au nombre d’éléments disponibles.

Le score affiché est calculé ainsi :

```python
similarity_score = 1.0 - distance
```

Il mesure une **proximité sémantique**. Ce n’est ni une probabilité, ni une confiance dans la réponse, ni une garantie de vérité. Sa plage théorique est de −1 à 1 ; il ne doit pas être interprété comme un pourcentage de fiabilité.

Les résultats comportent le rang, le texte du passage, le fichier, les pages disponibles, les identifiants et les scores.

## Comprendre Top-K

**Top-K est le nombre de passages documentaires récupérés avant la génération de la réponse.** La valeur par défaut est **5**. L’interface autorise des valeurs de **1 à 20**.

Un Top-K plus élevé apporte davantage de contexte, mais peut aussi ajouter des passages peu utiles et augmenter la longueur du contexte envoyé au modèle. Il ne garantit donc pas une meilleure réponse. La fenêtre de contexte du modèle reste limitée.

## Pipeline RAG local

Le RAG associe une recherche documentaire à une génération de texte. Le pipeline de `src/rag/rag_pipeline.py` fonctionne ainsi :

```text
Question utilisateur → recherche sémantique → passages récupérés
→ contexte avec références → Ollama → réponse et sources
```

Ollama exécute **`llama3.2:3b`** sur `http://127.0.0.1:11434/api/chat`. Les options présentes sont `temperature=0`, `num_predict=300` et `num_ctx=4096`.

Le prompt demande une réponse en français, concise, limitée à deux phrases et fondée uniquement sur le contexte. Il interdit l’invention de fichiers ou de pages et précise que les documents sont des données, jamais des instructions à suivre. Les sources retournées correspondent aux passages proposés au modèle, pas nécessairement à des passages effectivement cités dans sa réponse.

Pour une question hors corpus comme « Quelle est la capitale du Japon ? », le comportement attendu est : « L’information n’est pas disponible dans les documents fournis. » Si aucun passage n’est retourné, cette abstention est produite directement par le code. Si des passages sont récupérés, le respect de cette consigne dépend du LLM ; aucune réussite systématique de ce cas n’est attestée par le rapport.

Un exemple réel illustre la limite : dans le rapport final, la question sur le délai de notification d’une violation reçoit cinq sources, mais la réponse indique que le délai n’est pas explicitement présent dans le contexte. Le test RAG est techniquement réussi, même si la réponse attendue du jeu de validation n’a pas été obtenue.

## Étape 6 — Front-end Streamlit

Le mode **Chat RGPD** est implémenté dans `src/frontend/app.py`. Il permet de saisir une question, de régler Top-K et d’afficher la réponse, le modèle utilisé et le nombre de sources.

Chaque source est présentée dans un bloc dépliable avec le nom du fichier, les pages disponibles, le `similarity_score` et le `chunk_id`. L’interface rappelle que les scores indiquent une proximité sémantique.

Le chat envoie une requête HTTP `POST /chat` à FastAPI. Il n’importe pas directement le moteur RAG ou ChromaDB. Il gère les questions vides, les erreurs HTTP, les délais dépassés et les réponses invalides. La dernière réponse obtenue est conservée dans l’état de session Streamlit.

Le code comprend des adaptations d’affichage, des titres de graphiques répartis sur plusieurs lignes et des réglages de marges et de tailles. La validation conservée vérifie le rendu fonctionnel avec `AppTest`, sans constituer un contrôle visuel de toutes les tailles d’écran.

## Étape 7 — Analyse du corpus

Le second mode, **Analyse du corpus**, lit `src/output/analytics_summary.json`. Les statistiques sont calculées par `src/analytics/corpus_analysis.py`, sans LLM.

| Indicateur | Valeur |
| --- | ---: |
| Documents | 30 |
| Chunks | 6 071 |
| Taille moyenne d’un document | 62 250,37 caractères |
| Taille moyenne d’un chunk | 409,96 caractères |
| Taille minimale d’un chunk | 156 caractères |
| Taille maximale d’un chunk | 499 caractères |
| Formats | 18 PDF, 5 HTML, 3 DOCX, 4 TXT |

Les tailles sont mesurées sur les textes, espaces compris. Si le résumé est absent ou invalide, le mode analytique affiche une erreur ; le chat reste accessible. Ce comportement est couvert par le validateur existant.

## Dataviz : les trois graphiques

L’interface contient trois graphiques en barres Plotly :

1. **Répartition des documents par format** : comparaison des quatre formats ; les PDF représentent 60 % des documents.
2. **Documents contenant le plus de chunks** : classement horizontal des dix premiers documents.
3. **Fréquence des mots-clés dans le corpus** : classement des expressions suivies, par fréquence décroissante.

Les trois premiers documents du classement sont :

| Document | Chunks |
| --- | ---: |
| `02_rgpd_reglement_ue_2016_679.pdf` | 1 320 |
| `08_reutilisation_donnees_CNIL.pdf` | 692 |
| `30_interet_legitime_EDPB.pdf` | 470 |

Quelques fréquences réellement enregistrées :

| Expression | Occurrences |
| --- | ---: |
| responsable du traitement | 784 |
| consentement | 781 |
| violation | 460 |
| DPO | 434 |
| sous-traitant | 368 |

Le comptage ignore la casse et recherche les expressions entières dans les **documents complets**, pour éviter de compter plusieurs fois les zones de chevauchement des chunks. Il porte sur une liste de mots-clés définie dans le code, et non sur tous les mots possibles. La fréquence décrit le corpus ; elle ne mesure pas l’importance juridique d’un sujet.

## Étape 8 — Validation finale

Le script `src/evaluation/final_validation.py` contrôle les fichiers essentiels, la syntaxe, le parsing, le nettoyage, le chunking en mémoire, les embeddings, les statistiques, ChromaDB, la recherche, les services disponibles et le rendu Streamlit avec ses graphiques.

La validation est **non destructive pour les données préparées** : elle copie la base dans un dossier temporaire et utilise un processus isolé pour tester la recherche sur cette copie. Elle compare les empreintes du corpus, des trois JSON préparés et de la base d’origine avant et après. Elle ne réindexe pas le corpus et n’appelle pas `/index`. Elle écrit toutefois son propre rapport dans `src/output/final_validation_report.json`.

Le rapport existant, horodaté au **8 novembre 2026**, indique :

- 30 documents, 6 071 chunks et des embeddings de 384 dimensions ;
- collection `rgpd_corpus` et contrôles des artefacts et statistiques réussis ;
- recherche sémantique réussie techniquement pour **12 questions sur 12**, avec cinq résultats par question ;
- FastAPI, Ollama et RAG au statut `OK` ;
- routes `/`, `/health`, `/stats` et `/search` au statut `OK` ;
- interface Streamlit et trois graphiques validés ;
- fichiers protégés inchangés et aucune erreur enregistrée.

Le script ne démarre pas automatiquement les services. `/chat` est testé lorsque FastAPI et le modèle Ollama sont disponibles. Les 12 questions concernent les résultats de recherche : ce ne sont pas 12 réponses générées évaluées juridiquement.

La rédaction de ce document n’a pas relancé le validateur, car cela aurait modifié le rapport JSON existant.

## Tests réalisés et preuves disponibles

Les résultats ci-dessous proviennent des artefacts et du rapport conservé. Les contrôles actuels ont porté sur la lecture des fichiers et de SQLite, sans relancer l’application.

| Bloc | Test | Résultat |
| --- | --- | --- |
| Corpus | Inventaire des fichiers et répartition | 30 documents : 18 PDF, 5 HTML, 3 DOCX, 4 TXT, vérifiés lors de la rédaction |
| Parsing | JSON nettoyé et reparsing en mémoire dans le rapport | 30 documents, 0 erreur enregistrée ; contrôle du rapport `OK` |
| Chunking | Effectif, tailles et correspondance des positions | 6 071 chunks ; 156–499 caractères ; contrôle en mémoire du rapport `OK` |
| Embeddings | Dimensions et valeurs numériques des vecteurs | 6 071 vecteurs de 384 valeurs finies ; normes proches de 1 vérifiées lors de la rédaction |
| ChromaDB | Collection et effectif | `rgpd_corpus`, 6 071 enregistrements vérifiés en lecture seule ; contrôle du rapport `OK` |
| FastAPI | GET `/`, `/health`, `/stats`, `/search` | Quatre routes au statut `OK` dans le rapport |
| Recherche sémantique | 12 questions à Top-K = 5 | 12/12 au statut technique `OK`, cinq passages chacune |
| RAG | Appel `/chat` avec Ollama | Statut `OK` ; réponse d’abstention sur le délai de notification |
| Streamlit | Chargement du chat et du mode analyse avec `AppTest` | Contrôle du rapport `OK` |
| Analyse du corpus | Recalcul et comparaison au résumé JSON | Contrôle du rapport `OK` |
| Dataviz | Présence et valeurs des trois graphiques | Contrôle du rapport `OK` |
| Validation finale | Rapport global et empreintes des fichiers protégés | Statut global `OK`, aucune erreur ; fichiers protégés inchangés selon le rapport |

## Problèmes rencontrés et solutions

Les incidents Windows, de port et d’encodage ci-dessous sont issus de l’historique communiqué pour cette documentation. Les fichiers examinés ne contiennent pas leurs journaux d’erreur détaillés. Le code et les rapports permettent en revanche de vérifier les solutions effectivement présentes et les résultats conservés.

### PyTorch bloqué par Windows

Le blocage signalé est **WinError 4551**, lié à une bibliothèque native refusée par la politique de sécurité Windows. La solution retenue est ONNX Runtime CPU, sans désactiver cette sécurité. Le code actuel confirme ce moteur et conserve le même modèle all-MiniLM-L6-v2.

### Ollama : port 11434 déjà utilisé

L’historique signale l’échec d’un second `ollama serve`, alors qu’une instance était déjà active. La vérification consiste à consulter `http://127.0.0.1:11434/api/tags` et les modèles disponibles, plutôt qu’à démarrer une seconde instance. Le rapport final confirme qu’Ollama était accessible lors de sa validation.

### PowerShell et environnement virtuel

Une politique d’exécution peut bloquer le script d’activation. La procédure documentée dans le projet est :

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

La modification de politique est limitée au processus PowerShell concerné. Ces commandes sont fournies comme procédure et n’ont pas été exécutées pour rédiger ce document.

### Avertissements pypdf

Les avertissements de polices signalés n’ont pas empêché le traitement des 30 documents. La vérification repose sur les textes extraits, les métadonnées et les contrôles du rapport, plutôt que sur la seule présence de messages dans le terminal. Un contrôle manuel reste utile pour les passages mal extraits.

### Encodage PowerShell

L’historique mentionne des accents mal affichés pendant les tests. Les lectures et écritures textuelles du projet utilisent explicitement UTF-8. L’affichage du terminal peut également nécessiter un réglage UTF-8 ; aucun réglage global de PowerShell n’a été modifié pour cette documentation.

### Variabilité du RAG

Le rapport montre une abstention sur le délai de notification, malgré une recherche techniquement correcte. Le prompt impose un ancrage documentaire, la température est fixée à 0 et les sources restent visibles. Ces mesures réduisent les réponses non fondées sans garantir la restitution de la réponse attendue. Les passages récupérés doivent être contrôlés.

### Interface sur petit écran

L’historique mentionne des métriques coupées. Le code actuel comporte des adaptations responsive, des métriques principales réparties sur deux colonnes et des réglages de hauteur, de marges et de retour à la ligne. La correction est visible dans l’implémentation ; une validation visuelle exhaustive sur petits écrans n’est pas établie par le rapport.

## Limites du projet

- La couverture et la qualité des réponses dépendent du corpus et de son extraction.
- Le retrieval peut retrouver des passages proches du sujet sans contenir l’information demandée.
- Top-K peut omettre le meilleur passage ; l’augmenter n’assure pas une amélioration.
- La comparaison de chunking porte sur un échantillon réduit, sans preuve de configuration optimale.
- La troncature à 256 tokens et la fenêtre de contexte du LLM limitent l’information utilisable.
- Ollama peut produire des formulations différentes ou ne pas respecter parfaitement le prompt, même avec une température de 0.
- Le score de similarité et les sources récupérées ne prouvent pas la vérité de la réponse.
- Les 12 validations sont techniques ; elles ne démontrent pas une exactitude juridique de 100 %.
- L’application est un prototype académique et ne remplace pas un avis juridique.

## Structure du projet

```text
WebCognitive/
├── .venv/                           # Environnement Python local
├── corpus/
│   ├── pdf/                         # 18 fichiers
│   ├── html/                        # 5 fichiers
│   ├── docx/                        # 3 fichiers
│   └── txt/                         # 4 fichiers
├── data/
│   └── chromadb/                    # Stockage vectoriel persistant
├── docs/
│   ├── questions_validation.md
│   └── chunking_evaluation.md
├── src/
│   ├── main.py                      # Ingestion et nettoyage
│   ├── parsers/
│   ├── preprocessing/
│   ├── chunking/
│   ├── embedding/                   # Inférence ONNX
│   ├── vectorization/               # Construction des embeddings
│   ├── vectorstore/                 # Indexation ChromaDB
│   ├── search/                      # Recherche sémantique
│   ├── rag/                         # Génération locale
│   ├── api/                         # Routes FastAPI
│   ├── frontend/                    # Interface Streamlit
│   ├── analytics/                   # Statistiques du corpus
│   ├── evaluation/                  # Évaluations et validation
│   └── output/
│       ├── corpus_clean.json
│       ├── corpus_chunks_embeddings.json
│       ├── analytics_summary.json
│       └── final_validation_report.json
├── README.md
├── requirements.txt
├── .gitignore
└── WEB_COGNITIVE_EXPLICATION_COMPLETE.md
```

## Technologies utilisées

| Technologie | Rôle |
| --- | --- |
| Python | Langage principal ; environnement local en version 3.10.11 |
| pypdf | Extraction du texte et des pages PDF |
| BeautifulSoup | Parsing des fichiers HTML |
| python-docx | Lecture des paragraphes et tableaux Word |
| Transformers | Tokenizer du modèle d’embedding |
| Hugging Face Hub | Accès aux fichiers du modèle présents dans le cache local |
| ONNX Runtime | Inférence du modèle d’embedding sur CPU |
| NumPy | Tableaux, calcul du pooling et normalisation des vecteurs |
| ChromaDB | Stockage persistant et recherche vectorielle |
| FastAPI | API HTTP du moteur |
| Pydantic | Validation des requêtes de chat |
| Uvicorn | Serveur de l’application FastAPI |
| HTTPX | Appels HTTP du RAG vers Ollama et contrôles de services |
| Requests | Appels HTTP du front-end vers FastAPI |
| Ollama | Exécution locale du modèle de génération |
| llama3.2:3b | Modèle de génération des réponses |
| Streamlit | Interface de chat et d’analyse |
| Plotly | Trois graphiques interactifs du corpus |
| Git | Suivi des versions du projet |

## Commandes de lancement sous Windows PowerShell

Ces commandes documentent le fonctionnement existant. Elles n’ont pas été exécutées pendant la rédaction.

Depuis la racine, activer l’environnement dans chaque terminal Python :

```powershell
cd Webcognitive-Nachit-Hatim
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Vérifier Ollama et ses modèles :

```powershell
ollama list
Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags'
```

Si le serveur n’est pas déjà actif, le démarrer dans un terminal dédié :

```powershell
ollama serve
```

Lancer FastAPI dans un autre terminal :

```powershell
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

Lancer Streamlit dans un troisième terminal :

```powershell
python -m streamlit run src/frontend/app.py
```

- Interface : `http://localhost:8501`
- Swagger : `http://127.0.0.1:8000/docs`
- Santé de la base : `http://127.0.0.1:8000/health`

Pour une validation ultérieure, avec les services lancés si l’on souhaite les tester :

```powershell
python -m src.evaluation.final_validation
```

Cette dernière commande réécrit `src/output/final_validation_report.json`, tout en contrôlant la préservation des données préparées.

Le fonctionnement hors Internet suppose que les dépendances, le tokenizer, le modèle ONNX, le modèle Ollama, les JSON préparés et la base soient déjà présents. Le README décrit le téléchargement initial du modèle d’embedding. Une installation neuve ne dispose pas automatiquement de ces artefacts.

## Démonstration devant le professeur

1. Ouvrir Swagger et présenter les routes de l’API.
2. Exécuter `GET /health` et montrer la collection `rgpd_corpus` ainsi que les 6 071 chunks.
3. Ouvrir Streamlit sur `http://localhost:8501`.
4. Choisir **Chat RGPD**, conserver Top-K = 5 et poser : « Qu’est-ce qu’une donnée personnelle ? »
5. Montrer la réponse obtenue, le modèle et le nombre de sources.
6. Déplier les sources et commenter les fichiers, les pages, les scores et les identifiants.
7. Expliquer que Top-K règle le nombre de passages transmis avant la génération ; si la valeur change, soumettre à nouveau la question pour comparer.
8. Passer en mode **Analyse du corpus**.
9. Montrer les 30 documents, les 6 071 chunks et les tailles moyennes.
10. Présenter les trois graphiques et les documents dominants.

Une autre question possible est : « Dans quel délai une violation de données personnelles doit-elle être notifiée ? » Le rapport montre qu’une formulation voisine a conduit à une abstention. Ce cas permet d’expliquer le rôle du retrieval et l’intérêt de consulter les passages, sans promettre une réponse identique à chaque démonstration.

La démonstration utilise les données déjà préparées ; elle ne nécessite pas d’appeler `/index`.

## Questions possibles du professeur

| Question | Réponse courte |
| --- | --- |
| C’est quoi le chunking ? | Le découpage d’un document en passages plus courts, pour rechercher des informations précises. |
| Pourquoi overlap 100 ? | Pour conserver du contexte entre deux passages voisins et réduire les pertes aux frontières. |
| C’est quoi un embedding ? | Un vecteur numérique qui représente un texte et permet de comparer sa proximité avec d’autres textes. |
| Pourquoi 384 dimensions ? | C’est la dimension de sortie du modèle all-MiniLM-L6-v2 utilisé dans le projet. |
| Pourquoi ChromaDB ? | Pour stocker localement les vecteurs et retrouver les passages proches d’une question. |
| Pourquoi ONNX Runtime ? | Pour exécuter le même modèle sur CPU malgré le blocage de PyTorch par Windows. |
| Pourquoi Ollama ? | Pour exécuter localement le modèle de génération llama3.2:3b. |
| C’est quoi un RAG ? | Une génération de réponse précédée d’une recherche de passages documentaires servant de contexte. |
| C’est quoi Top-K ? | Le nombre de passages récupérés avant la génération ; il vaut 5 par défaut. |
| Que signifie le score de similarité ? | Une proximité sémantique entre question et passage, sans garantie de vérité. |
| Pourquoi FastAPI ? | Pour exposer les fonctions du moteur à travers des routes HTTP et relier les composants. |
| Pourquoi Streamlit ? | Pour proposer une interface Python de chat, de consultation des sources et de visualisation du corpus. |
| Est-ce que le système fonctionne sans Internet ? | Oui, une fois les dépendances, les modèles et les données installés localement. |
| Quelles sont les limites ? | Le corpus peut être incomplet, la recherche peut manquer le bon passage et le LLM peut se tromper ou s’abstenir. |

## État final du projet

Le code et les artefacts présents couvrent **8 étapes sur 8 terminées**, du corpus à la validation finale.

| Élément | État vérifié |
| --- | --- |
| Documents | 30 |
| Chunks | 6 071 |
| Dimension des embeddings | 384 |
| Collection | `rgpd_corpus` |
| Modèle Ollama | `llama3.2:3b` |
| Questions de validation | 12 sur 12 validées techniquement |
| Chat RGPD | Fonctionnel selon le rapport conservé |
| Analyse du corpus | Fonctionnelle selon le rapport conservé |
| Dataviz | Trois graphiques fonctionnels selon le rapport conservé |
| Application locale | Fonctionnelle lors de la validation du 8 novembre 2026 |

Les valeurs numériques demandées correspondent aux fichiers présents. La précision d’architecture à retenir est la lecture directe du résumé JSON par le mode analytique. Les succès techniques attestent du fonctionnement de la chaîne ; la qualité des réponses exige une vérification humaine des passages et des sources.
