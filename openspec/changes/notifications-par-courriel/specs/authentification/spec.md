## MODIFIED Requirements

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
