## MODIFIED Requirements

### Requirement: Effet de la suppression
Une suppression confirmée SHALL effacer le courriel, l'adresse et le téléphone, rendre le mot de passe
inutilisable, supprimer les demandes et relations de contact du compte dans les deux sens, retirer ses
outils en effaçant photo, description et notes privées, effacer le message des prêts qu'il a demandés,
annuler ses demandes d'emprunt en attente et prêts acceptés sans remise déclarée, des deux côtés, et
effacer ses préférences de notification et les avis en attente qui lui sont destinés.

#### Scenario: Données personnelles effacées
- **WHEN** Alice, avec une adresse et un téléphone, supprime son compte
- **THEN** son compte n'a plus ni courriel, ni adresse, ni téléphone
- **AND** son prénom et son nom sont gardés

#### Scenario: Contacts défaits
- **WHEN** Alice est en contact avec Bob, a reçu une demande de Carole et en a envoyé une à Denis
- **AND** Alice supprime son compte
- **THEN** Bob ne la voit plus dans « Mes contacts », la demande de Carole et celle à Denis n'existent plus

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
