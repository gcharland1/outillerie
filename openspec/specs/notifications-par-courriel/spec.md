# notifications-par-courriel Specification

## Purpose
Avis de prêt et de contact envoyés par courriel aux comptes qui les ont choisis : file d'envoi,
quota quotidien, service planifié et désabonnement par type (ADR 0029 à 0033).

## Requirements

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

### Requirement: Avis de prêt
Chaque transition SHALL donner un avis à l'autre partie, sous l'interrupteur indiqué : demande créée
(au propriétaire, « Nouvelle demande de prêt ») ; acceptée (« Demande acceptée ») ; refusée
(« Demande refusée ») ; remise déclarée (« Remise déclarée ») ; retour déclaré (« Retour déclaré ») ;
« Pas reçu » d'une remise ou d'un retour (« Pas reçu ») ; retrait ou annulation (« Demande ou prêt
annulé »). « Outil reçu » et la reprise d'un outil MUST NOT donner d'avis.

#### Scenario: Nouvelle demande
- **WHEN** Bob a activé « Nouvelle demande de prêt » et Alice demande sa perceuse
- **THEN** un avis part vers Bob

#### Scenario: Demande acceptée
- **WHEN** Alice a activé « Demande acceptée » et Bob accepte sa demande
- **THEN** un avis part vers Alice

#### Scenario: Pas reçu d'un retour
- **WHEN** Alice a activé « Pas reçu » et Bob répond « Pas reçu » au retour qu'elle a déclaré
- **THEN** un avis part vers Alice

#### Scenario: Outil reçu
- **WHEN** Alice confirme avoir reçu la perceuse de Bob
- **THEN** aucun avis ne part

### Requirement: Avis d'annulation
Une demande ou un prêt annulé SHALL donner l'avis « Demande ou prêt annulé » à l'autre partie, quelle
qu'en soit la cause : retrait, annulation, outil retiré ou « Hors d'usage », contact retiré, compte
supprimé, ou « Pas reçu » qui annule une remise. Le texte MUST dire seulement que la demande ou le
prêt est annulé, sans en donner la cause.

#### Scenario: Outil retiré
- **WHEN** Alice a activé l'avis et une demande pour la perceuse de Bob, que Bob retire
- **THEN** un avis « annulé » part vers Alice, sans dire que l'outil a été retiré

#### Scenario: Contact retiré
- **WHEN** Alice a activé l'avis et un prêt accepté avec Bob, qui la retire de ses contacts
- **THEN** un avis « annulé » part vers Alice, sans mentionner le retrait du contact

#### Scenario: Pas reçu qui annule
- **WHEN** la perceuse de Bob est passée « Hors d'usage » après sa remise déclarée, et Alice répond « Pas reçu »
- **THEN** le prêt est annulé et l'avis « annulé » part vers Bob, pas l'avis « Pas reçu »

#### Scenario: Compte supprimé
- **WHEN** Alice a activé l'avis et une demande à venir pour la scie de Carole, qui supprime son compte
- **THEN** un avis « annulé » part vers Alice

### Requirement: Avis de contact
Une demande de contact SHALL donner l'avis « Nouvelle demande de contact » à son destinataire, et
son acceptation l'avis « Demande de contact acceptée » à son auteur. Un refus de demande et le
retrait d'un contact MUST NOT donner d'avis.

#### Scenario: Demande reçue
- **WHEN** Bob a activé l'avis et Alice lui envoie une demande de contact
- **THEN** un avis part vers Bob

#### Scenario: Refus discret
- **WHEN** Bob refuse la demande d'Alice
- **THEN** aucun avis ne part vers Alice

### Requirement: Avis lié au succès de l'action
Un avis SHALL être inscrit avec l'action, seulement si elle réussit. Une action refusée, en conflit ou
resoumise sur un état déjà changé MUST NOT donner d'avis.

#### Scenario: Resoumission
- **WHEN** Bob accepte la demande d'Alice, puis resoumet le même formulaire
- **THEN** un seul avis part vers Alice

#### Scenario: Collision de dates
- **WHEN** Bob accepte une demande dont les dates chevauchent un prêt déjà accepté, et l'acceptation est refusée
- **THEN** aucun avis ne part

### Requirement: Avis devenu caduc
À l'envoi, un avis qui appelle une action SHALL être abandonné si son objet n'est plus dans l'état qui
l'a motivé : demande de prêt qui n'est plus en attente ou a expiré, remise ou retour qui n'est plus à confirmer,
demande de contact qui n'existe plus. Les autres avis partent.

#### Scenario: Demande retirée avant l'envoi
- **WHEN** Alice demande la perceuse de Bob puis retire sa demande avant le passage du service
- **THEN** l'avis « Nouvelle demande de prêt » est abandonné et l'avis « annulé » part, si Bob l'a activé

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

### Requirement: Réessais
Un envoi qui échoue SHALL être retenté 15 minutes plus tard, jusqu'à 3 tentatives ; après la troisième,
l'avis est marqué en échec et n'est plus retenté.

#### Scenario: Échec puis succès
- **WHEN** le premier envoi d'un avis échoue et le second réussit
- **THEN** le second a lieu au moins 15 minutes après le premier et l'avis est marqué envoyé

#### Scenario: Trois échecs
- **WHEN** les trois envois d'un avis échouent
- **THEN** l'avis est marqué en échec et le service ne le retente plus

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

### Requirement: Purge de la file
Le système SHALL effacer les avis envoyés, abandonnés ou en échec depuis plus de 7 jours.

#### Scenario: Avis ancien
- **WHEN** un avis est envoyé depuis 8 jours et le service fait un passage
- **THEN** il n'est plus conservé

### Requirement: Lien de désabonnement
Chaque avis SHALL porter un lien de désabonnement propre au compte et au type de l'avis, valable sans
connexion et sans expiration. Il mène à une page qui ne modifie rien, nomme le courriel du compte et
l'avis visés et offre « Ne plus recevoir », gris, et « Gérer mes préférences », gris, vers
« Préférences ». Le lien d'un compte supprimé, altéré ou d'un type inconnu affiche « Ce lien n'est pas
valide ».

#### Scenario: Page sans effet
- **WHEN** Bob ouvre le lien de désabonnement d'un avis « Nouvelle demande de prêt »
- **THEN** la page nomme son courriel et l'avis, et « Nouvelle demande de prêt » est toujours activé

#### Scenario: Ne plus recevoir
- **WHEN** Bob clique « Ne plus recevoir »
- **THEN** « Nouvelle demande de prêt » est désactivé, ses autres avis restent inchangés
- **AND** la page affiche « Vous ne recevrez plus cet avis »

#### Scenario: Autre compte connecté
- **WHEN** Carole est connectée et ouvre le lien de désabonnement de Bob, puis clique « Ne plus recevoir »
- **THEN** c'est l'avis de Bob qui est désactivé, pas celui de Carole

#### Scenario: Compte supprimé
- **WHEN** Bob a supprimé son compte et son ancien lien est ouvert
- **THEN** la page affiche « Ce lien n'est pas valide »

### Requirement: Désabonnement en un clic
Chaque avis SHALL porter les en-têtes `List-Unsubscribe` (l'adresse du lien) et `List-Unsubscribe-Post`.
Un POST vers cette adresse avec le corps `List-Unsubscribe=One-Click` MUST désactiver le type de
l'avis sans jeton anti-CSRF ni connexion. Un lien invalide n'y modifie rien. Les courriels envoyés sur
le moment (confirmation, déconnexion de tous les appareils) MUST NOT porter ces en-têtes ni de pied de
désabonnement.

#### Scenario: Un clic depuis la messagerie
- **WHEN** la messagerie de Bob envoie le POST en un clic d'un avis « Demande acceptée »
- **THEN** « Demande acceptée » est désactivé pour Bob

#### Scenario: POST sans le corps attendu
- **WHEN** un POST vers l'adresse du lien n'a pas le corps `List-Unsubscribe=One-Click`
- **THEN** rien n'est modifié

### Requirement: Jeton de désabonnement absent des journaux
Le journal des requêtes de l'app MUST masquer le jeton d'un lien de désabonnement. La page de
désabonnement MUST NOT transmettre son adresse à un autre site.

#### Scenario: Journal masqué
- **WHEN** Bob ouvre son lien de désabonnement
- **THEN** la ligne du journal ne contient pas le jeton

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
