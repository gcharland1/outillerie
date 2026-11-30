# Questions — résumé des nouveaux outils des contacts (changement 3 de 3)

Issue traitée : #65 « Recevoir des notifications par courriel », dernier des trois changements décidés au
tri : « Un contact ajoute un nouvel outil à sa liste », envoyé en résumé. Les changements 1
(`openspec/changes/archive/2026-11-29-notifications-par-courriel/`, ADR 0029 à 0033) et 2
(`openspec/changes/archive/2026-11-29-rappel-d-echeance-des-prets/`, ADR 0034) sont livrés. La PR
fermera #65.
Entrées : le dernier commentaire de tri de #65 (`understood`, 2026-11-27 19:55, « Tri »), les changements
1 et 2, puis quatre agents (code, specs et ADR, cas limites, antériorité).

| # | Question | Réponse | Source | Décidé par |
|---|----------|---------|--------|------------|
| 1 | Envoyer sans outil ? | Non : seulement s'il y a des outils, jamais « Aucun nouvel outil » | Tri | utilisateur |
| 2 | Fréquence ? | Quotidienne ou hebdomadaire au choix ; l'hebdomadaire part un jour fixe propre à chaque compte, réparti sur la semaine | Tri | utilisateur |
| 3 | Outils exclus ? | Un outil restauré ou remis en état ne compte pas | Tri | utilisateur |
| 4 | Par défaut ? | Désactivé, comme tout avis | Tri | utilisateur |
| 5 | Interrupteur et stockage de la fréquence | Onzième type `tools_digest`, sous-section « Contacts », libellé « Nouveaux outils de mes contacts », priorité 2 ; colonne nullable `notification_preference.frequency` avec `CHECK IN ('daily','weekly')`, sans `ENUM` ; choix sous l'interrupteur comme le délai du rappel ; valeur hors liste ignorée ; fréquence gardée à la désactivation et au désabonnement | Tri ; ADR 0007, 0032, 0034 ; `preferences.py:57-62` | convention |
| 6 | Jour de l'hebdomadaire | `user.id % 7`, 0 = lundi (`date.weekday()`), affiché dans Préférences (« Chaque semaine (le lundi) ») | Tri | convention |
| 7 | Nouvel outil | Ajouté dans la fenêtre (`Tool.created_at`) et visible du destinataire au moment de l'envoi (actif, pas « Hors d'usage », propriétaire contact) ; restauration et remise en état ne touchent pas `created_at`, donc exclues d'office ; même règle que « Nouveaux outils » de l'accueil | `models/tool.py:40` ; `catalog.py:248-258,369-374` ; spec `accueil` l.171-181 | convention |
| 8 | Retiré, « Hors d'usage », contact retiré ou compte supprimé avant l'envoi | Exclu au rendu ; sans outil restant, le résumé est abandonné | `catalog._visible` ; ADR 0029 (rendu à l'envoi) | convention |
| 9 | Créé « Hors d'usage » puis réparé dans la fenêtre ; créé, retiré et restauré dans la fenêtre | Compte : il est nouveau et visible à l'envoi ; réparé ou restauré après la fin de sa fenêtre, il ne paraît dans aucun résumé | Lecture du tri | convention |
| 10 | Outil d'un compte devenu contact pendant la fenêtre | Compte s'il a été ajouté dans la fenêtre, comme à l'accueil | spec `accueil` ; archive `2026-11-19-page-d-accueil/questions.md` l.14 | convention |
| 11 | Fenêtre et trace | Colonne nullable `notification_preference.digest_since` (début de la prochaine fenêtre) : posée au passage de désactivé à activé, avancée à la fin de la fenêtre à chaque échéance, même sans outil ; `updated_at` ne convient pas (réécrit à chaque enregistrement) et la file non plus (purgée après 7 jours) ; changer de fréquence ne perd ni ne double rien | Tri ; `notifications.py:27,122` ; `preferences.py:60-62` | convention |
| 12 | Pause (désactivé puis réactivé) | La fenêtre repart de la réactivation : les outils ajoutés pendant la pause ne sont pas envoyés | Tri (« depuis l'activation ») | convention (ajoutée) |
| 13 | Moment | À partir de 8 h, heure du site, comme le rappel, y compris retenu par le quota ; quotidien : dû chaque jour ; hebdomadaire : dû le jour du compte ; fenêtre close à minuit (heure du site) du jour d'envoi, ce qui rattrape un passage manqué et évite la course avec un outil en cours d'ajout | ADR 0034 ; `catalog.recent_since` | convention (ajoutée) |
| 14 | Au plus un par période | Lecture `FOR UPDATE … WHERE digest_since < fin`, avancée de `digest_since` et mise en file dans la même transaction : un second passage attend, puis ne trouve plus rien | Inferred ; motif de l'ADR 0034 | convention |
| 15 | Résumé retenu (quota, réessai) quand le suivant est dû | La ligne en attente voit sa fin de fenêtre repoussée au lieu d'une seconde ligne ; aucun outil perdu ni doublé | Motif `enqueue` (`notifications.py:210-216`) | convention |
| 16 | Ligne de file | Colonnes nullables `outgoing_email.period_start` et `period_end` ; la liste est rendue à l'envoi | ADR 0029 (ids seulement) | convention |
| 17 | Contenu | Objet fixe « Nouveaux outils de vos contacts » ; une ligne par outil « nom — prénom nom », du plus récent au plus ancien, au plus 20, puis « et N autres » ; lien vers « Trouver un outil » trié par ajout ; pied commun ; ni description, ni adresse, ni téléphone ; espaces et caractères de contrôle d'un nom ramenés à un espace, caractères de format retirés sauf les liants | Spec « Contenu d'un avis » ; accueil (« Voir plus ») ; cas limites | convention (ajoutée) |
| 18 | Activation | Le premier résumé ne couvre que la période depuis l'activation : la règle « activation tardive » vaut aussi pour lui | Spec `notifications-par-courriel` l.12-14 ; Tri | convention |
| 19 | Retour arrière vers le changement 2 | Colonnes nullables ignorées par l'ancien code ; résumés laissés en attente ; un lien de résumé ouvert sous le changement 2 est « pas valide » (limite acceptée) | ADR 0007, 0017 ; `notifications.py:258,295` | convention |
| 20 | Specs touchées | Deltas `notifications-par-courriel` (résumé ajouté ; MODIFIED : objet et ordre d'envoi, destinataire et activation, limite de 24 h, quota, contenu) et `preferences` (section, défauts, enregistrement) ; rien dans `outils-des-contacts`, `inventaire`, `contacts` | Specs principales | convention |
| 21 | ADR | 0035 « Résumé des nouveaux outils des contacts », complète 0029, 0032 et 0034 | `docs/decisions/README.md` | convention |
| 22 | Fréquence présélectionnée à l'activation | Hebdomadaire (« Chaque semaine »), lue ainsi quand rien n'est enregistré | Réponse de l'utilisateur (session du 2026-11-30) | utilisateur |
