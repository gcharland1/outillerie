# Proposal

## Why

Un utilisateur ne sait pas qu'un contact vient d'ajouter un outil tant qu'il n'ouvre pas le site.
L'issue #65 prévoit un résumé des nouveaux outils des contacts, dernier des trois changements décidés
au tri, sur la file d'envoi des changements 1 et 2 (ADR 0029 à 0034).

Décisions et sources dans [questions.md](questions.md). ADR suivis : 0007, 0017, 0027, 0029, 0032,
0033, 0034. ADR proposé : 0035 « Résumé des nouveaux outils des contacts », qui complète 0029, 0032 et
0034.

## What Changes

- « Préférences », sous-section « Contacts » : onzième interrupteur « Nouveaux outils de mes
  contacts », désactivé par défaut, et la fréquence : « Chaque jour » ou « Chaque semaine »
  (présélectionnée, avec le jour propre au compte).
- Le service planifié envoie, à partir de 8 h heure du site, un résumé des outils ajoutés par les
  contacts depuis le résumé précédent ou l'activation, seulement s'il y en a, au plus un par période ;
  un outil restauré ou remis en état ne compte pas.
- La file sert les avis d'action, puis les rappels, puis les résumés.

Hors périmètre : résumé des demandes ou des prêts, lien par contact, résumé en HTML.

Closes #65 (dernier des trois changements).

## Capabilities

### New Capabilities

### Modified Capabilities
- `notifications-par-courriel` : résumé des nouveaux outils ; ordre de la file ; activation, limite
  de 24 h, quota et contenu précisés.
- `preferences` : interrupteur et fréquence du résumé.

## Impact

`app/notifications.py`, `app/preferences.py`, `models/notification.py`, révision Alembic additive
(colonnes nullables `notification_preference.frequency` et `digest_since`, `outgoing_email.period_start`
et `period_end`), gabarits `preferences/show.html` et `notifications/tools_digest.txt`,
`docs/schema.md`, tests.
