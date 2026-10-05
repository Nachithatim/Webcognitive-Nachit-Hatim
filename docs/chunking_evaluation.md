# Évaluation des configurations de chunking

Échantillon : les trois documents ci-dessous, dans leur intégralité, lus depuis `src/output/corpus_clean.json`.

- `01_guide_securite_donnees_CNIL_2024.pdf`
- `02_rgpd_reglement_ue_2016_679.pdf`
- `03_guide_rgpd_developpeur_CNIL.html`

Modèle : `sentence-transformers/all-MiniLM-L6-v2`, ONNX Runtime, `CPUExecutionProvider`. Inférence locale, sans PyTorch.

| Configuration | Taille / overlap | Chunks | Moyenne (car.) | Min | Max | Embeddings de chunks | Dimension | Temps (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | 300 / 50 | 2878 | 245.0 | 130 | 299 | 2878 | 384 | 23.03 |
| B | 500 / 100 | 1758 | 415.1 | 178 | 499 | 1758 | 384 | 27.55 |
| C | 800 / 150 | 1049 | 676.1 | 320 | 799 | 1049 | 384 | 22.36 |

Les temps mesurés incluent le chunking, les embeddings des chunks, les trois embeddings de questions et la recherche en mémoire. Ils excluent la lecture du corpus, le chargement initial du modèle et l'export.

Chargement initial du modèle : 1.13 s. Une seule mesure par configuration, dans l'ordre A, B, C ; les temps restent indicatifs.

Le nombre d'embeddings du tableau compte uniquement les chunks ; trois embeddings de questions sont également générés par configuration.

## Résultats des questions

### Question 1

Dans quel délai une violation de données présentant un risque doit-elle être notifiée à la CNIL ?

**Configuration A — score 0.698845**

Source : `01_guide_securite_donnees_CNIL_2024.pdf`

Meilleur chunk :

```text
de toutes les violations de données personnelles.
• Notifier80 à la CNIL, dans les 72 heures (tel que prévu par le RGPD), les violations présentant un risque
pour les droits et libertés des personnes et, en cas de de risque élevé et sauf exception prévue par
```

**Configuration B — score 0.675159**

Source : `01_guide_securite_donnees_CNIL_2024.pdf`

Meilleur chunk :

```text
réagir en cas de violation de
données (atteinte à la confidentialité, l’intégrité ou la disponibilité).
Il convient d’être préparé à l’éventualité d’un incident pour intervenir à temps et de manière
appropriée, en intégrant l’objectif de limiter les effets pour les personnes dont les données sont
concernées. Le responsable de traitement peut être amené à notifier la CNIL ou informer les
personnes concernées de l’incident en fonction du risque pour celles-ci.
```

**Configuration C — score 0.648684**

Source : `01_guide_securite_donnees_CNIL_2024.pdf`

Meilleur chunk :

```text
cas de de risque élevé et sauf exception prévue par
le RGPD81, informer les personnes concernées pour qu’elles puissent en limiter les conséquences82.
Ce qu’il ne faut pas faire
• Attendre que les personnes concernées ou des tiers détectent un incident et le signalent.
• Omettre l’analyse des risques qu’une violation de données personnelles pourrait avoir pour les
droits et libertés des personnes.
• Attendre d’avoir des informations précises pour notifier la CNIL alors qu’il est clairement établi
qu’une violation s’est produite. Les notifications de données peuvent être transmises en deux
temps: une initiale, dans les 72h, puis une complémentaire ensuite si nécessaire.
```

### Question 2

Qu'est-ce qu'une donnée à caractère personnel selon le RGPD ?

**Configuration A — score 0.685447**

Source : `01_guide_securite_donnees_CNIL_2024.pdf`

Meilleur chunk :

```text
doit obligatoirement être menée selon le RGPD 88. Une AIPD
comporte non seulement une partie dédiée à la réflexion sur les risques, objet de la présente fiche,
mais également une partie dédiée au volet juridique des traitements de données personnelles.
```

**Configuration B — score 0.613642**

Source : `01_guide_securite_donnees_CNIL_2024.pdf`

Meilleur chunk :

```text
pratiques d’administration, d’audits, etc.
59 Entendu au sens du RGPD.
60 Articles 5.2 et 24.1 du RGPD.
61 La Commission européenne a publié des clauses contractuelles types sur lesquelles ce contrat peut reposer (voir « Clauses
contractuelles types entre responsable de traitement et sous-traitant », cnil.fr).
62 Un incident de sécurité est caractérisé de « violation de données à caractère personnel » lorsqu’il touche à des données
personnelles.
```

**Configuration C — score 0.607299**

Source : `02_rgpd_reglement_ue_2016_679.pdf`

Meilleur chunk :

```text
caractère personnel et d'autres droits fondamentaux,
lorsque l'intérêt public le commande, notamment le traitement des données à caractère personnel dans le
domaine du droit du travail et du droit de la protection sociale, y compris les retraites, et à des fins de sécurité,
de surveillance et d'alerte sanitaire, de prévention ou de contrôle de maladies transmissibles et d'autres menaces
graves pour la santé.
```

### Question 3

Quelle approche permet d'intégrer la protection des données dès la conception d'un projet informatique ?

**Configuration A — score 0.767487**

Source : `02_rgpd_reglement_ue_2016_679.pdf`

Meilleur chunk :

```text
règles internes et mettre en œuvre des mesures qui
respectent, en particulier, les principes de protection des données dès la conception et de protection des données
par défaut.
```

**Configuration B — score 0.745373**

Source : `01_guide_securite_donnees_CNIL_2024.pdf`

Meilleur chunk :

```text
INFORMATIQUES
Intégrer la sécurité et la protection des données personnelles au plus tôt
dans les projets.
La protection des données personnelles doit être intégrée dans le cycle de développement
informatique dès la phase de conception et pour les configurations par défaut afin d’offrir aux
personnes concernées une meilleure maîtrise de leurs données et de limiter les erreurs, pertes,
modifications non autorisées, ou mauvais usages de celles-ci dans les applications.
```

**Configuration C — score 0.707787**

Source : `01_guide_securite_donnees_CNIL_2024.pdf`

Meilleur chunk :

```text
28
FICHE 11 - ENCADRER LES DÉVELOPPEMENTS
INFORMATIQUES
Intégrer la sécurité et la protection des données personnelles au plus tôt
dans les projets.
La protection des données personnelles doit être intégrée dans le cycle de développement
informatique dès la phase de conception et pour les configurations par défaut afin d’offrir aux
personnes concernées une meilleure maîtrise de leurs données et de limiter les erreurs, pertes,
modifications non autorisées, ou mauvais usages de celles-ci dans les applications.
Les précautions élémentaires
• Intégrer la protection des données, y compris ses exigences en termes de sécurité des données,
dès la conception de l’application ou du service.
```

## Configuration retenue

Nous conservons B : `chunk_size=500`, `overlap=100`. Cette configuration offre un compromis entre contexte et nombre de vecteurs. Ces trois questions sur un échantillon restreint ne démontrent pas à elles seules un avantage net d'une autre configuration. Un score cosinus plus élevé ne garantit pas que le passage répond mieux à la question.

Lecture des résultats : A retrouve explicitement les 72 heures pour la question 1 ; C retrouve aussi ce délai, tandis que B retourne un passage général sans délai. Pour la question 2, aucun meilleur chunk ne donne la définition demandée. Pour la question 3, les trois configurations retrouvent la protection dès la conception, avec davantage de contexte pour B et C. A améliore donc la première recherche, sans démontrer une amélioration globale suffisante pour remplacer B.

Le tokenizer existant tronque à 256 tokens : un chunk de 800 caractères peut dépasser cette limite selon son contenu. Les paramètres du pipeline et du modèle n'ont pas été modifiés.

## Erreurs

Aucune erreur rencontrée.
