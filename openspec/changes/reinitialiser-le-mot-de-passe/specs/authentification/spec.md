## ADDED Requirements

### Requirement: Règle du mot de passe
Tout nouveau mot de passe, à l'inscription, à la réinitialisation ou au changement depuis le profil,
MUST compter de 8 à 128 caractères, dont au moins un chiffre (0 à 9), une lettre majuscule (accentuée
comprise) et un caractère spécial (ni lettre, ni chiffre 0 à 9, ni espace) ; les espaces sont permis. Il
n'est jamais rogné ni normalisé. Un mot de passe déjà enregistré, même non conforme, reste valide.

#### Scenario: Conforme
- **WHEN** un mot de passe vaut `Outil-2026`
- **THEN** il est accepté

#### Scenario: Majuscule accentuée et espaces
- **WHEN** un mot de passe vaut `Égal à 7 !`
- **THEN** il est accepté

#### Scenario: Trop court ou incomplet
- **WHEN** un mot de passe vaut `Ab1-`, `outil-2026`, `Outil-deux` ou `Outil2026`
- **THEN** il est refusé avec « Le mot de passe doit compter au moins 8 caractères, dont un chiffre, une majuscule et un caractère spécial. »

#### Scenario: Trop long
- **WHEN** un mot de passe compte 129 caractères
- **THEN** il est refusé avec « Le mot de passe ne doit pas dépasser 128 caractères. »

#### Scenario: Compte existant
- **WHEN** Alice, inscrite avec `secret123` avant cette règle, se connecte
- **THEN** elle est connectée

### Requirement: Lien vers la réinitialisation
La page de connexion SHALL offrir un bouton gris « Mot de passe oublié ? » vers la demande de
réinitialisation, `/mot-de-passe-oublie`, ouverte à tous.

#### Scenario: Bouton sur la connexion
- **WHEN** un visiteur ouvre `/login`
- **THEN** il voit le bouton gris « Mot de passe oublié ? » vers `/mot-de-passe-oublie`

### Requirement: Demande de réinitialisation
Le formulaire de `/mot-de-passe-oublie` SHALL envoyer un lien de réinitialisation à l'adresse d'un
compte non supprimé dont le courriel correspond, sans égard à la casse ni aux espaces, au plus un
toutes les 5 minutes par compte. Dans tous les cas, échec d'envoi compris, il MUST rediriger vers la
connexion avec le même message : « Si un compte correspond à ce courriel, un lien de réinitialisation
vient d'y être envoyé. »

#### Scenario: Compte existant
- **WHEN** Alice demande la réinitialisation avec « ␠Alice@Example.COM␠ »
- **THEN** un courriel avec le lien part vers `alice@example.com`
- **AND** elle est redirigée vers `/login` avec le message neutre

#### Scenario: Courriel inconnu
- **WHEN** un visiteur demande la réinitialisation pour `inconnu@example.com`
- **THEN** aucun courriel ne part et il voit le même message neutre

#### Scenario: Demande trop rapprochée
- **WHEN** Alice redemande un lien 2 minutes après le premier
- **THEN** aucun courriel ne part et elle voit le même message neutre

#### Scenario: Deux demandes simultanées
- **WHEN** deux demandes pour Alice arrivent en même temps
- **THEN** un seul courriel part

#### Scenario: Compte non confirmé
- **WHEN** Denis, non confirmé, demande la réinitialisation
- **THEN** le lien lui est envoyé

### Requirement: Lien de réinitialisation
Le courriel SHALL contenir un lien signé, valide une heure, propre au compte et à sa version de
session. L'ouvrir MUST NOT rien modifier : la page demande le nouveau mot de passe et sa confirmation.
Expiré, il affiche « Ce lien a expiré. » et un bouton bleu « Demander un nouveau lien » ; altéré, déjà
utilisé ou invalidé (suppression, déconnexion de tous les appareils, changement au profil), « Ce lien
n'est pas valide. ». La page n'est ni mise en cache ni transmise à un autre site.

#### Scenario: Page sans effet
- **WHEN** Alice ouvre son lien
- **THEN** la page demande le nouveau mot de passe et sa confirmation, et son mot de passe n'a pas changé

#### Scenario: Lien expiré
- **WHEN** Alice ouvre son lien 61 minutes après sa demande
- **THEN** la page affiche « Ce lien a expiré. » et le bouton « Demander un nouveau lien »

#### Scenario: Lien invalidé
- **WHEN** Alice a cliqué « Déconnecter tous mes appareils » après avoir reçu le lien, puis l'ouvre
- **THEN** la page affiche « Ce lien n'est pas valide. »

### Requirement: Réinitialisation du mot de passe
L'envoi du formulaire du lien SHALL, si le lien est valide et que le mot de passe respecte la règle et
sa confirmation, remplacer le mot de passe du compte du lien, révoquer ses sessions et cookies
persistants, confirmer son courriel et fermer la session du navigateur, quel que soit le compte
connecté, puis rediriger vers `/login` avec « Votre mot de passe a été réinitialisé. Connectez-vous avec
le nouveau. ». Un lien invalide l'emporte sur une erreur de mot de passe ; il ne sert qu'une fois.

#### Scenario: Réinitialisation réussie
- **WHEN** Alice envoie `Outil-2026` et sa confirmation par son lien
- **THEN** elle est redirigée vers `/login` avec le message de succès et se connecte avec `Outil-2026`
- **AND** son ancien mot de passe ne fonctionne plus

#### Scenario: Autres appareils coupés
- **WHEN** Alice était connectée sur son téléphone, avec « Rester connecté », et réinitialise depuis son ordinateur
- **THEN** son téléphone est traité comme un visiteur à sa requête suivante

#### Scenario: Lien utilisé deux fois
- **WHEN** Alice envoie deux fois le formulaire du même lien
- **THEN** le second envoi affiche « Ce lien n'est pas valide. » et ne change rien

#### Scenario: Mot de passe non conforme
- **WHEN** Alice envoie `outil` par son lien
- **THEN** la page du lien affiche le message de la règle, les champs vidés, et rien ne change

#### Scenario: Lien expiré au moment de l'envoi
- **WHEN** Alice ouvre la page du lien à 55 minutes et l'envoie à 62 minutes
- **THEN** la page affiche « Ce lien a expiré. » et rien ne change

#### Scenario: Autre compte connecté
- **WHEN** Carole est connectée et envoie le lien d'Alice
- **THEN** c'est le mot de passe d'Alice qui change, et le navigateur n'est plus connecté

#### Scenario: Compte supprimé entre-temps
- **WHEN** Alice supprime son compte après avoir reçu le lien, puis l'envoie
- **THEN** la page affiche « Ce lien n'est pas valide. »

#### Scenario: Compte non confirmé
- **WHEN** Denis, non confirmé, réinitialise son mot de passe par le lien
- **THEN** son courriel est confirmé

### Requirement: Jeton de réinitialisation absent des journaux
Les journaux de l'app MUST masquer le jeton d'un lien de réinitialisation, y compris dans la trace
d'une erreur, comme ceux de la confirmation et du désabonnement.

#### Scenario: Ligne de requête
- **WHEN** Alice ouvre son lien
- **THEN** la ligne du journal ne contient pas le jeton

#### Scenario: Erreur 500
- **WHEN** une erreur survient pendant l'ouverture d'un lien de confirmation, de désabonnement ou de réinitialisation
- **THEN** le journal de l'erreur ne contient pas le jeton

## MODIFIED Requirements

### Requirement: Création de compte
Le système SHALL créer un compte non confirmé à partir d'un courriel, d'un mot de passe, d'un prénom
et d'un nom soumis sur la page `/register`, lui envoyer un courriel de confirmation (capacité
`confirmation-du-courriel`) une fois le compte créé, puis rediriger vers la page de connexion avec
« Compte créé. Un courriel de confirmation a été envoyé à <courriel>. » comme message de succès. Le
mot de passe et sa confirmation MUST respecter la règle du mot de passe et correspondre ; sinon le
compte n'est pas créé, toutes les erreurs sont affichées ensemble, le courriel, le prénom et le nom sont
réaffichés et les champs de mot de passe vidés. Le courriel est enregistré sans les espaces autour. Le formulaire MUST NOT demander de nom
d'utilisateur.

#### Scenario: Inscription réussie
- **WHEN** un visiteur soumet le formulaire d'inscription avec un courriel libre, un mot de passe conforme confirmé et tous les champs remplis
- **THEN** un compte non confirmé est créé avec ces informations
- **AND** un courriel de confirmation est envoyé à ce courriel
- **AND** le visiteur est redirigé vers `/login` avec « Compte créé. Un courriel de confirmation a été envoyé à <courriel>. »

#### Scenario: Échec d'envoi à l'inscription
- **WHEN** l'envoi du courriel de confirmation échoue à l'inscription
- **THEN** le compte est quand même créé et le visiteur est redirigé vers `/login` avec le même message

#### Scenario: Nom d'utilisateur déjà pris
- **WHEN** un visiteur ouvre la page d'inscription
- **THEN** le formulaire ne demande aucun nom d'utilisateur, et aucun nom n'est donc jamais « déjà pris »

#### Scenario: Espaces retirés
- **WHEN** un visiteur s'inscrit avec le courriel « ␠bob@example.com␠ »
- **THEN** le compte est enregistré avec le courriel `bob@example.com`

#### Scenario: Mot de passe non conforme
- **WHEN** un visiteur s'inscrit avec le mot de passe `motdepasse`
- **THEN** aucun compte n'est créé et la page affiche « Le mot de passe doit compter au moins 8 caractères, dont un chiffre, une majuscule et un caractère spécial. »
- **AND** le courriel, le prénom et le nom sont réaffichés, les mots de passe non

#### Scenario: Confirmation différente
- **WHEN** un visiteur s'inscrit avec `Outil-2026` et la confirmation `Outil-2025`
- **THEN** aucun compte n'est créé et la page affiche « Les deux mots de passe ne correspondent pas. »

#### Scenario: Toutes les erreurs ensemble
- **WHEN** un visiteur s'inscrit avec un courriel déjà utilisé et un mot de passe non conforme
- **THEN** la page affiche les deux erreurs

### Requirement: Mot de passe jamais stocké en clair
Le système MUST conserver le mot de passe d'un compte uniquement sous forme de hachage salé ; le
mot de passe soumis ne SHALL jamais être enregistré ni affiché tel quel.

#### Scenario: Hachage à l'inscription
- **WHEN** un compte est créé avec le mot de passe `Outil-2026`
- **THEN** la valeur enregistrée pour le mot de passe est différente de `Outil-2026`
- **AND** elle permet de vérifier `Outil-2026` à la connexion

### Requirement: Sessions d'un compte supprimé
Toute session ouverte d'un compte supprimé, dans n'importe quel navigateur, MUST être traitée comme
celle d'un visiteur dès sa requête suivante, sans attendre son expiration (ADR 0023). Il en va de
même d'un cookie persistant de ce compte. Hors suppression du compte, « Déconnecter tous mes appareils »,
la réinitialisation du mot de passe et son changement depuis le profil révoquent les sessions et les
cookies persistants d'un compte (ADR 0028, 0036) ; le changement depuis le profil garde l'appareil qui
l'a fait.

#### Scenario: Session ouverte dans un autre navigateur
- **WHEN** Alice est connectée sur son ordinateur et sur son téléphone
- **AND** elle supprime son compte depuis son ordinateur
- **THEN** la requête suivante de son téléphone vers une page réservée la redirige vers `/login`

#### Scenario: Cookie copié
- **WHEN** une copie du cookie de session d'Alice est renvoyée après la suppression de son compte, avant 30 minutes
- **THEN** le système la traite comme un visiteur

#### Scenario: Cookie persistant copié
- **WHEN** une copie du cookie persistant d'Alice est renvoyée après la suppression de son compte
- **THEN** le système la traite comme un visiteur
