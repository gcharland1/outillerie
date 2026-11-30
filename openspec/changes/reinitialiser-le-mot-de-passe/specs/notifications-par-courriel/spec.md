## MODIFIED Requirements

### Requirement: Désabonnement en un clic
Chaque avis SHALL porter les en-têtes `List-Unsubscribe` (l'adresse du lien) et `List-Unsubscribe-Post`.
Un POST vers cette adresse avec le corps `List-Unsubscribe=One-Click` MUST désactiver le type de
l'avis sans jeton anti-CSRF ni connexion. Un lien invalide n'y modifie rien. Les courriels envoyés sur
le moment (confirmation, déconnexion de tous les appareils, réinitialisation et changement du mot de
passe) MUST NOT porter ces en-têtes ni de pied de
désabonnement.

#### Scenario: Un clic depuis la messagerie
- **WHEN** la messagerie de Bob envoie le POST en un clic d'un avis « Demande acceptée »
- **THEN** « Demande acceptée » est désactivé pour Bob

#### Scenario: POST sans le corps attendu
- **WHEN** un POST vers l'adresse du lien n'a pas le corps `List-Unsubscribe=One-Click`
- **THEN** rien n'est modifié
