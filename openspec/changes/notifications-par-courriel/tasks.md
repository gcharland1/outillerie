# Tasks

## 1. Schéma

- [x] 1.1 Modèles `NotificationPreference`, `OutgoingEmail`, `EmailQuota` et `User.preferences_seen_at` (design « Schéma ») ; révision Alembic additive au nom ASCII, `upgrade` et `downgrade` relus ; `EXPECTED_CONSTRAINT_NAMES` de `test_schema.py` et `docs/schema.md` (paracelsus) à jour ; vérifié par `flask db check` vide et `test_schema.py`

## 2. Envoi et file

- [x] 2.1 `mail.send` rend un booléen, accepte des en-têtes, ignore l'erreur de fermeture, ne lève jamais ; tests : succès, échec à l'envoi (`False`), erreur à la fermeture après acceptation (`True`), en-têtes présents
- [x] 2.2 `app/notifications.py` : types et libellés, `enqueue` (filtres destinataire, préférence, limite de 24 h) ; tests de chaque filtre, dont deux outils différents dans l'heure qui donnent deux avis
- [x] 2.3 `notifications.send_now` ; `email_confirmation.send_link` et `profile.logout_all` l'utilisent ; tests : ligne inscrite et quota incrémenté au succès comme à l'échec, envoi au-delà de 280, aucun en-tête `List-Unsubscribe`
- [x] 2.4 Rendu des neuf avis (gabarits texte, contexte de requête sur `SITE_URL`, objet fixe, pied, en-têtes) ; tests : contenu de « Nouvelle demande de prêt » sans le message, liens absolus, objet sans texte saisi
- [x] 2.5 Commande `flask courriels passage` : purge, réservation `SKIP LOCKED`, revérifications (destinataire, préférence, objet caduc), quota sous verrou, envoi hors transaction, réessais à 15 min, échec à la 3e, type inconnu ignoré ; tests de chaque scénario des exigences « Envoi par le service planifié », « Réessais », « Quota quotidien » (changement de jour du site), « Purge de la file », « Avis devenu caduc »
- [x] 2.6 `flask courriels boucle` : attente interruptible, arrêt entre deux lignes sur SIGTERM ; tests avec attente et signal simulés, sans attente réelle

## 3. Déclencheurs

- [x] 3.1 `loans.create` et `loans.act` mettent en file dans la branche de succès (type selon le statut final) ; tests de chaque transition, « Outil reçu » sans avis, resoumission et collision de dates sans avis
- [x] 3.2 `catalog.cancel_unstarted_loans` sélectionne `FOR UPDATE` puis annule par ids et met `loan_canceled` en file ; appelants (retrait et « Hors d'usage » d'un outil, retrait d'un contact, suppression d'un compte) passent l'auteur ; tests de chaque cascade, texte sans cause
- [x] 3.3 `contacts.send_request` et `contacts.accept` mettent en file ; refus sans avis ; tests, dont la demande renvoyée dans les 24 h sans second avis
- [x] 3.4 `delete_account` efface préférences et lignes en attente du compte ; tests de l'exigence modifiée « Effet de la suppression »

## 4. Préférences

- [x] 4.1 Blueprint `preferences` : page, interrupteurs en CSS, enregistrement (case absente, nom inconnu, compte supprimé, deux onglets), message du compte non confirmé ; tests des exigences de `preferences`
- [x] 4.2 Pastille : `preferences_seen_at` posé au premier GET, processeur de contexte, entrée du menu active avec `pending_badge`, total du nom ; `.menu-item-upcoming` retirée ; `test_navigation.py` et tests de la pastille (exigence modifiée de `contacts`) ; `.claude/rules/templates.md` (« plus tard » retiré)

## 5. Désabonnement

- [x] 5.1 Jeton signé sans expiration (sel propre, charge id, courriel, type) et routes GET (sans effet, `Referrer-Policy: same-origin`), POST bouton (CSRF), POST en un clic (`csrf.exempt`, corps exigé) ; tests de chaque scénario de « Lien de désabonnement » et « Désabonnement en un clic », dont le bouton soumis en HTTPS (`X-Forwarded-Proto: https`) avec CSRF strict et le bouton sans jeton refusé (400)
- [x] 5.2 Filtre des journaux étendu à `/desabonnement/` ; test du masquage pour la confirmation et le désabonnement

## 6. Connexion

- [x] 6.1 Champ caché `next` et `safe_next` ; tests : retour à `/preferences`, gardé après un échec, refus de `https://x`, `//x`, `/\x` et d'un chemin avec tabulation

## 7. Déploiement

- [x] 7.1 Service `notifications` dans `compose.yaml` (design « Service planifié ») ; étape CI `docker compose config --quiet` avec variables factices ; vérifié par cette commande en local

## 8. Fin

- [x] 8.1 `/verifier` rend « terminé »
