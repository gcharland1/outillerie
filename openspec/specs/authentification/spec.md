# authentification Specification

## Purpose
Permettre à un voisin de créer un compte, de s'y connecter et de fermer sa session, que ce soit
volontairement ou après une période d'inactivité, sans exposer son mot de passe.

## Requirements

### Requirement: Courriel unique
Le système MUST refuser de créer un compte avec un courriel déjà utilisé par un autre compte, sans
égard à la casse ni aux espaces autour, et l'indiquer sur la page d'inscription. Le message révèle
qu'un compte utilise ce courriel : la protection contre l'énumération des comptes ne vaut que pour
la connexion (ADR 0020). Le courriel d'un compte supprimé est effacé (ADR 0023) : il est libre, et
le nouveau compte n'a aucun lien avec l'ancien.

#### Scenario: Courriel déjà utilisé
- **WHEN** un compte existe avec le courriel `alice@example.com`
- **AND** un visiteur soumet le formulaire d'inscription avec le courriel `Alice@Example.com`
- **THEN** aucun compte n'est créé
- **AND** la page d'inscription affiche « Le courriel est déjà utilisé »

#### Scenario: Courriel avec espaces déjà utilisé
- **WHEN** un compte existe avec le courriel `alice@example.com`
- **AND** un visiteur soumet le formulaire d'inscription avec le courriel « ␠alice@example.com␠ »
- **THEN** aucun compte n'est créé
- **AND** la page d'inscription affiche « Le courriel est déjà utilisé »

#### Scenario: Courriel d'un compte supprimé
- **WHEN** Alice, inscrite avec `alice@example.com`, a supprimé son compte
- **AND** un visiteur s'inscrit avec `alice@example.com`
- **THEN** un nouveau compte est créé, sans les contacts, outils ni prêts de l'ancien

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

### Requirement: Connexion
Le système SHALL ouvrir une session pour l'utilisateur qui soumet sur `/login` son courriel et un
mot de passe valides, puis le rediriger vers la page du site qu'il demandait avant la connexion, ou
vers la page d'accueil. Seul un chemin du site MUST être suivi : une adresse vers un autre site mène à
l'accueil. Le courriel est comparé sans égard
à la casse ni aux espaces autour. La réponse à des identifiants invalides MUST NOT révéler, ni par
son contenu ni par son délai, si le courriel a un compte ; elle réaffiche le courriel saisi, jamais
le mot de passe. Un compte supprimé MUST NOT ouvrir de session.

#### Scenario: Identifiants valides
- **WHEN** un utilisateur soumet son courriel et son mot de passe corrects
- **THEN** il est redirigé vers `/`
- **AND** les requêtes suivantes le reconnaissent comme connecté

#### Scenario: Casse et espaces du courriel
- **WHEN** Alice, inscrite avec `alice@example.com`, soumet « ␠Alice@Example.COM␠ » et son mot de passe
- **THEN** elle est connectée

#### Scenario: Identifiants invalides
- **WHEN** un visiteur soumet un courriel inconnu ou un mot de passe erroné
- **THEN** aucune session n'est ouverte
- **AND** la page de connexion affiche « Le courriel ou le mot de passe est invalide », sans préciser lequel
- **AND** le champ du courriel contient le courriel saisi et celui du mot de passe est vide

#### Scenario: Nom inconnu indiscernable d'un mauvais mot de passe
- **WHEN** un visiteur soumet un courriel inconnu, puis un courriel existant avec un mot de passe erroné
- **THEN** les deux réponses sont identiques, au courriel réaffiché près
- **AND** dans les deux cas, le mot de passe soumis passe par la même vérification de hachage

#### Scenario: Nom d'utilisateur refusé
- **WHEN** un visiteur soumet `alice` au lieu de son courriel
- **THEN** aucune session n'est ouverte et la page affiche « Le courriel ou le mot de passe est invalide »

#### Scenario: Compte supprimé
- **WHEN** Alice a supprimé son compte et soumet son ancien courriel et son ancien mot de passe
- **THEN** aucune session n'est ouverte
- **AND** la page affiche « Le courriel ou le mot de passe est invalide », comme pour un courriel inconnu

#### Scenario: Retour à la page demandée
- **WHEN** un visiteur ouvre `/preferences`, est mené à la connexion et soumet des identifiants valides
- **THEN** il est redirigé vers `/preferences`

#### Scenario: Page demandée gardée après un échec
- **WHEN** un visiteur mené à la connexion depuis `/preferences` se trompe de mot de passe, puis réussit
- **THEN** il est redirigé vers `/preferences`

#### Scenario: Adresse d'un autre site refusée
- **WHEN** la connexion porte comme page demandée `https://x`, `//x`, `/\x` ou un chemin qui contient une tabulation
- **THEN** l'utilisateur est redirigé vers `/`

### Requirement: Déconnexion
Le système SHALL fermer la session de l'utilisateur sur une requête `POST /logout`, effacer le cookie
persistant de cet appareil, puis le rediriger vers la page de déconnexion avec le message « Vous êtes
déconnecté ». La déconnexion MUST NOT être possible par une requête `GET`.

#### Scenario: Déconnexion d'un utilisateur connecté
- **WHEN** un utilisateur connecté envoie `POST /logout`
- **THEN** il est redirigé vers `/logged-out`, qui affiche « Vous êtes déconnecté »
- **AND** les requêtes suivantes le traitent comme un visiteur

#### Scenario: Déconnexion d'un utilisateur resté connecté
- **WHEN** Alice, connectée case cochée, envoie `POST /logout`
- **THEN** la réponse efface le cookie persistant
- **AND** 31 minutes plus tard, le navigateur est traité comme un visiteur

#### Scenario: Déconnexion sans session
- **WHEN** un visiteur non connecté envoie `POST /logout`
- **THEN** il est redirigé vers `/logged-out` sans erreur

#### Scenario: Requête GET refusée
- **WHEN** un client envoie `GET /logout`
- **THEN** le système répond 405
- **AND** une session ouverte reste ouverte

### Requirement: Page de déconnexion
Le système SHALL servir sur `GET /logged-out` une page qui confirme la fin de la session, avec un
lien vers la connexion. Message : « Vous êtes déconnecté » par défaut ; pour le motif `inactivity`,
« Votre session a expiré après N minutes d'inactivité », N étant la durée d'expiration en vigueur ;
pour le motif `account-deleted`, « Votre compte a été supprimé » ; pour le motif `all-devices`,
« Tous vos appareils ont été déconnectés ».
Un utilisateur encore connecté MUST y être redirigé vers `/` sans être déconnecté.

#### Scenario: Page après une déconnexion
- **WHEN** un visiteur ouvre `/logged-out`
- **THEN** la page affiche « Vous êtes déconnecté » et un lien vers `/login`

#### Scenario: Page après une expiration
- **WHEN** un visiteur ouvre `/logged-out?reason=inactivity`
- **THEN** la page affiche « Votre session a expiré après 30 minutes d'inactivité » et un lien vers `/login`

#### Scenario: Page après la suppression du compte
- **WHEN** un visiteur ouvre `/logged-out?reason=account-deleted`
- **THEN** la page affiche « Votre compte a été supprimé » et un lien vers `/login`
- **AND** elle n'affiche pas « Vous êtes déconnecté »

#### Scenario: Page après la déconnexion de tous les appareils
- **WHEN** un visiteur ouvre `/logged-out?reason=all-devices`
- **THEN** la page affiche « Tous vos appareils ont été déconnectés » et un lien vers `/login`

#### Scenario: Durée affichée selon la configuration
- **WHEN** la durée d'expiration est configurée à 15 minutes et un visiteur ouvre `/logged-out?reason=inactivity`
- **THEN** la page affiche « Votre session a expiré après 15 minutes d'inactivité »

#### Scenario: Motif inconnu
- **WHEN** un visiteur ouvre `/logged-out?reason=autre`
- **THEN** la page affiche « Vous êtes déconnecté »

#### Scenario: Utilisateur encore connecté
- **WHEN** un utilisateur connecté ouvre `/logged-out?reason=inactivity`
- **THEN** il est redirigé vers `/`
- **AND** il reste connecté

### Requirement: Expiration par inactivité
Le système SHALL fermer automatiquement une session restée 30 minutes sans requête. Chaque requête
d'un utilisateur connecté MUST repousser l'expiration de 30 minutes. L'expiration MUST être vérifiée
par le serveur, y compris pour un cookie de session réutilisé après ce délai. Un appareil qui porte
le cookie persistant de « Rester connecté » rouvre une session sans nouvelle connexion.

#### Scenario: Session inactive expirée
- **WHEN** un utilisateur connecté sans cocher « Rester connecté » envoie une requête plus de 30 minutes après sa dernière requête
- **THEN** il est traité comme un visiteur

#### Scenario: Activité qui prolonge la session
- **WHEN** un utilisateur connecté envoie une requête toutes les 20 minutes pendant une heure
- **THEN** il reste connecté à chaque requête

### Requirement: Avis d'expiration dans le navigateur
Une page servie à un utilisateur connecté sans cookie persistant SHALL, 30 minutes après son
chargement sans autre navigation, amener le navigateur sur `/logged-out?reason=inactivity` sans
action de l'utilisateur. Une page servie à un utilisateur resté connecté MUST NOT le faire. Ce
comportement MUST fonctionner sans JavaScript.

#### Scenario: Page laissée ouverte
- **WHEN** un utilisateur connecté sans cocher « Rester connecté » laisse une page ouverte 30 minutes sans naviguer
- **THEN** le navigateur affiche la page de déconnexion avec « Votre session a expiré après 30 minutes d'inactivité »

#### Scenario: Activité dans un autre onglet
- **WHEN** une page reste ouverte 30 minutes dans un onglet pendant que l'utilisateur navigue dans un autre onglet
- **THEN** l'onglet inactif revient sur `/`
- **AND** l'utilisateur reste connecté

#### Scenario: Page servie à un utilisateur resté connecté
- **WHEN** Alice, connectée case cochée, ouvre une page du site
- **THEN** la page ne déclenche aucune redirection d'expiration

#### Scenario: Page servie à un visiteur
- **WHEN** un visiteur ouvre une page du site
- **THEN** la page ne déclenche aucune redirection d'expiration

### Requirement: Pages connectées non mises en cache
Toute réponse servie à un utilisateur connecté MUST interdire sa mise en cache par le navigateur,
pour qu'après une déconnexion ou une expiration, le retour arrière ne réaffiche aucun contenu
réservé à l'utilisateur connecté.

#### Scenario: En-tête pour un utilisateur connecté
- **WHEN** un utilisateur connecté ouvre une page du site
- **THEN** la réponse porte l'en-tête `Cache-Control: no-store`

#### Scenario: Pages de visiteur cachables
- **WHEN** un visiteur ouvre la page de connexion ou de création de compte
- **THEN** la réponse ne porte pas `Cache-Control: no-store`

#### Scenario: Retour arrière après déconnexion
- **WHEN** un utilisateur se déconnecte puis utilise le bouton « Précédent » du navigateur pour revenir à l'accueil
- **THEN** le navigateur redemande la page au serveur
- **AND** il est redirigé vers la page de connexion

### Requirement: Protection du cookie de session
Le cookie de session et le cookie persistant de « Rester connecté » MUST être inaccessibles au
JavaScript de la page et MUST NOT être envoyés lors d'une requête `POST` émise depuis un autre site.

#### Scenario: Attributs du cookie
- **WHEN** le système ouvre une session à la connexion
- **THEN** le cookie de session porte les attributs `HttpOnly` et `SameSite=Lax`

#### Scenario: Attributs du cookie persistant
- **WHEN** un utilisateur se connecte case cochée
- **THEN** le cookie persistant porte les attributs `HttpOnly` et `SameSite=Lax`

### Requirement: État de connexion dans la navigation
La barre de navigation SHALL afficher les liens « Connexion » et « Inscription » à un visiteur, et
le prénom suivi du nom de l'utilisateur avec un bouton « Me déconnecter » à un utilisateur connecté.

#### Scenario: Navigation d'un visiteur
- **WHEN** un visiteur ouvre une page du site
- **THEN** la navigation affiche « Connexion » et « Inscription »
- **AND** elle n'affiche pas « Me déconnecter »

#### Scenario: Navigation d'un utilisateur connecté
- **WHEN** Alice Tremblay, connectée, ouvre une page du site
- **THEN** la navigation affiche « Alice Tremblay » et le bouton « Me déconnecter »
- **AND** elle n'affiche ni « Connexion » ni « Inscription »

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

### Requirement: Rester connecté sur un appareil
La page de connexion SHALL offrir la case « Rester connecté sur cet appareil », décochée par défaut,
sous le mot de passe. Une connexion réussie case cochée MUST poser un cookie persistant qui reconnaît
l'utilisateur 30 jours après sa dernière requête, au-delà de l'expiration par inactivité ; chaque
requête de l'utilisateur ainsi reconnu repousse ce terme de 30 jours. Toute autre valeur du champ
vaut décochée. Le terme est appliqué par le navigateur seulement (ADR 0028).

#### Scenario: Case affichée décochée
- **WHEN** un visiteur ouvre `/login`
- **THEN** la page affiche la case « Rester connecté sur cet appareil », décochée

#### Scenario: Connexion case cochée
- **WHEN** Alice se connecte avec la case cochée
- **THEN** la réponse pose un cookie persistant qui expire dans 30 jours

#### Scenario: Reconnue après l'expiration de la session
- **WHEN** Alice s'est connectée case cochée et envoie une requête 31 minutes après sa dernière requête
- **THEN** elle est reconnue comme connectée
- **AND** la réponse repousse le terme du cookie persistant à 30 jours

#### Scenario: Activité qui prolonge le cookie persistant
- **WHEN** Alice, connectée case cochée, ouvre une page
- **THEN** la réponse renouvelle le cookie persistant pour 30 jours

#### Scenario: Connexion case décochée
- **WHEN** Alice se connecte sans cocher la case, puis ouvre plusieurs pages
- **THEN** aucune réponse ne pose de cookie persistant
- **AND** sa session expire après 30 minutes d'inactivité

#### Scenario: Navigateur partagé
- **WHEN** Bob s'est connecté case cochée dans un navigateur, puis Alice s'y connecte sans cocher la case
- **THEN** la réponse efface le cookie persistant de Bob
- **AND** 31 minutes plus tard, le navigateur est traité comme un visiteur, jamais comme Bob

#### Scenario: Valeur de case inattendue
- **WHEN** un visiteur soumet la connexion avec une valeur inattendue pour la case
- **THEN** il est connecté comme si la case était décochée

#### Scenario: Échec de connexion case cochée
- **WHEN** un visiteur soumet un mot de passe erroné avec la case cochée
- **THEN** aucun cookie persistant n'est posé
- **AND** la page de connexion réaffiche la case cochée

#### Scenario: Cookie persistant expiré
- **WHEN** le navigateur d'Alice n'envoie plus le cookie persistant, expiré, et que sa session a expiré
- **THEN** elle est traitée comme une visiteuse, sans message particulier

#### Scenario: Session ouverte avant le déploiement
- **WHEN** une session ouverte avant le déploiement de ce changement envoie une requête
- **THEN** elle reste ouverte

#### Scenario: Identifiant de session altéré
- **WHEN** une session porte un identifiant de compte d'un format inattendu
- **THEN** elle est traitée comme celle d'un visiteur, sans erreur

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
