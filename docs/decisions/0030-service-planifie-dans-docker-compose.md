---
status: accepted
date: 2026-11-29
decision-makers: Gabriel Charland
---

# Service planifié dans Docker Compose

## Contexte et problème

La file d'envoi (ADR 0029) doit être vidée chaque minute. L'image lance un seul processus Flask, et le
déploiement par sondage (ADR 0017) monte la pile avec un seul `compose.yaml`. Complète l'ADR 0017
sans le remplacer. Changement OpenSpec : `openspec/changes/archive/2026-11-29-notifications-par-courriel/` (`questions.md`, n° 24, 25, 37, 39).

## Options considérées

* Un service Compose de plus, sur la même image, qui lance la commande en boucle
* Un timer systemd sur l'hôte
* Un ordonnanceur dans le processus de l'app (APScheduler)

## Décision

Option retenue : « un service Compose sur la même image », parce qu'il se déploie et revient en arrière
avec le dépôt, sans installation manuelle sur l'hôte ni nouvelle dépendance.

* Service `notifications` : image `outillerie-app:${APP_TAG:-dev}` sans `build`, `pull_policy: never`,
  commande en forme liste (Python en PID 1, reçoit SIGTERM), même configuration que l'app sauf
  `SKIP_DB_UPGRADE`, aucune migration, aucun port, `restart: unless-stopped`,
  `stop_grace_period: 60s`.
* Le déploiement passe `--remove-orphans` à `docker compose up`, à la montée comme au retour arrière :
  sans lui, un retour vers une version qui ignore le service le laisserait tourner sur le code raté.
* Le script de déploiement s'exécute depuis une copie installée : `--remove-orphans` arrive dans une PR
  préalable, et `installer.sh` est relancé sur le serveur avant le merge du premier changement qui
  ajoute le service.
* La CI vérifie `compose.yaml` par `docker compose config`.

### Conséquences

* Bon, parce que le service suit l'image du commit déployé et revient en arrière avec elle.
* Mauvais, parce qu'un service sans healthcheck qui plante au démarrage n'échoue pas forcément le
  déploiement : il redémarre en boucle.
* Mauvais, parce que la mise en production demande une étape manuelle (relancer `installer.sh`).
