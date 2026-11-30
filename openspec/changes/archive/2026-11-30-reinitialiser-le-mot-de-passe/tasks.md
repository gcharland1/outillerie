# Tasks

## 1. Schéma et règle

- [x] 1.1 `user.password_reset_sent_at` (nullable) ; révision Alembic additive au nom ASCII, aller-retour testé ; `docs/schema.md` ; vérifié par `flask db check` vide
- [x] 1.2 `app/passwords.py` (règle, messages) ; tests de chaque scénario de « Règle du mot de passe » (conforme, majuscule accentuée et espaces, incomplets, trop long, chaîne vide, champ absent)
- [x] 1.3 Inscription : règle et confirmation, toutes les erreurs ensemble, champs réaffichés, TODO retirés, `id` et `autocomplete` ; formulaires d'inscription des tests existants rendus conformes ; tests de « Création de compte » et « Mot de passe jamais stocké en clair »

## 2. Réinitialisation

- [x] 2.1 Types `PASSWORD_RESET` et `PASSWORD_CHANGED_NOTICE` ; `app/password_reset.py` (lien, `account_of`) ; demande `/mot-de-passe-oublie` et bouton sur la connexion ; tests de « Lien vers la réinitialisation » et « Demande de réinitialisation » (existant, inconnu, trop rapprochée, deux simultanées, non confirmé, message neutre identique)
- [x] 2.2 Page du lien et réinitialisation (`UPDATE` conditionné, `end_session`, message, avis) ; tests de « Lien de réinitialisation », « Réinitialisation du mot de passe » et « Confirmation par la réinitialisation du mot de passe », dont le POST en HTTPS avec CSRF strict et `Referrer-Policy`
- [x] 2.3 Filtre des journaux étendu au chemin du lien et posé sur `app.logger` ; tests des deux scénarios de « Jeton de réinitialisation absent des journaux »

## 3. Profil

- [x] 3.1 Carte « Changer mon mot de passe » et `POST /profile/password` (verrou, vérifications, rotation, appareil courant gardé, avis) ; tests de « Section « Changer mon mot de passe » », « Changement du mot de passe » (dont rester connecté et autres appareils) et « Avis du changement du mot de passe », et de « Profil réservé à un utilisateur connecté »

## 4. Fin

- [x] 4.1 `/verifier` rend « terminé »
