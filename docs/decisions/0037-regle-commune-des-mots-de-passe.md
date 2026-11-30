---
status: accepted
date: 2026-11-30
decision-makers: Gabriel Charland
---

# Règle commune des mots de passe

## Contexte et problème

L'inscription n'impose aucune règle et ne vérifie même pas la confirmation. L'issue #67 fixe une règle
pour tout nouveau mot de passe : 8 caractères minimum, dont un chiffre, une majuscule et un caractère
spécial, sans toucher aux mots de passe existants. Complète l'ADR 0012, qui laisse ouverte la validation
des formulaires. Changement OpenSpec : `openspec/changes/archive/2026-11-30-reinitialiser-le-mot-de-passe/`.

## Options considérées

* Une fonction de validation partagée, appelée par chaque vue
* Des validateurs WTForms
* Une longueur minimale seule, sans règle de composition

## Décision

Option retenue : « une fonction partagée », parce que la règle s'applique à trois formulaires
(inscription, réinitialisation, profil) sans introduire WTForms pour la seule validation, et que la
composition est la décision de l'utilisateur.

* 8 à 128 caractères comptés dans la chaîne reçue ; au moins un chiffre 0-9, une lettre majuscule
  (accentuée comprise) et un caractère ni lettre, ni chiffre 0-9, ni espace (un chiffre d'une autre
  écriture ou un exposant compte donc comme spécial) ; espaces permis.
* Jamais rogné ni normalisé : les hachages existants restent comparables.
* Les mots de passe existants, même non conformes, restent valides pour se connecter, supprimer le compte
  et confirmer un changement ; rien n'est forcé à la connexion.
* Le serveur seul juge : ni `maxlength` ni `pattern` dans les gabarits.

### Conséquences

* Bon, parce qu'une seule règle et un seul message valent partout.
* Mauvais, parce que deux formes Unicode d'un même mot de passe ne correspondent pas.
* Mauvais, parce que des comptes anciens gardent un mot de passe faible tant qu'ils ne le changent pas.
