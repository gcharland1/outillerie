---
status: accepted
date: 2026-11-29
decision-makers: Gabriel Charland
---

# Désabonnement par lien signé et POST en un clic exempté du CSRF

## Contexte et problème

Chaque avis doit permettre de se désabonner sans connexion, et les grandes messageries attendent un
désabonnement en un clic (`List-Unsubscribe-Post`, RFC 8058). L'ADR 0012 exige un jeton anti-CSRF sur
tout POST. Complète les ADR 0012 et 0027. Changement OpenSpec : `openspec/changes/archive/2026-11-29-notifications-par-courriel/` (`questions.md`, n° 9, 29).

## Options considérées

* Lien signé sans expiration vers une page sans effet, bouton protégé par CSRF, et POST en un clic
  exempté du CSRF
* Simple lien vers « Préférences », connexion requise

## Décision

Option retenue : « lien signé et POST en un clic exempté », parce qu'il marche sans connexion et
répond à l'attente des messageries.

* Jeton itsdangerous non horodaté, sel propre, charge {id, courriel, type} : un compte supprimé
  (courriel effacé, ADR 0023) ou un type inconnu invalident le lien.
* La page GET ne modifie rien (les antivirus de messagerie suivent les liens) et pose
  `Referrer-Policy: same-origin` ; son bouton poste vers une autre route, protégée par CSRF.
* Seul le POST en un clic vers l'adresse de l'en-tête est exempté du CSRF ; le jeton signé et le corps
  `List-Unsubscribe=One-Click` en sont la preuve. C'est la première exemption de l'ADR 0012.
* Le lien agit sur le compte du jeton, jamais sur celui de la session ; il coupe seulement le type de
  l'avis reçu. Le jeton est masqué dans les journaux.

### Conséquences

* Bon, parce qu'un destinataire se désabonne en un geste, même déconnecté.
* Mauvais, parce qu'un lien transféré permet à un tiers de couper cet avis, sans autre effet.
* Mauvais, parce qu'un changement de `FLASK_SECRET_KEY` invalide tous les liens déjà envoyés.
* Mauvais, parce que la charge du jeton est signée, pas chiffrée : le courriel s'y lit, comme dans le
  lien de confirmation (ADR 0027), et le lien peut passer par les journaux d'intermédiaires.
