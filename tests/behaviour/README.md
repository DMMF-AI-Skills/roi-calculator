# Tests de comportement / Behaviour tests

**FR** — Les tests unitaires valident le moteur. Ce dossier décrit ce que Claude doit faire *avec* le skill : se déclencher au bon moment, extraire correctement les données (5 % n'est pas 500 %, chiffre d'affaires ≠ bénéfice), demander ce qui manque, ne jamais modifier un résultat calculé.

**EN** — Unit tests validate the engine. This folder describes what Claude must do *with* the skill: trigger at the right time, extract data correctly (5% is not 500%, revenue is not profit), ask for what is missing, never alter a computed result.

`cases.json` : 39 cas, 8 catégories (trigger, no-trigger, extraction, missing-info, integrity, fallback, catalog, outputs).

- `prompt` : la demande utilisateur / the user request.
- `expect` : grille de correction pour une relecture humaine ou un évaluateur LLM / rubric for human or LLM grading.
- `engine_input` + `golden` : entrée moteur correspondante et résultat que la réponse doit citer sans le modifier. Ces valeurs sont vérifiées automatiquement contre `roi.py` (`python3 -m unittest discover -s tests`).

Procédure / Procedure: run each `prompt` in a fresh conversation with the skill installed, save the transcript, grade it against `expect`, and compare quoted figures with `golden`. Un cas échoue si un chiffre cité diffère du `golden`. / A case fails if a quoted figure differs from `golden`.
