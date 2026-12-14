# 🛡️ Veille DevSecOps — Agent IA & RAG

Agent autonome qui automatise la recherche, le filtrage et l'évaluation technique des offres d'**alternance** DevSecOps/Cloud/Sécurité — jusqu'à recommander le bon CV et générer une ébauche de candidature. Il combine l'**API officielle France Travail** (OAuth2), le **scraping multi-plateformes** (Playwright) et une **analyse IA collaborative à deux modèles** (Groq : `openai/gpt-oss-120b` + `qwen/qwen3.8-27b`) enrichie d'une **mémoire vectorielle persistante (RAG avec ChromaDB)**. Le pipeline tourne entièrement en autonomie via **GitHub Actions**, sans qu'aucune machine personnelle ait besoin d'être allumée.

> 🎯 Conçu pour un étudiant en MSc Cybersécurité & Cloud à Epitech Nancy, sans permis de conduire : seules les offres en **alternance**, à **Nancy et alentours** ou en **télétravail intégral non ambigu**, passent les filtres.

---

## ✨ Fonctionnalités

### Recherche & collecte
- 🌍 **API France Travail (Offres d'emploi v2)** : OAuth2 *client credentials*, recherches ciblées Nancy 30 km + France entière par mot-clé, filtrées `natureContrat=E2` (alternance)
- 🎓 **API La Bonne Alternance** (`api.apprentissage.beta.gouv.fr`) : agrégateur officiel de l'État dédié à l'alternance (France Travail + CFA + entreprises), interrogé par **code ROME** plutôt que mot-clé — une recherche locale (départements 54/57/55/88) et une recherche nationale sans restriction de lieu ni de télétravail (candidat disponible partout en France). Ne renvoie que des offres d'apprentissage/professionnalisation par construction
- 🔎 **Scraping HelloWork** (alternance, triées par date) — 3 recherches par mot-clé : Nancy & alentours (20 km), full remote, et France entière sans restriction de lieu. APEC a été retiré (page bloquée, timeout systématique). Indeed, Welcome to the Jungle et Choose Your Boss ont été retirés : les trois sont protégées par Cloudflare (blocage systématique pour les deux premiers ; blocage de session dès la 2e requête rapprochée, persistant même avec 10s de pause, pour le troisième) — voir historique Git pour le détail de chaque investigation
- 🩺 **Diagnostic automatique des blocages de scraping** : capture d'écran (une par domaine et par run) en cas d'échec réellement anormal, uploadée en artefact CI (`debug_screenshots/`) — un simple "0 résultat" pour une recherche pointue n'est plus confondu avec un vrai blocage/site cassé
- 🔑 **Mots-clés paramétrables** : liste centrale (`MOTS_CLES_COMPLETS`) couvrant SecOps, Cloud Security Engineer, DevSecOps, DevOps, SRE, Ingénieur Cloud, etc.
- 🎒 **Collecte des offres de stage en parallèle de l'alternance** : France Travail (recherche par mot-clé + « stage », sans filtre `natureContrat` fiable côté API — le tri se fait par texte) et HelloWork (`c=Stage`, une seule recherche France entière — pas les 3 variantes de l'alternance, pour ne pas doubler le temps de scraping Playwright et dépasser le timeout CI) sont aussi interrogés pour le stage ; La Bonne Alternance reste alternance-only par construction et n'est pas utilisée pour le stage. Chaque offre de stage est analysée par la même IA, avec le même quota partagé, puis écrite dans un **fichier Excel séparé** (`suivi_stages_<groupe>.xlsx`) pour ne jamais mélanger alternance et stage dans un même fichier
- 📰 **LesJeudis (alternance + stage, sans analyse IA)** : API JSON publique découverte par inspection du trafic réseau du site (pas de clé requise, pas de scraping HTML) — recherche par mot-clé avec filtre serveur fiable sur le type de contrat (`employment_type`). Volontairement **sans passage par l'IA** (le site est généraliste, pas alternance/stage-only comme La Bonne Alternance, et y ajouter une analyse IA consommerait vite le quota Groq partagé) : les offres sont juste filtrées (anti-école, anti-secteur public) et listées brutes (entreprise, titre, lien) dans `suivi_lesjeudis_<groupe>.xlsx`

### Exécution parallèle (matrix GitHub Actions)
- 🧩 Les mots-clés sont répartis en **4 groupes indépendants** (`secu`, `cloud-devops`, `infra-sre`, `dev`) qui tournent **en parallèle** sur 4 runners distincts
- 🔗 Un job **`fusionner`** rassemble les résultats des 4 groupes en un seul **Excel Master**, dédupliqué par lien d'offre

### Filtrage (avant de consommer du temps IA)
- 🚪 **Filtre géographique désactivé temporairement** (`veille/pipeline.py`, candidat disponible partout en France) : toutes les offres passent ce filtre quelle que soit la ville, tant que les autres filtres (école, contrat, secteur public) sont respectés. Le filtre existe toujours dans `core/filtres.py` (`filtre_logistique`) et peut être réactivé en décommentant 2 lignes dans `pipeline.py`. Les noms de villes et d'écoles restent comparés par **mot entier**, accents ignorés (fini "Metzervisse" qui matche "Metz" ou "Pepsi" qui matche "EPSI")
- 📋 **Filtre type de contrat** : exige la présence explicite d'un terme d'alternance/apprentissage — écarte les CDI/CDD classiques (appliqué au scraping uniquement, les deux API ne renvoient que de l'alternance par construction)
- 🎓 **Anti-écoles concurrentes** : liste noire (ISCOD, CESI, OpenClassrooms, EPSI, Sup de Vinci…), filtre indépendant appliqué à toutes les sources — un code postal 54 ne permet plus de le contourner
- 🔁 **Anti-doublons inter-runs** : mémoire de 14 jours par groupe (`historique_offres_<groupe>.json`), avec normalisation des URLs (APEC) et du code postal (comparaison stricte du département, pas une recherche de sous-chaîne)
- 🔁 **Anti-doublons intra-run, avant l'appel IA** : une même offre postée sur plusieurs sources (ex: France Travail + La Bonne Alternance, qui resyndique souvent France Travail) est détectée par similarité de texte (`difflib`) et ne consomme qu'**une seule** analyse IA — le lien supplémentaire est simplement rattaché à l'entrée existante

### Analyse IA collaborative (deux modèles hébergés chez Groq)
- 🧠 **Étape 1 — dégrossissage rapide** (Groq, `openai/gpt-oss-120b`) : note technique `/10`, points forts, technos à découvrir, verdict, titre et entreprise
- 🔬 **Étape 2 — relecture critique** (Groq, `qwen/qwen3.8-27b`) : un second modèle, **d'une autre famille**, relit l'analyse complète du premier et produit la version **finale**. Le score initial et un résumé de l'ajustement (`✅ Confirmé` / `🔧 Ajusté`) sont conservés pour traçabilité
- 🗃️ **Mémoire vectorielle RAG (ChromaDB)**, une base par groupe : chaque offre est vectorisée et comparée aux évaluations passées, injectée en **référence de calibration uniquement** (jamais recopiée telle quelle)
- 🔄 **Boucle de feedback réel** (`feedback_candidatures.json`, versionné dans Git) : l'utilisateur y enregistre le résultat réel d'une candidature (`entretien` / `refus` / `sans_reponse` + date), reporté dans les métadonnées ChromaDB au début de chaque run. La calibration RAG (étapes 1 **et** 2) en tient compte pour recalibrer sur des résultats réels plutôt que sur la seule cohérence de l'IA avec elle-même
- 🏢 **Nom d'entreprise fiabilisé** : pour les offres France Travail, le nom structuré fourni par l'API est utilisé en priorité plutôt que de laisser l'IA le deviner du texte libre
- 🛡️ **Filet de sécurité anti-format cassé** : validation systématique du format de note (extraction par regex, bornée entre 0 et 10), retry automatique sur erreur de rate-limit (429)
- 🔁 **Pas d'offre perdue sur panne IA** : si l'analyse échoue (fournisseur indisponible, erreur réseau), l'offre n'est **pas** inscrite dans l'historique anti-doublons et sera retentée au run suivant
- 🎯 **Quota de sécurité** (`MAX_ANALYSES_PAR_RUN = 35`) : plafonne le nombre d'analyses IA par run et par groupe, partagé entre France Travail, La Bonne Alternance et le scraping (dans cet ordre) — au-delà des limites Groq gratuites (200K tokens/jour) si les 4 groupes tirent chacun sur leur plein quota le même jour ; le filet de sécurité anti-rate-limit (retry) absorbe les dépassements ponctuels
- ✍️ **Génération de candidature** : pour toute offre notée ≥ 8/10 (score final), un message d'accroche LinkedIn et une ébauche de lettre de motivation sont générés automatiquement, à partir du profil du candidat, des points forts identifiés et du texte de l'offre

### Recommandation de CV
- 📄 **Un CV adapté par groupe**, en 2 versions chacun :
  - **Design** (mise en page colorée, tags de compétences) — pour un envoi manuel ou LinkedIn
  - **ATS** (une colonne, texte brut) — pour les formulaires de candidature en ligne qui reparsent automatiquement le CV
- Chaque groupe met en avant des compétences et projets différents (ex: `secu` → Cybersécurité en premier ; `infra-sre` → Systèmes & Réseaux en premier)
- Les liens vers les 2 versions (`CV (design)` / `CV (ATS)`) sont ajoutés automatiquement dans l'Excel, pointant vers le repo GitHub — plus besoin de deviner quel CV joindre à quelle candidature

### Sorties & notifications
- 📊 **Tableau de bord Excel** par groupe + Master fusionné : entreprise, poste, score final, score initial, ajustement collaboratif, verdict, CV recommandés, message LinkedIn, lettre de motivation, colonnes **Statut**/**Notes perso** libres. En-tête figée, filtres automatiques et largeurs de colonnes adaptées
- 🎨 **Mise en forme conditionnelle** sur le score final : vert (≥ seuil de candidature), orange (5 à ce seuil), rouge (< 5) — repérer les offres intéressantes d'un coup d'œil sans lire chaque ligne
- 🧹 **Revalidation rétroactive** : à chaque run (même sans nouvelle offre), les lignes déjà présentes dans l'Excel sont repassées aux filtres secteur public et écoles concurrentes actuels (Entreprise + Titre du Poste + Verdict IA, seules infos conservées a posteriori) et retirées si elles ne passeraient plus — utile quand le filtre s'améliore après coup, sans purge manuelle
- 💾 **Sorties garanties même en cas de crash** : l'historique, le rapport Markdown et l'Excel sont écrits dans un bloc `finally`, donc les analyses déjà faites ne sont pas perdues si le scraping plante en cours de run
- 📁 **Rapports Markdown quotidiens**, archivés par jour et par groupe
- 🔔 **Alertes Discord en temps réel** dès qu'une offre passe tous les filtres
- 📧 **E-mail de fin de pipeline** (Gmail SMTP) : résumé chiffré (nombre d'offres, meilleure offre du jour), lien vers le run, Excel Master en pièce jointe — envoyé que le run réussisse ou échoue

### Automatisation (CI/CD)
- ⏰ **GitHub Actions** : exécution quotidienne programmée (`cron`) + déclenchement manuel (`workflow_dispatch`)
- 🔒 **Concurrency guard** : empêche deux runs de tourner en parallèle
- 💾 **Persistance via cache** (pas de commit Git) : mémoire IA, historique anti-doublons, Excel et rapports survivent d'un run à l'autre grâce au cache GitHub Actions
- ⚡ **Runs plus rapides** : cache pip, cache du navigateur Chromium (clé sur la version de Playwright) et cache du modèle d'embedding ChromaDB ; `sentence-transformers` (et donc PyTorch) n'est plus installé, ChromaDB utilise son modèle ONNX intégré
- 🧪 **Tests unitaires comme garde-fou quotidien** : `pytest` (avec seuil de couverture) tourne à chaque push et **avant chaque veille**. En cas d'échec : e-mail d'alerte et veille bloquée pour la journée, pour ne jamais lancer une collecte sur du code cassé — voir la section Tests
- 📦 **Artefacts téléchargeables** : résultats de chaque groupe + Master, conservés 30 jours

---

## 🏗️ Architecture

```
.
├── veille_devsecops.py             # Point d'entrée (appelle veille.main.executer)
├── veille/                          # Package principal
│   ├── main.py                      #   Générateurs d'offres par source + executer()
│   ├── pipeline.py                  #   OffreCandidate + Pipeline (filtres, dédup, IA, Discord) commun à toutes les sources
│   ├── fusion.py                    #   Fusion des Excel de groupe en Master (python -m veille.fusion)
│   ├── core/                        #   constantes (sans effet de bord), config (env + clients à la demande), filtres, historique, utils, feedback
│   ├── collecte/                    #   France Travail, La Bonne Alternance, scraping Playwright
│   ├── ia/                          #   Analyse IA collaborative (Groq, deux modèles) + RAG
│   └── sortie/                      #   Rapport Markdown, Excel (+ excel_style), notifications Discord
├── tests/                           # Tests unitaires pytest (tests/fixtures : pages HTML locales pour le scraping)
├── requirements.txt                 # Dépendances d'exécution (requirements-dev.txt pour les tests)
├── pyproject.toml                   # Configuration pytest et couverture (seuil minimal)
├── .pre-commit-config.yaml          # Hook pre-push : lance les tests avant chaque git push
├── .env                             # Secrets locaux (non versionné)
├── .github/workflows/veille.yml    # Pipeline CI/CD (tests → matrix 4 groupes → fusion → email)
├── .github/workflows/tests.yml     # Tests + couverture, à chaque push / PR et appelé par veille.yml
├── cv/                              # CV par groupe, versionnés dans Git (fichiers statiques)
│   ├── CV_Bonkey_FIAGNIGBE_admin-systeme-cyber.pdf
│   ├── CV_Bonkey_FIAGNIGBE_devops.pdf
│   ├── CV_Bonkey_FIAGNIGBE_dev.pdf
│   └── archive/                     # Anciens CV (Deniz), conservés mais non utilisés par l'app
├── feedback_candidatures.json       # Retour réel des candidatures, VERSIONNÉ (voir Analyse IA)
├── historique_offres_<groupe>.json # Anti-doublons (14 jours), un par groupe — géré par le cache CI
├── memoire_ia_<groupe>/            # Mémoire vectorielle ChromaDB, une par groupe — géré par le cache CI
├── suivi_candidatures_<groupe>.xlsx # Tableau de bord Excel (alternance) par groupe — géré par le cache CI
├── suivi_candidatures_MASTER.xlsx  # Tableau de bord alternance fusionné (job "fusionner")
├── suivi_stages_<groupe>.xlsx      # Tableau de bord Excel (stage) par groupe, fichier séparé — géré par le cache CI
├── suivi_stages_MASTER.xlsx        # Tableau de bord stage fusionné (job "fusionner")
├── suivi_lesjeudis_<groupe>.xlsx   # Offres LesJeudis brutes (sans IA) par groupe — géré par le cache CI
├── suivi_lesjeudis_MASTER.xlsx     # Offres LesJeudis fusionnées (job "fusionner")
├── debug_screenshots/               # Captures de diagnostic sur blocage de scraping — artefact CI du run, non persistant
└── Historique/
    └── AAAAMMJJ/
        └── <groupe>/
            └── rapport_alternances.md
```

### Pipeline de traitement (par groupe, en parallèle)

```
     Tests unitaires (job "tests") — en échec ? → e-mail d'alerte,
     veille et fusion NON lancées ce jour-là
                            ▼
     Application du feedback réel (feedback_candidatures.json) dans
     la mémoire RAG du groupe — une fois, avant de traiter les offres
                            ▼
┌─ MOTEUR 1 ─────────┐  ┌─ MOTEUR 2 ─────────────┐  ┌─ MOTEUR 3 ──────────────────────┐
│ API France Travail │  │ API La Bonne Alternance│  │ Scraping Playwright              │
│ (OAuth2), par      │  │ par code ROME du       │  │ (HelloWork)                      │
│ mot-clé du groupe  │  │ groupe (local + nationale)│  │                                │
└──────────┬──────────┘  └───────────┬────────────┘  └────────────────┬─────────────────┘
           └──────────────────────────┬─────────────────────────────────┘
                            ▼
       Anti-doublons inter-runs (mémoire 14 jours, URL + code postal)
                            ▼
     Anti-doublons intra-run (similarité de texte, avant appel IA)
                            ▼
     Filtre géographique (désactivé temporairement — candidat disponible partout en France)
                            ▼
     Filtre type de contrat (alternance/apprentissage explicite)
                            ▼
     RAG : recherche d'un souvenir similaire dans ChromaDB
     → injection en RÉFÉRENCE uniquement, avec le résultat réel de
     candidature s'il est connu (jamais recopié tel quel)
                            ▼
        Étape 1 : analyse initiale (Groq, openai/gpt-oss-120b)
                            ▼
        Étape 2 : relecture critique et correction (Groq,
        qwen/qwen3.8-27b) → score final + traçabilité de l'ajustement
                            ▼
     Score final ≥ 8/10 ? → génération candidature (message LinkedIn
                             + lettre de motivation)
                            ▼
     Ajout du CV recommandé (design + ATS) selon le groupe
                            ▼
     Alerte Discord + rapport Markdown archivé
                            ▼
     Mise à jour du tableau de bord Excel du groupe
                            │
                            ▼ (job "fusionner", après les 4 groupes)
     Fusion des 4 Excel en un Master dédupliqué
                            ▼
     E-mail de fin de pipeline (résumé + Excel Master en pièce jointe)
```

## ⚙️ Prérequis

- [Python 3.11+](https://www.python.org/downloads/)
- Un compte [GroqCloud](https://console.groq.com) avec une clé API (gratuit)
- Un compte [francetravail.io](https://francetravail.io) avec une application souscrite à l'API **Offres d'emploi v2** (gratuit)
- Un compte sur [api.apprentissage.beta.gouv.fr](https://api.apprentissage.beta.gouv.fr) avec une clé d'accès à l'API **La Bonne Alternance** (gratuit, usage non lucratif)
- *(Optionnel)* Un webhook Discord pour les alertes
- *(Optionnel)* Un compte Gmail avec un mot de passe d'application pour les notifications e-mail

## 🚀 Installation (exécution locale)

```bash
# 1. Dépendances Python
pip install -r requirements.txt

# 2. Navigateur Chromium pour Playwright
playwright install chromium

# 3. (Recommandé) Outils de test + hook pre-push, voir la section Tests
pip install -r requirements-dev.txt
pre-commit install
```

## 🔐 Configuration

À la racine du projet, créez un fichier `.env` :

```env
# Identifiants API France Travail (Offres d'emploi v2)
FT_CLIENT_ID=votre_client_id_ici
FT_CLIENT_SECRET=votre_client_secret_ici

# Clé d'accès API La Bonne Alternance (apprentissage.beta.gouv.fr)
LBA_API_KEY=votre_cle_api_ici

# Clé API Groq (analyse et relecture)
GROQ_API_KEY=votre_cle_groq_ici

# Alertes Discord (optionnel)
WEBHOOK_DISCORD=votre_url_webhook_ici
```

> 💡 Les valeurs sont nettoyées automatiquement (`.strip()`). Si les clés France Travail ou La Bonne Alternance sont absentes, l'étape API correspondante est simplement ignorée et le reste du pipeline tourne quand même.

### Secrets GitHub Actions (pour le CI/CD)

Sur le repo GitHub → **Settings → Secrets and variables → Actions**, ajouter :

| Secret | Usage |
|---|---|
| `FT_CLIENT_ID` / `FT_CLIENT_SECRET` | API France Travail |
| `LBA_API_KEY` | API La Bonne Alternance |
| `GROQ_API_KEY` | Étapes 1 et 2 de l'analyse IA (Groq Cloud) |
| `WEBHOOK_DISCORD` | Alertes temps réel |
| `EMAIL_USERNAME` / `EMAIL_APP_PASSWORD` | Notification e-mail de fin de pipeline (Gmail) |

## ▶️ Utilisation

### Lancement manuel (un seul groupe, ex: test local)

```bash
GROUPE_ID=secu MOTS_CLES_GROUPE="SecOps,Cloud Security Engineer" python veille_devsecops.py
```

Sans `GROUPE_ID`/`MOTS_CLES_GROUPE`, le script traite l'intégralité de `MOTS_CLES_COMPLETS` sous l'identifiant `default`.

### Enregistrer le résultat réel d'une candidature

```bash
python -m veille.core.feedback "https://www.hellowork.com/fr-fr/emplois/12345.html" entretien 2026-09-12
```

L'URL est normalisée comme dans le pipeline (donc identique à la clé utilisée dans la mémoire RAG), le statut attendu est `entretien`, `refus` ou `sans_reponse`, la date est optionnelle (aujourd'hui par défaut). Le fichier `feedback_candidatures.json` est mis à jour et sera pris en compte au prochain run après commit.

### Fusionner des Excel de groupe localement

```bash
python -m veille.fusion resultats-bruts suivi_candidatures_MASTER.xlsx
python -m veille.fusion resultats-bruts suivi_stages_MASTER.xlsx "suivi_stages_*.xlsx"
python -m veille.fusion resultats-bruts suivi_lesjeudis_MASTER.xlsx "suivi_lesjeudis_*.xlsx"
```

### Automatisation (GitHub Actions)

Le workflow `.github/workflows/veille.yml` :
1. Lance d'abord les **tests unitaires** (workflow `tests.yml` réutilisé). S'ils échouent : un e-mail d'alerte part avec la sortie complète de `pytest` en pièce jointe, et **la veille du jour est bloquée** (groupes et fusion non exécutés)
2. Lance les 4 groupes (`secu`, `cloud-devops`, `infra-sre`, `dev`) **en parallèle**, chacun avec son sous-ensemble de mots-clés
3. Chaque groupe : applique le feedback réel connu, interroge France Travail (alternance + stage) + La Bonne Alternance (alternance uniquement) + scrape HelloWork (alternance + stage) + interroge l'API LesJeudis (alternance + stage, sans IA), déduplique, filtre, analyse puis relecture via Groq pour les 3 premières sources, associe le CV recommandé, met à jour ses trois Excel (alternance, stage, LesJeudis brut) et son historique
4. Une fois les 4 groupes terminés, le job `fusionner` télécharge leurs résultats et produit `suivi_candidatures_MASTER.xlsx`, `suivi_stages_MASTER.xlsx` **et** `suivi_lesjeudis_MASTER.xlsx` via `python -m veille.fusion` (même code de style Excel et même seuil que les groupes, plus de copie à synchroniser à la main)
5. Un e-mail de fin de pipeline est envoyé avec le résumé et l'Excel Master en pièce jointe

Déclenchement : automatique tous les jours (`cron`), ou manuel via l'onglet **Actions → Run workflow**. Après un correctif suite à une alerte de tests, ce lancement manuel permet de rattraper la veille du jour.

## 🧪 Tests

Les tests ne font **aucun appel réseau** : les API, Groq, ChromaDB, Discord et Playwright sont remplacés par des doublures (`tests/doublures.py`). Un seul test lance réellement Chromium, sur des pages HTML locales (`tests/fixtures/`), et il est ignoré si le navigateur n'est pas installé.

| Commande | Usage |
|---|---|
| `pytest` | Lance tout, en une vingtaine de secondes |
| `pytest -v` | Affiche chaque test par son nom : lisible comme une checklist des comportements attendus |
| `pytest --cov` | Ajoute le tableau de couverture par fichier avec les lignes non testées ; échoue sous le seuil `fail_under` de `pyproject.toml` |
| `pytest --cov --cov-report=html` | Génère `htmlcov/index.html`, à ouvrir dans un navigateur pour voir ligne par ligne ce qui est couvert |
| `pytest tests/test_filtres.py` | Un seul fichier, par exemple pendant qu'on retouche les filtres |

Ce qui est couvert : filtres, notes, utilitaires, historique, feedback, configuration, collecte (France Travail, La Bonne Alternance, scraping), analyse IA (prompts, mémoire RAG, retries), pipeline, rapport Markdown, Excel, Discord, fusion Master et point d'entrée.

Ce que les tests ne peuvent pas détecter : un changement de HTML sur HelloWork ou une évolution des API. Pour ça, seul un vrai run compte (`workflow_dispatch`, ou lancement local avec le `.env`).

### Avant chaque push (hook local)

`pre-commit install` (une seule fois, après `pip install -r requirements-dev.txt`) pose un hook `pre-push` : `git push` lance `pytest --cov` et refuse l'envoi si un test échoue ou si la couverture passe sous le seuil. Le push subit donc exactement la même vérification que la CI. Pour pousser malgré tout (rare) : `git push --no-verify`.

### En CI

- `tests.yml` tourne à chaque push et pull request, avec le tableau de couverture dans le résumé du job et la sortie complète de `pytest` en artefact
- `veille.yml` appelle ce même workflow **avant** de lancer la veille. En échec : e-mail d'alerte (`🚫 Tests en échec, veille bloquée aujourd'hui`) avec le rapport en pièce jointe, et les jobs `veille` et `fusionner` ne sont pas exécutés. Une fois le correctif poussé, relancer la veille depuis **Actions → Run workflow**

## 🔧 Personnalisation

| Paramètre | Emplacement | Valeur par défaut |
|---|---|---|
| Groupes et répartition des mots-clés | `matrix.include` dans `veille.yml` | 4 groupes (secu / cloud-devops / infra-sre / dev) |
| Liste complète des mots-clés | `MOTS_CLES_COMPLETS` (`core/constantes.py`) | 19 intitulés (SecOps → Développeur Logiciel) |
| Codes ROME par groupe (La Bonne Alternance) | `ROME_PAR_GROUPE` (`core/constantes.py`) | secu → M1802, cloud-devops → M1801, infra-sre → M1810, dev → M1805 |
| Zone géographique | `VILLES_54` / `VILLES_TER_NANCY` / `SIGNAUX_FULL_REMOTE` (`core/filtres.py`) | Nancy et banlieue / 54 / Toul / Lunéville / Pont-à-Mousson / Metz / Thionville / Sarrebourg / Bar-le-Duc / Épinal / télétravail intégral non ambigu |
| Écoles écartées | `ECOLES_CONCURRENTES` (`core/filtres.py`) | ISCOD, CESI, OpenClassrooms, Sup de Vinci, My Digital School, EPSI, NEXA Digital School, REDSUP, 2i Academy, Studi CFA, EEMI Paris |
| Terme de contrat exigé | `MOTS_ALTERNANCE` (`core/filtres.py`) | alternance, alternant, apprenti, contrat de pro |
| CV recommandé par groupe | `CV_PAR_GROUPE` (`core/constantes.py`) | secu/infra-sre → `cv/CV_Bonkey_FIAGNIGBE_admin-systeme-cyber.pdf`, cloud-devops → `cv/CV_Bonkey_FIAGNIGBE_devops.pdf` |
| Seuil de génération de candidature | `SEUIL_CANDIDATURE` (`core/constantes.py`) | 8.0 / 10 |
| Seuil de similarité mémoire RAG | `SEUIL_DISTANCE_RAG` (`core/constantes.py`) | distance < 1.0 |
| Seuil de similarité anti-doublons intra-run (avant appel IA) | `SEUIL_SIMILARITE_DEDUP` (`core/utils.py`) | ratio `difflib` ≥ 0.85 |
| Statuts de feedback réel | `feedback_candidatures.json` | `entretien` / `refus` / `sans_reponse` (texte libre accepté) |
| Quota d'analyses IA par run/groupe | `MAX_ANALYSES_PAR_RUN` (`core/constantes.py`) | 35 |
| Pause entre deux analyses IA | `PAUSE_ENTRE_ANALYSES` (`core/constantes.py`) | 2 s |
| Durée de mémoire anti-doublons | `JOURS_MEMOIRE` (`core/constantes.py`) | 14 jours |
| Modèle étape 1 (dégrossissage) | `MODELE_IA` (`core/constantes.py`) | `openai/gpt-oss-120b` (Groq) |
| Modèle étape 2 (relecture) | `MODELE_IA_VALIDATION` (`core/constantes.py`) | `qwen/qwen3.8-27b` (Groq) |
| Fichier Excel (alternance) | `FICHIER_EXCEL` (`core/config.py`) | `suivi_candidatures_<groupe>.xlsx` |
| Fichier Excel (stage) | `FICHIER_EXCEL_STAGE` (`core/config.py`) | `suivi_stages_<groupe>.xlsx` |
| Terme de stage exigé | `MOTS_STAGE` (`core/filtres.py`) | stage, stagiaire |
| Fichier Excel (LesJeudis, sans IA) | `FICHIER_EXCEL_LESJEUDIS` (`core/config.py`) | `suivi_lesjeudis_<groupe>.xlsx` |
| Type de contrat LesJeudis (alternance/stage) | `EMPLOYMENT_TYPE_ALTERNANCE` / `EMPLOYMENT_TYPE_STAGE` (`collecte/lesjeudis.py`) | filtre fiable côté API (`employment_type`) |

## 🛠️ Stack technique

| Composant | Rôle |
|---|---|
| **Python 3** | Langage principal |
| **Requests + OAuth2** | API France Travail (token *client credentials*) |
| **API La Bonne Alternance** | Agrégateur officiel d'offres d'apprentissage, par code ROME |
| **API LesJeudis** | Offres alternance/stage tech, sans analyse IA |
| **Playwright** (Chromium headless) | Scraping des plateformes dynamiques |
| **Groq Cloud** — `openai/gpt-oss-120b` | Analyse IA initiale (rapide, sortie JSON forcée) |
| **Groq Cloud** — `qwen/qwen3.8-27b` | Relecture critique et correction (modèle d'une autre famille) |
| **ChromaDB** (persistant, un par groupe, embedding ONNX intégré) | Mémoire vectorielle RAG des verdicts passés |
| **pandas + openpyxl** | Tableaux de bord Excel (par groupe + Master fusionné) |
| **python-dotenv** | Gestion des secrets locaux (`.env`) |
| **pytest** | Tests unitaires (filtres, notes, pipeline, fusion) |
| **GitHub Actions** | CI/CD : matrix parallèle, cache, artefacts |
| **dawidd6/action-send-mail** | Notification e-mail de fin de pipeline |
| **Discord Webhook** | Alertes temps réel |