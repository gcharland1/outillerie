# protection-csrf Specification

## Purpose
Empêcher un autre site, ou une page piégée, de soumettre un formulaire de L'Outillerie au nom
d'un voisin à son insu.

## Requirements

### Requirement: Jeton exigé sur toute requête POST
Le système MUST refuser, par une réponse 400 et sans effet, toute requête `POST` qui ne porte pas
un jeton anti-CSRF valide émis par le site pour la même session de navigateur. Cela vaut pour
tous les formulaires, y compris l'inscription, la connexion et la déconnexion. Seul le POST en un
clic de désabonnement, envoyé par une messagerie et prouvé par son lien signé, en est exempté.

#### Scenario: Connexion sans jeton
- **WHEN** un visiteur soumet des identifiants valides à `/login` sans jeton
- **THEN** le système répond 400
- **AND** aucune session n'est ouverte

#### Scenario: Déconnexion sans jeton
- **WHEN** un utilisateur connecté envoie `POST /logout` sans jeton
- **THEN** le système répond 400
- **AND** il reste connecté

#### Scenario: Enregistrement d'outil avec un jeton invalide
- **WHEN** un utilisateur connecté soumet le formulaire d'enregistrement d'un outil avec un jeton altéré
- **THEN** le système répond 400
- **AND** aucun outil n'est enregistré

#### Scenario: Bouton « Ne plus recevoir » sans jeton
- **WHEN** le formulaire « Ne plus recevoir » de la page de désabonnement est soumis sans jeton
- **THEN** le système répond 400 et l'avis reste activé

### Requirement: Formulaires du site acceptés
Chaque formulaire `POST` servi par le site SHALL inclure un jeton valide aussi longtemps que la
session de navigateur qui l'a reçu, de sorte qu'un voisin qui le soumet dans ce délai n'est pas
refusé pour cette raison. La session d'un visiteur, comme celle d'un utilisateur connecté, expire
après 30 minutes sans être renouvelée.

#### Scenario: Connexion depuis la page de connexion
- **WHEN** un visiteur ouvre `/login` et soumet le formulaire avec des identifiants valides et le jeton de la page
- **THEN** il est connecté et redirigé vers `/`

#### Scenario: Formulaire ouvert vingt minutes
- **WHEN** un visiteur soumet le formulaire de connexion 20 minutes après avoir ouvert `/login`
- **THEN** il est connecté et redirigé vers `/`

### Requirement: Message au refus
Une requête refusée pour un jeton absent ou invalide SHALL afficher, dans la mise en page du site,
« Le formulaire a expiré ou est invalide. Rechargez la page et réessayez. »

#### Scenario: Formulaire expiré
- **WHEN** une requête `POST` est refusée faute de jeton valide
- **THEN** la page affiche « Le formulaire a expiré ou est invalide. Rechargez la page et réessayez. »

#### Scenario: Page de connexion ouverte trop longtemps
- **WHEN** un visiteur soumet le formulaire de connexion 31 minutes après avoir ouvert `/login`
- **THEN** le système répond 400 et aucune session n'est ouverte
- **AND** la page affiche « Le formulaire a expiré ou est invalide. Rechargez la page et réessayez. »
