---
status: accepted
date: 2026-11-30
decision-makers: Gabriel Charland
---

# Résumé des nouveaux outils des contacts

## Contexte et problème

L'issue #65 prévoit un résumé, quotidien ou hebdomadaire, des outils ajoutés par les contacts depuis le
résumé précédent ou depuis l'activation. La file d'envoi est purgée après 7 jours (ADR 0029), soit la
durée d'une période hebdomadaire : elle ne peut pas porter la trace d'un résumé comme elle porte celle du
rappel (ADR 0034). Complète les ADR 0029, 0032 et 0034 sans les remplacer. Changement OpenSpec :
`openspec/changes/archive/2026-11-30-resume-des-nouveaux-outils/` (`questions.md`).

## Options considérées

* Trace sur la préférence : `notification_preference.digest_since`, début de la prochaine période
* Trace dans la file, avec une conservation allongée pour ce type
* Une table dédiée des résumés envoyés

## Décision

Option retenue : « trace sur la préférence », parce qu'une colonne suffit, qu'une période vide n'a pas
besoin de ligne et que la purge de la file reste la même pour tous les types.

* `digest_since` est posé à l'activation (passage de désactivé à activé) et avancé à la fin de chaque
  période due, même vide, après une lecture `FOR UPDATE … WHERE digest_since < fin` qui rend deux
  passages idempotents ; changer de fréquence ne perd ni ne double rien.
* La période se termine à minuit, heure du site, le jour dû ; le résumé part à partir de 8 h ;
  l'hebdomadaire est dû le jour `user.id % 7` (0 = lundi), ou au passage suivant si ce jour a été
  manqué.
* La ligne de file porte `period_start` et `period_end` ; la liste des outils est rendue à l'envoi
  (visibilité du jour), et un résumé sans outil visible est abandonné ; une ligne qui attend encore,
  dont la période touche la nouvelle et qui n'est ni en cours d'envoi ni en attente de réessai, est
  prolongée au lieu d'en
  ajouter une.
* Fréquence dans `notification_preference.frequency`, nullable, `CHECK IN ('daily', 'weekly')`, lue
  `weekly` quand elle manque. Priorité 2 dans la file.

### Conséquences

* Bon, parce qu'aucun outil n'est perdu ni doublé, même après un changement de fréquence ou une panne.
* Bon, parce que la file garde une seule règle de purge.
* Mauvais, parce que la préférence porte désormais un état de service, et plus seulement un choix.
* Mauvais, parce qu'un outil réparé ou restauré après la fin de sa période n'est jamais annoncé.
