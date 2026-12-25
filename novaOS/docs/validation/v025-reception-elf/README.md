# v0.25.0 — Réception des six ELF après programmation OEM

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Segments et SHA-256](segments.json) · [Mesures](mesures.json)

**Réception limitée aux scénarios exécutés.** Les douze ELF reconstruits reproduisent les empreintes brutes archivées et les dix versions dépouillées reproduisent les leurs. L’archive antérieure contenait des empreintes, sans les octets ELF. Les fichiers de cette réception sont de nouvelles constructions, conservées séparément. Seul `modele.elf` est identique entre révisions. La qualification hôte du [mandat 2](../v025-programmation-oem/README.md) reste acquise dans sa portée.

## Entrées et attribution

Témoin puis candidat mesuré. La pointe documentaire `b1066bc96943259a2795ada759b64ce464e5bea2` ajoute huit fichiers de rapport, sans changer l’assemblage testé. Les deux reçus correspondent octet pour octet aux archives. Un seul des neuf verrous change, NovaKernel.

| NovaOS | NovaKernel |
|---|---|
| `75660c0872477d5db949e64617e9b04d4b05af7f` | `ecffd2ac6f36e5bd0c86c276f683efe614f26202` |
| `71ef01bc2332e98efe9422043973636f9819fe10` | `a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3` |

NovaDrivers `e166f119f2294446e3767ccb8ce14d7d8847be97` · NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`.

Préfixes des empreintes brutes et nombre d’octets différents à position fixe dans les segments. Pour les cinq noyaux, les quatre PT_LOAD sont RW, RX, R, RW dans cet ordre. Les deux RW restent identiques. Pour le modèle, les trois segments sont identiques. Le type, l’ISA, l’entrée, les offsets, les adresses virtuelles et physiques, les tailles fichier et mémoire, les permissions et l’alignement restent identiques par paire. Les dix dépouillements préservent les segments chargés de leur propre ELF.

| Produit | SHA-256 témoin → candidat | RX | R | Sites de source |
|---|---|---:|---:|---:|
| modele.elf | 3398651977e4 → 3398651977e4 | 0 | 0 | 0 |
| arm | e4a9ffce3dd5 → 948077a0fb6c | 0 | 58 | 57 |
| x86 | 100068ebcdd7 → 50a16639586e | 3 227 | 66 | 64 |
| q35 | 8bf3c90ceabd → 51176ac17601 | 0 | 134 | 100 |
| live-admission-a8 | 0934ec6da274 → 13d11f9c9ca2 | 4 129 | 66 | 64 |
| photo-decodeurs | fd1a84be5922 → 115d3074d5ba | 4 077 | 66 | 64 |

- **Lecture seule.** Les 349 sites modifiés se décomposent en enregistrements chemin, longueur, ligne et colonne. Seule la ligne change. En comparant les objets Git, chaque ligne pointée avant et après est textuellement identique. Décalages observés dans `sched/process/ipc/mod.rs` (+8), `hardware/physical_dma/natif.rs` (+246) et `hardware/physical_dma/port_oem.rs` (+34). Les références de source sont observables, notamment par le profilage et les diagnostics de panique (`sched/gate.rs`, `sched/profile.rs`, `main.rs`). Aucun effacement de ces écarts. La concordance des sites ne démontre ni l’inaccessibilité de ces données ni l’identité de tous les résultats.
- **Code.** Dans x86, `Recu::annuler_pour` et `Unite::verifier` changent d’ordre. Dans les deux profils passifs, `Memory::release_page` et `Memory::allocate_page` changent également d’adresse. Les étendues des fonctions sont conservées. Après rapprochement par symbole et rang, chaque instruction différente conserve ses octets hors déplacement relatif de 32 bits. Les cibles décodées correspondent, y compris les accès RIP suivis d’un immédiat. Appels et accès RIP respectifs, x86 32 et 6, live-admission-a8 76 et 14, photo-decodeurs 53 et 14. La comparaison brute précède ce rapprochement. Aucune normalisation du fichier. Aucun changement de logique identifié dans ces différences. Les références indirectes, les adresses observables, les diagnostics et les chemins non exécutés limitent la conclusion.
- **Attribution.** Les deux révisions construites au même emplacement ont reproduit les empreintes du premier couple. Aucune dérive observée dans ces conditions. Le classement des fonctions varie entre les deux révisions. Ces mesures n’isolent pas une cause interne au compilateur. L’avertissement rust-objcopy/libLLVM est commun et le passage explicite par llvm-objcopy a réussi.

## Exécutions invitées

Douze démarrages sous QEMU 11.1.4 TCG à 384 Mio, dix Q35 et deux ArmVirt, en série. Les empreintes chargées commencent par `948077a0fb6c` pour arm, `3a78ed4e514d` pour x86 et `085f9e5fc967` pour les huit cas q35. NET4 utilise `7cd52c8f1397` sur Q35 et `1a60f7ea7035` sur ArmVirt. Magasins inactifs, contrôles PK, KEK, db, dbx par démarrage et retrait sous verrou. Les noyaux x86 chargés sont les versions dépouillées contrôlées. ArmVirt GICv2 charge le produit brut.

- **arm et x86 ordinaires.** Un démarrage chacun avec `smp-test`, un vCPU, deux acteurs IPC, 1 000 tours et rendez-vous final. Aucun résultat multicœur ou Ethernet déduit de cette épreuve.
- **q35, 82574L émulé.** Deux générations dans chacun de `multi-msi`, `multi-msix`, `multi-reprise` et `multi-neuf`. Deux rendus de huit cadres par scénario, huit cadres communs dans reprise et huit nouveaux dans neuf. Dans `retard`, une attente purgée, dette conservée, aucun rendu des huit cadres et réadmission refusée. Le pair et les descripteurs sont contrôlés séparément. La réserve historique MSI 3/4 reste inexpliquée.
- **q35, suite longue.** ARP, NDP, IPv4/IPv6, écho, DHCPv4/v6, DNS, UDP et TCP sur le pair local. Sur 930 trames capturées, 611 TX soldés, 608 livrés après filtrage volontaire des rangs 7, 8 et 25, 319 RX indépendants via PORTAL 6. Le dernier avis TX relève 1 133 IRQ, puis le dernier DD RX 1 135. Les 1 135 remappages sont un total de ce scénario, sans règle de bijection générale. Le contrôle terminal réussit.
- **NET4 séparé.** Q35 Ring 3 et ArmVirt EL0 avec `ethernet-net4-ram` et l’acteur intégré. Par ISA, dix cycles de 410 TX et 404 RX, IPv4/IPv6, DHCP, DNS, UDP et TCP. Le lecteur a contrôlé 8 140 récoltes et rejeté hors ligne 793 mutations NET4, 30 d’isolation, 54 de pages et 20 de notifications. Ces deux ELF ont d’autres empreintes. Ils ne qualifient pas les profils ordinaires par substitution.
- **Profils passifs.** Construction et analyse seulement. Contrôle statique de pile photo-decodeurs, 76 264 octets hors registres sauvegardés. Incidence en exécution non exclue pour les deux. Modèle ELF identique, sans nouveau démarrage propre. Pas de rejeu mémoire au-delà de 384 Mio, aucune modification d’allocation ou de conversion dans cette réception, aucune mesure de pression.

## Rectification de l’attribution de stockage

Pour les cinq démarrages Ethernet, `bail_q35.profil` traduit `retard` en `multi-piloteperdu`. Les profils, le lanceur contrôlé `banc.py::executer` et son adaptation Foundation établissent les arguments ci-dessous. Le journal de ces cinq cas conserve les profils et les compteurs, sans copie complète de argv.

```text
-machine q35,accel=tcg,smm=on,sata=off
-device virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=
-device virtio-blk-pci,id=stockage,addr=08.0,drive=donnees,disable-legacy=on,iommu_platform=on,romfile=
```

Le canari `sata.raw` à 06.0 et le témoin actif en lecture à 08.0 sont **VirtIO-blk**. Compteurs du canari et du support de démarrage inchangés, aucune écriture ni FLUSH supplémentaire du témoin. Les relevés finaux donnent 270 lectures pour multi-msi, 273 pour multi-msix, 272 pour multi-reprise, 273 pour multi-neuf et 134 pour retard. Les domaines et routes du voisin ont été suivis aux jalons.

**Erratum ciblé FR/EN.** L’expression « témoin SATA » dans [titulaire, ligne 33](../v025-titulaire-oem/README.md#L33) et [publication, ligne 36](../v025-publication-oem/README.md#L36) désigne en réalité VirtIO-blk. Les archives aux révisions `c8edb6746e5705c8f5b26d6c0ba07007c235b88e` et `59a6b165937af3fbe66654ea8c1fc71240ab8a7d` confirment chacune les trois profils reprise, neuf et retard et la même sélection des périphériques. Les résultats d’isolation et de comptabilité gardent cette portée. Les rapports historiques et leurs empreintes sont conservés.

Les profils distincts `sata` (ide-hd sur ide.0) et `nvme` (nvme à 06.0) refusent respectivement « AHCI herite actif » et « propriete NVMe non remise ». Zéro trame, zéro remappage, aucune prise, écriture ou commande FLUSH supplémentaire. Les lectures autonomes de [PCIe lot 2](../v025-pcie-autonome/README.md) restent à NovaOS `b20858a0a8deb0161288deecc7cae19ae0a8ea8a`, Kernel `8f20c7d3343b677b14e77ed3fcb4fbda40269d5c`. Leurs profils voisin-nvme/ahci avec suite-pcie sont distincts et n’ont pas été rejoués.

Aucun nouvel accès OEM, aucune preuve physique TGP/ALX, aucune levée des 70 refus ou du veto GM107. Mort entre consommation TX et DD et ancienne opération DMA/IRQ après scellement toujours hors preuve. Mandat 3 non engagé. A8 fermé, v0.25.0 ouverte.
