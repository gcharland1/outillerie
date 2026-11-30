---
status: accepted
date: 2026-11-30
decision-makers: Gabriel Charland
---

# Réinitialiser et changer le mot de passe

## Contexte et problème

Aucun utilisateur ne peut reprendre un compte dont il a oublié le mot de passe, ni le changer (issue #67).
Le lien signé de la confirmation (ADR 0027), la version de session (ADR 0028) et l'envoi compté au quota
(ADR 0029) existent. Complète les ADR 0020, 0027, 0028 et 0029 sans les remplacer. Changement OpenSpec :
`openspec/changes/archive/2026-11-30-reinitialiser-le-mot-de-passe/` (`questions.md`).

## Options considérées

* Lien signé sans état, rendu à usage unique par la version de session
* Jeton aléatoire enregistré en base, effacé à l'usage
* Code à usage unique saisi dans un formulaire

## Décision

Option retenue : « lien signé sans état, à usage unique par la version de session », parce qu'il reprend
le motif de l'ADR 0027 sans table de plus et que la rotation de `session_version` (ADR 0028), déjà
nécessaire pour couper les sessions, invalide le lien du même coup.

* Lien `itsdangerous`, sel propre, charge {id, courriel, session_version}, valide 1 heure (et non
  30 jours comme la confirmation, puisqu'il donne le compte) ; « Déconnecter tous mes appareils », un
  changement au profil ou une suppression l'invalident.
* La page du lien ne modifie rien ; son POST (CSRF) remplace le mot de passe, fait tourner la version,
  confirme le courriel et ferme la session du navigateur dans un `UPDATE` conditionné sur la version du
  lien : seul le premier de deux envois passe. Pas de connexion automatique.
* La demande répond toujours par le même message neutre ; au plus un courriel par compte toutes les
  5 minutes (`user.password_reset_sent_at`, ligne verrouillée) ; aucune limite par IP (ADR 0020).
* Au profil : mot de passe actuel exigé, nouveau différent ; les autres appareils sont coupés, l'appareil
  courant reçoit la nouvelle version et son cookie persistant est réécrit. Bouton bleu sans page de
  confirmation, malgré la règle des actions dangereuses : la saisie du mot de passe actuel en tient lieu
  et la déconnexion des autres appareils n'est pas l'action choisie.
* Le lien et l'avis « Votre mot de passe a changé » partent par `send_now` : comptés au quota, jamais
  retenus, sans pied de désabonnement.

### Conséquences

* Bon, parce qu'un lien volé ne sert qu'une heure et une fois, et que toutes les sessions d'un voleur
  sont coupées.
* Mauvais, parce qu'un compte existant répond plus lentement (envoi synchrone) : l'inscription révèle
  déjà qu'un courriel a un compte (ADR 0020).
* Mauvais, parce qu'un anonyme peut consommer le quota quotidien par des demandes, comme par
  l'inscription.
* Mauvais, parce que le titulaire d'un courriel prend un compte non confirmé créé par un tiers avec son
  adresse ; il peut le supprimer.
