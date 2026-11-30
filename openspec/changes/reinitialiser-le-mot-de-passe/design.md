# Design

## Context

Voir [proposal.md](proposal.md) ; décisions et sources dans [questions.md](questions.md) (numéros entre
parenthèses). La confirmation du courriel (ADR 0027) fournit le motif du lien signé, de la page GET sans
effet et du POST protégé par CSRF ; « Déconnecter tous mes appareils » (ADR 0028) fournit la rotation
de `session_version` ; #65 fournit `notifications.send_now` (ADR 0029).

## Goals / Non-Goals

**Goals:** reprendre un compte par courriel ; changer son mot de passe ; une seule règle de mot de passe.

**Non-Goals:** limite des essais ; validation du prénom et du nom ; normalisation Unicode ; changement de
courriel.

## Decisions

### Règle (3, 4, 11, 12, 13 ; ADR 0037)
`app/passwords.py` : `errors(password, confirmation)` rend la liste des messages : vide ou trop court,
ou sans chiffre 0-9, majuscule (`isupper`) ou caractère spécial (ni `isalpha`, ni chiffre 0-9, ni
`isspace`) → message de la règle ; plus de 128 caractères → message du maximum ; confirmation différente
→ « Les deux mots de passe ne correspondent pas. ». Rien n'est rogné ni normalisé ; un champ absent vaut
`""`. Inscription, réinitialisation et profil l'appellent ; la connexion et la suppression non.

### Inscription (13)
`register` lit les champs avec un défaut `""`, cumule l'erreur « courriel déjà utilisé » et celles de la
règle, et réaffiche courriel, prénom et nom ; jamais les mots de passe. Les deux TODO sont retirés ; les
champs ont `id` et `autocomplete="new-password"`.

### Demande (5, 8, 9, 10, 22)
`GET/POST /mot-de-passe-oublie` (gabarit `forgot_password.html`). Le POST cherche le compte vivant au
courriel (`lower`, `strip`) sous `FOR UPDATE`, compare `password_reset_sent_at` à `clock_timestamp()`
(5 minutes), pose la date, valide, puis envoie par `notifications.send_now(PASSWORD_RESET, …)` à
l'adresse enregistrée. Dans tous les cas, redirection vers `/login` avec le message neutre.

### Lien (6, 7, 21 ; ADR 0036)
`app/password_reset.py`, sur le modèle de `email_confirmation.py` : `URLSafeTimedSerializer`, sel
`reinitialisation-mot-de-passe`, charge `{id, email, session_version}`, `max_age` 1 h ; `account_of`
distingue l'expiration de l'invalidité, relit le compte vivant au même courriel (sans casse) et à la
même version, et attrape `KeyError` et `TypeError`. `GET /reinitialiser-mot-de-passe/<jeton>`
(gabarit `reset_password.html`) affiche le formulaire, le jeton en champ caché, avec
`Referrer-Policy: same-origin` et `Cache-Control: no-store`.

### Réinitialisation (15, 18 ; ADR 0028, 0036)
`POST /reinitialiser-mot-de-passe` : relire le lien (il l'emporte), puis la règle ; puis
`UPDATE user SET password, session_version = session_version + 1, email_confirmed_at =
coalesce(email_confirmed_at, now()) WHERE id, lower(email), deleted_at IS NULL, session_version = :v
RETURNING email, first_name` ; aucune ligne : « Ce lien n'est pas valide. ». Puis commit,
`auth.end_session()`, `flash` de succès (après, sinon effacé), avis par `send_now(PASSWORD_CHANGED_NOTICE)`
et redirection vers `/login`.

### Profil (16, 17, 18, 19 ; ADR 0022, 0028)
`POST /profile/password` : choix « rester connecté » lu (`login_remembered()`) ; ligne du compte vivant
sous `FOR UPDATE` avec `populate_existing` (sinon déconnexion et `/login`) ; vérifications (actuel juste,
règle, différent de l'actuel), toutes les erreurs ensemble ; sinon `account.password` et
`account.session_version += 1`, commit, `login_user(account, remember=…)` (ou `_remember = "clear"`),
avis si le courriel est confirmé, `flash` et retour à « Mon profil ». Bouton bleu sans page de
confirmation : la saisie du mot de passe actuel en tient lieu (17).

### Journaux (20)
Le filtre de `mail.py` masque aussi `/reinitialiser-mot-de-passe/`. Sur `app.logger`, une variante ne
masque que les rapports d'erreur (« Exception on … », qui contiennent le chemin) : un courriel non
envoyé, écrit dans ce journal en développement, garde son lien, mais en *quoted-printable* (lignes
coupées par « = »), comme celui de la confirmation avant ce changement.

### Schéma (26)
Une révision additive : `user.password_reset_sent_at timestamptz NULL`. Les types d'envoi n'ont pas de
`CHECK`.

## Risks / Trade-offs

- Réponse plus lente pour un compte existant (envoi synchrone) : l'inscription révèle déjà qu'un courriel
  a un compte (ADR 0020).
- Un anonyme peut consommer le quota quotidien en demandant des liens (12 par heure et par compte connu),
  comme par l'inscription ; aucune limite par IP (ADR 0020).
- Le titulaire d'un courriel prend, par la réinitialisation, un compte non confirmé créé par un tiers avec
  son adresse ; il peut le supprimer.
- Un échec d'envoi consomme la fenêtre de 5 minutes, comme pour la confirmation.
- Une requête du même navigateur partie avec l'ancien cookie, en même temps qu'un changement au profil,
  peut déconnecter l'appareil courant (fenêtre de quelques millisecondes), comme pour #61.
- Deux formes Unicode d'un même mot de passe ne correspondent pas (aucune normalisation).
- Limites non vérifiables par un test : réception réelle du courriel.
