# Design

## Context

Voir [proposal.md](proposal.md) ; chaque décision et sa source sont dans [questions.md](questions.md)
(numéros entre parenthèses ci-dessous). Aujourd'hui, `mail.send` envoie en synchrone, une connexion
SMTP par message, et ne rend rien ; trois appelants l'utilisent après leur commit (inscription, renvoi
de la confirmation, déconnexion de tous les appareils).

## Goals / Non-Goals

**Goals:**
- Avis de prêt et de contact choisis par l'utilisateur, désactivés par défaut.
- Envoi hors requête, borné par un quota quotidien, sans saturer le service de courriel.
- Désabonnement par type, sans connexion.

**Non-Goals:**
- Rappel d'échéance (changement 2), résumé des nouveaux outils (changement 3) : la file, le quota et
  le service les accueilleront par de nouveaux types et une priorité plus basse.
- Courriels HTML ; historique des avis visible par l'utilisateur.

## Decisions

### Types d'avis (40)
Neuf types, un par interrupteur : `loan_requested`, `loan_accepted`, `loan_refused`,
`loan_handed_over`, `loan_given_back`, `loan_not_received`, `loan_canceled`, `contact_requested`,
`contact_accepted`. La transition choisit le type, sauf `not-received` qui devient `loan_canceled`
quand le prêt finit annulé (`loans.py:322-324`) (15). Retrait, annulation et cascades : `loan_canceled`,
texte neutre (17). Les types synchrones `email_confirmation` et `logout_all_notice` n'ont pas
d'interrupteur. La liste vit dans `app/notifications.py` ; aucune contrainte `CHECK` sur le type, pour
qu'un type des changements 2 et 3 ne demande pas de migration ; une version ignore à l'envoi un type
qu'elle ne connaît pas (ligne laissée en attente, retour arrière) (22, 35).

### Schéma (22, 23 ; ADR 0032 et 0029)
- `user.preferences_seen_at timestamptz NULL`.
- `notification_preference` : `user_id` FK, `kind varchar(40)`, `enabled bool NOT NULL`,
  `updated_at` ; clé primaire `(user_id, kind)` ; écriture `INSERT … ON CONFLICT DO UPDATE`.
- `outgoing_email` : `id`, `kind`, `recipient_id` FK user, `actor_id` FK user NULL, `loan_id` FK loan
  NULL, `tool_id` FK tool NULL, `contact_request_id` sans FK NULL (la demande est supprimée quand on y
  répond, ADR 0013), `status` (`pending`, `sent`, `abandoned`, `failed`, avec `CHECK`), `attempts`,
  `next_attempt_at`, `created_at`, `finished_at` ; index partiel `(next_attempt_at, id) WHERE status =
  'pending'` pour la réservation, index `(status, finished_at)` pour la purge, index
  `(kind, actor_id, recipient_id, created_at)` pour la limite de 24 h.
- `email_quota` : `site_day date` clé primaire, `attempts int NOT NULL`.
- Révision additive unique (ADR 0007), nom ASCII, `downgrade` testé ; `test_schema.py` et
  `docs/schema.md` à jour.

### Mise en file (12-14, 19-20, 41)
`notifications.enqueue(kind, recipient_id, actor_id, loan=…, contact_request_id=…)` ajoute la ligne
dans la session de l'action, avant son commit : un rollback ou un `IntegrityError` n'envoie rien. Elle
ne fait rien si le destinataire n'est pas confirmé, est supprimé, n'a pas activé le type, ou si une ligne
du même type, même auteur, même destinataire et même objet (outil ; paire de comptes pour un contact)
a moins de 24 h et n'est pas abandonnée ; si cette ligne attend encore, elle pointe désormais vers le
nouvel objet (une demande retirée puis refaite garde son avis) ; elle est lue `FOR UPDATE`, pour
qu'une ligne que le service abandonne au même moment ne retienne plus rien. Appels : `loans.create`, `loans.act` (branche de succès), `contacts.send_request`,
`contacts.accept` (auteur lu avant la suppression), et `catalog.cancel_unstarted_loans`, qui sélectionne
d'abord `FOR UPDATE` les prêts visés (id, outil, emprunteur, propriétaire), les annule par ids et met
un `loan_canceled` en file vers l'autre partie de chacun ; ses appelants passent l'auteur de la cascade
(retrait ou « Hors d'usage » d'un outil, retrait d'un contact, suppression d'un compte).

### Service planifié (24, 25 ; ADR 0029 et 0030)
Groupe de commandes `flask courriels` dans `app/notifications.py` : `passage` fait un passage et
`boucle` répète `passage` puis attend 60 s par `threading.Event.wait`, réveillé par SIGTERM ; le
drapeau d'arrêt est lu entre deux lignes. Un passage :
1. purge les lignes terminées depuis plus de 7 jours ;
2. tant que le lot (50 lignes) n'est pas épuisé et que l'arrêt n'est pas demandé :
   - **réserver**, en une courte transaction : la plus ancienne ligne due par `FOR UPDATE SKIP
     LOCKED`, `FOR SHARE` sur son destinataire ; revérifier destinataire, confirmation, préférence et
     état de l'objet (sinon `abandoned`, commit, ligne suivante) ; incrémenter `email_quota` du jour du
     site (`site_today()`) par `INSERT … ON CONFLICT DO UPDATE … RETURNING attempts` (la ligne du jour,
     verrouillée, sérialise deux boucles) et, au-delà de 280, annuler la transaction et terminer le
     passage ; sinon `attempts + 1`, `next_attempt_at = now() + 15 min`, commit, et rendre le courriel ;
   - **envoyer**, hors transaction : aucun verrou n'est tenu pendant le SMTP, et la ligne, repoussée
     de 15 minutes, n'est reprise par aucune autre boucle ;
   - **conclure** : `sent` si l'envoi a réussi, sinon `failed` si `attempts` vaut 3, sinon la ligne
     reste `pending` pour la tentative suivante. Un arrêt brutal entre l'envoi et cette étape fait
     renvoyer le courriel 15 minutes plus tard (au moins une fois).

Le quota compte les tentatives, pas les lignes. Horloge : `now()` de PostgreSQL pour les réessais et la
purge, jour du site en Python ; les tests décalent les horodatages en SQL et remplacent `site_today`.

Compose : service `notifications`, image `outillerie-app:${APP_TAG:-dev}` sans `build`,
`pull_policy: never`, `command: ["flask", "courriels", "boucle"]` (Python en PID 1, reçoit SIGTERM),
même bloc `environment` que `app` (ancre YAML) sauf `SKIP_DB_UPGRADE`, `depends_on` `app` sain,
`restart: unless-stopped`, `stop_grace_period: 60s`, aucun port ni healthcheck. La CI ajoute
`docker compose config --quiet` avec des variables factices (37).

### Envoi SMTP (27, 28 ; ADR 0031)
`mail.send(to, subject, body, headers=None) -> bool` : `True` dès que `send_message` a réussi ; la
fermeture de connexion est dans un `try` séparé qui ignore son erreur ; aucune exception ne sort ;
`True` en test (le message va dans `mail_outbox`) et sans `SMTP_HOST`. `notifications.send_now(kind, recipient,
to, subject, body)` envoie puis, dans sa propre courte transaction, inscrit une ligne `sent` ou
`failed` et incrémente le quota, sans jamais le consulter ; appelé par `email_confirmation.send_link` et `profile.logout_all`.

### Rendu des avis (26, 33)
Un gabarit texte par type sous `templates/notifications/`, rendu dans
`app.test_request_context(base_url=SITE_URL)` pour que `url_for(..., _external=True)` bâtisse les liens
hors requête. Objet fixe par type. Pied commun : lien de désabonnement, lien vers « Préférences ».
En-têtes `List-Unsubscribe: <lien>` et `List-Unsubscribe-Post: List-Unsubscribe=One-Click` sur les
neuf types seulement.

### Désabonnement (29, 30 ; ADR 0033)
Jeton `URLSafeSerializer` (sans horodatage), sel `desabonnement-courriel`, charge
`{id, email, kind}` ; valide si le compte existe, n'est pas supprimé, a exactement ce courriel et si
le type a un interrupteur. Routes du Blueprint `preferences` :
- `GET /desabonnement/<jeton>` : page sans effet, `Referrer-Policy: same-origin`, nomme le courriel et
  l'avis ; « Ne plus recevoir » (gris) et « Gérer mes préférences » (`<a class="button">` gris).
- `POST /desabonnement/<jeton>` : un clic, `csrf.exempt`, exige `List-Unsubscribe=One-Click` dans le
  formulaire, répond 200 sans page.
- `POST /desabonnement` : le bouton, jeton en champ caché, CSRF ; réaffiche la page avec « Vous ne
  recevrez plus cet avis ».
L'écriture verrouille le compte vivant puis désactive le type. `ConfirmationTokenFilter` masque aussi
`/desabonnement/` (et reçoit son premier test).

### Préférences et pastille (32 ; ADR 0032)
Blueprint `preferences` à `/preferences` : GET affiche les deux sous-sections et pose
`preferences_seen_at = now() WHERE id = :me AND preferences_seen_at IS NULL` ; POST enregistre les neuf
interrupteurs (case absente = désactivé, nom inconnu ignoré) sur le compte vivant verrouillé, sinon
déconnexion comme `profile.save`. Interrupteurs : `<input type="checkbox" role="switch">` stylés en CSS
(ADR 0001). Processeur de contexte `preferences_to_see` (1 si jamais ouvert) ajouté à la somme de la
pastille du nom ; l'entrée du menu devient un lien avec `pending_badge` ; `.menu-item-upcoming` est
retirée ; règle des gabarits mise à jour.

### Retour après connexion (31)
`login.html` porte un champ caché `next` (rendu au GET depuis la requête, gardé après un échec) ;
`auth.safe_next(value)` n'accepte qu'un chemin qui commence par un seul `/`, sans `\`, caractère de
contrôle ni espace, dont `urlsplit` ne rend ni schéma ni hôte ; sinon `index`.

### Suppression d'un compte (34)
`delete_account` efface les préférences et les lignes `pending` du compte, après les cascades (qui
mettent en file vers les autres parties) ; ses lignes terminées restent jusqu'à la purge.

## Risks / Trade-offs

- Une demande refaite pendant l'envoi de la première (au plus le délai SMTP) n'a pas d'avis propre :
  la ligne, repointée, part avec les dates de la première ; c'est la règle d'un avis par jour.
- Deux demandes vivantes du même auteur pour le même outil dans la journée : l'avis suit la dernière ;
  si elle est retirée, il est abandonné même si la première attend encore.
- Sans ligne existante, deux actions simultanées pour la même chose (deux acceptations du même
  emprunteur pour le même outil) insèrent chacune leur avis : au pire un doublon, faute d'index unique.

- Précondition de mise en production (39) : sans `--remove-orphans` dans le script installé, un retour
  arrière de ce changement laisserait tourner le service de la version ratée. La PR « services
  orphelins au déploiement » et la relance d'`installer.sh` passent avant le merge.
- Livraison au moins une fois : un arrêt brutal (au-delà de 60 s) ou une erreur après l'acceptation du
  message peut produire un doublon.
- Retour arrière avant ce changement : les avis en attente partent au redéploiement (revérifiés) ;
  l'ancienne image n'inscrit pas ses envois synchrones, donc le quota est sous-compté, ce que couvre la
  marge de 20.
- Le jour du site et celui du fournisseur peuvent différer (heure de remise à zéro inconnue) : marge
  de 20 courriels.
- Le quota réel de l'offre Brevo et l'usage déclaré (« confirmations ») ne sont vérifiés nulle part :
  à vérifier par l'utilisateur dans la console Brevo (38).
- Limites connues, non vérifiables par un test : rendu réel dans les messageries, comportement du
  désabonnement en un clic chez chaque fournisseur, démarrage du service dans la pile de production.
