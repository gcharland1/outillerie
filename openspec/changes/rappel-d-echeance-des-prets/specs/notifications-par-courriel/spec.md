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
Un rappel MUST NOT partir avant 8 h, heure du site, même retenu par le quota ou en réessai, ni le jour de la remise (premier jour du prêt ou
jour de la réception confirmée), ni après le jour de l'échéance ; un rappel qui n'est plus envoyable
pour cette raison ou parce que le prêt n'est plus remis ou en cours est abandonné.

#### Scenario: Pas la nuit
- **WHEN** le service passe le 9 décembre à 3 h
- **THEN** le rappel d'Alice ne part pas avant 8 h

#### Scenario: Retenu par le quota
- **WHEN** le rappel d'Alice, dû le lendemain, n'a pas pu partir hier à cause du quota et le service passe à 3 h
- **THEN** il attend 8 h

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

### Requirement: Destinataire d'un avis
Un avis SHALL partir seulement vers un compte non supprimé, au courriel confirmé, qui a activé
l'interrupteur de cet avis. Ces conditions MUST être vérifiées au moment de l'action et de nouveau à
l'envoi ; un avis qui ne les remplit plus à l'envoi est abandonné. Activer un interrupteur MUST NOT
faire partir les avis d'actions antérieures ; le rappel d'échéance, qui porte sur un prêt encore à
rendre, n'est pas un avis d'action.

#### Scenario: Interrupteur désactivé
- **WHEN** Alice demande la perceuse de Bob, qui n'a pas activé « Nouvelle demande de prêt »
- **THEN** aucun courriel ne part vers Bob

#### Scenario: Courriel non confirmé
- **WHEN** Denis, non confirmé, a activé « Nouvelle demande de prêt » et Alice demande sa scie
- **THEN** aucun courriel ne part vers Denis

#### Scenario: Interrupteur coupé avant l'envoi
- **WHEN** Alice demande la perceuse de Bob, puis Bob désactive l'avis avant le passage du service
- **THEN** l'avis est abandonné et aucun courriel ne part

#### Scenario: Activation tardive
- **WHEN** Alice a demandé la perceuse de Bob hier, et Bob active « Nouvelle demande de prêt » aujourd'hui
- **THEN** aucun courriel ne part pour la demande d'hier

### Requirement: Un avis par jour pour la même chose
Le système MUST NOT inscrire un second avis causé par une action, du même type, par le même compte, vers le même
destinataire, pour le même objet (le même outil pour un prêt, la même paire de comptes pour un
contact) moins de 24 heures après le premier, sauf si le premier a été abandonné sans partir. L'action
reste faite. Le rappel d'échéance suit sa propre règle : un par prêt.

#### Scenario: Demandes de contact répétées
- **WHEN** Alice envoie une demande de contact à Bob, Bob la refuse, et Alice la renvoie une heure plus tard
- **THEN** la seconde demande existe, mais un seul avis part vers Bob

#### Scenario: Deux outils
- **WHEN** Alice demande la perceuse puis la scie de Bob dans la même heure
- **THEN** deux avis partent vers Bob

### Requirement: Quota quotidien
Le système SHALL compter chaque tentative d'envoi, file et courriels envoyés sur le moment compris,
par jour du site (America/Toronto). Le service MUST NOT tenter un envoi de la file une fois 280
tentatives comptées dans la journée ; les avis restants attendent le lendemain. Un courriel envoyé sur
le moment n'est jamais retenu par le quota.

#### Scenario: Plafond atteint
- **WHEN** 280 tentatives sont comptées aujourd'hui et un avis est en file
- **THEN** il ne part pas aujourd'hui
- **AND** il part au premier passage après minuit, heure du site, ou à partir de 8 h pour un rappel

#### Scenario: Confirmation au-delà du plafond
- **WHEN** 280 tentatives sont comptées et Eve s'inscrit
- **THEN** son courriel de confirmation part et le compte du jour passe à 281

### Requirement: Contenu d'un avis
Un avis SHALL être un courriel en texte brut, en français, qui salue le destinataire par son prénom,
avec un objet fixe propre au type, sans texte saisi par un utilisateur. Le corps nomme l'autre
partie, et pour un prêt l'outil et les dates (la date de fin pour un rappel), et donne un lien vers « Mes prêts » ou « Mes
contacts ». Il MUST NOT contenir le message de l'emprunteur, la raison d'un retrait, une adresse ni un
téléphone. Son pied donne le lien de désabonnement et un lien vers « Préférences ».

#### Scenario: Nouvelle demande de prêt
- **WHEN** l'avis de la demande d'Alice, avec le message « Pour la terrasse », part vers Bob
- **THEN** il nomme Alice, la perceuse et les dates, et donne un lien vers « Mes prêts »
- **AND** il ne contient pas « Pour la terrasse »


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
