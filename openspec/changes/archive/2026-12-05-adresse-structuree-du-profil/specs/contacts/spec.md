## ADDED Requirements

### Requirement: Distance entre deux contacts
Le site SHALL enregistrer, pour chaque paire de contacts qui ont tous deux une adresse structurée, une
seule distance à vol d'oiseau entre leurs coordonnées, en mètres entiers, sans interroger
OpenStreetMap : quand l'un des deux enregistre son adresse, et quand ils deviennent contacts. Aucune
page ni aucun courriel ne l'affiche.

#### Scenario: Contacts qui ont une adresse
- **WHEN** Alice et Bob sont contacts et Alice enregistre son adresse, Bob ayant déjà la sienne
- **THEN** une distance est enregistrée entre Alice et Bob

#### Scenario: Nouvelle adresse
- **WHEN** Alice, en contact avec Bob, change d'adresse
- **THEN** la distance entre Alice et Bob est celle de la nouvelle adresse

#### Scenario: Contact sans adresse
- **WHEN** Alice enregistre son adresse et son contact Carole n'en a pas
- **THEN** aucune distance n'est enregistrée entre Alice et Carole

#### Scenario: Nouveaux contacts
- **WHEN** Bob accepte la demande d'Alice, et tous deux ont une adresse structurée
- **THEN** une distance est enregistrée entre Alice et Bob, sans interroger OpenStreetMap

#### Scenario: Même bâtiment
- **WHEN** Alice et Bob, contacts, ont la même adresse
- **THEN** leur distance est 0

#### Scenario: Deux contacts changent d'adresse au même moment
- **WHEN** Alice et Bob, contacts, enregistrent une nouvelle adresse au même moment
- **THEN** les deux enregistrements réussissent et la distance enregistrée est celle de leurs deux nouvelles adresses

#### Scenario: Distance jamais affichée
- **WHEN** Alice ouvre la page de son contact Bob ou « Mes contacts »
- **THEN** ni la distance, ni l'adresse de Bob ne sont affichées

### Requirement: Fin d'une distance
La distance entre deux contacts MUST disparaître quand l'un des deux retire son adresse, quand le
contact est retiré, ou quand l'un des deux comptes est supprimé.

#### Scenario: Contact retiré
- **WHEN** Alice retire Bob de ses contacts
- **THEN** aucune distance n'est enregistrée entre Alice et Bob

#### Scenario: Adresse retirée
- **WHEN** Alice, en contact avec Bob, retire son adresse
- **THEN** aucune distance n'est enregistrée entre Alice et Bob
