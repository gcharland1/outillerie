# Proposal

## Why

Un utilisateur n'apprend qu'en ouvrant le site qu'une demande l'attend ou qu'un prêt a changé :
l'issue #65 demande des notifications par courriel, choisies dans une page « Préférences ». Le tri l'a
découpée en trois changements ; celui-ci est le premier : la page, la file d'envoi, le service qui la
vide, les avis de prêt et de contact et le désabonnement.

Décisions et sources dans [questions.md](questions.md). ADR suivis : 0001, 0007, 0011, 0012, 0013,
0017, 0022, 0023, 0027, 0028. ADR proposés : 0029 à 0033 (ci-dessous).

## What Changes

- Page « Préférences » (`/preferences`), activée dans le menu du compte : section « Notifications par
  courriel », sous-sections « Prêts » (7 interrupteurs) et « Contacts » (2), toutes désactivées par
  défaut. Une pastille signale la page jusqu'à la première visite.
- Avis par courriel, pour un compte confirmé qui a activé l'interrupteur : nouvelle demande de prêt,
  demande acceptée, refusée, remise déclarée, retour déclaré, « Pas reçu », demande ou prêt annulé
  (retrait, annulation, annulations en cascade) ; nouvelle demande de contact, demande acceptée.
- File d'envoi : les avis s'inscrivent dans la transaction de l'action et partent par un service
  planifié, une boucle d'une minute ; 3 tentatives espacées de 15 minutes ; au plus 280 envois de la
  file par jour du site, sur un quota de 300 où comptent aussi les courriels envoyés sur le moment ;
  au plus un avis par jour pour la même chose.
- Désabonnement : chaque avis porte un lien signé, sans connexion ni expiration, et l'en-tête
  `List-Unsubscribe` en un clic ; il coupe le seul type du courriel reçu.
- La connexion ramène à la page demandée (`next`, chemin du site seulement).
- Courriels envoyés sur le moment (confirmation, renvoi, avis de « déconnecter tous mes appareils ») :
  inchangés pour l'utilisateur, désormais comptés dans le quota.
- Retrait d'un contact : les demandes et prêts annulés par le retrait donnent l'avis « annulé », sans
  cause.

Précondition : la PR « services orphelins au déploiement » (`--remove-orphans` dans le script de
déploiement) est mergée et `deploiement/installer.sh` relancé sur le serveur avant le merge de ce
changement (questions.md, n° 39).

Hors périmètre : rappel d'échéance (changement 2), résumé des nouveaux outils des contacts
(changement 3), courriels en HTML, avis à l'expiration d'une demande ou au retard d'un prêt.

Refs #65 (non fermée : les changements 2 et 3 restent).

ADR proposés :
- 0029 File d'envoi des courriels, quota et service planifié
- 0030 Service planifié dans Docker Compose (complète 0017)
- 0031 Un envoi SMTP rend son résultat (complète 0027)
- 0032 Préférences de notification et pastille de Préférences
- 0033 Désabonnement par lien signé et POST en un clic exempté du CSRF (complète 0012 et 0027)

## Capabilities

### New Capabilities
- `preferences` : page « Préférences », interrupteurs des notifications, entrée du menu et pastille.
- `notifications-par-courriel` : avis, file d'envoi, quota, service planifié, désabonnement.

### Modified Capabilities
- `contacts` : pastille du nom (ajout de Préférences) ; avis d'annulation au retrait d'un contact.
- `profil` : suppression d'un compte (préférences et envois en attente effacés) ; avis de la
  déconnexion de tous les appareils compté.
- `confirmation-du-courriel` : envoi compté dans le quota, jamais bloqué.
- `authentification` : retour à la page demandée après la connexion.
- `protection-csrf` : exception du POST en un clic de désabonnement.
- `deploiement` : service planifié et son redémarrage automatique.

## Impact

Nouveaux modules `app/preferences.py` et `app/notifications.py` (commande `flask courriels`),
modèles et révision Alembic additive (deux tables de préférences et d'envois, une de quota, une colonne
`user.preferences_seen_at`), `app/mail.py`, `app/loans.py`, `app/contacts.py`, `app/catalog.py`,
`app/tools.py`, `app/profile.py`, `app/auth.py`, `app/email_confirmation.py`, gabarits (`base.html`,
`login.html`, `preferences/`, `notifications/`), `site.css`, `compose.yaml`, CI
(`docker compose config`), `docs/schema.md`, `.claude/rules/templates.md`, tests.
