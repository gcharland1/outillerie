---
status: accepted
date: 2026-12-05
decision-makers: Gabriel Charland
---

# Géocoder les adresses par Nominatim et enregistrer les distances entre contacts

## Contexte et problème

Le futur filtre de recherche par rayon doit comparer les adresses des utilisateurs, mais l'adresse du
profil est un texte libre de 250 caractères, sans coordonnées (issue #74). Il faut choisir comment
valider une adresse et en tirer une position, où ranger l'adresse structurée, et comment garder les
distances entre contacts. Le tri de #57 avait renvoyé ce choix à un ADR (géocodage, schéma, vie privée).
Changement OpenSpec : `openspec/changes/archive/2026-12-05-adresse-structuree-du-profil/` (décisions et sources dans
`questions.md`).

## Options considérées

* Nominatim public (OpenStreetMap), appelé avec `urllib`, coordonnées arrondies sur `user`, distances à
  vol d'oiseau enregistrées par paire de contacts
* Nominatim auto-hébergé
* Un service commercial (Google, Mapbox, Postes Canada) : leurs conditions limitent la conservation des
  coordonnées, ou sont payantes
* Coordonnées seules, distance calculée à la volée au moment du filtre, sans table
* Distance routière (OSRM, OpenRouteService)

## Décision

Option retenue : « Nominatim public, coordonnées arrondies, distances par paire », parce que c'est
gratuit, que la licence d'OpenStreetMap permet de conserver les résultats, et que l'issue demande
d'enregistrer la distance entre deux contacts.

* **Service.** Recherche structurée sur l'instance publique (`countrycodes=ca`, sans code postal ni
  unité), User-Agent `L'Outillerie (<SITE_URL>)`, au plus une requête par seconde par un verrou du
  processus (l'app tourne en un seul processus, `application/main.py`). Adresse valide : un résultat au
  numéro civique. Délai dépassé ou erreur : enregistrement refusé, le client rendant un résultat sans
  lever d'exception (comme l'ADR 0031), l'erreur journalisée par son seul type. Aucune nouvelle variable
  d'environnement. Attribution « © contributeurs OpenStreetMap » sous le formulaire.
* **Client HTTP.** `urllib` de la bibliothèque standard, sans nouvelle dépendance.
* **Schéma.** Colonnes nullables sur `user` : numéro civique, rue, unité, municipalité, code postal,
  province (`CHECK` sur les 13 codes, ADR 0007), latitude et longitude à 3 décimales (~100 m), présentes
  ensemble ou absentes ensemble. Le pays, toujours le Canada, n'est pas stocké. La colonne `address`
  reste ; elle sera retirée par une révision séparée quand plus aucun profil n'en aura (ADR 0007).
* **Distances.** Table `contact_distance` en paire rangée (`user_a_id < user_b_id`, ADR 0013), clé
  étrangère composite vers `contact_relation` en `ON DELETE CASCADE`, distance à vol d'oiseau en mètres
  entiers. Une ligne n'existe que si les deux contacts ont des coordonnées. Elle est écrite à
  l'acceptation d'un contact et à l'enregistrement d'une adresse, sous verrou `FOR NO KEY UPDATE` du
  compte et de ses contacts ; elle disparaît avec la relation ou au retrait de l'adresse.
* **Vie privée.** Ni adresse, ni coordonnées, ni distance ne sont montrées à un autre utilisateur ni
  mises dans un courriel. La suppression d'un compte efface aussi les nouvelles colonnes : cet ADR
  complète l'ADR 0023 sans le remplacer. Le futur filtre par rayon devra empêcher de trianguler un
  domicile en variant le rayon.

### Conséquences

* Bon, parce que ni dépendance, ni coût, ni variable à renseigner sur le serveur.
* Bon, parce que le filtre par rayon lira une distance déjà calculée, sans appel externe.
* Mauvais, parce qu'une adresse réelle dont le numéro civique manque dans OpenStreetMap est refusée.
* Mauvais, parce que l'adresse saisie part chez un tiers (la fondation OpenStreetMap), signalé par la
  seule attribution.
* Mauvais, parce que la limite d'une requête par seconde tient par un verrou de processus : un passage
  à plusieurs processus devra la revoir, sous peine de blocage par Nominatim.
* Mauvais, parce que la table des distances duplique une donnée dérivée des coordonnées : chaque
  écriture d'adresse ou de relation doit la tenir à jour.
* Mauvais, parce que l'enregistrement d'une adresse dépend d'un service extérieur : s'il est
  indisponible, l'utilisateur doit réessayer plus tard.
* Mauvais, parce qu'un retour à l'image précédente (ADR 0017) garde l'adresse structurée et les
  coordonnées d'un compte supprimé pendant la fenêtre, et n'écrit pas la distance des contacts acceptés
  pendant celle-ci ; rien ne les rattrape au redéploiement.
