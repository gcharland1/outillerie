# Proposal

## Why

Le futur filtre par rayon doit comparer les adresses des utilisateurs, mais l'adresse du profil est un
texte libre sans garantie de format ni position : l'issue #74 demande une adresse structurée, validée par
OpenStreetMap, et la distance enregistrée entre deux contacts.

Décisions et sources dans [questions.md](questions.md). ADR suivis : 0007, 0011, 0012, 0013, 0022,
0023, 0031. ADR proposé : 0038 « Géocoder les adresses par Nominatim et enregistrer les distances entre
contacts » (annoncé au tri).

## What Changes

- « Mon profil » affiche l'adresse au format de Postes Canada et offre « Modifier mon adresse », vers
  `/profile/adresse` : numéro civique, rue, unité (facultative), municipalité, province (QC par défaut)
  et code postal.
- À l'enregistrement, Nominatim doit trouver le numéro civique au Canada ; sinon le formulaire est en
  erreur. Service indisponible ou lent : refus avec un message distinct, adresse précédente gardée.
- Coordonnées arrondies à ~100 m, jamais affichées ; attribution OpenStreetMap sous le formulaire.
- « Retirer mon adresse », avec confirmation, efface adresse structurée, coordonnées, distances et
  adresse texte.
- L'adresse texte existante reste affichée, en lecture seule, avec un avertissement, jusqu'à son
  remplacement ; le formulaire du profil ne garde que le téléphone.
- Distance à vol d'oiseau enregistrée entre deux contacts qui ont une adresse structurée : à
  l'enregistrement d'une adresse et à l'acceptation d'un contact ; effacée au retrait de l'adresse, du
  contact ou du compte.
- La suppression d'un compte efface aussi l'adresse structurée et les coordonnées.

Hors périmètre : filtre de recherche par rayon (le sélecteur reste « à venir »), affichage d'une
distance, retrait de la colonne `user.address` (révision séparée, plus tard), autocomplétion.

Closes #74.

## Capabilities

### New Capabilities

### Modified Capabilities
- `profil` : page et retrait de l'adresse, vérification par OpenStreetMap, adresse héritée, formulaire
  réduit au téléphone, suppression étendue.
- `contacts` : distance entre deux contacts.

## Impact

Nouveau module `app/geocoding.py` (Nominatim, limite, distance) ; `app/profile.py`, `app/contacts.py`,
`models/user.py`, `models/contact.py` (`ContactDistance`), révision Alembic additive, gabarits
`profile/show.html`, `profile/address.html`, `profile/confirm_remove_address.html`, `docs/schema.md`,
tests. Aucune dépendance ni variable d'environnement ajoutée.
