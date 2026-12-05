# profil Specification

## Purpose
Permettre à un utilisateur connecté de consulter ses informations, de modifier son adresse et son
téléphone, et de supprimer son compte en effaçant ses données personnelles sans casser l'historique
des prêts de ses anciens partenaires (ADR 0023).

## Requirements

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

### Requirement: Accès depuis le menu du compte
Le menu du compte d'un utilisateur connecté SHALL avoir « Mon profil » pour première entrée, un lien
texte vers `/profile` comme les autres entrées du menu, et non plus une entrée grisée. Pour un compte
non confirmé, « Mon profil » SHALL porter une pastille « 1 », annoncée « courriel à confirmer » aux
lecteurs d'écran. La navigation d'un visiteur MUST NOT l'offrir.

#### Scenario: Première entrée du menu
- **WHEN** un utilisateur connecté ouvre son menu du compte
- **THEN** sa première entrée est le lien « Mon profil », vers `/profile`, avant « Gérer mes outils »

#### Scenario: Compte non confirmé
- **WHEN** Alice, non confirmée, ouvre une page du site
- **THEN** « Mon profil » porte une pastille « 1 » dans son menu du compte

#### Scenario: Compte confirmé
- **WHEN** Alice, confirmée, ouvre une page du site
- **THEN** « Mon profil » ne porte aucune pastille

#### Scenario: Visiteur
- **WHEN** un visiteur ouvre une page du site
- **THEN** la navigation ne contient pas « Mon profil »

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

### Requirement: Section « Supprimer mon compte »
Au bas de « Mon profil », une section « Supprimer mon compte » SHALL afficher « La suppression de
votre compte est irréversible. » et le bouton rouge « Supprimer mon compte », qui mène à la page de
confirmation.

#### Scenario: Section sans prêt en cours
- **WHEN** Alice n'a aucun prêt en cours et ouvre « Mon profil »
- **THEN** la section « Supprimer mon compte » est la dernière de la page
- **AND** elle affiche « La suppression de votre compte est irréversible. » et le bouton rouge « Supprimer mon compte », qui mène à la page de confirmation

### Requirement: Suppression bloquée par un prêt en cours
Tant que l'utilisateur a, comme emprunteur ou comme prêteur, un prêt « Remise à confirmer »,
« Prêté » ou « Retour à confirmer », retards compris, la section SHALL désactiver le bouton (grisé),
afficher « Tous vos prêts en cours doivent être complétés avant de supprimer votre compte », lister
ces prêts (outil, autre personne, statut) et offrir un lien vers « Mes prêts ».

#### Scenario: Emprunt en cours
- **WHEN** Alice a la perceuse de Bob et ouvre « Mon profil »
- **THEN** le bouton « Supprimer mon compte » est désactivé et grisé
- **AND** la section affiche « Tous vos prêts en cours doivent être complétés avant de supprimer votre compte », liste la perceuse avec Bob Gagnon et « Prêté », et un lien vers « Mes prêts »

#### Scenario: Prêt en retard
- **WHEN** Bob a la scie d'Alice depuis une date de fin passée
- **THEN** la section de « Mon profil » d'Alice liste la scie avec « En retard » et le bouton est désactivé

#### Scenario: Remise ou retour déclarés
- **WHEN** Alice a déclaré avoir remis son rabot à Bob, et Carole a déclaré lui avoir rendu sa ponceuse
- **THEN** la section liste le rabot et la ponceuse et le bouton est désactivé

#### Scenario: Demandes et prêts acceptés ne bloquent pas
- **WHEN** Alice n'a qu'une demande d'emprunt en attente et un prêt accepté sans remise déclarée
- **THEN** le bouton « Supprimer mon compte » est actif

#### Scenario: Confirmation demandée malgré un prêt en cours
- **WHEN** Alice a la perceuse de Bob et demande la page de confirmation de la suppression
- **THEN** elle est redirigée vers « Mon profil », qui affiche « Tous vos prêts en cours doivent être complétés avant de supprimer votre compte »

### Requirement: Page de confirmation de la suppression
La page de confirmation SHALL afficher « La suppression de votre compte est irréversible. », annoncer
les demandes d'emprunt en attente et les prêts acceptés sans remise déclarée qui seront annulés, s'il
y en a, et demander le nom complet et le mot de passe actuel, avec « Annuler », gris, vers « Mon
profil », et « Confirmer la suppression », rouge. L'ouvrir ne supprime rien.

#### Scenario: Page sans annulation
- **WHEN** Alice n'a ni demande d'emprunt ni prêt accepté et clique « Supprimer mon compte »
- **THEN** la page demande son nom complet et son mot de passe, avec « Annuler » gris et « Confirmer la suppression » rouge
- **AND** elle n'annonce aucune annulation et le compte d'Alice existe toujours

#### Scenario: Annulations annoncées
- **WHEN** Alice a demandé la perceuse de Bob, sans réponse, et a accepté de prêter sa scie à Carole, sans remise déclarée
- **AND** Alice ouvre la confirmation de la suppression
- **THEN** la page annonce « 1 demande d'emprunt en attente et 1 prêt accepté seront annulés »

#### Scenario: Annuler
- **WHEN** Alice clique « Annuler » sur la page de confirmation
- **THEN** elle revient sur « Mon profil » et son compte n'est pas supprimé

### Requirement: Vérification avant la suppression
L'envoi de la confirmation SHALL supprimer le compte seulement si le nom saisi égale le prénom suivi
du nom, sans égard à la casse, aux accents ni aux espaces autour, un tiret valant une espace et
plusieurs espaces une seule, et si le mot de passe est celui du compte. Sinon, MUST rien supprimer et
réafficher la page avec « Le nom ou le mot de passe ne correspond pas », le nom saisi et un mot de
passe vide.

#### Scenario: Nom saisi sans accents ni majuscules
- **WHEN** Élise Côté-Roy saisit « elise cote roy » et son mot de passe, puis confirme
- **THEN** son compte est supprimé

#### Scenario: Mauvais nom
- **WHEN** Alice Tremblay saisit « Alice » et son mot de passe, puis confirme
- **THEN** son compte n'est pas supprimé
- **AND** la page affiche « Le nom ou le mot de passe ne correspond pas », le champ du nom contient « Alice » et celui du mot de passe est vide

#### Scenario: Mauvais mot de passe
- **WHEN** Alice saisit « Alice Tremblay » et un mot de passe erroné, puis confirme
- **THEN** son compte n'est pas supprimé et la page affiche « Le nom ou le mot de passe ne correspond pas »

#### Scenario: Champs vides
- **WHEN** Alice confirme sans rien saisir
- **THEN** son compte n'est pas supprimé et la page affiche « Le nom ou le mot de passe ne correspond pas »

#### Scenario: Prêt en cours au moment de l'envoi
- **WHEN** Alice a ouvert la confirmation, puis Bob a déclaré lui avoir remis sa perceuse
- **AND** Alice confirme avec son nom et son mot de passe
- **THEN** son compte n'est pas supprimé
- **AND** elle est redirigée vers « Mon profil », qui affiche « Tous vos prêts en cours doivent être complétés avant de supprimer votre compte »

#### Scenario: Envoi forgé malgré un prêt en cours
- **WHEN** Alice a la perceuse de Bob et envoie directement le formulaire de suppression avec son nom et son mot de passe
- **THEN** son compte n'est pas supprimé et la perceuse reste « Prêté »

#### Scenario: Envoi sans jeton CSRF
- **WHEN** le formulaire de suppression est envoyé sans jeton CSRF valide
- **THEN** le système répond 400 et le compte n'est pas supprimé

#### Scenario: Pas de suppression par un lien
- **WHEN** la suppression est demandée sans envoi de formulaire (`GET`)
- **THEN** le compte n'est pas supprimé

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

### Requirement: Fin de session après la suppression
Une suppression confirmée SHALL fermer la session, effacer le cookie persistant de « Rester
connecté » de l'appareil et mener l'utilisateur à `/logged-out?reason=account-deleted`, qui affiche
« Votre compte a été supprimé ».

#### Scenario: Déconnexion après la suppression
- **WHEN** Alice confirme la suppression de son compte
- **THEN** elle est redirigée vers `/logged-out?reason=account-deleted`, qui affiche « Votre compte a été supprimé »
- **AND** les requêtes suivantes la traitent comme une visiteuse

#### Scenario: Suppression d'un compte resté connecté
- **WHEN** Alice, connectée case « Rester connecté » cochée, confirme la suppression de son compte
- **THEN** la réponse efface le cookie persistant

### Requirement: Section « Déconnecter tous mes appareils »
« Mon profil » SHALL afficher, juste avant « Supprimer mon compte », une section « Déconnecter tous
mes appareils » avec le texte « Ferme votre session sur tous vos appareils, celui-ci compris. » et le
bouton rouge « Déconnecter tous mes appareils », qui mène à la page de confirmation. La section
s'affiche aussi pour un compte au courriel non confirmé.

#### Scenario: Section affichée
- **WHEN** Alice ouvre « Mon profil »
- **THEN** la section « Déconnecter tous mes appareils » précède « Supprimer mon compte »
- **AND** son bouton rouge « Déconnecter tous mes appareils » mène à la page de confirmation

### Requirement: Page de confirmation de la déconnexion de tous les appareils
`GET /profile/logout-all` SHALL afficher « Tous vos appareils, celui-ci compris, seront déconnectés.
Vous devrez vous reconnecter. », avec « Annuler », gris, vers « Mon profil », et « Déconnecter tous
mes appareils », rouge, qui envoie la confirmation en POST. L'ouvrir ne déconnecte rien. Un visiteur
non connecté est mené à la connexion.

#### Scenario: Page de confirmation
- **WHEN** Alice clique « Déconnecter tous mes appareils » sur « Mon profil »
- **THEN** la page de confirmation s'affiche avec « Annuler » gris et « Déconnecter tous mes appareils » rouge
- **AND** les autres appareils d'Alice restent connectés

#### Scenario: Annuler
- **WHEN** Alice clique « Annuler » sur la page de confirmation
- **THEN** elle revient sur « Mon profil », toujours connectée

#### Scenario: Visiteur
- **WHEN** un visiteur ouvre `/profile/logout-all`
- **THEN** il est redirigé vers `/login`

### Requirement: Effet de la déconnexion de tous les appareils
`POST /profile/logout-all`, avec un jeton CSRF valide, SHALL changer la version de session du compte
connecté : toutes ses sessions et tous ses cookies persistants, sur tous les appareils, MUST être
traités comme ceux d'un visiteur dès leur requête suivante (ADR 0028). L'appareil courant MUST être
déconnecté, son cookie persistant effacé, et mené à `/logged-out?reason=all-devices`. Le mot de passe
n'est pas redemandé. Un compte supprimé entre-temps n'est pas modifié : la requête mène à `/login`.

#### Scenario: Autre appareil déconnecté
- **WHEN** Alice est connectée sur son ordinateur et sur son téléphone
- **AND** elle confirme « Déconnecter tous mes appareils » depuis son ordinateur
- **THEN** la requête suivante de son téléphone vers une page réservée la redirige vers `/login`

#### Scenario: Cookie persistant révoqué
- **WHEN** Alice s'est connectée case « Rester connecté » cochée sur son téléphone
- **AND** elle confirme « Déconnecter tous mes appareils » depuis son ordinateur
- **THEN** le cookie persistant de son téléphone ne la reconnecte plus

#### Scenario: Appareil courant
- **WHEN** Alice confirme « Déconnecter tous mes appareils »
- **THEN** elle est redirigée vers `/logged-out?reason=all-devices`, qui affiche « Tous vos appareils ont été déconnectés »
- **AND** la réponse efface le cookie persistant de l'appareil
- **AND** elle peut se reconnecter avec son mot de passe

#### Scenario: Envoi sans jeton CSRF
- **WHEN** Alice envoie `POST /profile/logout-all` sans jeton CSRF
- **THEN** le système répond 400 et aucune session n'est révoquée

#### Scenario: Envoi sans session
- **WHEN** un visiteur envoie `POST /profile/logout-all`
- **THEN** il est redirigé vers `/login` et aucun compte n'est modifié

### Requirement: Avis de la déconnexion de tous les appareils
Après la révocation, le système SHALL envoyer à l'adresse du compte, si elle est confirmée, un
courriel en texte brut, objet « Vos appareils ont été déconnectés », qui salue l'utilisateur par son
prénom et dit que tous les appareils connectés à son compte ont été déconnectés. Il MUST NOT contenir
de lien, d'adresse ni de téléphone. Un échec d'envoi MUST NOT empêcher la révocation ni la
déconnexion. Un compte au courriel non confirmé ne reçoit rien. L'envoi compte dans le quota quotidien des courriels
sans jamais être retenu par lui.

#### Scenario: Avis envoyé
- **WHEN** Alice, au courriel confirmé, confirme « Déconnecter tous mes appareils »
- **THEN** un courriel « Vos appareils ont été déconnectés » part à son adresse, avec son prénom et sans lien

#### Scenario: Échec d'envoi
- **WHEN** l'envoi du courriel échoue
- **THEN** les sessions d'Alice sont quand même révoquées et elle arrive sur `/logged-out?reason=all-devices`

#### Scenario: Courriel non confirmé
- **WHEN** Denis, au courriel non confirmé, confirme « Déconnecter tous mes appareils »
- **THEN** ses sessions sont révoquées et aucun courriel ne part

### Requirement: Section « Changer mon mot de passe »
« Mon profil » SHALL afficher, juste avant « Déconnecter tous mes appareils », une section « Changer
mon mot de passe » avec le mot de passe actuel, le nouveau et sa confirmation, la règle en aide et un
bouton bleu « Changer mon mot de passe ». Elle s'affiche aussi pour un compte non confirmé.

#### Scenario: Section affichée
- **WHEN** Alice ouvre « Mon profil »
- **THEN** la section « Changer mon mot de passe » précède « Déconnecter tous mes appareils »

### Requirement: Changement du mot de passe
L'envoi SHALL remplacer le mot de passe si l'actuel est juste et que le nouveau respecte la règle,
correspond à sa confirmation et diffère de l'actuel ; sinon rien ne change, toutes les erreurs sont
affichées et les champs vidés. Le changement révoque les autres appareils, garde l'appareil courant
connecté avec son choix « Rester connecté », et affiche « Votre mot de passe a été changé ». Un compte
supprimé entre-temps n'est pas modifié et est déconnecté.

#### Scenario: Changement réussi
- **WHEN** Alice envoie son mot de passe actuel, `Outil-2026` et sa confirmation
- **THEN** « Mon profil » affiche « Votre mot de passe a été changé » et elle est toujours connectée
- **AND** elle se connectera désormais avec `Outil-2026`

#### Scenario: Autres appareils coupés
- **WHEN** Alice change son mot de passe sur son ordinateur et était connectée sur son téléphone
- **THEN** son téléphone est traité comme un visiteur à sa requête suivante

#### Scenario: Rester connecté gardé
- **WHEN** Alice, connectée avec « Rester connecté », change son mot de passe
- **THEN** son cookie persistant est réécrit et la reconnaît après la fin de sa session

#### Scenario: Mot de passe actuel faux
- **WHEN** Alice envoie un mot de passe actuel faux
- **THEN** la page affiche « Le mot de passe actuel est invalide » et rien ne change

#### Scenario: Identique à l'actuel
- **WHEN** Alice choisit comme nouveau son mot de passe actuel
- **THEN** la page affiche « Le nouveau mot de passe doit être différent de l'actuel. »

#### Scenario: Ancien mot de passe non conforme
- **WHEN** Alice, inscrite avec `secret123`, le donne comme mot de passe actuel avec un nouveau conforme
- **THEN** le changement réussit

### Requirement: Avis du changement du mot de passe
Après une réinitialisation ou un changement depuis le profil, le système SHALL envoyer à l'adresse du
compte, si elle est confirmée, un courriel en texte brut, objet « Votre mot de passe a changé », qui
salue l'utilisateur par son prénom, sans lien, adresse ni téléphone. Un échec d'envoi MUST NOT empêcher
le changement. L'envoi compte dans le quota quotidien sans jamais être retenu par lui.

#### Scenario: Avis après un changement
- **WHEN** Alice, au courriel confirmé, change son mot de passe
- **THEN** un courriel « Votre mot de passe a changé » part vers son adresse, sans lien

#### Scenario: Avis après une réinitialisation
- **WHEN** Denis, non confirmé, réinitialise son mot de passe par le lien
- **THEN** son courriel est confirmé et l'avis part

#### Scenario: Compte non confirmé
- **WHEN** Denis, non confirmé, change son mot de passe depuis le profil
- **THEN** aucun courriel ne part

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
