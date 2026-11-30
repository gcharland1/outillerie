## ADDED Requirements

### Requirement: Rappel d'échéance
Le système SHALL envoyer à l'emprunteur qui a activé « Rappel d'échéance » un rappel pour chaque prêt
remis ou en cours (« Remise à confirmer » ou « Prêté ») dont l'échéance tombe aujourd'hui ou dans le
délai choisi, au plus un par prêt, le premier jour où c'est vrai. Activer le rappel ou allonger le
délai vaut pour les prêts déjà dans leur délai qui n'ont pas eu de rappel.

#### Scenario: La veille
- **WHEN** Alice a activé le rappel « la veille » et emprunte la perceuse de Bob jusqu'au 10 décembre
- **THEN** un rappel part vers Alice le 9 décembre à partir de 8 h

#### Scenario: Activation dans le délai
- **WHEN** Alice active le rappel « la veille » le 9 décembre pour un prêt qui finit le 10
- **THEN** un rappel part au passage suivant

#### Scenario: Un seul rappel
- **WHEN** le rappel d'Alice est parti et le service repasse, ou qu'Alice change son délai
- **THEN** aucun second rappel ne part pour ce prêt

### Requirement: Moment du rappel
Un rappel MUST NOT partir avant 8 h, heure du site, ni le jour de la remise (premier jour du prêt ou
jour de la réception confirmée), ni après le jour de l'échéance ; un rappel qui n'est plus envoyable
pour cette raison ou parce que le prêt n'est plus remis ou en cours est abandonné.

#### Scenario: Pas la nuit
- **WHEN** le service passe le 9 décembre à 3 h
- **THEN** le rappel d'Alice ne part pas avant 8 h

#### Scenario: Prêt plus court que le délai
- **WHEN** Alice a choisi « 5 jours avant » et emprunte la scie de Bob du 8 au 10 décembre
- **THEN** aucun rappel ne part le 8, jour de la remise, et un rappel part le 9

#### Scenario: Prêt d'un jour
- **WHEN** Alice emprunte la scie de Bob le 8 décembre seulement
- **THEN** aucun rappel ne part

#### Scenario: Passage manqué
- **WHEN** le service s'arrête du 8 au 9 décembre et repart le 9 à 10 h, pour un prêt qui finit le 10 avec « 2 jours avant »
- **THEN** le rappel part le 9 à 10 h

#### Scenario: Prêt non visé
- **WHEN** le prêt d'Alice est « Retour à confirmer », ou accepté sans remise
- **THEN** aucun rappel ne part

#### Scenario: Prêt rendu avant l'envoi
- **WHEN** un rappel est inscrit puis Alice déclare le retour avant qu'il parte
- **THEN** le rappel est abandonné

#### Scenario: Échéance passée
- **WHEN** un rappel inscrit n'est pas parti le jour de l'échéance (quota atteint)
- **THEN** il est abandonné le lendemain

#### Scenario: Deux prêts du même outil
- **WHEN** Alice emprunte la perceuse de Bob du 1er au 3 décembre, puis du 5 au 8
- **THEN** chaque prêt a son propre rappel

#### Scenario: Contenu
- **WHEN** le rappel du prêt de la perceuse de Bob part vers Alice la veille
- **THEN** il nomme la perceuse, Bob et la date de fin, dit « demain » et donne un lien vers « Mes prêts » et le pied de désabonnement
- **AND** il ne contient ni l'adresse ni le téléphone de Bob

## MODIFIED Requirements

### Requirement: Envoi par le service planifié
Les avis SHALL partir par un service distinct de l'app, qui traite la file au moins une fois par
minute : les avis causés par une action d'abord, puis les rappels, chacun des plus anciens aux plus
récents. Un envoi est réussi dès que le serveur de courriel a accepté le message ; un doublon rare est
préféré à une perte. Deux instances du service MUST NOT envoyer le même avis en même temps.

#### Scenario: Avis envoyé
- **WHEN** un avis est en file et le service fait un passage
- **THEN** le courriel part et l'avis est marqué envoyé

#### Scenario: Deux instances
- **WHEN** deux instances du service font un passage en même temps
- **THEN** chaque avis part une seule fois

#### Scenario: Avis d'action avant un rappel
- **WHEN** un rappel attend depuis le matin et un avis « Nouvelle demande de prêt » arrive ensuite, le quota ne laissant partir qu'un courriel
- **THEN** l'avis de demande part et le rappel attend
