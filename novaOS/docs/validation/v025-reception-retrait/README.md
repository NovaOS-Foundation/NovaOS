# Réception du retrait après programmation sans armement ni trafic

11 décembre 2026 · [EN](README.en.md) · [Recette](reproduire.md) · [Résultats invités](mesures.json)

**Réception limitée aux scénarios exécutés.** Les douze démarrages ont abouti. Aucun fournisseur OEM invité n'exécute le retrait programmé. Sa validation reste celle du [banc hôte](../v025-retrait-programme/README.md) avec autorité et matériel représentés. Aucune anomalie fonctionnelle nouvelle observée.

## Produits et provenance

- A · NovaOS `a47a420a4d7cd8193698f2c46e7ee809c5c16466` / NovaKernel `a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3` · `prog-v025-1211/comparaison`.
- B · A → `finprog-v025-1211/comparaison`.
- C · NovaOS `da99d7621338da503b9499a040ac71e704ca00d0` / NovaKernel `94768b06a992f1ad3d3f16d9659a90aa1d41c20b` · `finprog-v025-1211/comparaison`.
- NovaDrivers `e166f119f2294446e3767ccb8ce14d7d8847be97` · NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`.
- NovaOS docs · `c166a645aec888de4059ee00530299f4b887af0d`.

A et C proviennent des archives. B reconstruit le témoin dans le répertoire de C. Il manquait notamment la dépendance de construction novaos.d et l'acteur 82574-natif.elf pour les lanceurs. Les deux assemblages utilisent les neuf verrous de leur révision. Les reçus correspondent aux originaux. La reconstruction de C reproduit les six fichiers bruts et les cinq dérivés à l'octet près. Aucune réécriture des ELF comparés.

| ELF | ISA · e_entry | C SHA-256 · raw / stripped | B → C · RX / R (octets) | C |
|---|---|---|---:|---|
| arm | AArch64 · 0xffffffff80075f74 | afc2b488b09b / eb97d75d681c | 0 / 0 | smp-test · raw |
| x86 | x86_64 · 0xffffffff8008c720 | de07b5463057 / 7704670c79cd | 0 / 4 | smp-test · stripped |
| q35 | x86_64 · 0xffffffff800be0c0 | 97b272f7c313 / aef7980fc658 | 0 / 70 | 82574L · stripped |
| live-admission-a8 | x86_64 · 0xffffffff800bd4a0 | dca47b46e2d0 / 6cb83c5214dd | 5 224 / 182 | Analyse seule |
| photo-decodeurs | x86_64 · 0xffffffff8011ef20 | 157bf99665b0 / 644f0c978368 | 5 018 / 182 | Analyse seule |
| modele.elf | x86_64 · 0x1000000 | a34ee41b919c / — | 0 / 0 | Analyse seule |

[Empreintes complètes B/C](commun.json) · [A/C](../v025-retrait-programme/segments.json) · [A/B](chemin.json) · [B/C](compare.json). Les positions, tailles fichier/mémoire, alignements, permissions et entrées sont identiques entre B et C. PT_LOAD dans l'ordre RW, RX, R, RW pour les noyaux et RX, R, RW pour modele.elf. Aucun octet RW divergent. Les 15 comparaisons brut/dérivé de A, B et C conservent les segments chargés, le type, l'ISA et l'entrée.

### Séparer les effets

- A → C présente des différences chargées sur les six produits. A → B, à sources identiques, localise pour les cinq noyaux tout l'écart chargé dans les [ELF incorporés](chemin-inc.json) de la zone R. ARM compte 261 691 octets différents dans 12 intervalles sur 29. Les quatre x86 en comptent chacun 273 445 dans 10 intervalles sur 30, 34, 32 et 32 respectivement. L'intervalle va de l'en-tête ELF64 à la fin de la table des sections, sans double comptage imbriqué. L'effet du contexte de construction est mesuré sans imputer chaque octet au chemin.
- A → B pour [modele.elf](modele.json) change 1 576 octets R, dont huit octets de croissance (2 752 → 2 760), avec quatre occurrences du chemin. Les 131 octets RX différents touchent 123 instructions sur 7 019. Seuls changent les opérandes d'adresse vers R (+8 pour 119, +3 pour deux, +31 et +248 pour les autres). La valeur sémantique de chaque donnée visée reste à établir.
- B → C ne change [aucun intervalle incorporé](commun-inc.json). ARM et modele.elf sont intégralement identiques. Les [41 localisations](attribution3.json) de natif.rs décalées de 294 lignes désignent le même fichier, la même colonne et la même ligne source Git. Elles expliquent les 4 et 70 octets sur x86 et q35, et quatre octets pour chaque diagnostic.
- Dans chacun des deux diagnostics, 89 pointeurs de la table clavier ciblent les mêmes instructions après déplacement. Trois fonctions ont changé de position à taille constante, Recu::annuler_pour, Memory::report et EventDecoder::process_keyevent. Après rapprochement par symbole et rang, les références modifiées rejoignent les destinations attendues. Pour live-admission-a8, 45 appels, un saut et 17 références RIP sur 309 407 instructions. Pour photo-decodeurs, 22 appels, un saut et 13 références RIP sur 339 866. Les adresses, localisations et usages indirects peuvent rester observables. Aucune équivalence générale ni exécution des diagnostics n'est revendiquée.

### Chaîne de construction

Darwin ARM64, rustc 1.99.1, LLVM de rustc 23.1.1, outils LLVM 23.1.7. Dans le journal candidat initial build-apres, lignes 207, 281, 327, 481, 544 et 766, le dépouillement de scripts de compilation hôtes par rust-objcopy signale SIGABRT. dyld ne charge pas @rpath/libLLVM.dylib. Les messages concernent les constructions x86, Arm, Q35, l'inventaire passif NovaFS et les deux profils passifs. Six messages ne dénombrent pas six processus distincts. Cargo termine, modele.elf est compilé séparément. La passe explicite llvm-objcopy réussit sur les cinq noyaux, avec trois symboles conservés sur les passifs. Aucun lien causal établi avec les écarts, aucune installation.

## Douze démarrages TCG à 384 Mio

- Q35 et ArmVirt/GICv2 ordinaires, un vCPU chacun. smp-test termine 1 000 tours IPC avec 106 et 31 ticks. Aucun résultat multiprocesseur.
- Q35 82574L, huit démarrages. multi-msi et multi-msix terminent. multi-reprise et multi-neuf utilisent deux générations de huit cadres avec respectivement huit et zéro cadres communs. retard constate la mort du pilote, une attente purgée et une dette conservée sans réadmission. Les canaris sata.raw des cinq cas sont **VirtIO-blk** selon banc.py, sata=off et virtio-blk-pci. Aucun transfert SATA déduit.
- Les profils sata et nvme refusent respectivement AHCI hérité actif et propriété NVMe non remise. Zéro lecture, écriture ou FLUSH sur les témoins, aucun remappage. Les [lectures autonomes PCIe 2](../v025-pcie-autonome/README.md) restent historiques.
- suite termine Ethernet, ARP/NDP, IPv4/IPv6, DHCPv4/v6, DNS, UDP et TCP. Sur 930 trames, 611 TX soldés, 608 livrés après pertes volontaires 7, 8 et 25, 319 RX indépendants via PORTAL 6. Dernier avis TX à 1 170 IRQ, dernier DD RX à 1 172, 1 172 remappages. Les WAIT 6/7/8 sont observés. La pause après TX 414 correspond au délai TCP prévu par liaison_pci.py, intervalle de capture 633 → 634 de 121,738 s. Aucun déblocage manuel.
- Deux démarrages NET4 sur [produits distincts](net4-produits.sha256), Q35 de683ef3ddb0 et Arm 30b65318172c. Par ISA, 37 bilans, dont 27 sans trafic et dix cycles de 410 TX et 404 RX, six restitutions et quatre conservations. 8 140 récoltes, 12 doublons, dix délais, 37 purges et dix réveils. Les lecteurs refusent 793 altérations NET4, 30 d'isolation, 54 de pages et 20 de notifications. Les processus sont invités, les cartes TGP et ALX restent modélisées.

Six séquences sous verrou partagé, originaux inactifs contrôlés, PK/KEK/db/dbx vérifiés par démarrage, copies retirées et verrou libéré. La modification du terminateur ne change ni placement ni conversion d'adresse nécessitant un autre point mémoire. 4, 16, 32, 64 et 128 Gio, pression mémoire, menu complet, UTM et matériel non exercés. Les tests hôtes du lot ont été relus sans les rejouer. Les 48 sélecteurs, 40 et 30 refus PCIe et veto GM107 restent ceux du candidat contrôlé.

## Limites de clôture

Aucun changement de production. Les régressions du lecteur couvrent les adresses courtes autrefois ignorées et la table de sauts auparavant interprétée comme des localisations. Quatre altérations de pointeur sont refusées. MSI 3/4 reste inexpliqué. Décès entre consommation TX et DD et ancien DMA/IRQ après scellement restent non exercés.

Il manque toujours le producteur authentifié de garde dès la première exposition, la liaison 16/32 octets, la maîtrise des agents et du BAR, le transport MAC/PHY, l'activation sous bail et le raccord PORTAL OEM aux prêts et notifications. Le drainage et la restitution après trafic restent à développer et qualifier. Sur Dynabook, préserver NVMe et vérifier SWFLAG. Sur MSI, démontrer la séparation bidirectionnelle avec GM107, préserver SATA et établir la charge ALX ainsi que les IRQ avec INTx masqué. A8 fermé, v0.25.0 ouverte. Aucun mandat 3 ni essai physique.

## Conservation

Les neuf verrous et les fournisseurs sont inchangés. Le manifeste privé de 199 fichiers et le reçu de nettoyage sont vérifiés après retrait des quatre répertoires de travail. Aucun lecteur local, lien ou dépendance d'image à conserver n'a été identifié. L'avertissement de lsof concernait un autre volume SMB que le disque local contrôlé. OS-build revient à 4 589 980 Kio. Pic des quatre sorties relevé à 6 320 948 Kio pour 15 Gio prévus. Espace libre de 336 006 192 Kio avant à 335 441 128 Kio après nettoyage. Preuves privées de 139 740 Kio, sans disque de VM permanent. Environ 32 min de développement et 27 min de réception à la rédaction, plafond cumulé de 120 min. Les bilans antérieurs de 176/180 et 31/60 min restent séparés.
