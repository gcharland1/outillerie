# Design

## Context

Voir [proposal.md](proposal.md) et [questions.md](questions.md).

## Goals / Non-Goals

**Goals:** qu'une montée de la pile n'en laisse tourner que les services de son `compose.yaml`.

**Non-Goals:** le service planifié.

## Decisions

`up()` ajoute `--remove-orphans` à ses options : la montée et le retour arrière passent par elle.
L'amorçage d'`installer.sh` et les commandes manuelles de `deploiement/README.md` reçoivent la même
option.

## Risks / Trade-offs

- La copie installée ne change qu'à la relance d'`installer.sh` : étape manuelle de l'utilisateur,
  précondition au merge des notifications.
- Un conteneur lancé à la main dans le projet Compose `outillerie-prod` serait retiré au déploiement suivant.
