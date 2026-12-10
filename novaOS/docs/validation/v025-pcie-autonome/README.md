# PCIe lot 2 · lectures autonomes après sortie UEFI

10 décembre 2026 · [English](README.en.md) · [Reproduction](reproduire.md) · [Proposition PCIe](roadmap.md) · [Mesures](mesures.json) · [Témoins](temoins.json)

**Reprise en lecture démontrée après une pause contrôlée**, séparément sur NVMe et SATA/AHCI émulés. Les services UEFI sont terminés. NovaKernel reconstruit les files, émet de nouvelles commandes, traite les interruptions et compare les données. Le banc reste terminal, mono-BSP, sans service bloc permanent. Aucune opération en vol n’est transférée entre propriétaires. A8 fermé, v0.25.0 ouverte.

[Empreintes des noyaux, applications EFI et traces mesurées](identites.json).

## Révisions et responsabilités

| Dépôt | Entrée | Révision mesurée |
|---|---|---|
| NovaOS | `4bfc690aa33b86c895271137e64657f04b949c1d` | `c35e55964afb4134a7911ac7976cf64718d09d21` |
| NovaKernel | `9cc9c69281eee7779f35d799af0bd381fbe0d322` | `8f20c7d3343b677b14e77ed3fcb4fbda40269d5c` |
| NovaDrivers | `b45d81074acc65425c54c52d57370d24b0d0ab0e` | identique |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | identique |

Seul le [verrou Kernel](../../../../components/novakernel.lock.json) avance, par trois enfants directs et sept chemins remplacés au total. SHA-256 du verrou `07a394404655e2f2f60bfa82c9aeb84760681fdaa113480a79d5f88c530bc763`. Aucun import supplémentaire. Les pièces de revue sont ajoutées ensuite. Les mesures restent attribuées à leur révision.

Dans NovaKernel, sous `novaOS/kernel/src`, `main.rs` conditionne le relais à la clôture du prêt RAM, à la sortie EFI, au scellement et aux tables attendues. `memory/firmware.rs` limite les nouvelles fenêtres superviseur aux pages NVS des files et données admises. `arch/x86_64/interrupts.rs` installe la porte 227 du seul profil. `hardware/mod.rs` vérifie fonction, BAR, capacités, repos, route, notification et réponse par transport. `hardware/driver_resources.rs` partage une série synchrone qui se bloque avant chaque tentative et ne se rouvre que sur validation. La clôture consomme la série. Elle ne délivre aucun droit de libération. Compteur u64 vérifié, refus avant transport en cas d’épuisement.

## Ce qui a réellement été exécuté

1. Sous Q35 TCG, OVMF et les gestionnaires du banc exécutent le [retrait précédent](../v025-pcie-voisins/README.md). Cinq secteurs 512 octets, LBA 8 à 12, sont lus avant la pause. Arrêt des moteurs, coupure de la maîtrise du bus et des notifications avant Limine. Le support de démarrage réside en RAM.
2. Après sortie EFI et transfert, le noyau autonome vérifie la remise et relit le secteur 12. Les bornes J puis K établissent le point de départ. Le courtier du banc agit en mode privilégié. Il conserve le domaine 3 de 00:06.0 et l’entrée de remappage 3 vers le vecteur 227 du BSP. Il réactive uniquement le transport fermé du banc. Aucun appel de service de démarrage après relais.
3. Le noyau lit les LBA 13 puis 14 dans deux plages distinctes préremplies avec A5. Le motif attendu à l’octet j est (19 × LBA + 7 × j) modulo 256. Le secteur 12 reste intact. Le [lecteur](relire.py) rapproche journal, descripteurs, données intégrales, traces VT-d, contrôleur, IRQ traitées, fin de commande et compteurs QMP aux bornes L et M. Au nominal le nombre de lectures passe de 5 à 6 puis 7 et les octets de 2 560 à 3 072 puis 3 584.
4. NVMe utilise deux commandes de création puis deux lectures sur NSID 1. Phase, CID, SQID, tête et statut sont relus. Quatre notifications MSI-X sont traitées. AHCI utilise deux READ DMA EXT sur le port 0. Le noyau contrôle CI, erreurs, FIS et nombre d’octets. Deux MSI sont traitées. En fin nominale les moteurs sont de nouveau arrêtés.
5. Les deux EDU restent distincts. La cible retirée perd son domaine et sa route. Le voisin 00:05.0 garde domaine 2, vecteur 226 et témoin mémoire. Les tables et acquittements sont comparés aux bornes, les transactions observées dans la trace du moteur. Une seconde unité logique sur **le même contrôleur** (NSID 2 ou port 1) reste sans E/S. Empreintes initiales et finales des fichiers identiques, compteurs de lecture du voisin, d’écriture et de FLUSH nuls aux bornes, y compris avec calque SATA. Cela ne qualifie ni une charge concurrente de stockage ni deux contrôleurs actifs simultanément.

La maîtrise du bus est déjà permise au tout début du profil EFI. La preuve commence avec la garde du banc et ne remonte pas aux premières allocations du firmware. Les deux témoins Ethernet sont arrêtés par le superviseur après observation, avec SIGTERM consigné. Les démarrages de stockage se terminent par la sortie privée Q35.

## Résultats sur la révision mesurée

26 démarrages du nouveau profil, dont 13 par transport. Un nominal à chacune des six tailles (384 Mio, 4, 16, 32, 64 et 128 Gio), cinq interruptions ou erreurs et deux refus préalables à 384 Mio par transport. Les grandes tailles exercent l’adressage du banc fixe sans mise sous pression de toute la RAM. La seconde commande de lecture est la cible des incidents ci-dessous.

| Cas | Observation indépendante et décision |
|---|---|
| n · nominal | Deux lectures validées, moteurs parqués. Quatre tentatives validées sur NVMe en comptant les deux créations, deux sur AHCI. |
| e · erreur | LBA 16 384 hors du volume de 8 Mio. Une lecture invalide au compteur, aucune donnée acceptée. NVMe renvoie une erreur dans la CQ. AHCI signale TFES et conserve CI actif. Sur ce parcours AHCI trois remappages après relais et deux IRQ traitées. Cause de l’écart non établie. |
| m · IRQ absente | Masquage volontaire à la source. Les données et la complétion sont visibles sans seconde notification de lecture dans l’intervalle. Refus. |
| d · délai | Débit de lecture limité par QEMU à 512 octets/s. À l’échéance, aucune complétion reconnue et premier mot A5A5A5A5. Ensuite le secteur entier apparaît et le premier mot vaut 1F18110A en petit-boutiste. NVMe présente CSTS=2 sans nouvelle CQ valide. AHCI présente la cause de fin avec CI retombé. Les pauses QMP peuvent faire progresser le backend. Impossible de dater exactement la transaction par rapport à la coupure de maîtrise du bus. |
| s · interruption de service | Abandon injecté après notification réelle, avant consommation de la réponse. Le code de stockage est dans le noyau. Aucun processus pilote de stockage distinct n’a été tué. |
| c · intégrité | Dernier octet du secteur 14 volontairement différent. La commande aboutit et la comparaison refuse les données. |
| EFI 11 et 15 | Trois associations persistantes malgré le succès EFI, ou dernier WAIT absent malgré des indices égaux. Aucune commande autonome, aucune borne K. |

Dans les cinq incidents, seule la première lecture est validée. Le noyau coupe les nouvelles soumissions, masque les notifications et conserve les pages, files, traductions et réservations. PCI Command relu à 0x402. Aucun recyclage, même au nominal. La temporisation de 250 millions de cycles TSC est une borne du banc. Une expiration ne prouve aucun drainage. Les états successifs expliquent pourquoi la donnée finale seule serait trompeuse.

## Contrôles et limites

- 598 altérations refusées sur copies des traces du nouveau profil. Quatre tests de régression du lecteur. Pendant sa mise au point, l’oracle calculait à tort 4 au lieu de 1 pour la création de SQ, confondait le tampon à l’échéance et à la capture finale et attendait zéro lecture invalide même pour le LBA hors plage. Les corrections exigent les observations distinctes. Ces erreurs de lecture précèdent le premier commit du lecteur. Le premier emplacement de construction trop imbriqué a été refusé, puis corrigé sans modifier la règle.
- Six démarrages supplémentaires du profil PCIe historique à 384 Mio retrouvent les verdicts 3, 11 et 15. Deux autres démarrages exercent Ethernet lot 4 à 384 Mio en Ring 3 Q35 et EL0 ArmVirt/GICv2. Dix générations, 1 771 lignes BAIL identiques au témoin et 783 + 30 altérations refusées par architecture. Les files TGP/ALX restent modélisées. Les mesures de performance antérieures gardent leur portée.
- Hôte Darwin ARM64 natif et x86_64 sous Rosetta. Onze tests de ressources dont trois sur la série, un test des tables et contrôles Ethernet et de remise sur chaque ISA. Assemblage à neuf verrous, deux tests de chaîne, neuf tests communs, registre et fiches FR/EN, 257 fonctions et 48 sélecteurs conservés. Les 70 refus PCIe sont identiques. Aucun changement de NovaSDK ni de l’ABI publique.
- Les passages de préparation à `7c09083e` et `918f3d96` sont conservés séparément. Le second ajoute la comparaison à l’échéance puis après observation externe. Les chiffres ci-dessus concernent uniquement le candidat technique final. Aucun rejeu complet des menus, UTM, profils Ethernet anciens, grandes RAM Ethernet ou stockage invité Arm. Le nouveau profil est x86 Q35 uniquement, sans changement de menu, de profil Live ou du transport Ethernet. Validation physique de démarrage toujours requise avant toute intégration concernée.

La configuration fixe (un BSP, une fonction de stockage, files NVMe de huit entrées sans bouclage ou un emplacement AHCI, une opération à la fois, secteurs de 512 octets) borne une expérience reproductible. Les plafonds ne valent pas capacité de production. Une géométrie non couverte n’est pas admise par ce résultat. Avant le service serveur, découvrir et borner les ressources, définir les quotas, gérer la concurrence et qualifier la récupération. Aucun essai physique, support USB, changement de firmware, publication ou fusion. Gel `33bfa7c6` maintenu.
