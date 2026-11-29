## ADDED Requirements

### Requirement: Services retirés d'une version
Chaque montée de la pile, déploiement, retour arrière ou amorçage, MUST arrêter et retirer les services
que le `compose.yaml` de la version lancée ne déclare pas.

#### Scenario: Retour vers une version sans le service
- **WHEN** un commit qui ajoute un service ne devient pas sain et le serveur relance la version précédente, qui ne le déclare pas
- **THEN** ce service est arrêté et retiré

#### Scenario: Montée ordinaire
- **WHEN** un commit est déployé
- **THEN** la commande de montée demande le retrait des services non déclarés
