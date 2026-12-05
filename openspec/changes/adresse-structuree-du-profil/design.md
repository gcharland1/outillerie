# Design

## Context

Voir [proposal.md](proposal.md) ; décisions et sources dans [questions.md](questions.md) (numéros entre
parenthèses) ; choix d'architecture dans l'ADR 0038. L'adresse est aujourd'hui `user.address`
(texte, 250), saisie dans le formulaire du profil avec le téléphone (`app/profile.py`). Les relations
de contact sont des paires rangées (`models/contact.py`, ADR 0013), créées par `contacts.accept` sous
`lock_live_accounts` (`FOR SHARE` trié par id) et retirées par `contacts.remove` (ORM) ou en masse par
la suppression de compte. L'app tourne en un seul processus (`application/main.py`).

## Goals / Non-Goals

**Goals:** adresse structurée vérifiée ; coordonnées et distances tenues à jour sans appel externe hors
enregistrement d'une adresse.

**Non-Goals:** filtre par rayon ; affichage d'une distance ; retrait de `user.address` ; plusieurs
processus ; autocomplétion.

## Decisions

### Schéma (6, 15, 18, 19, 20 ; ADR 0007, 0013, 0038)
Une révision additive au nom ASCII :
- `user` : `civic_number` (10), `unit` (10), `street` (120), `municipality` (100), `postal_code` (7),
  `province` (2), `latitude` `Numeric(5,3)`, `longitude` `Numeric(6,3)`, tous nullables ;
  `ck_user_province_allowed` (13 codes) ; `ck_user_structured_address_complete` : `civic_number`, `street`,
  `municipality`, `postal_code`, `province`, `latitude` et `longitude` tous nuls ou tous non nuls.
- `contact_distance` : `user_a_id`, `user_b_id` (clé primaire), `meters` `Integer NOT NULL`,
  `ck_contact_distance_ordered_pair` (`user_a_id < user_b_id`), `ck_contact_distance_meters_positive`
  (`meters >= 0`), index `ix_contact_distance_user_b_id`, clé étrangère composite vers `contact_relation (user_a_id, user_b_id)`
  `ON DELETE CASCADE` : la suppression de compte efface les relations par un `delete()` en masse qui
  ne déclenche pas les cascades de l'ORM (18). Modèle `ContactDistance`, `passive_deletes=True` s'il a
  une relation ORM. Même fonction `pair()` que `ContactRelation`.

Alternative écartée : une table `user_address` 0..1, qui ajoute une jointure sans bénéfice et déplace
l'effacement de l'ADR 0023.

### Géocodage (7, 8, 9, 10, 16, 21, 23, 24 ; ADR 0031, 0038)
`app/geocoding.py` :
- `locate(civic_number, street, municipality, province)` rend `Location(latitude, longitude)`,
  `NOT_FOUND` ou `UNAVAILABLE`, sans lever. `GET https://nominatim.openstreetmap.org/search` avec
  `street=<civique> <rue>`, `city`, `state` (nom de la province), `countrycodes=ca`, `format=jsonv2`,
  `addressdetails=1`, `limit=5` ; en-tête `User-Agent: L'Outillerie (<SITE_URL>)`. Premier résultat dont
  `address.house_number` existe ; coordonnées arrondies à 3 décimales (`Decimal.quantize`,
  `ROUND_HALF_UP`) ; une coordonnée hors de ±90 ou ±180, ou `NaN`, donne `UNAVAILABLE`.
- Délai `GEOCODING_TIMEOUT_SECONDS = 5`, par opération du socket. `OSError` (dont `URLError`,
  `HTTPError`, `TimeoutError`), `http.client.HTTPException` (réponse tronquée ou mal formée) et les
  erreurs de lecture (`ValueError`, `TypeError`, `KeyError`, `AttributeError`, `ArithmeticError`)
  attrapés autour de l'appel et de la lecture : `UNAVAILABLE`, journal
  `"Géocodage impossible : %s"` avec `type(error).__name__` seul, car le message d'une erreur `urllib`
  contient l'URL, donc l'adresse (23).
- Limite : `threading.Lock` de module et `time.monotonic()` du dernier appel ; on attend jusqu'à une
  seconde après lui. Le verrou est pris avec `timeout=GEOCODING_TIMEOUT_SECONDS` ; échec :
  `UNAVAILABLE` (24). Avant l'appel, `save_address` termine par un `rollback` la transaction ouverte
  par `load_user` : aucune connexion ni verrou de table n'est tenu pendant l'attente.
- `distance_meters(a, b)` : haversine, rayon terrestre 6 371 008,8 m, arrondi à l'entier.
- `PROVINCES` : codes et noms français des 13 provinces et territoires, dans l'ordre alphabétique du nom.

Aucune variable d'environnement : l'URL est une constante et `SITE_URL` est déjà obligatoire hors
développement (16). Alternative écartée : `NOMINATIM_URL` et un User-Agent configurables, qui auraient
fait du `.env` du serveur une condition de merge pour un réglage que rien ne demande de changer.

### Enregistrement (17, 22, 26 ; ADR 0023)
`GET/POST /profile/adresse` (gabarit `profile/address.html`) :
1. Lire et valider les champs (`strip`, longueurs, province, code postal `^[A-Za-z]\d[A-Za-z] ?\d[A-Za-z]\d$`
   normalisé). Erreurs : réafficher, aucun appel.
2. Si civique, rue, municipalité et province égalent ceux enregistrés (comparaison exacte après
   `strip`) : garder les coordonnées, sans appel (22). Sinon `geocoding.locate`, hors transaction ;
   `NOT_FOUND` ou `UNAVAILABLE` : réafficher avec le message.
3. Transaction : `SELECT … FROM user WHERE id IN (moi, mes contacts) AND deleted_at IS NULL ORDER BY id
   FOR NO KEY UPDATE`, avec `populate_existing`. Mon compte absent : `rollback`, fin de session, `/login`.
   `FOR NO KEY UPDATE` sur les contacts aussi, et non `FOR UPDATE`, qui interbloquerait avec la
   suppression du compte d'un contact (ses avis insérés demandent `FOR KEY SHARE` sur nos lignes) : sinon deux contacts qui enregistrent en même temps liraient
   chacun l'ancienne position de l'autre ; le tri par id évite l'interblocage, et
   `lock_live_accounts` (`FOR SHARE`, même ordre) se sérialise avec lui (17).
4. Écrire les champs, `address = NULL` ; supprimer mes `contact_distance`, puis relire mes contacts
   et leurs coordonnées par une nouvelle requête, et insérer une ligne pour chacun qui en a. Relire
   après les verrous attrape un contact accepté pendant l'attente : la sous-requête du verrou, évaluée
   avant, ne le voit pas, et la suppression effacerait sa distance. Commit, `flash`, redirection vers
   `/profile`.

`GET/POST /profile/adresse/retirer` (gabarit `profile/confirm_remove_address.html`) : sans adresse,
redirection vers `/profile` (26). Le POST verrouille mon compte (`FOR NO KEY UPDATE`), met à NULL les champs,
les coordonnées et `address`, supprime mes distances, commit, `flash`.

### Retrait d'un contact
`contacts.remove` prend `lock_live_accounts` sur les deux comptes avant de supprimer la relation :
sinon un enregistrement d'adresse concurrent relirait la relation encore visible et son insertion de
distance échouerait sur la clé étrangère au commit du retrait.

### Acceptation d'un contact (4, 5)
Dans `contacts.accept`, après `lock_live_accounts` et la création de la relation (`flush`), relire les
deux comptes avec `populate_existing` et, si les deux ont des coordonnées, insérer la distance avant le
commit. Aucun appel à Nominatim.

### Profil et suppression (3, 11 ; ADR 0022, 0023)
Les deux lignes de l'adresse sont dans un `<p class="address-lines">` en `white-space: pre-wrap`, pour
garder les deux espaces avant le code postal.
Le formulaire du profil ne lit plus que `phone` ; `ADDRESS_MAX_LENGTH` et ses messages disparaissent.
`_render_show` passe les deux lignes formatées, l'adresse héritée et le drapeau du bouton de retrait.
« Modifier mon adresse » est `button primary` dans son propre groupe d'actions, « Retirer mon adresse »
`button error` ; la confirmation suit `confirm_logout_all.html`. `delete_account` met aussi à NULL les
nouvelles colonnes ; les distances tombent par la cascade de la relation.

### Tests (25)
- Fixture autouse dans `tests/conftest.py` : `app.geocoding.urlopen` remplacé par une fonction qui
  échoue le test ; aucun appel réel ne peut partir. Fixture `nominatim` qui fournit une réponse JSON ou
  une exception choisie, et enregistre les appels.
- La limite d'une requête par seconde se teste avec une horloge (`time.monotonic`, `time.sleep`)
  remplacée dans le module.
- La concurrence (deux contacts au même moment) se teste avec deux connexions, sur le modèle des tests
  de verrou existants.
- `caplog` : le type de l'erreur figure au journal, aucun champ de l'adresse.

## Risks / Trade-offs

- [Numéros civiques absents d'OpenStreetMap au Québec] → refus « introuvable », conséquence acceptée
  (réponse 6) ; à revoir si des membres sont bloqués. Couverture non vérifiée.
- [Format de la réponse de Nominatim (`address.house_number`, `lat`, `lon` en chaînes)] → vient de la
  documentation de Nominatim (Training), non vérifié en session ; toute lecture inattendue donne
  `UNAVAILABLE`, jamais une erreur 500. Aucun appel réel dans les tests : le premier appel réel aura lieu
  en production (limite connue, vérification humaine après le déploiement).
- [Attente derrière le verrou] → un utilisateur attend au plus le délai, puis voit « impossible pour le
  moment ».
- [Passage à plusieurs processus] → la limite ne tiendrait plus ; noté dans l'ADR 0038.

## Migration Plan

Révision additive seule (*expand*) : un retour arrière (ADR 0017) garde des colonnes et une table que
l'ancien code ignore. Pendant cette fenêtre, une suppression de compte laisse l'adresse structurée et
les coordonnées, et une acceptation n'écrit pas de distance, sans rattrapage au redéploiement. Aucune donnée migrée : les adresses texte restent jusqu'à leur remplacement. Le
retrait de `user.address` viendra dans une révision séparée (ADR 0007).
