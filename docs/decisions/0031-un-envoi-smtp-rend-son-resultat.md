---
status: accepted
date: 2026-11-29
decision-makers: Gabriel Charland
---

# Un envoi SMTP rend son résultat

## Contexte et problème

L'ADR 0027 envoie un courriel sans dire s'il est parti : l'appelant continue quoi qu'il arrive. La file
d'envoi (ADR 0029) doit savoir si un envoi a réussi pour réessayer ou conclure. Complète l'ADR 0027.
Changement OpenSpec : `openspec/changes/archive/2026-11-29-notifications-par-courriel/` (`questions.md`, n° 27, 28).

## Options considérées

* L'envoi rend un booléen et ne lève jamais d'exception
* L'envoi lève une exception que chaque appelant attrape

## Décision

Option retenue : « un booléen, jamais d'exception », parce qu'il garde la promesse de l'ADR 0027 aux
appelants synchrones (l'opération n'échoue pas à cause du courriel) tout en informant la file.

* Succès dès que le serveur SMTP a accepté le message ; une erreur à la fermeture de la connexion est
  ignorée.
* Des en-têtes supplémentaires peuvent être passés (`List-Unsubscribe`).
* En test et sans `SMTP_HOST`, l'envoi réussit.

### Conséquences

* Bon, parce que les appelants existants ne changent pas de comportement.
* Mauvais, parce qu'un message accepté puis perdu par le fournisseur compte comme envoyé.
