# Design

## Context

Voir [proposal.md](proposal.md) ; décisions et sources dans [questions.md](questions.md) (numéros
entre parenthèses). Les changements 1 et 2 ont livré la file, le quota, le service, les préférences par
type, la priorité par type (`Kind.priority`, 2 réservé au résumé) et le travail quotidien du rappel
(`queue_reminders`, ADR 0034).

## Goals / Non-Goals

**Goals:** un résumé par période des outils ajoutés par les contacts, sans courriel vide ni doublon.

**Non-Goals:** lien par contact ; historique des résumés ; résumé d'autres évènements.

## Decisions

### Type et préférence (5, 6, 22)
Onzième type `tools_digest`, section « Contacts », libellé « Nouveaux outils de mes contacts », objet
« Nouveaux outils de vos contacts », `priority=2`. Colonne `notification_preference.frequency
varchar(10) NULL`, `CHECK (frequency IN ('daily', 'weekly'))`, lue `weekly` quand elle manque.
`set_enabled(..., frequency=None)` ne l'écrit que si elle est fournie. Jour de la semaine :
`user.id % 7`, 0 = lundi (`date.weekday()`), affiché dans l'option « Chaque semaine (le lundi) ».

### Fenêtre (11, 12, 18 ; ADR 0035)
`notification_preference.digest_since timestamptz NULL` : début de la prochaine période. `set_enabled`
le pose à `now()` quand l'interrupteur passe de désactivé (ou absent) à activé, dans l'`ON CONFLICT`
(`CASE WHEN NOT notification_preference.enabled AND excluded.enabled …`) ; sinon il ne le touche pas.
Ni `updated_at` (réécrit à chaque enregistrement) ni la file (purgée après 7 jours) ne conviennent.

### Inscription (13, 14, 15 ; ADR 0035)
`queue_digests()` est appelé par `run_pass` après `queue_reminders`, à partir de 8 h du site. Pour
chaque préférence `tools_digest` active, compte confirmé et non supprimé, due (quotidienne, ou
hebdomadaire dont le jour `user.id % 7` est passé depuis `digest_since`, ce qui rattrape un jour
manqué) et dont `digest_since` précède la fin de période (minuit du site, aujourd'hui) : dans une transaction, `SELECT digest_since … WHERE digest_since <
fin FOR UPDATE` (un second passage attend, puis ne trouve plus rien), `UPDATE … SET digest_since =
fin`, puis, s'il y a au moins un outil dans [`digest_since`, fin) : une ligne `tools_digest` qui
attend pour ce compte, dont `period_end` égale le début de la nouvelle période (pas de pause entre
elles) et dont `next_attempt_at` est passé (ni en cours d'envoi ni en attente de réessai), voit son
`period_end` passer à la fin ; sinon une ligne est inscrite avec `period_start` et `period_end`.
Une période vide avance quand même `digest_since`.

### Rendu et abandon (7, 8, 9, 10, 16, 17)
Outils : `catalog._visible(destinataire)` et `Tool.created_at` dans [`period_start`, `period_end`), du
plus récent au plus ancien ; au plus 20 lignes « nom — prénom nom », puis « et N autres ». Dans les
noms, les espaces et caractères de contrôle sont ramenés à un espace et les caractères de format
retirés (inversion bidirectionnelle, caractères « tag » : un drapeau de région devient un drapeau
noir), sauf les liants U+200C et U+200D des emojis et des écritures. `_deliverable` abandonne la ligne si la
liste est vide. Lien vers `tools.find` avec `sort=added-desc`. `_send_next` étend sa garde de nuit au
résumé.

### Schéma (21 ; ADR 0007, 0035)
Une révision additive : `frequency` (+ `CHECK` nommé), `digest_since`, `outgoing_email.period_start` et
`period_end`, tous nullables ; `downgrade` qui les retire ; `test_schema.py`, `docs/schema.md`.

## Risks / Trade-offs

- Un outil réparé ou restauré après la fin de la période où il a été ajouté ne paraît dans aucun
  résumé.
- Un résumé en échec après trois tentatives est perdu, comme les autres avis ; sa période est passée.
- Retour arrière vers le changement 2 : les résumés en attente y restent et partent au retour ; un lien
  de résumé ouvert sous le changement 2 affiche « Ce lien n'est pas valide ».
- Volume : un résumé par compte au plus par jour ; priorité la plus basse, il attend le lendemain si
  le quota est atteint.
- Limites non vérifiables par un test : réception réelle dans les messageries.
