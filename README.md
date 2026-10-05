# WebCognitive Engine

## Thématique

RGPD et protection des données personnelles.

## Présentation du projet

WebCognitive Engine est une application intelligente de recherche
d'information basée sur un corpus documentaire multi-formats.

L'objectif est de permettre à un utilisateur d'interroger un ensemble
de documents consacrés au RGPD en langage naturel et de retrouver
les informations les plus pertinentes.

Le projet est conçu pour fonctionner entièrement en local avec des
technologies open-source.

## Corpus documentaire

Le corpus contient 30 documents consacrés au RGPD et à la protection
des données personnelles.

Les documents sont disponibles sous plusieurs formats :

- PDF
- HTML
- DOCX
- TXT

Le corpus aborde notamment :

- les principes généraux du RGPD ;
- les droits des personnes ;
- le consentement ;
- les violations de données personnelles ;
- la sécurité des données ;
- la protection des données dès la conception ;
- les analyses d'impact relatives à la protection des données (AIPD) ;
- le rôle du délégué à la protection des données (DPO) ;
- les responsables de traitement et les sous-traitants ;
- les transferts de données hors de l'Union européenne ;
- l'intérêt légitime ;
- le droit à l'effacement et le droit à la portabilité.

## Objectif général

L'objectif du projet est de transformer un corpus documentaire
hétérogène en une base de connaissances exploitable par un moteur
de recherche sémantique.

Le système devra permettre d'extraire, nettoyer, structurer,
découper et vectoriser les documents afin de pouvoir effectuer
des recherches basées sur le sens et non uniquement sur des
mots-clés exacts.

## Étape 1 - Cadrage, corpus et stratégie d'ingestion

Cette première étape consiste à définir le périmètre du projet
et à constituer un corpus documentaire cohérent.

Travail réalisé :

- choix de la thématique : RGPD et protection des données personnelles ;
- constitution d'un corpus de 30 documents ;
- utilisation de plusieurs formats : PDF, HTML, DOCX et TXT ;
- organisation des documents par format ;
- exploration manuelle du corpus ;
- création de questions de validation ;
- mise en place d'une arborescence propre du projet ;
- préparation du versioning avec Git ;
- préparation d'un environnement Python isolé.

Les questions permettant de vérifier le contenu du corpus sont
disponibles dans :

`docs/questions_validation.md`

## Étape 2 - Pipeline de parsing et prétraitement

La deuxième étape consiste à développer un pipeline Python capable
de lire automatiquement les différents formats du corpus.

Le système devra notamment :

- extraire le texte des fichiers PDF ;
- extraire le contenu principal des pages HTML ;
- lire les fichiers DOCX ;
- lire les fichiers TXT ;
- nettoyer les textes extraits ;
- supprimer les espaces et retours à la ligne inutiles ;
- gérer les problèmes d'encodage ;
- normaliser le contenu ;
- conserver les métadonnées des documents ;
- exporter les données nettoyées dans un format unifié comme JSON
  ou Markdown.

Bibliothèques prévues :

- pdfplumber ou PyPDF ;
- BeautifulSoup ;
- python-docx ;
- re ;
- json.

## Étape 3 - Chunking et vectorisation

La troisième étape consiste à préparer les textes pour la recherche
sémantique.

Les textes nettoyés seront découpés en segments appelés "chunks".

Un système d'overlap sera utilisé afin de conserver le contexte entre
deux segments successifs.

Chaque chunk sera ensuite transformé en représentation numérique
à l'aide d'un modèle d'embedding local.

Le modèle envisagé est :

`all-MiniLM-L6-v2`

via la bibliothèque :

`sentence-transformers`

Ces embeddings permettront ensuite de comparer la proximité
sémantique entre une question utilisateur et les différents
passages du corpus.

## Technologies utilisées ou prévues

- Python
- Git
- Markdown
- JSON
- pdfplumber / PyPDF
- BeautifulSoup
- python-docx
- Regex
- sentence-transformers
- Hugging Face
- NumPy

## Organisation du projet

```text
WebCognitive/
├── corpus/
│   ├── pdf/
│   ├── html/
│   ├── docx/
│   └── txt/
├── docs/
│   └── questions_validation.md
└── README.md