# Tasks

## 1. Schéma

- [x] 1.1 Colonnes `notification_preference.frequency` (+ `CHECK`) et `digest_since`, `outgoing_email.period_start` et `period_end`, nullables ; révision Alembic additive au nom ASCII, aller-retour testé ; `test_schema.py`, `docs/schema.md` ; vérifié par `flask db check` vide

## 2. Résumé

- [x] 2.1 Type `tools_digest`, `set_enabled` avec fréquence et `digest_since` posé à l'activation, `frequency_of` ; tests : activation, réactivation, enregistrement sans changement qui ne touche pas `digest_since`
- [x] 2.2 `queue_digests` dans `run_pass` (8 h, quotidien ou jour du compte, fin à minuit, avancée sous condition, ligne prolongée si une attend) ; tests de chaque scénario de « Résumé des nouveaux outils » et « Moment du résumé » (quotidien, aucun outil, hebdomadaire, activation, pause, changement de fréquence, retenu, deux passages, nuit, passage manqué)
- [x] 2.3 Rendu `tools_digest.txt` et abandon dans `_deliverable` ; garde de nuit et priorité ; tests de « Outils d'un résumé » et « Contenu du résumé » (restauré, retiré, contact retiré, nouveau contact, contenu, plus de 20) et de l'ordre rappel avant résumé

## 3. Préférences

- [x] 3.1 Interrupteur et choix de la fréquence avec le jour du compte ; fréquence hors liste ignorée, gardée à la désactivation ; tests des exigences modifiées de `preferences` (11 interrupteurs, « Chaque semaine » par défaut, fréquence choisie, hors liste, jour affiché)

## 4. Fin

- [x] 4.1 `/verifier` rend « terminé »
