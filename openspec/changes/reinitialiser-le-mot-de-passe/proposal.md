# Proposal

## Why

Un utilisateur qui a oublié son mot de passe n'a aucun moyen de reprendre son compte, et aucun ne peut
le changer : l'issue #67 demande la réinitialisation par courriel, le changement depuis le profil et une
règle commune pour tout nouveau mot de passe.

Décisions et sources dans [questions.md](questions.md). ADR suivis : 0001, 0007, 0012, 0020, 0022,
0023, 0027, 0028, 0029, 0031. ADR proposés : 0036 « Réinitialiser et changer le mot de passe »,
0037 « Règle commune des mots de passe » (tous deux annoncés au tri).

## What Changes

- Connexion : bouton gris « Mot de passe oublié ? » vers `/mot-de-passe-oublie`, qui envoie un lien
  signé valide une heure, au plus un toutes les 5 minutes par compte, avec un message neutre dans tous
  les cas.
- Le lien ouvre une page sans effet ; son envoi remplace le mot de passe, révoque toutes les sessions et
  cookies persistants, confirme le courriel, ferme la session du navigateur et mène à la connexion. Il ne
  sert qu'une fois.
- « Mon profil » : carte « Changer mon mot de passe » (mot de passe actuel exigé) ; les autres appareils
  sont coupés, l'appareil courant reste connecté.
- Règle de tout nouveau mot de passe (inscription comprise) : 8 à 128 caractères, un chiffre, une
  majuscule, un caractère spécial ; l'inscription vérifie enfin la confirmation et réaffiche ses champs.
  Les mots de passe existants restent valides.
- Avis « Votre mot de passe a changé » après une réinitialisation ou un changement.
- Le jeton des liens (confirmation, désabonnement, réinitialisation) est aussi masqué dans le journal
  d'une erreur.

Hors périmètre : limite des essais de mot de passe (issue annoncée par l'ADR 0020), validation du prénom
et du nom, normalisation Unicode.

Closes #67.

## Capabilities

### New Capabilities

### Modified Capabilities
- `authentification` : règle du mot de passe, inscription, parcours de réinitialisation, révocation,
  jeton absent des journaux.
- `profil` : changement du mot de passe et son avis.
- `confirmation-du-courriel` : confirmation par la réinitialisation.
- `notifications-par-courriel` : la réinitialisation et l'avis sans en-tête de désabonnement.

## Impact

Nouveaux modules `app/passwords.py` (règle) et `app/password_reset.py` (lien) ; `app/auth.py`,
`app/profile.py`, `app/mail.py`, `app/notifications.py` (deux types d'envoi), `app/__init__.py`,
`models/user.py`, révision Alembic additive (`user.password_reset_sent_at`), gabarits `login.html`,
`sign_up.html`, `profile/show.html`, `forgot_password.html`, `reset_password.html`, `docs/schema.md`,
tests.
