# Contribuer à ridgehop

**English** · [Français](CONTRIBUTING.fr.md)

Merci de votre aide ! ridgehop répond à la question « ce lien LoRa va-t-il passer, et sinon, où placer un relais ? » avec un vrai relief et
un vrai modèle de propagation. Le code, la documentation, les traductions, les presets et les **mesures terrain** comptent tous, et chaque type de
contribution apparaît dans le tableau des contributeurs du README.

## Votre première contribution en 10 minutes

Vous n'avez jamais envoyé de pull request ? Commencez ici. Les issues de traduction, de documentation et de preset ne nécessitent rien à installer : vous faites tout
dans le navigateur, et la CI lance les vérifications pour vous.

1. **Choisissez une issue.** Ouvrez la liste
   [first-timers-only](https://github.com/Joaquincuevas/ridgehop/labels/first-timers-only) (réservée aux personnes
   sans PR fusionnée ici), ou les [good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue)
   si cette liste est vide. Commentez *"I'd like to take this"* et elle vous sera assignée. Une seule issue first-timers-only par
   personne, pour qu'il en reste pour le prochain nouveau contributeur.
2. **Ouvrez le fichier dans le navigateur.** Cliquez sur le fichier indiqué dans "Files to touch", puis sur l'icône du crayon (ou appuyez sur `.`
   pour l'éditeur web). GitHub crée un fork du dépôt pour vous.
3. **Faites la modification** décrite dans l'issue. Gardez les commandes, les noms de fichiers et les liens exactement tels quels.
4. **Validez.** Cliquez sur "Commit changes…" (sur votre fork GitHub peut l'appeler "Propose changes") et écrivez un court
   message [Conventional Commits](https://www.conventionalcommits.org/) (en anglais), par ex. `docs: translate CONTRIBUTING to
   French`. GitHub le place sur une nouvelle branche de votre fork.
5. **Ouvrez la pull request.** GitHub vous le propose juste après le commit. Écrivez `Closes #N` (le numéro de l'issue) dans la
   description et envoyez. La CI lance Ruff et les tests hors ligne ; si quelque chose échoue, le journal indique quoi, et nous aidons dans
   la PR.

Les issues qui modifient du code Python ou des tests sont plus faciles avec une configuration locale : suivez la section suivante.

## De zéro à votre première PR en 15 minutes

Les commandes ci-dessous prennent **16 secondes** sur une machine où rien n'est installé (mesuré depuis un clone propre avec un
répertoire personnel vide : [journal d'exécution](docs/launch/runs/2026-12-11-first-pr-walkthrough.txt) (en anglais), relancez-le avec
`scripts/first_pr_walkthrough.sh`). Le reste des 15 minutes est pour vous : lire l'issue et faire la modification.
Les téléchargements représentent environ 350 Mo la première fois (Python et les dépendances), donc une connexion lente ajoute quelques minutes.

| Étape | Ce que vous faites | Durée estimée |
|---|---|---|
| 1 | Choisir une issue et la réclamer | 3 min |
| 2 | Forker, cloner, `uv sync` | 2 min |
| 3 | Lancer les tests hors ligne | 1 min |
| 4 | Faire la modification et lancer les vérifications | 7 min |
| 5 | Pousser et ouvrir la PR | 2 min |

1. **Choisissez une issue.** Parcourez les [good first issues](https://github.com/Joaquincuevas/ridgehop/labels/good%20first%20issue).
   Chacune liste les fichiers à modifier, les critères d'acceptation, un indice et une estimation de temps. Commentez *"I'd like to take
   this"* et elle est à vous. Pas besoin d'attendre une réponse pour commencer.
2. **Préparez un environnement de développement.** Choisissez-en un :
   - **Codespaces / devcontainer (rien à installer) :**
     [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Joaquincuevas/ridgehop?quickstart=1)
     Le conteneur installe [uv](https://docs.astral.sh/uv/) et les dépendances, puis lance les tests hors ligne.
   - **Local :** faites un fork du dépôt sur GitHub (ou `gh repo fork Joaquincuevas/ridgehop --clone`), puis
     ```bash
     curl -LsSf https://astral.sh/uv/install.sh | sh                # à ignorer si vous avez déjà uv
     git clone https://github.com/<you>/ridgehop && cd ridgehop     # votre fork
     uv sync                                                         # télécharge aussi Python si nécessaire
     ```
     Optionnel : pour lancer Ruff avant chaque commit, installez les hooks pre-commit :

     ```bash
     uvx pre-commit install
     ```

3. **Lancez les tests : une seule commande.**
   ```bash
   uv run pytest -m "not network"   # ~6 s, sans téléchargement
   uv run pytest                    # tout ; le premier lancement télécharge ~80 Mo de relief vers ~/.cache/ridgehop
   ```
4. **Faites la modification** sur une branche (`git switch -c fix/short-name`), ajoutez ou ajustez un test, puis lancez ce que la CI lance :
   ```bash
   uv run ruff check . && uv run ruff format --check . && uv run pytest -m "not network"
   uv run python scripts/smoke_stdio.py   # si les entrées/sorties d'un outil ont changé : lance le vrai serveur MCP via stdio
   ```
   `uv run ruff format .` corrige le formatage pour vous.
5. **Ouvrez la PR.** `git push -u origin fix/short-name`, puis ouvrez la PR contre `main`. Utilisez
   [Conventional Commits](https://www.conventionalcommits.org/) (en anglais) (`feat:`, `fix:`, `docs:`, `test:`) et écrivez
   `Closes #N` dans la description. La CI lance ruff, pytest sur Python 3.10–3.13 et le test de fumée stdio. Vous recevrez une
   revue sous 48 heures.

Bloqué ? Posez une question dans l'issue ou dans [Discussions → Q&A](https://github.com/Joaquincuevas/ridgehop/discussions/categories/q-a) (en anglais).
Les questions sont aussi des contributions.

## L'architecture en une page

```
MCP client (Claude, Cursor, …)
        │ JSON-RPC over stdio
        ▼
cli.py ──── subcommands (check, repeater, coverage, profile, presets, mesh); no command → MCP server
server.py ── 6 tools: elevation_profile · link_check · suggest_repeater · coverage · mesh_check · list_presets
   │           (pydantic-validated inputs; ValueError → readable ToolError)
   ├── link.py       link_check(): profile → ITM loss → margin → verdict; geometry(): line of sight + Fresnel
   ├── repeater.py   suggest_repeater(): grid of high points around A–B, 1 repeater or a chain (widest-path search)
   ├── coverage.py   coverage(): radial ITM sweep → margin grid → GeoJSON bands + optional PNG (stdlib zlib)
   ├── mesh.py       mesh_check(): every pair of nodes → groups (union-find) → repeaters between groups
   └── export.py     KML and Meshtastic Site Planner links
            │
            ├── radio.py + presets.yaml   preset name + overrides → frequency, TX power, gains, sensitivity
            ├── terrain.py                Copernicus GLO-30 tiles from AWS (cached in ~/.cache/ridgehop), bilinear
            │                             sampling, great-circle profiles
            └── itm.py                    Longley-Rice / ITM point-to-point (itmlogic), with SPLAT!'s conventions
```

- **Tout est une fonction pure de (terrain, radio, géométrie).** Aucun état global à part le cache de tuiles, donc la plupart
  des fonctionnalités peuvent être testées avec un profil synthétique et sans réseau (voir `tests/test_link.py` et la fixture `flat_terrain`
  dans `tests/test_coverage.py`).
- **Les presets sont des données.** Ajouter un preset de région ou de modem signifie modifier `presets.yaml`, citer la source, et ajouter une
  ligne à `tests/test_radio.py`.
- **Le modèle est validé, pas présumé.** `tests/reference/` compile SPLAT! (le moteur du Meshtastic Site Planner) et
  l'ITM de référence du NTIA localement et stocke leurs résultats ; `tests/test_itm.py` et `tests/test_accuracy.py` maintiennent
  ridgehop dans la tolérance des deux. Voir [docs/accuracy.md](docs/accuracy.md) (en anglais).
- **Les sorties des outils sont lues par un agent.** Gardez-les compactes et placez les grosses données (GeoJSON, PNG) dans des fichiers.

| Vous voulez… | Commencez dans |
|---|---|
| ajouter un preset de région / modem / débit de données LoRaWAN | `src/ridgehop/presets.yaml`, `tests/test_radio.py` |
| changer ce qu'un outil renvoie ou accepte | `src/ridgehop/server.py` + le module qu'il appelle, `scripts/smoke_stdio.py` |
| améliorer la recherche de répéteurs | `src/ridgehop/repeater.py`, `tests/test_repeater.py` |
| nouveau format de sortie (KML, lien Site Planner…) | `src/ridgehop/coverage.py` / `link.py` |
| sources de relief ou cache | `src/ridgehop/terrain.py`, `tests/test_terrain.py` |
| docs, traductions, exemples | `README*.md`, `docs/` |
| cas d'atlas / rapport de terrain | `docs/atlas/cases.yaml`, `data/field-reports/` |

## Pas développeur ? Très bienvenu

- **Rapports de terrain.** Deux nœuds, positions et hauteurs d'antenne connues, et s'ils communiquent (SNR/RSSI si vous les avez).
  Ouvrez une [issue de rapport de terrain](https://github.com/Joaquincuevas/ridgehop/issues/new?template=field_data.yml) (en anglais) ou ajoutez un
  fichier JSON comme décrit dans [docs/field-reports.md](docs/field-reports.md) (en anglais). C'est la chose la plus précieuse pour
  calibrer ridgehop.
- **Traductions.** Des READMEs en espagnol et en portugais brésilien existent ; des
  [issues de traduction](https://github.com/Joaquincuevas/ridgehop/labels/translation) ouvertes couvrent CONTRIBUTING, le guide de rapport
  de terrain et d'autres langues. Pas d'issue pour votre langue ? Utilisez le
  [formulaire de traduction](https://github.com/Joaquincuevas/ridgehop/issues/new?template=translation.yml) (en anglais).
- **Vérification des presets.** Votre région est-elle correcte ? Chaque valeur dans `presets.yaml` cite une source que vous pouvez vérifier.

### Modèles de PR

Le modèle par défaut convient aux changements de code. Pour les quatre types ci-dessous, ouvrez la PR depuis la page de comparaison de GitHub et ajoutez
`&template=<file>` à son URL, par ex.
`https://github.com/Joaquincuevas/ridgehop/compare/main...you:your-branch?expand=1&template=preset.md`.

| Votre PR | Modèle | Label |
|---|---|---|
| un preset de région ou de modem | [`preset.md`](.github/PULL_REQUEST_TEMPLATE/preset.md) | `region-preset` |
| un cas d'atlas | [`atlas-case.md`](.github/PULL_REQUEST_TEMPLATE/atlas-case.md) | `atlas-case` |
| un rapport de terrain | [`field-report.md`](.github/PULL_REQUEST_TEMPLATE/field-report.md) | `field-data` |
| une traduction | [`translation.md`](.github/PULL_REQUEST_TEMPLATE/translation.md) | `translation` |

## Règles de base

- **Citez vos sources.** Chaque valeur radio dans `presets.yaml` indique d'où elle vient. Si vous ne trouvez pas de source, marquez-la
  `TODO` au lieu de deviner.
- **Ne cassez pas la validation du modèle.** Si vous touchez `itm.py`, régénérez les références avec
  `uv run python tests/reference/make_reference.py` (nécessite git et un compilateur C++) et expliquez tout changement.
- Les tests qui téléchargent du relief sont marqués `@pytest.mark.network`.
- **N'écrivez jamais sur stdout** depuis le code de la bibliothèque : le serveur MCP parle JSON-RPC via stdio. Journalisez sur stderr.
- **Pas de code GPL dans le paquet.** SPLAT! n'est compilé que localement par le script de référence.
- **Réclamations.** Commentez "I'd like to take this" (ou `/claim`) sur une issue libre et elle vous est assignée tout de suite. Une
  réclamation sans activité pendant 14 jours (pas de commentaire, pas de PR liée) est libérée pour que quelqu'un d'autre puisse la prendre ; vous pouvez
  la réclamer à nouveau à tout moment. Une PR ouverte qui référence l'issue conserve la réclamation. Voir `scripts/claims.py`.

## Reconnaissance

Chaque contribution vous vaut une ligne dans le [tableau des contributeurs](README.md#contributors) via
[all-contributors](https://allcontributors.org) : code, docs, données, traductions, mais aussi idées et rapports de bugs qui
ont façonné une issue ou un correctif, même sans PR. Le CHANGELOG nomme l'auteur de chaque changement et chaque version liste
toutes les personnes qui ont aidé. `tests/test_contributors.py` vérifie que chaque personne nommée dans le CHANGELOG a une ligne dans les trois
READMEs.

En participant, vous acceptez le [Code de conduite](CODE_OF_CONDUCT.md) (en anglais).
