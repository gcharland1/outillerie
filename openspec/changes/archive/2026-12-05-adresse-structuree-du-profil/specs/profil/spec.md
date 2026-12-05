## MODIFIED Requirements

### Requirement: Profil réservé à un utilisateur connecté
La page « Mon profil » (`/profile`), la page de l'adresse (`/profile/adresse`), la page de
confirmation du retrait de l'adresse, la page de confirmation de la suppression, le changement du
mot de passe et leurs envois MUST
exiger une session ouverte : un visiteur est redirigé vers `/login`. Un utilisateur SHALL n'y voir et
n'y modifier que son propre compte : aucune de ces adresses ne désigne un autre compte.

#### Scenario: Visiteur non connecté
- **WHEN** un visiteur demande `/profile`
- **THEN** il est redirigé vers `/login`
- **AND** la page de connexion affiche « Veuillez vous connecter pour accéder à cette page »

#### Scenario: Envoi sans session
- **WHEN** un visiteur envoie le formulaire de suppression du compte, avec un jeton CSRF valide de sa session de visiteur
- **THEN** il est redirigé vers `/login` et aucun compte n'est modifié

#### Scenario: Page de l'adresse sans session
- **WHEN** un visiteur demande `/profile/adresse` ou envoie son formulaire
- **THEN** il est redirigé vers `/login` et aucun compte n'est modifié

### Requirement: Informations du profil
La page « Mon profil » SHALL afficher le prénom, le nom et le courriel de l'utilisateur en texte, sans
champ pour les modifier, la section « Mon adresse », et un formulaire avec son téléphone actuel, vide
s'il n'en a pas, et le bouton « Enregistrer ». Pour un compte non confirmé, elle SHALL commencer par un
bandeau « Votre courriel n'est pas confirmé. Confirmez-le avec le lien reçu à <courriel> pour emprunter
et accepter des demandes. » suivi du bouton « Renvoyer le courriel ».

#### Scenario: Page du profil
- **WHEN** Alice Tremblay, inscrite avec `alice@example.com`, sans téléphone, ouvre « Mon profil »
- **THEN** la page affiche « Alice Tremblay » et `alice@example.com`, sans champ pour les modifier
- **AND** le formulaire n'a que le champ du téléphone, vide

#### Scenario: Bandeau d'un compte non confirmé
- **WHEN** Alice, non confirmée, ouvre « Mon profil »
- **THEN** la page commence par « Votre courriel n'est pas confirmé. Confirmez-le avec le lien reçu à alice@example.com pour emprunter et accepter des demandes. » et le bouton « Renvoyer le courriel »

#### Scenario: Compte confirmé
- **WHEN** Alice, confirmée, ouvre « Mon profil »
- **THEN** la page n'affiche ni le bandeau ni « Renvoyer le courriel »

#### Scenario: Nom et courriel non modifiables
- **WHEN** Alice envoie le formulaire du profil avec en plus un prénom, un nom, un courriel et une adresse différents
- **THEN** son prénom, son nom, son courriel et son adresse ne changent pas

### Requirement: Effet de la suppression
Une suppression confirmée SHALL effacer le courriel, l'adresse texte, l'adresse structurée, ses
coordonnées et le téléphone, rendre le mot de passe
inutilisable, supprimer les demandes et relations de contact du compte dans les deux sens, avec leurs
distances, retirer ses
outils en effaçant photo, description et notes privées, effacer le message des prêts qu'il a demandés,
annuler ses demandes d'emprunt en attente et prêts acceptés sans remise déclarée, des deux côtés, et
effacer ses préférences de notification et les avis en attente qui lui sont destinés.

#### Scenario: Données personnelles effacées
- **WHEN** Alice, avec une adresse structurée et un téléphone, supprime son compte
- **THEN** son compte n'a plus ni courriel, ni adresse, ni coordonnées, ni téléphone
- **AND** son prénom et son nom sont gardés

#### Scenario: Adresse texte effacée
- **WHEN** Alice, avec l'adresse texte « 12 rue des Érables », supprime son compte
- **THEN** son compte n'a plus d'adresse texte

#### Scenario: Contacts défaits
- **WHEN** Alice est en contact avec Bob, a reçu une demande de Carole et en a envoyé une à Denis
- **AND** Alice supprime son compte
- **THEN** Bob ne la voit plus dans « Mes contacts », la demande de Carole et celle à Denis n'existent plus

#### Scenario: Distances effacées
- **WHEN** Alice et Bob, contacts, ont chacun une adresse structurée
- **AND** Alice supprime son compte
- **THEN** aucune distance n'est enregistrée pour Alice

#### Scenario: Outils retirés et vidés
- **WHEN** Alice a une perceuse avec photo, description et notes privées, et supprime son compte
- **THEN** la perceuse n'est plus en circulation, n'a plus ni photo, ni description, ni notes privées
- **AND** elle garde son nom et son état

#### Scenario: Demandes et prêts à venir annulés
- **WHEN** Alice a demandé la perceuse de Bob, sans réponse, et Carole a une acceptation à venir pour la scie d'Alice
- **AND** Alice supprime son compte
- **THEN** les deux sont « Annulée »

#### Scenario: Messages d'Alice effacés, ceux des autres gardés
- **WHEN** Alice a emprunté la perceuse de Bob avec le message « Pour la terrasse », et Bob a emprunté la scie d'Alice avec le message « Merci »
- **AND** les deux prêts sont « Complété » et Alice supprime son compte
- **THEN** les deux prêts sont gardés, le premier sans message et le second avec « Merci »

#### Scenario: Deux suppressions
- **WHEN** Alice puis Bob suppriment leur compte
- **THEN** les deux comptes sont supprimés sans erreur

#### Scenario: Préférences et avis en attente effacés
- **WHEN** Alice a activé des avis et un avis en attente lui est destiné
- **AND** Alice supprime son compte
- **THEN** elle n'a plus de préférences et l'avis en attente n'existe plus

## REMOVED Requirements

### Requirement: Modification de l'adresse et du téléphone
**Reason**: l'adresse quitte le formulaire du profil pour sa propre page, structurée et vérifiée.
**Migration**: le téléphone suit « Modification du téléphone » ; l'adresse suit « Page de l'adresse »,
« Enregistrement de l'adresse » et « Retrait de l'adresse ».

### Requirement: Validation de l'adresse et du téléphone
**Reason**: l'adresse texte n'est plus saisie.
**Migration**: le téléphone suit « Validation du téléphone » ; les champs de l'adresse suivent
« Validation des champs de l'adresse ».

## ADDED Requirements

### Requirement: Modification du téléphone
L'envoi du formulaire du profil SHALL enregistrer le téléphone sans les espaces autour ; un champ vide,
ou fait d'espaces, le retire. Le téléphone est gardé tel que saisi, sans normalisation. Après
l'enregistrement, l'utilisateur revient sur « Mon profil » avec le message de succès « Votre profil a
été enregistré ».

#### Scenario: Ajout du téléphone
- **WHEN** Alice, sans téléphone, envoie « ␠(418) 555-0123␠ » comme téléphone
- **THEN** son téléphone est « (418) 555-0123 »
- **AND** elle revient sur « Mon profil », qui affiche « Votre profil a été enregistré » comme un message de succès

#### Scenario: Retrait du téléphone
- **WHEN** Alice vide le champ du téléphone, ou n'y laisse que des espaces, et envoie le formulaire
- **THEN** elle n'a plus de téléphone

#### Scenario: Adresse texte gardée
- **WHEN** Alice, avec l'adresse texte « 12 rue des Érables », enregistre un téléphone
- **THEN** son adresse texte est toujours « 12 rue des Érables »

### Requirement: Validation du téléphone
Un téléphone de plus de 20 caractères, comptés sans les espaces autour, ou qui contient autre chose
que des chiffres de 0 à 9, des espaces et `+ - ( ) .`, MUST être refusé : rien n'est enregistré et le
formulaire est réaffiché avec la valeur saisie et le message de l'erreur.

#### Scenario: Longueur limite acceptée
- **WHEN** Alice envoie un téléphone de 20 caractères permis
- **THEN** il est enregistré

#### Scenario: Téléphone trop long
- **WHEN** Alice envoie un téléphone de 21 chiffres
- **THEN** son téléphone ne change pas et la page affiche « Le téléphone ne doit pas dépasser 20 caractères »

#### Scenario: Caractère refusé dans le téléphone
- **WHEN** Alice envoie « 418-555-0123 poste 4 » comme téléphone
- **THEN** son téléphone ne change pas
- **AND** la page affiche « Le téléphone ne peut contenir que des chiffres, des espaces et les caractères + - ( ) . »

### Requirement: Section « Mon adresse »
La section « Mon adresse » de « Mon profil » SHALL afficher l'adresse structurée sur deux lignes au
format de Postes Canada, `<unité>-<numéro civique> <rue>` (sans `<unité>-` s'il n'y a pas d'unité) puis
`<municipalité> <code de province>␠␠<code postal>` ; sinon l'adresse texte, suivie de « Votre adresse
n'est pas vérifiée. Modifiez-la pour profiter des fonctions de proximité. » ; sinon « Aucune adresse ».
Tout texte de l'adresse est affiché tel quel, sans être interprété comme du HTML.

#### Scenario: Adresse structurée
- **WHEN** Alice a l'adresse unité 3, 12 rue des Érables, Québec, QC, G1A 1A1, et ouvre « Mon profil »
- **THEN** la section affiche « 3-12 rue des Érables » puis « Québec QC  G1A 1A1 »

#### Scenario: Adresse sans unité
- **WHEN** Alice a l'adresse 8 avenue du Parc, Lévis, QC, G6V 2B3
- **THEN** la section affiche « 8 avenue du Parc » puis « Lévis QC  G6V 2B3 »

#### Scenario: Adresse texte héritée
- **WHEN** Alice a seulement l'adresse texte « 12 rue des Érables »
- **THEN** la section affiche « 12 rue des Érables » et « Votre adresse n'est pas vérifiée. Modifiez-la pour profiter des fonctions de proximité. »

#### Scenario: Aucune adresse
- **WHEN** Alice n'a aucune adresse
- **THEN** la section affiche « Aucune adresse »

#### Scenario: Texte affiché tel quel
- **WHEN** Alice a l'adresse texte `<script>alert(1)</script>`
- **THEN** « Mon profil » affiche ce texte tel quel, sans l'exécuter ni l'interpréter comme du HTML

### Requirement: Boutons de la section « Mon adresse »
La section « Mon adresse » SHALL offrir le bouton bleu « Modifier mon adresse », vers
`/profile/adresse`, et, s'il existe une adresse structurée ou texte, le bouton rouge « Retirer mon
adresse », vers la page de confirmation du retrait.

#### Scenario: Avec une adresse
- **WHEN** Alice a une adresse structurée, ou seulement une adresse texte, et ouvre « Mon profil »
- **THEN** la section offre « Modifier mon adresse » et « Retirer mon adresse »

#### Scenario: Sans adresse
- **WHEN** Alice n'a aucune adresse
- **THEN** la section offre « Modifier mon adresse », sans « Retirer mon adresse »

### Requirement: Page de l'adresse
La page `/profile/adresse` SHALL afficher, dans un formulaire envoyé en POST, les champs « Numéro
civique », « Unité » (facultatif), « Rue », « Municipalité », « Province » (les 13 provinces et
territoires par leur nom français, « Québec » par défaut) et « Code postal », remplis avec l'adresse
structurée actuelle s'il y en a une, le bouton bleu « Enregistrer » et le bouton gris « Annuler » vers
« Mon profil ».

#### Scenario: Première adresse
- **WHEN** Alice, sans adresse structurée, ouvre la page de l'adresse
- **THEN** les champs sont vides, sauf « Province », sur « Québec »

#### Scenario: Adresse existante
- **WHEN** Alice, avec l'adresse 12 rue des Érables, Québec, QC, G1A 1A1, ouvre la page de l'adresse
- **THEN** les champs contiennent cette adresse

### Requirement: Attribution OpenStreetMap
La page de l'adresse SHALL afficher sous le formulaire « © contributeurs OpenStreetMap », lien vers
`https://www.openstreetmap.org/copyright`.

#### Scenario: Attribution
- **WHEN** Alice ouvre la page de l'adresse
- **THEN** la page affiche « © contributeurs OpenStreetMap », lien vers `https://www.openstreetmap.org/copyright`

### Requirement: Validation des champs de l'adresse
L'envoi de la page de l'adresse MUST être refusé, sans interroger OpenStreetMap, quand, comptés sans les
espaces autour, le numéro civique, la rue ou la municipalité est vide, ou qu'un champ dépasse sa
longueur (numéro civique 10, unité 10, rue 120, municipalité 100). Le formulaire est alors réaffiché
avec les valeurs saisies et le message de chaque erreur, et rien n'est enregistré.

#### Scenario: Champ obligatoire vide
- **WHEN** Alice envoie l'adresse sans numéro civique
- **THEN** la page affiche « Le numéro civique est obligatoire. » et ses champs contiennent les valeurs saisies
- **AND** OpenStreetMap n'est pas interrogé et son adresse ne change pas

#### Scenario: Formulaire vide
- **WHEN** Alice envoie le formulaire sans rien remplir
- **THEN** la page affiche « Le numéro civique est obligatoire. », « La rue est obligatoire. », « La municipalité est obligatoire. » et « Le code postal doit avoir la forme A1A 1A1. »
- **AND** son adresse n'est pas retirée

#### Scenario: Champ trop long
- **WHEN** Alice envoie une rue de 121 caractères
- **THEN** la page affiche « La rue ne doit pas dépasser 120 caractères. »

### Requirement: Code postal et province
L'envoi de la page de l'adresse MUST être refusé, sans interroger OpenStreetMap, quand la province n'est
pas de la liste ou que le code postal n'a pas la forme lettre-chiffre-lettre chiffre-lettre-chiffre,
avec ou sans espace, majuscules ou minuscules. Un code postal accepté est enregistré en majuscules, avec
une espace au milieu.

#### Scenario: Code postal mal formé
- **WHEN** Alice envoie le code postal « 12345 »
- **THEN** la page affiche « Le code postal doit avoir la forme A1A 1A1. »

#### Scenario: Code postal normalisé
- **WHEN** Alice envoie le code postal « g1a1a1 » avec une adresse trouvée
- **THEN** son code postal est « G1A 1A1 »

#### Scenario: Province hors liste
- **WHEN** Alice envoie la province « XX »
- **THEN** la page affiche « Choisissez une province ou un territoire de la liste. »

### Requirement: Vérification de l'adresse par OpenStreetMap
Une adresse aux champs valides SHALL être cherchée auprès d'OpenStreetMap, au Canada, par son numéro
civique, sa rue, sa municipalité et sa province, sans l'unité ni le code postal. Elle est acceptée si un
résultat porte un numéro civique, avec les coordonnées de ce résultat. Sinon elle MUST être refusée avec
« Adresse introuvable. Vérifiez le numéro civique, la rue et la municipalité. », le formulaire réaffiché
avec les valeurs saisies et l'adresse précédente gardée.

#### Scenario: Adresse trouvée
- **WHEN** Alice envoie 12 rue des Érables, Québec, QC, G1A 1A1 et OpenStreetMap trouve ce numéro civique
- **THEN** son adresse structurée et ses coordonnées sont enregistrées

#### Scenario: Adresse introuvable
- **WHEN** OpenStreetMap ne trouve aucun résultat avec un numéro civique pour l'adresse d'Alice
- **THEN** la page affiche « Adresse introuvable. Vérifiez le numéro civique, la rue et la municipalité. » et ses champs contiennent les valeurs saisies
- **AND** son adresse précédente est gardée

#### Scenario: Rue seule
- **WHEN** OpenStreetMap ne trouve que la rue, sans le numéro civique
- **THEN** l'adresse est refusée comme introuvable

### Requirement: Vérification impossible
Si OpenStreetMap ne répond pas dans le délai, répond en erreur ou de façon illisible, l'adresse MUST être
refusée avec « La vérification de l'adresse est impossible pour le moment. Réessayez plus tard. », le
formulaire réaffiché avec les valeurs saisies et l'adresse précédente gardée.

#### Scenario: Service indisponible
- **WHEN** OpenStreetMap ne répond pas dans le délai, ou répond en erreur
- **THEN** la page affiche « La vérification de l'adresse est impossible pour le moment. Réessayez plus tard. »
- **AND** son adresse précédente est gardée

#### Scenario: Réponse illisible
- **WHEN** OpenStreetMap rend une réponse qui n'est pas du JSON attendu
- **THEN** la page affiche « La vérification de l'adresse est impossible pour le moment. Réessayez plus tard. »

### Requirement: Une vérification par seconde au plus
Le site MUST NOT interroger OpenStreetMap plus d'une fois par seconde.

#### Scenario: Deux vérifications rapprochées
- **WHEN** Alice et Bob envoient leur adresse au même moment
- **THEN** OpenStreetMap reçoit les deux demandes à au moins une seconde d'intervalle

### Requirement: Enregistrement de l'adresse
Une adresse acceptée SHALL remplacer l'adresse structurée et effacer l'adresse texte ; l'utilisateur
revient sur « Mon profil » avec le message de succès « Votre adresse a été enregistrée ». Si le compte a
été supprimé pendant la vérification, rien n'est enregistré, la session est fermée et l'utilisateur est
redirigé vers `/login`.

#### Scenario: Remplacement de l'adresse texte
- **WHEN** Alice, avec l'adresse texte « 12 rue des Érables », enregistre une adresse trouvée
- **THEN** elle n'a plus d'adresse texte et « Mon profil » affiche l'adresse structurée sans avertissement
- **AND** « Mon profil » affiche « Votre adresse a été enregistrée » comme un message de succès

#### Scenario: Compte supprimé pendant la vérification
- **WHEN** le compte d'Alice est supprimé pendant que son adresse est vérifiée
- **THEN** rien n'est enregistré et elle est redirigée vers `/login`

### Requirement: Adresse inchangée sans vérification
Une adresse dont le numéro civique, la rue, la municipalité et la province ne changent pas MUST être
enregistrée sans interroger OpenStreetMap, en gardant ses coordonnées.

#### Scenario: Seuls l'unité ou le code postal changent
- **WHEN** Alice change seulement l'unité de son adresse structurée
- **THEN** la nouvelle unité est enregistrée sans interroger OpenStreetMap

### Requirement: Confirmation du retrait de l'adresse
« Retirer mon adresse » SHALL mener à une page de confirmation qui affiche « Retirer votre adresse ?
Votre adresse et les distances avec vos contacts seront effacées. », le bouton rouge « Retirer mon
adresse » et le bouton gris « Annuler » vers « Mon profil ». Sans adresse, cette page ramène sur « Mon
profil ».

#### Scenario: Annulation
- **WHEN** Alice clique « Annuler » sur la page de confirmation
- **THEN** elle revient sur « Mon profil » et son adresse ne change pas

#### Scenario: Page sans adresse
- **WHEN** Alice, sans adresse, ouvre la page de confirmation
- **THEN** elle revient sur « Mon profil »

### Requirement: Retrait de l'adresse
La confirmation du retrait MUST effacer l'adresse structurée, ses coordonnées, l'adresse texte et les
distances avec ses contacts, puis ramener sur « Mon profil » avec le message de succès « Votre adresse a
été retirée ». Sans adresse, l'envoi ramène sur « Mon profil » sans rien changer.

#### Scenario: Retrait confirmé
- **WHEN** Alice, avec une adresse structurée et en contact avec Bob qui en a une, confirme le retrait
- **THEN** elle n'a plus d'adresse ni de coordonnées et aucune distance n'est enregistrée entre elle et Bob
- **AND** « Mon profil » affiche « Votre adresse a été retirée » et « Aucune adresse »

#### Scenario: Retrait de l'adresse texte
- **WHEN** Alice, avec seulement l'adresse texte « 12 rue des Érables », confirme le retrait
- **THEN** elle n'a plus d'adresse

#### Scenario: Second envoi
- **WHEN** Alice, sans adresse, envoie à nouveau le retrait
- **THEN** elle revient sur « Mon profil » sans changement

### Requirement: Confidentialité de l'adresse
Les coordonnées d'une adresse MUST être enregistrées arrondies à trois décimales et ne jamais être
affichées. Le journal du site MUST NOT contenir l'adresse saisie, même quand la vérification échoue.

#### Scenario: Coordonnées arrondies
- **WHEN** OpenStreetMap rend la position 46.81234, -71.20789 pour l'adresse d'Alice
- **THEN** ses coordonnées enregistrées sont 46.812, -71.208

#### Scenario: Échec sans adresse au journal
- **WHEN** la vérification de l'adresse d'Alice échoue par une erreur réseau
- **THEN** le journal nomme le type de l'erreur, sans contenir l'adresse saisie
