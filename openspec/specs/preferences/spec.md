# preferences Specification

## Purpose
Page « Préférences » de l'utilisateur connecté : choix des notifications par courriel, entrée du menu
du compte et sa pastille (ADR 0032).

## Requirements

### Requirement: Préférences réservées à un utilisateur connecté
La page « Préférences », `/preferences`, SHALL n'être servie qu'à un utilisateur connecté et ne
montrer que ses propres préférences. Un visiteur MUST être mené à la connexion, puis ramené à
`/preferences` une fois connecté.

#### Scenario: Visiteur
- **WHEN** un visiteur ouvre `/preferences`
- **THEN** il est redirigé vers la connexion
- **AND** une fois connecté, il arrive sur `/preferences`

### Requirement: Accès depuis le menu du compte
Le menu du compte d'un utilisateur connecté SHALL contenir « Préférences », un lien texte vers
`/preferences` comme les autres entrées, et non plus une entrée grisée.

#### Scenario: Entrée active
- **WHEN** Alice ouvre son menu du compte
- **THEN** « Préférences » est un lien vers `/preferences`

### Requirement: Pastille de Préférences
Tant qu'un compte n'a jamais ouvert « Préférences », chaque page SHALL afficher une pastille « 1 » à
côté de « Préférences » dans le menu du compte, annoncée « choix à faire » aux lecteurs d'écran, et
la compter dans la pastille du nom. La première ouverture de la page MUST l'effacer pour de bon. Elle
s'affiche aussi pour un compte non confirmé.

#### Scenario: Compte qui n'a jamais ouvert Préférences
- **WHEN** Alice, qui n'a jamais ouvert « Préférences » et n'a rien d'autre en attente, ouvre une page du site
- **THEN** une pastille « 1 » est affichée à côté de « Préférences » et à côté de son nom

#### Scenario: Pastille effacée
- **WHEN** Alice ouvre « Préférences », puis une autre page
- **THEN** aucune pastille n'est affichée à côté de « Préférences »

#### Scenario: Effacée même sans enregistrer
- **WHEN** Alice ouvre « Préférences » et la quitte sans rien changer
- **THEN** la pastille ne revient pas

### Requirement: Section « Notifications par courriel »
« Préférences » SHALL afficher une section « Notifications par courriel » avec une sous-section
« Prêts » : « Nouvelle demande de prêt », « Demande acceptée », « Demande refusée », « Remise
déclarée », « Retour déclaré », « Pas reçu », « Demande ou prêt annulé », « Rappel d'échéance » suivi
du choix du délai (« Le jour même », « La veille », « 2 jours avant », « 5 jours avant ») ; et une
sous-section « Contacts » : « Nouvelle demande de contact », « Demande de contact acceptée », « Nouveaux outils de
mes contacts » suivi du choix de la fréquence (« Chaque jour », « Chaque semaine », avec le jour du
compte). Chaque
avis a un interrupteur, sans JavaScript, et un bouton bleu « Enregistrer ».

#### Scenario: Section affichée
- **WHEN** Alice ouvre « Préférences »
- **THEN** elle voit les sous-sections « Prêts » et « Contacts » avec leurs 11 interrupteurs, le choix du délai, celui de la fréquence et le bouton « Enregistrer »

### Requirement: Préférences désactivées par défaut
Tout interrupteur jamais enregistré SHALL être désactivé, pour un compte nouveau comme pour un compte
existant. Sans délai enregistré, « La veille » est présélectionnée ; sans fréquence enregistrée, « Chaque
semaine ».

#### Scenario: Compte existant
- **WHEN** Bob, inscrit avant ce changement, ouvre « Préférences »
- **THEN** ses 11 interrupteurs sont désactivés, « La veille » et « Chaque semaine » présélectionnées

### Requirement: Enregistrement des préférences
« Enregistrer » SHALL enregistrer l'état de chaque interrupteur ; un interrupteur absent de l'envoi
vaut désactivé. Un nom d'avis inconnu, un délai ou une fréquence hors liste MUST être ignorés ; la valeur
enregistrée reste alors inchangée. Le délai et la fréquence sont gardés quand leur avis est
désactivé. La page MUST se réafficher
avec « Vos préférences ont été enregistrées » et l'état enregistré. Un compte supprimé entre-temps
n'est pas modifié et est déconnecté.

#### Scenario: Activer deux avis
- **WHEN** Alice active « Nouvelle demande de prêt » et « Nouvelle demande de contact » et enregistre
- **THEN** la page affiche « Vos préférences ont été enregistrées »
- **AND** ces deux interrupteurs sont activés et les 9 autres désactivés

#### Scenario: Tout désactiver
- **WHEN** Alice, avec deux avis activés, les désactive et enregistre
- **THEN** ses 11 interrupteurs sont désactivés

#### Scenario: Avis inconnu ignoré
- **WHEN** une requête d'enregistrement porte un nom d'avis qui n'existe pas
- **THEN** il est ignoré et les autres interrupteurs sont enregistrés

#### Scenario: Deux onglets
- **WHEN** Alice enregistre dans un onglet, puis dans un second ouvert avant
- **THEN** l'état du second enregistrement est celui retenu, sans erreur

#### Scenario: Délai choisi
- **WHEN** Alice active « Rappel d'échéance » avec « 2 jours avant » et enregistre
- **THEN** la page montre le rappel activé et « 2 jours avant » sélectionné

#### Scenario: Délai hors liste
- **WHEN** une requête d'enregistrement porte le délai 3
- **THEN** le délai enregistré reste inchangé et les interrupteurs sont enregistrés

#### Scenario: Délai gardé
- **WHEN** Alice, avec « 5 jours avant », désactive le rappel puis le réactive plus tard sans toucher au délai
- **THEN** « 5 jours avant » est toujours sélectionné

#### Scenario: Fréquence choisie
- **WHEN** Alice active « Nouveaux outils de mes contacts » avec « Chaque jour » et enregistre
- **THEN** la page montre le résumé activé et « Chaque jour » sélectionné

#### Scenario: Fréquence hors liste
- **WHEN** une requête d'enregistrement porte la fréquence « mensuelle »
- **THEN** la fréquence enregistrée reste inchangée et les interrupteurs sont enregistrés

#### Scenario: Jour affiché
- **WHEN** Alice ouvre « Préférences »
- **THEN** l'option « Chaque semaine » nomme son jour, par exemple « Chaque semaine (le jeudi) »

### Requirement: Courriel non confirmé
Pour un compte au courriel non confirmé, « Préférences » SHALL afficher « Aucun courriel ne vous est
envoyé tant que votre adresse n'est pas confirmée. » ; les interrupteurs restent modifiables.

#### Scenario: Compte non confirmé
- **WHEN** Denis, non confirmé, ouvre « Préférences »
- **THEN** la page affiche « Aucun courriel ne vous est envoyé tant que votre adresse n'est pas confirmée. »
