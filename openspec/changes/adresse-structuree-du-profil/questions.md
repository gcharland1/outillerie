# Questions — adresse structurée du profil

Issue traitée : #74 « Adresse structurées dans le profil ». La PR fermera #74.
Entrées : le corps de l'issue, les réponses de l'utilisateur au premier tri (2026-12-05 16:46), le dernier
commentaire de tri (`understood`, 2026-12-05), puis quatre agents (code, specs et ADR, cas limites, antériorité).

| # | Question | Réponse | Source | Décidé par |
|---|----------|---------|--------|------------|
| 1 | Validation de l'adresse | Appel à OpenStreetMap à l'enregistrement ; invalide : formulaire en erreur avec message | Issue « un appel est fait à OpenStreetMap pour valider l'adresse » | issue |
| 2 | Affichage | Texte au standard francophone de Postes Canada | Issue « Utiliser le standard francophone de Poste Canada » | issue |
| 3 | Adresses texte existantes | Conservées et affichées jusqu'au remplacement, avec un avertissement ; supprimées quand une adresse structurée les remplace | Issue § Adresses existantes | issue |
| 4 | Distances | Enregistrées par paire de contacts : calculées à l'enregistrement ou la modification d'une adresse et à l'entrée en contact, supprimées au retrait de l'adresse | Issue § Optimisation ; réponse 2 → B | issue |
| 5 | Nature de la distance | À vol d'oiseau, calculée localement depuis les coordonnées ; accepter un contact n'appelle jamais Nominatim | Réponse 1 → A | utilisateur |
| 6 | Champs | Numéro civique, rue, unité (facultative), municipalité, code postal, province dans une liste (QC par défaut) ; pays fixé au Canada | Réponse 3 → A | utilisateur |
| 7 | Service | Nominatim public (1 requête/s, User-Agent identifiant, attribution) | Réponse 4 → A | utilisateur |
| 8 | Client HTTP | `urllib` de la bibliothèque standard, sans nouvelle dépendance | Réponse 5 → A | utilisateur |
| 9 | Adresse valide | Un résultat au Canada au niveau du bâtiment (numéro civique trouvé) ; code postal non comparé | Réponse 6 → A | utilisateur |
| 10 | Nominatim indisponible ou lent | Enregistrement refusé avec un message distinct, adresse précédente conservée | Réponse 7 → A | utilisateur |
| 11 | Retrait permanent | Efface adresse structurée, coordonnées, distances et adresse texte héritée | Réponse 8 → A | utilisateur |
| 12 | Précision | Coordonnées arrondies à ~100 m ; aucune distance ni coordonnée affichée | Réponse 9 → A | utilisateur |
| 13 | Envoi à un tiers | Attribution OpenStreetMap seule, sans mention de vérification | Réponse 10 → B | utilisateur |
| 14 | Filtre par rayon | Hors périmètre : le sélecteur reste « à venir » | Réponse 11 → A ; Issue « Dans le futur » | utilisateur |
| 15 | Colonne `address` | Conservée ; supprimée plus tard par une révision séparée (ADR 0007) | Réponse 12 → A | utilisateur |
| 16 | Configuration de Nominatim | URL de l'instance publique en constante ; User-Agent `L'Outillerie (<SITE_URL>)`, `SITE_URL` étant déjà obligatoire hors développement : aucune nouvelle variable d'environnement, donc aucune condition sur le `.env` du serveur ni changement de `compose.yaml`. Remplace la convention du tri « URL et User-Agent en variables d'environnement » | Archive `confirmation-du-courriel/design.md:12-15` ; `app/__init__.py:16-28` | convention (modifiée) |
| 17 | Verrous à l'enregistrement d'une adresse | Appel à Nominatim hors transaction ; puis `FOR UPDATE` sur le compte et ceux de tous ses contacts, en une requête triée par id ; coordonnées des contacts relues sous verrou. Le `FOR SHARE` de `lock_live_accounts` interbloquerait deux contacts qui enregistrent en même temps | `contacts.py:248-256` ; Inferred | convention (précisée) |
| 18 | Cascade des distances | Clé étrangère composite vers `contact_relation(user_a_id, user_b_id)` en `ON DELETE CASCADE` en base : la suppression de compte efface les relations par un `delete()` en masse, sans cascade ORM | `profile.py:261-265` ; `contacts.py:191` | dépôt |
| 19 | Paire sans coordonnées | Aucune ligne de distance ; distance `NOT NULL` en mètres entiers | Inferred de #4 et #11 | convention |
| 20 | Types et contraintes | Latitude et longitude `Numeric(5,3)`/`Numeric(6,3)` ; CHECK « champs requis et coordonnées présents ensemble ou absents ensemble » ; CHECK de la province sur les 13 codes ; longueurs : civique 10, unité 10, rue 120, municipalité 100, code postal 7 | ADR 0007 ; `ck_tool_tool_condition` | convention |
| 21 | Réponses de Nominatim | Délai dépassé, erreur réseau, HTTP non 200, JSON illisible : « indisponible » ; 200 sans résultat au numéro civique : « introuvable » | Inferred de #9 et #10 | convention |
| 22 | Adresse inchangée | Civique, rue, municipalité et province identiques : aucun appel, coordonnées gardées ; unité et code postal mis à jour seuls | Convention du tri | convention |
| 23 | Journal | `OSError` et `ValueError` attrapés au plus près de l'appel, journalisés par leur seul type : le message d'une erreur `urllib` contient l'URL, donc l'adresse | `mail.py:29-36` | convention |
| 24 | Limite de 1 requête/s | `threading.Lock` et `time.monotonic` du dernier appel, un seul processus (`main.py:6`) ; attente bornée, au-delà « indisponible » | `main.py:6` ; Dockerfile:37 | convention |
| 25 | Tests | Fixture autouse qui fait échouer tout appel réseau du module ; fixture qui fournit la réponse choisie ; `caplog` vérifie que l'adresse n'est pas journalisée | `test_email_confirmation.py:131` ; `conftest.py:145` | convention |
| 26 | Confirmation du retrait sans adresse, second POST | Redirection vers le profil, sans effet | Inferred | convention |
| 27 | Deux comptes à la même adresse | Permis, distance 0 m, aucune unicité | No basis ; aucun motif d'unicité | convention |
| 28 | Courriel non confirmé | Peut enregistrer une adresse, comme aujourd'hui | `profile.py:78-100` | dépôt |
| 29 | Spec des distances | Exigence ADDED « Distance entre deux contacts » dans `contacts` ; « Acceptation » et « Retrait » inchangées | Inferred | convention |
| 30 | ADR | Un seul : 0038, qui complète 0023 sans le remplacer et cite 0007, 0013, 0031 | ADR 0026 (précédent « complète ») | convention |
| 31 | Contact accepté pendant l'enregistrement d'une adresse | Contacts relus après les verrous, sinon la distance du nouveau contact serait effacée | Grille (concurrence) ; Inferred du verrou de #17 | convention (ajoutée) |

## Conventions annoncées par le tri

Colonnes nullables sur `user`, pays non stocké ; distances en paire rangée liée à la relation de contact en
cascade ; mètres entiers, recalcul dans la transaction ; appel hors transaction puis verrou des comptes ;
1 requête/s par verrou du processus ; recherche structurée sans code postal ni unité ; code postal
`A1A 1A1`, 13 provinces et territoires ; format d'affichage ; pages `/profile/adresse` et
`/profile/adresse/retirer` ; formulaire du profil réduit au téléphone ; attribution sous le formulaire ;
configuration par variables d'environnement (renversée par #16) ; erreurs réseau journalisées par leur type ; anonymisation
étendue (ADR 0023) ; aucune migration de données.


Décomptes : issue 4, utilisateur 11, dépôt 2, convention 16. Aucune question `utilisateur` ouverte.
