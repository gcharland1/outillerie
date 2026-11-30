# Design

## Context

Voir [proposal.md](proposal.md) ; décisions et sources dans [questions.md](questions.md) (numéros entre
parenthèses). Le changement 1 a livré la file `outgoing_email`, le quota, le service `notifications`
(`flask courriels boucle`) et les préférences par type (ADR 0029, 0032).

## Goals / Non-Goals

**Goals:** un rappel par prêt remis, au délai choisi par l'emprunteur, sans courriel la nuit.

**Non-Goals:** avis de retard ; rappel au prêteur ; résumé des nouveaux outils (changement 3) ;
changement de dates d'un prêt (n'existe pas).

## Decisions

### Type et préférence (11, 12)
Dixième type `loan_reminder` dans `KINDS`, section « Prêts », libellé « Rappel d'échéance », objet
« Rappel : un outil à rendre », `priority=1`. Colonne `notification_preference.days_before smallint
NULL`, `CHECK (days_before IN (0, 1, 2, 5))` (NULL permis), lue comme 1 quand elle manque.
`set_enabled(user_id, kind, enabled, days_before=None)` n'écrit le délai que s'il est fourni : le
désabonnement et l'enregistrement d'un délai invalide le laissent intact. Page : `<select
name="days_before">` sous l'interrupteur, valeur préparée dans la vue.

### Inscription (5, 6, 7, 8, 20, 21 ; ADR 0034)
`queue_reminders()` est appelé par `run_pass` après la purge, à chaque passage, et ne fait rien avant
8 h, heure du site (`site_now()`, injectable dans les tests). Un seul
`INSERT INTO outgoing_email (kind, recipient_id, loan_id, tool_id) SELECT … ON CONFLICT DO NOTHING` :
prêts `catalog.HANDED_OVER`, `site_today() <= end_date <= site_today() + days_before`,
`start_date < site_today()`, `lent_at` absent ou d'un autre jour du site, emprunteur confirmé et non
supprimé, préférence `loan_reminder` active. Index unique partiel
`uq_outgoing_email_loan_reminder (loan_id) WHERE kind = 'loan_reminder'` : la trace « au plus un » tient
même entre deux passages simultanés. Toute ligne de rappel compte, quel que soit son statut ; elle est
créée au plus tôt 5 jours avant l'échéance et purgée au plus tôt 7 jours après sa fin, donc après la
fenêtre : le délai maximal doit rester inférieur à la conservation (`KEEP_FINISHED`). `enqueue` n'est pas
utilisé (sa limite de 24 h par outil ferait partager un rappel à deux prêts du même outil).

### Priorité (9 ; ADR 0034)
`Kind.priority` (0 pour les avis d'action et informatifs, 1 pour le rappel, 2 réservé au résumé) ;
`_send_next` réserve par `ORDER BY CASE kind … END, next_attempt_at, id`. Pas de colonne : la liste des
types vit dans le code (ADR 0032), et la file en attente reste petite (quota).

### Abandon à l'envoi (10)
`_deliverable` ajoute le cas `loan_reminder` : prêt dans `catalog.HANDED_OVER` et
`end_date >= site_today()`, sinon abandon. Les réessais (15 min) obéissent à la même borne.

### Rendu (12)
`notifications/loan_reminder.txt` : outil, prêteur, date de fin, puis « aujourd'hui », « demain » ou
« dans N jours » d'après `end_date - site_today()` au moment de l'envoi, lien vers « Mes prêts », pied
commun et en-têtes de désabonnement.

### Schéma (19 ; ADR 0007, 0034)
Une révision additive : la colonne nullable et son `CHECK` nommé, l'index unique partiel ;
`downgrade` qui les retire ; `test_schema.py` et `docs/schema.md` à jour.

## Risks / Trade-offs

- Une remise déclarée n'a pas d'horodatage : le jour de la remise est approché par le premier jour du
  prêt ou la réception confirmée ; une remise déclarée en retard, après le premier jour, peut recevoir
  son rappel le jour même.
- Un rappel abandonné (interrupteur coupé avant l'envoi) ou en échec ne repart pas : « au plus un ».
- Un rappel inscrit pendant « Remise à confirmer » puis retenu (quota, réessai) peut partir le jour où
  l'emprunteur confirme la réception : le jour de la remise n'est revérifié qu'à l'inscription.
- Retour arrière vers le changement 1 : les rappels en attente y restent, puis sont arrêtés au retour
  s'ils ont expiré ; un lien de rappel ouvert sous le changement 1 affiche « Ce lien n'est pas valide ».
- Limites non vérifiables par un test : réception réelle à 8 h dans les messageries.
