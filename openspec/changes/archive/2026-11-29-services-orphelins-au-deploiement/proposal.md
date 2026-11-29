# Proposal

## Why

Le changement des notifications (#65) ajoute un service Compose. Un retour arrière vers une version qui
ne le connaît pas doit l'arrêter, sinon il tourne sur le code raté. Le serveur exécute une copie
installée du script de déploiement : l'option doit y arriver avant le service. Décisions dans
[questions.md](questions.md). ADR suivi : 0017.

## What Changes

- `docker compose up` reçoit `--remove-orphans` à la montée, au retour arrière et à l'amorçage :
  un service absent du `compose.yaml` de la version lancée est arrêté et retiré.
- Après le merge, l'utilisateur relance `deploiement/installer.sh` sur le serveur.

Hors périmètre : le service planifié lui-même (changement `notifications-par-courriel`).

Refs #65.

## Capabilities

### New Capabilities

### Modified Capabilities
- `livraison-continue` : le retour arrière arrête les services inconnus de la version relancée.

## Impact

`deploiement/deployer.py`, `deploiement/installer.sh`, `deploiement/README.md`, `deploiement/tests/test_deployer.py`.
