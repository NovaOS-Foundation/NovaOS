# Essais de la version 0.26.3

[English](essais-v0.26.3.en.md) · [Journal des versions](../../CHANGELOG.md) · [Essais de la 0.26.2](essais-v0.26.2.md)

État au 27 décembre 2026. QEMU ne remplace pas un essai sur une machine réelle.

## Essayé sur PC

Une image avec le noyau exact de cette version, sans option d'essai, démarrée une fois sur chaque PC.

| Partie | Dynabook | MSI GE62 |
|---|---|---|
| Enregistrer par-dessus un fichier existant avec `vi` | réussi | réussi |
| Windows redémarre ensuite | réussi | réussi |
| Journal déposé sur la clé | déposé, non relu | non déposé |

Résultats donnés par Théo, à l'œil. Le détail des commandes tapées n'a pas été relevé. Sur PC, le disque NovaFS est en mémoire : les coupures de courant n'y ont pas été essayées.

## Essayé sous QEMU

x86_64, disques à secteurs de 512 et de 4 096 octets.

| Partie | Résultat |
|---|---|
| Coupure à chaque écriture du disque pendant des enregistrements de `vi` : 565 écritures en 512 octets, 558 en 4 096 | chaque fichier entier, jamais antérieur à la version annoncée enregistrée |
| Reprise après coupure : ouvrir, modifier et enregistrer de nouveau | réussi |
| Disque plein | ancien fichier intact, texte gardé dans `vi` |
| Fichier de 4 Mio enregistré 44 fois, espace rendu à chaque fois | réussi |
| Fichier changé ou droit retiré pendant l'édition | refusé, rien d'écrit |
| `:w!` sur un autre fichier : `NON`, puis `OUI` | réussi |
| `cp` sur un nom occupé | toujours refusé |
| Session `nsh` à l'écran du PC, toutes les formes de `:w`, `:x` et `:wq` | réussi |
| Essais existants de `vi`, de `nsh` et des commandes | réussi |

Chaque coupure donne jusqu'à trois disques : tout ce qui précède est écrit, seule la dernière écriture est arrivée, ou elle est coupée entre deux secteurs. `novaOS/tests/vi_remplacement.py` rejoue ces essais.

## Non essayé

- `nsh` avec un clavier USB sur PC ;
- une vraie coupure de courant sur un disque physique ;
- une écriture coupée au milieu d'un secteur : NovaFS refuse alors de monter le volume, [limite connue](vi-v0.26.3.md#limites) ;
- ARM.
