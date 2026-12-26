# Essais de la version 0.26.0

[English](essais-v0.26.0.en.md) · [Journal des versions](../../CHANGELOG.md) · [Essais de la 0.25.3](essais-v0.25.3.md)

État au 26 décembre 2026. QEMU ne remplace pas un essai sur une machine réelle.

## Essayé sur PC

Deux images d'essai, avec un clavier USB externe. La seconde n'a servi que sur le MSI :

| Partie | Dynabook | MSI GE62 |
|---|---|---|
| Noyau ordinaire, protection DMA, tous les processeurs | réussi | réussi |
| Contrôleur USB pris par le pilote hors du noyau | réussi | réussi |
| Clavier accepté par le code à six chiffres | réussi | non pris au premier essai, réussi au second |
| Clavier accepté par `Ctrl+O` | non essayé | réussi |
| Saisie de texte au clavier USB | réussi | réussi |
| Refus des autres appareils | webcam et lecteur de carte | un appareil interne |

Sur le MSI, le code n'a pas été pris au premier essai. Le défaut ne s'est pas reproduit au second, sur le même port. **Sa cause reste inconnue.** `Ctrl+O` reste possible avec le clavier interne.

Les images d'essai contenaient l'option `etapes-ecran`, absente du noyau ordinaire.

## Non essayé sur PC

Ces parties n'ont été essayées que sous QEMU :

- plusieurs claviers à la fois, et l'attente après des codes faux ;
- `Ctrl+N` et `Ctrl+L` ;
- les hubs externes ;
- les dix attaques simulées : pilote hostile, pilote muet ou planté, fausses frappes, accès mémoire interdits ;
- le remplacement d'un pilote tombé ;
- le noyau ordinaire publié, sans option d'essai.

Un vrai appareil USB malveillant n'a jamais été essayé. ARM n'a pas de pile USB.
