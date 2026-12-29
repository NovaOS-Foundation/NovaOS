# Tâches planifiées de chaque utilisateur

[Journal des versions](../../CHANGELOG.md) · [Essais](essais-v0.26.8.md) · [Comptes](comptes-v0.26.5.md) · [Fichiers chiffrés](chiffrement-v0.26.7.md)

Chaque compte a sa table de tâches, écrite avec `crontab`. `cron` les lance, que ce compte soit connecté ou non. Le modèle est cronie 1.7.1, le cron de Fedora et de Red Hat. `man crontab`, `man 5 crontab` et `man cron` décrivent tout en français et en anglais.

## Utilisation

```text
crontab -e          modifier ses tâches
crontab -l          les afficher
crontab -r          supprimer toute la table
crontab fichier     remplacer la table par un fichier
crontab -T fichier  vérifier un fichier sans l’installer
cat /var/log/cron/lea
```

Une ligne donne cinq champs puis une commande, par exemple `*/15 * * * * touch passage`.

Les tâches passent dès que la clé USB est ouverte : au démarrage depuis la 0.26.9, avec Ctrl+O avant. Personne n’a besoin de se connecter.

## Comparaison avec cronie

**Identique** : même option, même contrôle, même message. **Adaptée** : même usage, résultat différent. **Impossible** : NovaOS n’a pas ce que l’option commande, et le dit.

| `crontab` | État | Dans NovaOS |
|---|---|---|
| `crontab fichier`, `crontab -` | identique | |
| `-l`, commentaires en couleur, `NO_COLOR` | identique | |
| `-r`, `-i`, `-T` | identique | |
| `-e`, `VISUAL`, `EDITOR`, question après une faute | adaptée | sans `/tmp` sur la clé, le fichier temporaire est dans le dossier personnel |
| copie de l’ancienne table dans `.cache/crontab/crontab.bak` | adaptée | le dossier `.cache` est créé s’il manque |
| `-u compte` | adaptée | réservée à un administrateur, et inscrite au journal de sécurité |
| `-V` | identique | affiche `cronie 1.7.1`, la version suivie |
| `-n`, `-c` | impossible | pas de grappe de machines |
| `-s` | impossible | pas de SELinux |
| `-x` | identique | comme un cronie compilé sans mise au point : option refusée |
| `cron.allow`, `cron.deny` | adaptée | absents : tous les comptes ont droit à `crontab`, choix de Théo |

| Format d’une table | État | Dans NovaOS |
|---|---|---|
| cinq champs, listes, plages, pas, noms des mois et des jours | identique | |
| `6~15` tiré au hasard | identique | |
| `@reboot` | adaptée | à la première ouverture de la clé après le démarrage |
| `@hourly`, `@daily`, `@midnight`, `@weekly`, `@monthly`, `@yearly`, `@annually` | identique | |
| jour du mois et jour de la semaine : l’un des deux suffit | identique | |
| `%` et `\%` | identique | |
| `-` devant la ligne, pour la rendre muette | identique | réservé à un administrateur, comme à root |
| `HOME`, `LOGNAME`, `USER`, `PATH`, autres variables | identique | |
| `CRON_TZ` | adaptée | l’horloge du PC est supposée en UTC |
| `RANDOM_DELAY` | identique | |
| `SHELL` | adaptée | `nsh` exécute toujours la commande |
| `MAILTO`, `MAILFROM` | adaptée | aucun courrier : la sortie va au journal du compte |
| changement d’heure de moins de trois heures | identique | |

| `crond` | État | Dans NovaOS |
|---|---|---|
| `-h`, `-V` | identique | |
| lancé une seconde fois | identique | refusé, le service tourne déjà |
| `-n`, `-f`, `-i`, `-m`, `-p`, `-P`, `-s`, `-c`, `-x` | impossible | `cron` démarre avec le PC et ne se règle pas |

## Différences à connaître

- **Commande.** `nsh` n’a pas la redirection `>`, et ses tubes sont limités.
- **Une tâche à la fois.** cronie les lance ensemble. Ici, chacune attend la précédente, et 64 au plus attendent pour chaque compte.
- **Commande sans fin.** Après dix minutes, elle est arrêtée si un autre compte a une tâche qui attend. Sans personne de connecté, une touche tapée lui laisse dix secondes. `logout` aussi. `nsh` arrête de lui-même un script après 1 024 pas.
- **Tailles.** 16 Kio par table, 128 Kio pour toutes les tables. La sortie est gardée jusqu’à 16 Kio par tâche.
- **Invite sans compte.** Elle s’interrompt pour laisser passer les tâches, puis revient sans ses variables ni son historique. Un programme ouvert à cette invite retarde les tâches.
- **Horloge.** Sans `CRON_TZ`, l’heure est celle de l’invite. Sur un PC réglé à l’heure locale, comme le fait Windows, ne pas utiliser `CRON_TZ`. Deux règles exceptionnelles manquent : Cuba jusqu’en mars 2027, Gaza et Hébron après 2036.
- **Journal.** Des lignes s’ajoutent à celles de cronie : `STATUS`, `LATE`, `STOPPED` et `NOT RUN`.
- **PC éteint.** Une échéance manquée est sautée, comme avec cronie.

## Sécurité

- Une tâche a les droits que son compte a au moment où elle démarre, jamais ceux d’un administrateur. Un compte suspendu ou supprimé n’en lance aucune.
- L’accès à la table d’un autre compte est refusé, dans les deux sens.
- Une donnée surprotégée reste fermée à toute tâche, même si un accord est en cours dans la session.
- Un dossier personnel chiffré n’est ouvert aux tâches de son propriétaire que pendant sa session.
- Une tâche ne peut changer ni les comptes, ni sa propre table.
- Le service `cron` est un processus isolé. Il dit qu’une tâche est due, et le noyau vérifie puis la lance.

**Limites.** Les tables et `/var/log/cron` ne sont pas chiffrés : qui prend la clé peut les lire. N’y mets aucun mot de passe. Une clé d’une version précédente n’est pas convertie : les comptes changent de format.

## Aussi dans cette version

- Windows+L et Ctrl+Alt+L verrouillent l’écran. Ctrl+L l’efface. `lock` ne change pas.
- Les pages de manuel ont une nouvelle présentation, et le français est la langue de départ à l’écran du PC. `export LANG=en` donne l’anglais.
- `vi` termine la dernière ligne par un saut de ligne, comme les autres `vi`. `crontab` refuse un fichier qui n’en a pas.
