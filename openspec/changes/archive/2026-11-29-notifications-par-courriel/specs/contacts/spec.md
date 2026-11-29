## MODIFIED Requirements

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
