---
status: accepted
date: 2026-11-29
decision-makers: Gabriel Charland
---

# Rappel d'échéance et priorité de la file d'envoi

## Contexte et problème

L'issue #65 prévoit un rappel d'échéance à l'emprunteur, au plus un par prêt, au délai qu'il choisit.
La file d'envoi (ADR 0029) sert aujourd'hui les avis par ancienneté seule, sans travail quotidien ni
priorité, et les préférences (ADR 0032) n'ont pas de délai. Complète les ADR 0029 et 0032 sans les
remplacer. Changement OpenSpec : `openspec/changes/archive/2026-11-29-rappel-d-echeance-des-prets/` (`questions.md`).

## Options considérées

* Inscrire les rappels à chaque passage du service, trace dans la file elle-même
* Une tâche quotidienne à heure fixe et une colonne `loan.reminder_sent_at`

## Décision

Option retenue : « à chaque passage, trace dans la file », parce qu'elle rattrape seule un passage
manqué ou un service arrêté, sans table ni colonne de prêt de plus.

* `queue_reminders` inscrit, à chaque passage et à partir de 8 h heure du site, le rappel des prêts
  remis ou en cours dont l'échéance tombe dans le délai, sauf le jour de la remise.
* La ligne de la file est la trace : un index unique partiel par prêt (`kind = 'loan_reminder'`) et
  `ON CONFLICT DO NOTHING` garantissent un rappel par prêt, même entre deux passages ; elle survit à la
  fenêtre tant que le délai maximal (5 jours) reste inférieur à la conservation (7 jours).
* Priorité par type, dans le code : avis causés par une action, puis rappels, puis résumés, par
  ancienneté (`ORDER BY CASE kind`), sans colonne.
* Délai dans `notification_preference.days_before`, nullable, `CHECK IN (0, 1, 2, 5)`.
* À l'envoi, un rappel dont le prêt n'est plus remis ou dont l'échéance est passée est abandonné.

### Conséquences

* Bon, parce qu'un rappel manqué la nuit ou pendant une panne part au passage suivant, tant que
  l'échéance n'est pas passée.
* Bon, parce que la base garantit « au plus un rappel par prêt ».
* Mauvais, parce que l'index de réservation ne sert plus l'ordre par priorité : acceptable tant que la
  file en attente reste petite.
* Mauvais, parce qu'allonger un jour le délai au-delà de la conservation de la file casserait la trace
  sans erreur visible.
