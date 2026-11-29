## MODIFIED Requirements

### Requirement: Redémarrage automatique des services
Docker Compose SHALL redémarrer l'app, la base et le service d'envoi des courriels après un plantage ou un redémarrage de l'hôte, sauf s'ils ont été arrêtés volontairement.

#### Scenario: Redémarrage de l'hôte
- **WHEN** l'hôte redémarre alors que la pile était en marche
- **THEN** l'app, la base et le service d'envoi des courriels redémarrent sans intervention

## ADDED Requirements

### Requirement: Service d'envoi des courriels
La pile Compose SHALL contenir un service d'envoi des courriels qui tourne sur l'image de l'app du même
commit, avec la même configuration que l'app, sans publier de port ni lancer de migration. Un arrêt
demandé MUST le laisser finir le courriel en cours avant de s'arrêter.

#### Scenario: Même image que l'app
- **WHEN** la pile démarre avec l'image de l'app d'un commit
- **THEN** le service d'envoi tourne sur cette même image, sans port publié

#### Scenario: Arrêt pendant un passage
- **WHEN** le service reçoit l'ordre de s'arrêter pendant qu'il vide la file
- **THEN** il finit le courriel en cours, n'en commence pas d'autre et s'arrête
