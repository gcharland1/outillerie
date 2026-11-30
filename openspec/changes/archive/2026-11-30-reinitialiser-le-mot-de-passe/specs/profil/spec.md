## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: Profil réservé à un utilisateur connecté
La page « Mon profil » (`/profile`), la page de confirmation de la suppression, le changement du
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
