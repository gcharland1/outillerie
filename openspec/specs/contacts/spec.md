# contacts Specification

## Purpose
Permettre à deux voisins de se lier comme contacts, par une demande que l'un envoie et que
l'autre accepte ou refuse, et à chacun de gérer sa liste de contacts.

## Requirements

### Requirement: Contacts réservés à un utilisateur connecté
Les pages et actions de contact MUST exiger une session ouverte : un visiteur est redirigé vers
`/login`. Un utilisateur SHALL n'agir que sur les demandes qu'il a reçues ; une demande adressée
à un autre compte répond 404 et n'est pas modifiée.

#### Scenario: Visiteur non connecté
- **WHEN** un visiteur demande la page « Mes contacts »
- **THEN** il est redirigé vers `/login`
- **AND** la page de connexion affiche « Veuillez vous connecter pour accéder à cette page »

#### Scenario: Demande adressée à un autre voisin
- **WHEN** Alice a envoyé une demande à Bob
- **AND** Carole soumet l'acceptation de cette demande
- **THEN** le système répond 404
- **AND** la demande reste en attente et aucune relation n'est créée

#### Scenario: Le demandeur ne peut pas accepter sa propre demande
- **WHEN** Alice a envoyé une demande à Bob
- **AND** Alice soumet l'acceptation de cette demande
- **THEN** le système répond 404
- **AND** Alice et Bob ne sont pas en contact

### Requirement: Envoi d'une demande de contact
Un utilisateur connecté SHALL pouvoir envoyer une demande de contact à un autre compte. Une
demande existe tant que le destinataire n'y a pas répondu. Entre deux voisins, il MUST exister au
plus une demande, dans un sens ou dans l'autre. Une demande à un compte supprimé (ADR 0023) MUST
être refusée par une réponse 404, sans rien enregistrer.

#### Scenario: Demande envoyée
- **WHEN** Alice envoie une demande à Bob
- **THEN** une demande d'Alice à Bob est enregistrée

#### Scenario: Second envoi
- **WHEN** Alice a une demande envoyée à Bob
- **AND** Alice soumet de nouveau une demande à Bob
- **THEN** il n'existe toujours qu'une demande d'Alice à Bob

#### Scenario: Demande à un contact
- **WHEN** Alice et Bob sont en contact
- **AND** Alice soumet une demande à Bob
- **THEN** aucune demande n'est enregistrée

#### Scenario: Demande à soi-même
- **WHEN** Alice soumet une demande à son propre compte
- **THEN** le système répond 404
- **AND** aucune demande n'est enregistrée

#### Scenario: Demande croisée
- **WHEN** Bob a une demande envoyée à Alice
- **AND** Alice soumet une demande à Bob
- **THEN** aucune nouvelle demande n'est enregistrée
- **AND** Alice est redirigée vers « Mes contacts », où la demande de Bob attend sa réponse

#### Scenario: Demande à un compte supprimé
- **WHEN** Bob a supprimé son compte
- **AND** Alice soumet une demande à Bob, par exemple depuis une page de résultats ouverte avant la suppression
- **THEN** le système répond 404
- **AND** aucune demande n'est enregistrée

### Requirement: Demandes reçues
La page « Mes contacts » SHALL lister les demandes reçues de l'utilisateur, de la plus
ancienne à la plus récente, avec pour chacune le prénom et le nom du demandeur, et les actions « Accepter » et « Refuser ». Une demande envoyée par l'utilisateur n'y
figure pas.

#### Scenario: Demande reçue affichée
- **WHEN** Alice a envoyé une demande à Bob
- **AND** Bob ouvre « Mes contacts »
- **THEN** il voit la demande d'Alice, avec « Accepter » et « Refuser »

#### Scenario: Demande envoyée absente
- **WHEN** Alice a envoyé une demande à Bob
- **AND** Alice ouvre « Mes contacts »
- **THEN** la demande à Bob n'y figure pas

### Requirement: Acceptation d'une demande
Accepter une demande reçue SHALL supprimer la demande et lier les deux voisins comme contacts,
l'un pour l'autre.

#### Scenario: Demande acceptée
- **WHEN** Alice a envoyé une demande à Bob
- **AND** Bob clique « Accepter » à côté de la demande d'Alice
- **THEN** la demande n'existe plus et ne figure plus parmi les demandes reçues de Bob
- **AND** Alice figure dans la liste de contacts de Bob
- **AND** Bob figure dans la liste de contacts d'Alice

### Requirement: Refus d'une demande
Refuser une demande reçue SHALL supprimer la demande sans lier les deux voisins. Le demandeur
n'en est pas informé et peut envoyer une nouvelle demande.

#### Scenario: Demande refusée
- **WHEN** Alice a envoyé une demande à Bob
- **AND** Bob clique « Refuser » à côté de la demande d'Alice
- **THEN** la demande n'existe plus et ne figure plus parmi les demandes reçues de Bob
- **AND** Alice et Bob ne sont pas en contact

#### Scenario: Nouvelle demande après un refus
- **WHEN** Bob a refusé la demande d'Alice
- **AND** Alice envoie une nouvelle demande à Bob
- **THEN** une demande d'Alice à Bob est enregistrée

### Requirement: Demande qui n'existe plus
« Accepter » et « Refuser » SHALL ramener à la page d'où ils ont été envoyés, « Mes contacts » ou
l'accueil ; une origine inconnue ramène à « Mes contacts ». Accepter affiche « Vous êtes maintenant
en contact avec <prénom> <nom> » et refuser « Demande refusée », comme message de succès. Répondre
à une demande qui n'existe plus, parce qu'on y a déjà répondu (retour arrière, second envoi), MUST
laisser tout inchangé :
l'utilisateur revient sur cette page avec le message « Cette demande n'est plus en attente ».

#### Scenario: Refus après acceptation
- **WHEN** Bob a accepté la demande d'Alice
- **AND** Bob soumet le refus de la même demande depuis « Mes contacts »
- **THEN** il est redirigé vers « Mes contacts », qui affiche « Cette demande n'est plus en attente »
- **AND** Alice et Bob restent en contact

#### Scenario: Réponse depuis l'accueil
- **WHEN** Bob accepte la demande d'Alice depuis l'accueil
- **THEN** il revient sur l'accueil et Alice et Bob sont en contact

#### Scenario: Message de succès
- **WHEN** Bob accepte la demande d'Alice depuis « Mes contacts »
- **THEN** la page affiche « Vous êtes maintenant en contact avec Alice Tremblay » comme un message de succès

#### Scenario: Origine inconnue
- **WHEN** Bob refuse la demande d'Alice avec l'origine « https://exemple.com »
- **THEN** il est redirigé vers « Mes contacts »

### Requirement: Liste de mes contacts
La page « Mes contacts » SHALL lister les contacts de l'utilisateur, triés par prénom, puis nom,
sans égard à la casse ni aux accents, puis du plus ancien compte au plus récent, avec leur prénom,
leur nom et l'action « Retirer ».
Le nom d'un contact mène à sa page. Sans contact, elle affiche « Vous n'avez encore aucun
contact ».

#### Scenario: Contacts listés
- **WHEN** Bob est en contact avec Élise Roy, carole Roy et Alice Tremblay
- **THEN** sa page « Mes contacts » les liste dans l'ordre Alice Tremblay, carole Roy, Élise Roy

#### Scenario: Lien vers la page d'un contact
- **WHEN** Bob est en contact avec Alice et clique sur son nom dans « Mes contacts »
- **THEN** il arrive sur la page d'Alice

#### Scenario: Aucun contact
- **WHEN** Bob n'a aucun contact
- **THEN** sa page « Mes contacts » affiche « Vous n'avez encore aucun contact »

### Requirement: Retrait d'un contact
« Retirer » SHALL mener à une page de confirmation qui nomme le contact, avec « Retirer » et
« Annuler ». La confirmation défait la relation pour les deux voisins, sans les informer du retrait, et annule
les demandes d'emprunt en attente et les prêts acceptés non expirés, sans remise déclarée, de l'un
pour un outil de l'autre, qui donnent l'avis « Demande ou prêt annulé », sans cause ; la page de confirmation annonce leur nombre. Les prêts en cours restent intacts. Retirer
quelqu'un qui n'est pas ou plus un contact MUST laisser tout inchangé : redirection vers « Mes
contacts » avec « Cette personne ne fait pas partie de vos contacts ».

#### Scenario: Page de confirmation
- **WHEN** Bob clique « Retirer » à côté d'Alice
- **THEN** une page lui demande de confirmer le retrait d'Alice
- **AND** Alice et Bob sont toujours en contact

#### Scenario: Retrait confirmé
- **WHEN** Bob confirme le retrait d'Alice
- **THEN** Alice ne figure plus dans la liste de contacts de Bob
- **AND** Bob ne figure plus dans la liste de contacts d'Alice

#### Scenario: Demandes d'emprunt annulées
- **WHEN** Alice a demandé la perceuse de Bob et Bob a demandé la scie d'Alice, sans réponse
- **AND** Bob ouvre la confirmation du retrait d'Alice
- **THEN** la page annonce « 2 demandes d'emprunt en attente entre vous seront annulées »
- **AND** une fois le retrait confirmé, les deux demandes sont annulées

#### Scenario: Prêts acceptés annulés, prêt en cours gardé
- **WHEN** Bob a accepté de prêter son rabot à Alice, a déclaré lui avoir remis sa ponceuse, et Alice a sa perceuse
- **AND** Bob ouvre la confirmation du retrait d'Alice
- **THEN** la page annonce « 1 prêt accepté entre vous sera annulé »
- **AND** une fois le retrait confirmé, le prêt du rabot est « Annulée », celui de la ponceuse reste « Remise à confirmer » et celui de la perceuse « Prêté »

#### Scenario: Retrait déjà fait
- **WHEN** Bob a retiré Alice de ses contacts
- **AND** Bob soumet de nouveau la confirmation du retrait d'Alice
- **THEN** il est redirigé vers « Mes contacts », qui affiche « Cette personne ne fait pas partie de vos contacts »

#### Scenario: Avis d'annulation sans cause
- **WHEN** Alice a activé « Demande ou prêt annulé » et une demande en attente pour la perceuse de Bob
- **AND** Bob confirme le retrait d'Alice
- **THEN** un avis « annulé » part vers Alice, qui ne mentionne pas le retrait du contact

### Requirement: Accès depuis le menu du compte
Le menu du compte d'un utilisateur connecté SHALL contenir « Mes contacts », qui mène à la page
« Mes contacts ». La navigation d'un visiteur MUST NOT l'offrir.

#### Scenario: Utilisateur connecté
- **WHEN** un utilisateur connecté ouvre son menu du compte
- **THEN** il contient « Mes contacts »

#### Scenario: Visiteur
- **WHEN** un visiteur ouvre une page du site
- **THEN** la navigation ne contient pas « Mes contacts »

### Requirement: Pastille des demandes en attente
Quand un utilisateur connecté a des demandes reçues en attente, chaque page SHALL afficher une
pastille portant leur nombre à côté de « Mes contacts » dans le menu du compte, et une pastille
portant le total de ses demandes de contact en attente, du nombre de la pastille de « Mes prêts », de
celui de la pastille de « Mon profil » et de celui de la pastille de « Préférences » à côté de son nom. Sans rien en attente, aucune pastille
n'est affichée.

#### Scenario: Deux demandes en attente
- **WHEN** Alice et Carole ont chacune envoyé une demande à Bob
- **AND** Bob ouvre une page du site
- **THEN** une pastille « 2 » est affichée à côté de son nom et à côté de « Mes contacts »

#### Scenario: Demandes de contact et d'emprunt
- **WHEN** Carole a envoyé une demande de contact à Bob et Alice a demandé la perceuse de Bob
- **AND** Bob ouvre une page du site
- **THEN** une pastille « 2 » est affichée à côté de son nom
- **AND** une pastille « 1 » à côté de « Mes contacts » et une pastille « 1 » à côté de « Mes prêts »

#### Scenario: Demande de contact et retour à confirmer
- **WHEN** Carole a envoyé une demande de contact à Bob et Alice a déclaré avoir rendu la perceuse de Bob
- **AND** Bob ouvre une page du site
- **THEN** une pastille « 2 » est affichée à côté de son nom

#### Scenario: Courriel à confirmer
- **WHEN** Bob, non confirmé, a une demande de contact de Carole en attente
- **AND** Bob ouvre une page du site
- **THEN** une pastille « 2 » est affichée à côté de son nom

#### Scenario: Préférences jamais ouvertes
- **WHEN** Bob, confirmé, a une demande de contact de Carole en attente et n'a jamais ouvert « Préférences »
- **AND** Bob ouvre une page du site
- **THEN** une pastille « 2 » est affichée à côté de son nom

#### Scenario: Aucune demande en attente
- **WHEN** Bob, confirmé, qui a déjà ouvert « Préférences », a accepté ou refusé toutes ses demandes reçues et aucun prêt n'attend son action
- **THEN** aucune pastille n'est affichée

#### Scenario: Demande envoyée sans pastille
- **WHEN** Alice, confirmée, qui a déjà ouvert « Préférences », a envoyé une demande à Bob
- **AND** Alice ouvre une page du site
- **THEN** aucune pastille n'est affichée pour Alice

### Requirement: Page d'un contact
La page d'un contact SHALL afficher en titre son prénom et son nom (« Bob Gagnon »), puis ses
outils. Elle MUST NOT afficher son courriel, son adresse ni son
téléphone. Elle exige une session ouverte ; pour un compte qui n'est pas un contact de
l'utilisateur, l'utilisateur lui-même, un compte supprimé ou un compte inexistant, le système MUST
répondre 404.

#### Scenario: Page d'un contact
- **WHEN** Alice et Bob Gagnon sont en contact et Alice ouvre la page de Bob
- **THEN** la page a pour titre « Bob Gagnon »
- **AND** elle n'affiche ni son courriel, ni son adresse, ni son téléphone

#### Scenario: Non-contact
- **WHEN** Alice n'est pas en contact avec Carole et demande la page de Carole
- **THEN** le système répond 404

#### Scenario: Demande en attente
- **WHEN** Alice a envoyé à Carole une demande de contact qui attend une réponse
- **AND** Alice demande la page de Carole
- **THEN** le système répond 404

#### Scenario: Sa propre page
- **WHEN** Alice demande la page de contact de son propre compte
- **THEN** le système répond 404

#### Scenario: Ancien contact supprimé
- **WHEN** Alice et Bob étaient en contact et Bob a supprimé son compte
- **AND** Alice demande la page de Bob
- **THEN** le système répond 404

#### Scenario: Visiteur
- **WHEN** un visiteur demande la page d'un compte
- **THEN** il est redirigé vers `/login`

### Requirement: Distance entre deux contacts
Le site SHALL enregistrer, pour chaque paire de contacts qui ont tous deux une adresse structurée, une
seule distance à vol d'oiseau entre leurs coordonnées, en mètres entiers, sans interroger
OpenStreetMap : quand l'un des deux enregistre son adresse, et quand ils deviennent contacts. Aucune
page ni aucun courriel ne l'affiche.

#### Scenario: Contacts qui ont une adresse
- **WHEN** Alice et Bob sont contacts et Alice enregistre son adresse, Bob ayant déjà la sienne
- **THEN** une distance est enregistrée entre Alice et Bob

#### Scenario: Nouvelle adresse
- **WHEN** Alice, en contact avec Bob, change d'adresse
- **THEN** la distance entre Alice et Bob est celle de la nouvelle adresse

#### Scenario: Contact sans adresse
- **WHEN** Alice enregistre son adresse et son contact Carole n'en a pas
- **THEN** aucune distance n'est enregistrée entre Alice et Carole

#### Scenario: Nouveaux contacts
- **WHEN** Bob accepte la demande d'Alice, et tous deux ont une adresse structurée
- **THEN** une distance est enregistrée entre Alice et Bob, sans interroger OpenStreetMap

#### Scenario: Même bâtiment
- **WHEN** Alice et Bob, contacts, ont la même adresse
- **THEN** leur distance est 0

#### Scenario: Deux contacts changent d'adresse au même moment
- **WHEN** Alice et Bob, contacts, enregistrent une nouvelle adresse au même moment
- **THEN** les deux enregistrements réussissent et la distance enregistrée est celle de leurs deux nouvelles adresses

#### Scenario: Distance jamais affichée
- **WHEN** Alice ouvre la page de son contact Bob ou « Mes contacts »
- **THEN** ni la distance, ni l'adresse de Bob ne sont affichées

### Requirement: Fin d'une distance
La distance entre deux contacts MUST disparaître quand l'un des deux retire son adresse, quand le
contact est retiré, ou quand l'un des deux comptes est supprimé.

#### Scenario: Contact retiré
- **WHEN** Alice retire Bob de ses contacts
- **THEN** aucune distance n'est enregistrée entre Alice et Bob

#### Scenario: Adresse retirée
- **WHEN** Alice, en contact avec Bob, retire son adresse
- **THEN** aucune distance n'est enregistrée entre Alice et Bob
