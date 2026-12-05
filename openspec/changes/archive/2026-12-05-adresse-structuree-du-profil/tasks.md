# Tasks

## 1. Schéma et géocodage

- [x] 1.1 Colonnes de l'adresse structurée sur `user`, table `contact_distance` et leurs contraintes ; révision Alembic additive au nom ASCII, aller-retour testé ; `EXPECTED_CONSTRAINT_NAMES` de `tests/test_schema.py` ; `docs/schema.md` régénéré ; vérifié par `flask db check` vide
- [x] 1.2 `app/geocoding.py` (`locate`, limite d'une requête par seconde, `distance_meters`, `PROVINCES`) et fixtures de test sans réseau ; tests de « Vérification de l'adresse par OpenStreetMap » (trouvée, introuvable, rue seule), « Vérification impossible », « Une vérification par seconde au plus » et de « Confidentialité de l'adresse » (arrondi, journal sans adresse)

## 2. Profil

- [x] 2.1 Formulaire du profil réduit au téléphone, section « Mon adresse » ; tests de « Informations du profil », « Modification du téléphone », « Validation du téléphone », « Section « Mon adresse » » et « Boutons de la section « Mon adresse » » ; anciens tests de l'adresse texte réécrits
- [x] 2.2 Page `/profile/adresse` (validation, vérification, enregistrement, verrous, distances) ; tests de « Page de l'adresse », « Attribution OpenStreetMap », « Validation des champs de l'adresse », « Code postal et province », « Enregistrement de l'adresse », « Adresse inchangée sans vérification » et « Profil réservé à un utilisateur connecté » ; contact accepté pendant l'enregistrement
- [x] 2.3 Retrait `/profile/adresse/retirer` avec confirmation ; tests de « Confirmation du retrait de l'adresse » et « Retrait de l'adresse »
- [x] 2.4 Suppression de compte étendue ; tests de « Effet de la suppression » (données effacées, adresse texte, distances)

## 3. Contacts

- [x] 3.1 Distance à l'acceptation d'un contact ; tests de « Distance entre deux contacts » (adresse enregistrée, nouvelle adresse, contact sans adresse, nouveaux contacts, même bâtiment, deux contacts au même moment, jamais affichée) et « Fin d'une distance » (contact retiré, adresse retirée)

## 4. Fin

- [x] 4.1 `/verifier` rend « terminé »
