# Questions — services orphelins au déploiement

Changement préalable à #65 « Recevoir des notifications par courriel » (changement 1,
`notifications-par-courriel`, `questions.md` n° 39) : l'utilisateur a choisi de livrer d'abord
`--remove-orphans` dans le script de déploiement, puis de relancer `installer.sh` sur le serveur, avant
le merge du service planifié.

| # | Question | Réponse | Source | Décidé par |
|---|----------|---------|--------|------------|
| 1 | Ordre de mise en production | Cette PR d'abord ; l'utilisateur la merge, puis relance `deploiement/installer.sh` ; le changement des notifications ne se merge qu'ensuite | Réponse de l'utilisateur (session du 2026-11-29) | utilisateur |
| 2 | Où ajouter l'option | Dans `up()` de `deployer.py`, qui sert à la montée et au retour arrière, et à l'amorçage d'`installer.sh`, ainsi qu'aux deux commandes manuelles de `deploiement/README.md` (retour après un amorçage raté, restauration d'une sauvegarde) | `deploiement/deployer.py:183-187,293` ; `installer.sh:73` | dépôt |
| 3 | Effet aujourd'hui | Aucun : la pile ne compte que `app` et `db`, présents dans toutes les versions | `compose.yaml` | dépôt |
| 4 | ADR | Aucun nouveau : un détail du script de l'ADR 0017 ; la raison sera consignée par l'ADR 0030, livré avec le changement des notifications | ADR 0017 | convention |
