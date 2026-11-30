# Proposal

## Why

Un emprunteur oublie facilement la date de retour d'un outil. L'issue #65 prévoit un rappel
d'échéance, deuxième des trois changements décidés au tri, sur la file d'envoi livrée par le
changement 1 (ADR 0029 à 0033).

Décisions et sources dans [questions.md](questions.md). ADR suivis : 0007, 0017, 0027, 0029, 0032,
0033. ADR proposé : 0034 « Rappel d'échéance et priorité de la file d'envoi », qui complète 0029 et
0032.

## What Changes

- « Préférences », sous-section « Prêts » : un dixième interrupteur « Rappel d'échéance », désactivé
  par défaut, et le choix du délai : le jour même, la veille (proposée), 2 jours ou 5 jours avant.
- Le service planifié inscrit, à chaque passage, le rappel de chaque prêt remis ou en cours dont
  l'échéance tombe dans le délai choisi par l'emprunteur, au plus un par prêt, jamais le jour de la
  remise ni après l'échéance ; il part à partir de 8 h, heure du site.
- La file sert les avis causés par une action avant les rappels.
- Le rappel se désabonne par son lien, comme tout avis.

Hors périmètre : avis de retard, rappel au prêteur, résumé des nouveaux outils (changement 3).

Refs #65 (non fermée : le changement 3 reste).

## Capabilities

### New Capabilities

### Modified Capabilities
- `notifications-par-courriel` : rappel d'échéance ; ordre de la file.
- `preferences` : interrupteur et délai du rappel.

## Impact

`app/notifications.py`, `app/preferences.py`, `models/notification.py`, révision Alembic additive
(colonne `notification_preference.days_before`, index unique partiel sur la file),
gabarits `preferences/show.html` et `notifications/loan_reminder.txt`, `site.css`, `docs/schema.md`,
tests.
