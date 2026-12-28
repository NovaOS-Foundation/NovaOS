# Essais de la version 0.26.11

[English](essais-v0.26.11.en.md) · [Journal des versions](../../CHANGELOG.md) · [Protection DMA permanente](protection-dma-permanente.md) · [Essais de la 0.26.10](essais-v0.26.10.md)

Un seul changement dans le noyau : chaque carte d'une unité VT-d reçoit sa propre route d'interruption.

## Essayé sur PC

Le 29 décembre 2026, avec une image d'essai du même code, qui affichait encore 0.26.10. **Essais concluants** pour Théo. Relevé dans les journaux gardés sur la clé :

| PC | Démarrages | Contrôleurs USB | Interruption |
|---|---|---|---|
| Dynabook | 1 | `0068` et `00a0` | les deux ; avant, `00a0` n'en avait pas |
| MSI | 3 | `00a0` seul | oui, comme avant |

Aucun refus VT-d. Windows démarre toujours sur les deux PC. Ces démarrages complètent aussi les essais de la 0.26.10 sur le MSI :

- YubiKey inscrite, utilisée pour se connecter et pour rouvrir l'écran, y compris branchée dès le démarrage ;
- écran verrouillé quand la YubiKey est retirée, et après un temps sans frappe ;
- après `usb --unblock`, un clavier externe reste bloqué jusqu'à Ctrl+O, puis fonctionne.

Le premier enregistrement des comptes après un démarrage a pris 1,5 s sur les deux PC, contre 12 à 44 ms sinon. La clé USB elle-même est la cause probable, non prouvée.

## Essayé sous QEMU

x86_64, image de clé complète.

| Partie | Résultat |
|---|---|
| Deux contrôleurs USB sur la même unité VT-d, clé de démarrage sur l'un et clavier sur l'autre | les deux ont leur interruption ; un seul avec la 0.26.10 |
| Comptes, et ports USB bloqués | réussi |

Sur l'ordinateur de développement, les 119 essais de la bibliothèque VT-d vérifient aussi : table pleine, table modifiée, vidage perdu, et fermeture d'une route pendant que les autres servent.

## Non essayé

- la carte réseau et l'USB sur la même unité : pas de pilote réseau dans le noyau ordinaire ;
- sur PC, des appareils branchés sur les deux contrôleurs du Dynabook en même temps, sans relevé précis ;
- ARM, sans VT-d.
