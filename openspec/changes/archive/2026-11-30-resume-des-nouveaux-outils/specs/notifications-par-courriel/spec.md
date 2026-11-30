## ADDED Requirements

### Requirement: Résumé des nouveaux outils
Le système SHALL envoyer au compte qui a activé « Nouveaux outils de mes contacts » un résumé des
outils ajoutés par ses contacts depuis le résumé précédent, ou depuis l'activation pour le premier,
au plus un par période : chaque jour, ou chaque semaine le jour propre au compte. Aucun résumé ne
part sans outil. Changer de fréquence ne perd ni ne double aucun outil.

#### Scenario: Résumé quotidien
- **WHEN** Alice a choisi « Chaque jour » et Bob, son contact, ajoute une scie lundi après-midi
- **THEN** mardi à partir de 8 h, un résumé part vers Alice avec la scie

#### Scenario: Aucun outil
- **WHEN** aucun contact d'Alice n'a ajouté d'outil depuis son dernier résumé
- **THEN** aucun résumé ne part

#### Scenario: Résumé hebdomadaire
- **WHEN** Alice a choisi « Chaque semaine », son jour est le jeudi, et Bob ajoute une scie samedi et une perceuse lundi
- **THEN** jeudi à partir de 8 h, un seul résumé part avec les deux outils

#### Scenario: Depuis l'activation
- **WHEN** Bob a ajouté une scie avant qu'Alice active le résumé
- **THEN** la scie ne figure dans aucun résumé d'Alice

#### Scenario: Pause
- **WHEN** Alice désactive le résumé, Bob ajoute une scie, puis Alice le réactive
- **THEN** la scie ne figure dans aucun résumé d'Alice

#### Scenario: Changement de fréquence
- **WHEN** Alice passe de « Chaque semaine » à « Chaque jour » au milieu de sa semaine
- **THEN** son prochain résumé couvre tout ce qui a été ajouté depuis son dernier résumé, sans doublon

#### Scenario: Retenu par le quota
- **WHEN** le résumé d'Alice n'a pas pu partir hier et un nouvel outil est ajouté
- **THEN** un seul résumé part, avec les outils des deux périodes

#### Scenario: Deux passages
- **WHEN** deux passages du service ont lieu en même temps
- **THEN** un seul résumé est inscrit pour la période

### Requirement: Outils d'un résumé
Un résumé SHALL lister les outils ajoutés dans sa période qui sont, au moment de l'envoi, visibles du
destinataire (en circulation, pas « Hors d'usage », d'un contact). Un outil restauré ou remis en état
ne compte pas comme ajouté. Un résumé dont plus aucun outil n'est visible à l'envoi est abandonné.

#### Scenario: Outil restauré
- **WHEN** Bob remet en circulation une perceuse ajoutée le mois dernier
- **THEN** elle ne figure pas dans le résumé d'Alice

#### Scenario: Outil retiré avant l'envoi
- **WHEN** Bob ajoute une scie puis la retire avant le passage qui envoie le résumé d'Alice
- **THEN** la scie n'y figure pas, et sans autre outil le résumé est abandonné

#### Scenario: Contact retiré avant l'envoi
- **WHEN** Bob ajoute une scie, puis Alice le retire de ses contacts avant l'envoi
- **THEN** la scie ne figure pas dans le résumé d'Alice

#### Scenario: Nouveau contact
- **WHEN** Carole devient contact d'Alice et a ajouté une ponceuse depuis le dernier résumé d'Alice
- **THEN** la ponceuse figure dans le prochain résumé d'Alice

### Requirement: Moment du résumé
Un résumé MUST NOT partir avant 8 h, heure du site, même retenu par le quota ou en réessai. Sa période
se termine à minuit, heure du site, le jour où il est dû ; un passage manqué est rattrapé au passage
suivant. Le jour d'un résumé hebdomadaire est propre à chaque compte et réparti sur la semaine.

#### Scenario: Pas la nuit
- **WHEN** le service passe à 3 h un jour où le résumé d'Alice est dû
- **THEN** le résumé ne part pas avant 8 h

#### Scenario: Passage manqué
- **WHEN** le service est arrêté le jeudi, jour d'Alice, et repart le vendredi à 10 h
- **THEN** le résumé d'Alice part le vendredi et couvre aussi ce qui a été ajouté jeudi

### Requirement: Contenu du résumé
Le résumé SHALL être un courriel en texte brut, en français, d'objet fixe « Nouveaux outils de vos
contacts », qui salue le destinataire par son prénom et liste au plus 20 outils, du plus récent au
plus ancien, chacun avec son nom et celui de son propriétaire, puis « et N autres » s'il y en a plus ;
il donne un lien vers « Trouver un outil » trié par ajout et le pied de désabonnement. Il MUST NOT
contenir de description, d'adresse ni de téléphone.

#### Scenario: Contenu
- **WHEN** le résumé d'Alice part avec la scie de Bob Gagnon
- **THEN** il contient « Scie — Bob Gagnon », un lien vers « Trouver un outil » et le pied de désabonnement

#### Scenario: Plus de 20 outils
- **WHEN** les contacts d'Alice ont ajouté 23 outils dans la période
- **THEN** le résumé liste les 20 plus récents puis « et 3 autres »

## MODIFIED Requirements

### Requirement: Destinataire d'un avis
Un avis SHALL partir seulement vers un compte non supprimé, au courriel confirmé, qui a activé
l'interrupteur de cet avis. Ces conditions MUST être vérifiées au moment de l'action et de nouveau à
l'envoi ; un avis qui ne les remplit plus à l'envoi est abandonné. Activer un interrupteur MUST NOT
faire partir les avis d'actions antérieures ; le rappel d'échéance, qui porte sur un prêt encore à
rendre, n'est pas un avis d'action ; le résumé des nouveaux outils ne couvre que la période
depuis son activation.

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
reste faite. Le rappel d'échéance suit sa propre règle : un par prêt ; le résumé aussi : un par compte et
par période.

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
- **AND** il part au premier passage après minuit, heure du site, ou à partir de 8 h pour un rappel ou un résumé

#### Scenario: Confirmation au-delà du plafond
- **WHEN** 280 tentatives sont comptées et Eve s'inscrit
- **THEN** son courriel de confirmation part et le compte du jour passe à 281

### Requirement: Contenu d'un avis
Un avis SHALL être un courriel en texte brut, en français, qui salue le destinataire par son prénom,
avec un objet fixe propre au type, sans texte saisi par un utilisateur. Le corps nomme l'autre
partie, et pour un prêt l'outil et les dates (la date de fin pour un rappel), et donne un lien vers « Mes prêts » ou « Mes
contacts » ; le résumé suit sa propre exigence. Il MUST NOT contenir le message de l'emprunteur, la raison d'un retrait, une adresse ni un
téléphone. Son pied donne le lien de désabonnement et un lien vers « Préférences ».

#### Scenario: Nouvelle demande de prêt
- **WHEN** l'avis de la demande d'Alice, avec le message « Pour la terrasse », part vers Bob
- **THEN** il nomme Alice, la perceuse et les dates, et donne un lien vers « Mes prêts »
- **AND** il ne contient pas « Pour la terrasse »

### Requirement: Envoi par le service planifié
Les avis SHALL partir par un service distinct de l'app, qui traite la file au moins une fois par
minute : les avis causés par une action d'abord, puis les rappels, puis les résumés, chacun des plus anciens aux plus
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

#### Scenario: Rappel avant un résumé
- **WHEN** un résumé attend depuis le matin et un rappel arrive ensuite, le quota ne laissant partir qu'un courriel
- **THEN** le rappel part et le résumé attend
