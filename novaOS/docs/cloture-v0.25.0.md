# NovaOS v0.25.0 — Clôture sur le laboratoire QEMU

[English](cloture-v0.25.0.en.md)

**Décision MOA du 17 décembre 2026.** La v0.25.0 se clôt sur les preuves de laboratoire QEMU Q35 et ArmVirt. L’admission physique des contrôleurs Ethernet I219-V13 du Dynabook TECRA A50-J et E2400 du MSI GE62 6QC est reportée. A8 physique reste fermé. L’intégration dans `main` et le tag annoté `v0.25.0` restent soumis à la revue MOE des références ci-dessous et à la non-régression.

**Critère de clôture fixé par la MOA : le réseau fonctionne.** Sur l’arbre intégré, sous Q35 et ArmVirt, les recettes réseau doivent repasser : ARP/NDP, IPv4/ICMP et ICMPv6, UDP, TCP, `netctl` et routes statiques, ainsi que l’échange de trames du 82574L émulé. Aucun essai sur le Dynabook ni sur le MSI n’est requis.

## Références proposées

| Dépôt | Branche | Commit proposé | `main` au 17 décembre |
|---|---|---|---|
| NovaKernel | `codex/ethernet-pcie-v025` | `1125e002c50faa0c605ce2cf6ac429963b076989` | `f3efc891e01352b49225941d15b74cb28be73910` |
| NovaDrivers | `codex/ethernet-pcie-v025` | `af5747080584ada2f88130b2bdcec0f74b793dea` | `e362d17a641f6885f64853c5bf73e39f9bcebe25` |
| NovaNet | `codex/ethernet-pcie-v025` | `bf3f5920e43b8e17a1a4924e844ef6739a362742` | `2ec802c3eac30bafda509eaa32a383b2714567de` |
| NovaOS | `codex/ethernet-pcie-v025` | `e85ae807a73f7c14c0e988f791298dc86f08dd6c`, avant ce dossier | `93b81b25744ff3d19671fcdce50e243660ee3ce1` |

Dans chaque dépôt, `main` est un ancêtre de la branche proposée. NovaOS verrouille les révisions des composants et s’intègre en dernier.

## Périmètre qualifié en laboratoire

| Domaine | Résultat retenu | Pièces |
|---|---|---|
| Pile réseau, déjà dans `main` | IPv4/ICMP et ICMPv6 après ARP/NDP, UDP et TCP natifs, routes statiques, ports éphémères et commande `netctl` sur Q35 et ArmVirt. | [Socle](architecture-ethernet/socle-reseau.md) · [IPv4/ICMP](architecture-ethernet/ipv4-icmp.md) · [UDP](architecture-ethernet/udp-natif.md) · [TCP](architecture-ethernet/tcp-natif.md) · [Réseau configurable](architecture-ethernet/reseau-configurable.md) |
| Gestionnaire dynamique de pilotes | 4D : lancement d’un pilote VirtIO-net sélectionné en EL0 sur AArch64. 4E.1 : 768 reprises du gestionnaire et du lanceur, p95 de 19,94 ms pour une cible de 1 000 ms. 4F : groupe NIC dynamique sur Q35, avec le NVMe sous pilote et bail indépendants. | [4D](gestionnaire-pilotes/phase4d-v0.25.0.md) · [4E.1](gestionnaire-pilotes/phase4e1-v0.25.0.md) · [4F](gestionnaire-pilotes/phase4f-v0.25.0.md) |
| Ethernet PCIe émulé | 82574L sous Q35 : 12 verdicts attendus sur 12 avec le pilote Ring 3, le courtier et les applications de l’assemblage Foundation. | [82574L Q35](validation/v025-ethernet-q35/README.md) |
| Familles TGP et ALX représentées | Lien cuivre vérifié avant armement, 30 scénarios Q35. Dix trames IPv4 sur dix sous bail OEM. Lien automatique à 10, 100 et 1 000 Mbit/s. Sept vitesses sur les deux architectures. Renégociation NET4 sur Q35 et ArmVirt/GICv2. Réception autonome de NovaNet, 514 trames pour 513 émissions par modèle. | [Lien](validation/v025-lien-oem/README.md) · [Trames](validation/v025-trames-oem/README.md) · [Automatique](validation/v025-auto-oem/README.md) · [Vitesses](validation/v025-vitesses/README.md) · [Renégociation](validation/v025-renegociation/README.md) · [Réception](validation/v025-rx-libre/README.md) |
| Remise EFI et coexistence | Sous OVMF, deux remises fermées et quatre refus attendus sur six démarrages. 90 démarrages du profil fermé de désignation de l’enfant, quatre nominaux et 86 refus à la borne attendue. Un Child Ethernet en Ring 3 coexiste avec le bail du pilote NVMe. | [Remise OVMF](validation/v025-efi-reel/README.md) · [Enfant EFI](validation/v025-enfant-efi/README.md) · [Coexistence NVMe](validation/v025-coexistence-nvme/README.md) |

## Limites et éléments reportés

- **Matériel physique.** La décision du 11 décembre 2026 déclare les deux contrôleurs non admissibles. Les portes D1 à D5 restent ouvertes. Le 7 décembre, six démarrages passifs de diagnostic ont eu lieu sur le Dynabook et le MSI, avec 53 QR vérifiés sur 53. Aucune prise, aucune trame et aucun essai actif n’ont été réalisés sur un PC. [Admission](validation/v025-garanties-admission/README.md) · [Démarrages passifs](validation/v025-courtier-passif/physique.md)
- **Modèles.** Les contrôleurs TGP et ALX, leur lien et leur garde sont représentés en RAM. Aucun chiffre ne mesure un débit physique.
- **Décisions ouvertes.** Plusieurs pièces `v025-*` portent la mention « décision proposée à la MOE ». La revue statue sur leur maintien dans le périmètre intégré ou leur report.
- **Versions.** Comme pour les clôtures précédentes, le noyau et les commandes affichent 0.20.0. L’ABI native reste en v1, NovaFS en v0.9.13 P9 et l’image UTM distribuée en v0.17.0.

## Avant l’intégration

1. Revue MOE des références et du périmètre.
2. Non-régression réseau selon le critère ci-dessus, sur Q35 et ArmVirt, sous le verrou commun et la règle des magasins inactifs. Le poste du 17 décembre n’avait ni chaîne Rust ni QEMU.
3. Intégration dans `main` dans l’ordre NovaKernel, NovaDrivers, NovaNet puis NovaOS. Publication sans envoi forcé et vérification des SHA distants.
4. Tag annoté `v0.25.0` sur les références approuvées.

## Branches, réparations et sauvegardes au 17 décembre 2026

- **Tri.** Les 126 branches `codex/v025-*` étaient des variantes parallèles. Leur contenu est repris ou supplanté par le commit suivant de `codex/ethernet-pcie-v025`. 97 sont rangées sous `refs/archive/v025/` dans NovaOS (50) et NovaKernel (47). Les 29 autres restent en place : 27 sont extraites dans des worktrees Codex d’un autre poste et deux concernent NovaDrivers.
- **Branches locales.** NovaOS 18, NovaKernel 8, NovaDrivers 9, NovaNet 4. Chantiers actifs : `codex/ethernet-pcie-v025` dans les quatre dépôts, `codex/ethernet-debits-v030` dans NovaOS, `codex/rtc-aarch64-fenetre-1712` dans NovaKernel. Le dépassement de l’objectif tient aux 27 worktrees à contrôler sur leur poste.
- **Réparations.** NovaDrivers : l’arbre `1be768ac` et le commit `520ae355` sont reconstitués à l’identique depuis l’index du worktree, et deux fichiers sont importés depuis Time Machine. NovaNet : le commit `49ce1001` est importé depuis Time Machine, puis les deux greffes `refs/replace` sont retirées. `git fsck --connectivity-only` ne signale plus aucun objet manquant.
- **Sauvegardes.** `OS-archives/archivage-branches-v025-20261217/` contient un bundle complet par dépôt, les copies brutes antérieures des `.git` de NovaDrivers et NovaNet, `SHA256SUMS`, la liste des références archivées et celle des greffes retirées.
