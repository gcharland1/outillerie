## MODIFIED Requirements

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
