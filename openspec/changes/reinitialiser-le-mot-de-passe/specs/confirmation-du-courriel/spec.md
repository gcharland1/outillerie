## ADDED Requirements

### Requirement: Confirmation par la réinitialisation du mot de passe
Une réinitialisation du mot de passe par le lien reçu SHALL confirmer le courriel du compte s'il ne
l'était pas : recevoir le lien prouve l'accès à l'adresse.

#### Scenario: Confirmé par la réinitialisation
- **WHEN** Denis, non confirmé, réinitialise son mot de passe
- **THEN** il peut emprunter et accepter des demandes, sans autre confirmation
