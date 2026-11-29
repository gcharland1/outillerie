---
status: accepted
date: 2026-11-29
decision-makers: Gabriel Charland
---

# Préférences de notification et pastille de Préférences

## Contexte et problème

Chaque compte choisit les avis qu'il reçoit, tous désactivés par défaut, comptes existants compris ; une
pastille l'invite à visiter « Préférences » une fois. Changement OpenSpec : `openspec/changes/archive/2026-11-29-notifications-par-courriel/` (`questions.md`, n° 3,
4, 22, 32, 40).

## Options considérées

* Une table `notification_preference` (compte, type, activé), défaut implicite quand la ligne manque
* Une colonne booléenne par type sur `user`

## Décision

Option retenue : « une table par (compte, type) », parce qu'ajouter un type ne touche pas `user` et
qu'aucun remplissage n'est requis.

* Clé primaire (compte, type) ; écriture `INSERT … ON CONFLICT DO UPDATE` (le dernier qui écrit
  gagne) ; type sans `CHECK`, la liste vit dans le code.
* Pastille : colonne nullable `user.preferences_seen_at`, posée une seule fois à la première visite.
* Neuf types, un par interrupteur, regroupés par situation vécue par le destinataire.

### Conséquences

* Bon, parce que les changements suivants ajoutent leurs types et colonnes sans migration de `user`.
* Mauvais, parce qu'un type mal orthographié dans le code n'est arrêté par aucune contrainte de la base.
