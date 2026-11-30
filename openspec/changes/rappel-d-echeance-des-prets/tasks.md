# Tasks

## 1. Schéma

- [x] 1.1 `NotificationPreference.days_before` (nullable, `CHECK IN (0,1,2,5)`) et index unique partiel `uq_outgoing_email_loan_reminder` ; révision Alembic additive au nom ASCII, `upgrade`/`downgrade` relus et testés en aller-retour ; `test_schema.py` et `docs/schema.md` ; vérifié par `flask db check` vide et `test_schema.py`

## 2. Rappel

- [x] 2.1 Type `loan_reminder` et `Kind.priority` ; réservation par priorité puis ancienneté ; tests : avis d'action servi avant un rappel plus ancien quand le quota ne laisse partir qu'un courriel
- [x] 2.2 `queue_reminders` dans `run_pass` (8 h du site, fenêtre, statuts, jour de la remise, compte, préférence, `ON CONFLICT DO NOTHING`) ; tests de chaque scénario de « Rappel d'échéance » et « Moment du rappel » (veille, nuit, un seul, délai changé, prêt court, prêt d'un jour, passage manqué, activation dans le délai, prêts non visés, deux prêts du même outil, deux passages simultanés)
- [x] 2.3 `_deliverable` : rappel abandonné si le prêt n'est plus remis ou si l'échéance est passée ; gabarit `loan_reminder.txt` ; tests : retour déclaré avant l'envoi, échéance passée, contenu (« demain », prêteur, outil, date, sans adresse ni téléphone), désabonnement par lien qui garde le délai

## 3. Préférences

- [x] 3.1 Interrupteur et choix du délai dans la page, `set_enabled` avec délai, délai hors liste ignoré, délai gardé à la désactivation ; tests des exigences modifiées de `preferences` (10 interrupteurs, « La veille » par défaut, délai choisi, hors liste, gardé)

## 4. Fin

- [x] 4.1 `/verifier` rend « terminé »
