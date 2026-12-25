# Essais de la version 0.25.3

[English](essais-v0.25.3.en.md) · [Journal des versions](../../CHANGELOG.md) · [Protection DMA](protection-dma-permanente.md) · [Clôture de la 0.25](cloture-v0.25.0.md)

État au 25 décembre 2026. QEMU ne remplace pas un essai sur une machine réelle.

Les corrections de clôture du même jour ne changent ni le noyau ni les programmes x86_64 essayés ci-dessous. Elles concernent ARM et les laboratoires réseau, essayés sous QEMU seulement. [Tableau des essais](cloture-v0.25.0.md#essais-du-25-décembre-2026-sous-qemu)

## Essayé sur PC

| Partie | Dynabook | MSI GE62 |
|---|---|---|
| Protection DMA permanente | réussi | réussi |
| Journal sur clé USB | réussi | réussi |
| Masquage de l'IOAPIC | effet non affiché | réussi |
| Noyau ordinaire, huit processeurs et clavier | réussi | **non essayé sur PC** |
| Trames de laboratoire de la carte réseau I219 | réussi | **non essayé sur PC** |

L'image du Dynabook contenait aussi l'option `etapes-ecran`, absente du noyau publié.

## Non essayé sur PC

Ces parties n'ont été essayées que sous QEMU :

- les refus de `SYSCALL_FILTER` et de `RANDOM_FILL` ;
- le blocage d'une carte hostile ou branchée à chaud, par exemple sur un port Thunderbolt ;
- les échecs de masquage de l'IOAPIC ;
- le service Ethernet complet, dont NovaNet et les paquets NovaDrivers ;
- NovaAuth ;
- NovaFS et le stockage sur de vrais disques ;
- les programmes du SDK 0.2.1 et leurs threads. Sur ARM, une application faite avec ce SDK est maintenant refusée à la construction de l'image ;
- toute la version ARM (AArch64), jamais essayée sur une machine physique ;
- les noyaux compilés depuis les révisions publiées, dont le code est identique à celui des images essayées.
