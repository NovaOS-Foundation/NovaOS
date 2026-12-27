# `vi` 0.26.3 : enregistrer par-dessus un fichier existant

[Journal des versions](../../CHANGELOG.md) · [Essais](essais-v0.26.3.md) · [Utilisation de vi](vi-v0.16.2.md)

## Ce que fait chaque commande

| Commande | Fichier ouvert par `vi` | Autre fichier existant | Nom libre |
|---|---|---|---|
| `:w`, `:wq`, `:x` | remplacé | sans objet | créé |
| `:w!`, `:wq!`, `:x!` | remplacé | sans objet | créé |
| `:w nom` | remplacé si c'est lui | refusé, `vi` indique d'ajouter `!` | créé après `OUI` |
| `:w! nom` | remplacé si c'est lui | remplacé après `OUI` | créé après `OUI` |

Le fichier « ouvert » est celui que `vi` a lu ou enregistré en dernier. `nsh` retient son identité et sa révision. S'il a été modifié, supprimé ou recréé par un autre programme, `vi` annonce un conflit et n'écrit rien, même avec `!`. Le texte reste dans l'éditeur, à enregistrer sous un autre nom.

## Garantie

L'ancien fichier reste entier, sous son nom, jusqu'à ce que le nouveau soit complet sur le disque. Il n'est jamais supprimé d'abord.

1. NovaFS crée une copie privée dans le même répertoire, y écrit tout le texte et la synchronise.
2. Il vérifie que l'ancien fichier est toujours celui que `vi` connaît.
3. Il fait passer le nom de l'ancien au nouveau en une seule transaction.

Après une coupure, le nom donne donc l'ancien fichier entier ou le nouveau entier. Quand `vi` affiche « fichier enregistré », le nouveau est acquis. En cas d'erreur ou de disque plein, l'ancien reste et `vi` garde le texte.

## Limites

- Il faut assez de place pour l'ancien et le nouveau fichier à la fois.
- Une coupure pendant l'étape 1 peut laisser un fichier caché `.nova-copie-…` dans le répertoire. Aucune donnée n'est perdue. `cp` a la même limite.
- NovaFS écrit sa référence principale dans un seul secteur. Si le disque coupe l'écriture au milieu de ce secteur, NovaFS refuse de monter le volume au lieu de deviner. Cette limite vaut pour toute écriture, pas seulement pour celle-ci. Les deux versions restent sur le disque. [Audit](https://github.com/NovaOS-Foundation/NovaFS/blob/main/docs/novafs-p9-ancres-dechirees.md)
- Sur PC, le disque NovaFS est en mémoire : tout disparaît à l'arrêt.
- `cp` et `mv` refusent toujours un nom occupé.

## Droits

La portée `SELECT_REPLACE` du protocole de fichiers exige `TRAVERSE`, `ADD`, `REMOVE` et `FILE_WRITE` sur le répertoire. `nsh` la demande pour un seul nom et la retire dès la fin de l'enregistrement. L'éditeur, dans son processus isolé, ne peut ni la demander ni répondre `OUI` à la place de la personne. Le format du disque ne change pas.
