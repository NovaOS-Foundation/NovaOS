# Essais de la version 0.26.2

[English](essais-v0.26.2.en.md) · [Journal des versions](../../CHANGELOG.md) · [Essais de la 0.26.1](essais-v0.26.1.md)

État au 27 décembre 2026. QEMU ne remplace pas un essai sur une machine réelle.

## Essayé sur PC

Deux images d'essai, sur le Dynabook et sur le MSI. La seconde corrige `vi`.

| Partie | Dynabook | MSI GE62 |
|---|---|---|
| Noyau ordinaire, protection DMA, aucun accès refusé | réussi | réussi |
| Session `nsh` à l'écran, commandes tapées au clavier interne | réussi | réussi |
| Commandes lancées et terminées sans erreur, image 1 puis image 2 | 15 puis 4 | 12 puis 6 |
| `vi` en plein écran et `:wq!`, image 2 | réussi | réussi |
| Autre clé USB branchée pendant la session : bloquée | réussi | réussi |
| Journal déposé par `Ctrl+O` depuis la session, empreintes justes | réussi | réussi |
| Windows redémarre ensuite | réussi | réussi |

Le journal compte les commandes sans donner leur nom. L'affichage a été vérifié à l'œil.

Les images d'essai portaient encore le numéro 0.26.1 et l'option `etapes-ecran`, absente du noyau ordinaire.

## Non essayé sur PC

- le noyau publié, avec le numéro 0.26.2 et sans l'option d'essai ;
- `nsh` avec un clavier USB ;
- la liste des commandes une par une, et `exit` suivi d'une nouvelle session.

## Essayé sous QEMU

`novaOS/tests/session_pc.py` lit l'écran et tape au clavier, sur l'ISO et sur l'image de clé, avec le clavier interne puis un clavier USB.

| Partie | Résultat |
|---|---|
| Lire, compter, copier, déplacer, créer et supprimer des fichiers, tubes | réussi |
| `more` page par page, édition de la ligne et historique | réussi |
| `vi` : plein écran, flèches, toutes les formes de `:w`, `:x` et `:wq`, refus de remplacer | réussi |
| Avis USB pendant `vi`, avec et sans question | réussi |
| Quatre sessions de suite après `exit`, fichiers gardés, mémoire stable | réussi |

## Limites des essais

L'écran simulé fait 800 × 600. ARM garde son démarrage d'avant : son noyau a seulement été compilé, avec le contrôle de taille d'un programme de stockage neutralisé pour cet essai.
