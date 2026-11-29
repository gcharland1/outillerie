## MODIFIED Requirements

### Requirement: Envoi du courriel de confirmation
Chaque envoi d'un courriel de confirmation MUST enregistrer son heure sur le compte. Un échec d'envoi
MUST être journalisé sans le lien et MUST NOT annuler l'opération qui l'a demandé. Chaque envoi compte dans le quota quotidien des
courriels, qui MUST NOT le retenir.

#### Scenario: Échec d'envoi
- **WHEN** le serveur SMTP refuse le courriel de confirmation d'Alice
- **THEN** l'échec est journalisé sans le lien et l'opération qui l'a demandé réussit quand même

#### Scenario: Quota atteint
- **WHEN** le quota de la file est atteint pour la journée et Eve s'inscrit
- **THEN** son courriel de confirmation part quand même et compte dans le quota du jour
