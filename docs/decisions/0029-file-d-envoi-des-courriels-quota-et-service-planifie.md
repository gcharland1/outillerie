---
status: accepted
date: 2026-11-29
decision-makers: Gabriel Charland
---

# File d'envoi des courriels, quota quotidien et service planifié

## Contexte et problème

L'issue #65 ajoute des avis par courriel aux actions de prêt et de contact. L'envoi actuel est
synchrone, une connexion SMTP par message, dans la requête (ADR 0027). L'utilisateur veut éviter de
saturer le service de courriel et fixer un quota de 300 courriels par jour. Changement OpenSpec :
`openspec/changes/archive/2026-11-29-notifications-par-courriel/` (`questions.md`, n° 5-7, 11, 23, 24).

## Options considérées

* Envoi synchrone après le commit de l'action, sans file
* Table d'envois remplie dans la transaction de l'action, vidée par un service planifié
* File externe (Redis, RabbitMQ) et un worker

## Décision

Option retenue : « table d'envois vidée par un service planifié », parce qu'elle borne le débit sans
nouvelle dépendance, qu'un rollback de l'action n'envoie rien et que PostgreSQL suffit à la réservation.

* Une ligne par avis : type, destinataire, auteur et ids de l'objet, jamais d'adresse, de nom ni de
  texte ; le courriel est rendu à l'envoi, après revérification du destinataire, de sa préférence et de
  l'état de l'objet.
* Une commande `flask courriels` boucle chaque minute. Réservation par `FOR UPDATE SKIP LOCKED` en
  courte transaction ; la ligne est repoussée de 15 minutes avant l'envoi, fait hors transaction.
  Livraison au moins une fois ; 3 tentatives espacées de 15 minutes, puis échec.
* Quota compté en tentatives par jour du site (America/Toronto), dans une table à une ligne par jour
  incrémentée sous verrou ; la file s'arrête à 280 ; les courriels envoyés sur le moment
  (confirmation, avis de sécurité) s'y comptent sans jamais être retenus.
* Au plus un avis du même type, du même auteur, au même destinataire, sur le même objet par 24 h.
* Purge des lignes terminées après 7 jours.

### Conséquences

* Bon, parce que le débit vers le fournisseur est borné et qu'une panne SMTP n'affecte pas les actions.
* Bon, parce que les rappels et résumés des changements suivants réutilisent la file par de nouveaux
  types, sans migration (le type n'a pas de `CHECK`).
* Mauvais, parce qu'un avis attend jusqu'à une minute, et jusqu'au lendemain une fois le quota atteint.
* Mauvais, parce qu'un arrêt brutal après l'envoi peut produire un doublon.
* Mauvais, parce qu'un second processus tourne en production (ADR 0030).
