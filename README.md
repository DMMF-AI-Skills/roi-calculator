# roi-calculator

> **EN** — Transform any investment idea into a financial analysis, a professional report and an interactive simulator.
> **FR** — Transformez n'importe quel projet d'investissement en une analyse financière, un rapport professionnel et un simulateur interactif.

**FR** — Un skill pour Claude qui répond à la question « est-ce rentable ? » pour n'importe quel investissement : achat de matériel, travaux, bien locatif, installation solaire, lancement d'activité.
**EN** — A Claude skill that answers "is it worth it?" for any investment: equipment, renovation, rental property, solar installation, business launch.

Édité par / Published by Delta Multimedia France (DMMF).

## Ce que fait le skill / What it does

| FR | EN |
|---|---|
| VAN, TRI, ROI, indice de profitabilité | NPV, IRR, ROI, profitability index |
| Délai de retour simple et actualisé | Simple and discounted payback |
| Effet d'un emprunt sur les fonds propres | Loan impact on equity |
| Scénarios pessimiste / optimiste | Pessimistic / optimistic scenarios |
| Sensibilité : quelles hypothèses pèsent le plus | Sensitivity: which assumptions matter most |
| Seuils : prix maximal, recette minimale, marge de sécurité | Thresholds: maximum price, minimum revenue, safety margin |
| Trésorerie : besoin maximal, échéancier d'emprunt, DSCR | Liquidity: peak funding need, loan schedule, DSCR |
| Résultat traçable : version du moteur, hypothèses normalisées | Traceable result: engine version, normalised inputs |
| Catalogue de produits et services (investissement, ventes) | Catalog of products and services (investment, sales) |
| Rapport HTML autonome, intégrable dans un site | Self-contained HTML report, embeddable in a website |
| Page interactive : champs et curseurs, recalcul immédiat | Interactive page: fields and sliders, instant recalculation |

Les calculs sont faits par un script Python sans dépendance (`skills/roi-calculator/scripts/roi.py`), pas « de tête » par le modèle. Les formules sont des méthodes financières standard, documentées dans `skills/roi-calculator/references/methods.md`.

Calculations are done by a dependency-free Python script, not by the model's mental arithmetic. Formulas are standard finance methods, documented in `skills/roi-calculator/references/methods.md`.

## Trois niveaux de fiabilité / Three reliability levels

| | FR | EN |
|---|---|---|
| 1 | Moteur officiel `roi.py` exécuté : méthodologie versionnée et testée | Official `roi.py` engine executed: versioned, tested methodology |
| 2 | Code reconstitué par l'IA (skill installé sans le script) : simulation non vérifiée | Code rebuilt by the AI (skill installed without the script): unverified simulation |
| 3 | Aucune exécution de code : estimation indicative | No code execution: indicative estimate |

Le skill annonce toujours le niveau utilisé. Pour le niveau 1, installez le dossier complet `roi-calculator`, pas seulement `SKILL.md`. / The skill always states which level was used. For level 1, install the whole `roi-calculator` folder, not only `SKILL.md`.

Le moteur ne dépend pas de Claude : `roi.py` s'utilise seul en ligne de commande ou comme module Python, avec `schema.json` pour contrat d'entrée. / The engine does not depend on Claude: `roi.py` runs on its own from the command line or as a Python module, with `schema.json` as its input contract.

## Installation

**Claude (claude.ai / app)** — téléchargez le fichier `roi-calculator.skill` dans les [releases](https://github.com/DMMF-AI-Skills/roi-calculator/releases) et ajoutez-le dans Plug-ins > Skills (Customize > Skills). / Download `roi-calculator.skill` from the [releases](https://github.com/DMMF-AI-Skills/roi-calculator/releases) and add it under Plug-ins > Skills (Customize > Skills).

**Claude Code**

```bash
/plugin marketplace add DMMF-AI-Skills/roi-calculator
/plugin install roi-calculator@dmmf-ai-skills
```

Ou en copiant le dossier du skill / or by copying the skill folder:

```bash
git clone https://github.com/DMMF-AI-Skills/roi-calculator.git
cp -r roi-calculator/skills/roi-calculator ~/.claude/skills/
```

## Ce que le plugin exécute / What the plugin runs

**FR** — Le plugin contient un seul skill, sans hook, sans serveur MCP, sans commande ni agent. Quand vous posez une question de rentabilité, Claude lance en local le script Python `skills/roi-calculator/scripts/roi.py` (bibliothèque standard uniquement, aucune installation de paquet, aucun accès réseau, aucune lecture de variable d'environnement ni d'identifiant). Il écrit dans le dossier de travail les résultats et, si demandé, un fichier HTML autonome. Ce fichier HTML contient par défaut une ligne de crédit avec un lien vers ce dépôt (désactivable avec `--no-signature`) et n'envoie aucune donnée.

**EN** — The plugin contains a single skill, with no hook, MCP server, command or agent. When you ask a profitability question, Claude runs the Python script `skills/roi-calculator/scripts/roi.py` locally (standard library only, no package install, no network access, no reading of environment variables or credentials). It writes results and, on request, a self-contained HTML file in the working folder. By default that HTML file carries a credit line linking to this repository (disable with `--no-signature`) and sends no data.

## Utilisation / Usage

Demandez simplement / Just ask:

> J'hésite à acheter une machine à 100 000 €. Elle me rapporterait 22 000 € par an pour 4 000 € d'entretien. C'est rentable sur 10 ans ?

> I'm looking at a 250k installation with a 150k loan at 4.5% over 12 years, bringing in 38k a year. What's the IRR and when do I break even?

En ligne de commande / From the command line:

```bash
python skills/roi-calculator/scripts/roi.py skills/roi-calculator/examples/projet_simple.json --markdown --lang fr
python skills/roi-calculator/scripts/roi.py skills/roi-calculator/examples/projet_complet.json --markdown --lang en
```

## Rapport HTML / HTML report

```bash
python skills/roi-calculator/scripts/roi.py skills/roi-calculator/examples/projet_complet.json --html rapport.html --lang fr
python skills/roi-calculator/scripts/roi.py projet.json --html bloc.html --html-fragment
```

**FR** — `--html` écrit une page complète, sans dépendance ni appel réseau : cartes d'indicateurs, graphique animé de la trésorerie cumulée, seuils, scénarios, sensibilité, points d'attention, hypothèses. Avec `--html-fragment`, la sortie est un seul bloc `<section class="roi-report">` aux styles isolés, à coller dans une page existante. Si le site hôte supprime les balises `<script>`, seule l'infobulle du graphique disparaît. Un exemple est fourni : `skills/roi-calculator/examples/rapport_exemple.html`.

**EN** — `--html` writes a complete page with no dependency and no network call: indicator cards, animated cumulative cash-flow chart, thresholds, scenarios, sensitivity, warnings, assumptions. With `--html-fragment` the output is a single `<section class="roi-report">` block with scoped styles, to paste into an existing page. If the host site strips `<script>` tags, only the chart tooltip is lost. A sample is included: `skills/roi-calculator/examples/rapport_exemple.html`.

## Catalogue et page interactive / Catalog and interactive page

```bash
python skills/roi-calculator/scripts/roi.py skills/roi-calculator/examples/projet_catalogue.json --html-interactive simulateur.html --lang fr
```

**FR** — Le bloc `catalog` du fichier d'entrée décrit le projet ligne par ligne : `investment` (nom, prix unitaire, quantité) et `sales` (nom, prix unitaire, coût unitaire, quantité par an). `--html-interactive` écrit une page où ces lignes se règlent avec des champs et des curseurs ; les résultats se recalculent dans le navigateur. Le calcul embarqué est une version réduite du moteur (sans emprunt, éléments exceptionnels, scénarios ni sensibilité), comparée à `roi.py` par les tests. Le bouton d'export fournit le JSON à repasser dans `roi.py` pour le rapport complet. Exemple : `skills/roi-calculator/examples/simulateur_exemple.html`.

**EN** — The `catalog` block of the input file describes the project line by line: `investment` (name, unit price, quantity) and `sales` (name, unit price, unit cost, quantity per year). `--html-interactive` writes a page where these lines are set with fields and sliders; results are recalculated in the browser. The embedded calculation is a reduced version of the engine (no loan, one-off items, scenarios or sensitivity), compared with `roi.py` by the tests. The export button gives the JSON to run through `roi.py` for the full report. Sample: `skills/roi-calculator/examples/simulateur_exemple.html`.

**Signature / Credit line** — Les rapports et simulateurs HTML se terminent par une ligne discrète « Généré avec DMMF ROI Calculator » (masquée à l'impression). Pour la retirer : `--no-signature`. / HTML reports and simulators end with a discreet "Generated with DMMF ROI Calculator" line (hidden when printed). Remove it with `--no-signature`.

## Périmètre / Scope

**FR** — Calculateur généraliste de rentabilité économique : chiffres annuels avant impôt, un décaissement initial suivi de flux annuels. Non modélisés : fiscalité, amortissements comptables, flux mensuels, besoin en fonds de roulement, financements complexes, investissements progressifs (hors flux exceptionnels via `cash_flows`).
**EN** — General-purpose economic profitability calculator: yearly pre-tax figures, one initial outlay followed by yearly flows. Not modelled: tax, accounting depreciation, monthly flows, working capital, complex financing, staged investments (other than through exceptional flows in `cash_flows`).

## Tests

```bash
python -m unittest discover -s tests
```

Les tests valident le moteur (46 tests, dont la concordance Python/JavaScript sur 60 projets aléatoires reproductibles) ; `tests/behaviour/` décrit 39 cas pour valider le comportement conversationnel de Claude. / Tests validate the engine (46 tests, including Python/JavaScript parity on 60 seeded random projects); `tests/behaviour/` holds 39 cases to validate Claude's conversational behaviour.

## Avertissement / Disclaimer

Outil de simulation et de compréhension. Il ne constitue pas un conseil financier, fiscal, juridique ou notarial. Les résultats dépendent entièrement des hypothèses saisies.

Simulation and understanding tool. It is not financial, tax, legal or notarial advice. Results depend entirely on the assumptions entered.

## Licence / License

MIT — voir / see [LICENSE](LICENSE).
