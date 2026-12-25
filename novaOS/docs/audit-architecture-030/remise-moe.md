# Première pré-stable autonome · proposition du 10 décembre 2026

[English](README.en.md) · [Matrice et sources par domaine](matrice.md) · [Lot Ethernet](../validation/v025-net2/README.md) · [Décision de sortie](../reconciliation-v0300/jalon-prestable.md) · [Calendrier existant](../reconciliation-v0300/proposition.md)

## Décision proposée

Garder les deux PC obligatoires. Prioriser un bail de bout en bout avec le véritable courtier et, en parallèle, une lecture autonome du voisin après EFI. Aucun essai physique n’est prêt. A8 fermé, veto GM107 et 70 refus maintenus. v0.25.0 reste ouverte. Ce dossier ne modifie aucun jalon officiel.

## Ce qui a été examiné

La [matrice](matrice.md) donne 45 lots de travail, leurs prérequis, leur cible, leur coût indicatif et le critère encore ouvert. **État** S spécifié, I implémenté dans la portée indiquée, M testé sur modèle, G exécuté en invité, P observation physique passive uniquement, ? service complet non retrouvé dans la sélection. Aucun P ne signifie Ethernet actif qualifié. Les niveaux peuvent viser des parties différentes d’une ligne. Les dossiers historiques valent à leur révision. Seul le lot Ethernet lié décrit les exécutions nouvelles.

**Revue** E signifie examen ciblé du critère et de ses pièces, P examen partiel. Les tests de pilote, le registre et les verrous ont été relus ou rejoués dans la portée indiquée. Pour le reste, lecture ciblée de code, décisions et résultats antérieurs. Index lexical de 1 165 chemins versionnés C, C++, Rust, assembleur et Swift, hors catalogue généré, avec tests et exemples. Les chemins identiques dans des dépôts différents comptent séparément. 121 fichiers sont cités à un passage précis. Chercher un terme ne démontre ni présence d’un service ni absence de code. Exemple, TLS peut désigner le stockage local d’un thread.

**Non examinés** en profondeur, les variantes hors profils, les dépendances tierces transitives, l’ensemble des commandes, les droits de redistribution de chaque firmware, chaque rôle protocolaire, les scénarios de panne physiques et la reproductibilité native complète. Vérifier ces points par manifestes de distribution et essais de sortie. Aucun verdict global de sécurité, de conformité ou de couverture.

### Révisions

[Objets, arbres, empreintes et passages](sources.json). Les liens Git identifient les objets privés, y compris les commits non publiés. Utiliser localement `git -C ../NovaKernel show SHA:chemin` en remplaçant le dépôt, le SHA et le chemin. Depuis la racine NovaOS, `python3 -B novaOS/docs/audit-architecture-030/verifier.py` contrôle les objets, les ancres, la parité structurelle et le graphe. Fournir en argument le reçu de l’assemblage **mesuré** pour contrôler aussi ses neuf apports.

- Base intégrateur 3803e0fa, puis candidat mesuré 52ee1d16. Seuls les verrous Kernel 84d23581 → 2c0514f9 et Drivers a2e6093b → e947bc16 changent. NovaNet 2ec802c3 et six autres fournisseurs inchangés. Les lignes hors Ethernet utilisent les mêmes entrées pertinentes. CUT est un passage séparé.
- NovaCoreUtils 543aeb99 est verrouillé. La pointe locale 7567578b ajoute un commit documentaire, neuf chemins. NovaFS f38b6404 est verrouillé. cf61fb95 ajoute deux commits de livraison et de reprise, 21 chemins hors moteur. Ne pas substituer ces pointes. Les cinq autres fournisseurs, dont NovaNet, correspondent à leurs verrous.
- Hors assemblage, NovaUI 303e2269, NovaWM cf27aeb4 (NovaUI.rev concorde) et NovaGPU 8b336f02 sont des prototypes hôtes locaux. Leur présence change le constat des audits de migration. Pas de dépendance graphique imposée au serveur. .github 97684125 porte le profil documentaire. Aucune branche GitHub trouvée pour les trois prototypes, NovaToolchain et les trois NovaCompat lors du relevé. Ces quatre dernières destinations n’ont pas de source locale recensée. Leur besoin fonctionnel demeure distinct.

## Ordonnancement soumis à la MOE

Les engagements viennent du [jalon](../reconciliation-v0300/jalon-prestable.md), du [contrat plateforme](../reconciliation-v0300/contrat-plateforme.md), de la [connectivité](../reconciliation-v0300/connectivite.md) et de la [recette serveur](../reconciliation-v0300/acceptation-serveur.md). Les regroupements, coûts et portes intermédiaires ci-dessous sont proposés. Les reliquats antérieurs restent dus. Toute nouveauté hors gel va par défaut après la stable.

| Fenêtre | Travaux parallélisables et condition de passage |
|---|---|
| v0.25.0 | Lier droits, files et crédits à l’incarnation du courtier. Mesurer perte et retrait sous cette autorité. En parallèle, sur Q35, maintenir séparément NVMe puis AHCI/SATA après le relais. Exiger une nouvelle commande **émise par le noyau autonome**, secteur témoin distinct, complétion, IRQ attribuée, aucune écriture et continuité des protections jusqu’au drainage. Le [lot 1](../validation/v025-pcie-voisins/README.md) s’arrêtait au stationnement. Proposer le placement de cette porte à la MOE. Clôture Ethernet seulement après garde continue, décisions physiques distinctes puis trafic complet sur les deux cartes. |
| Avant et pendant .26 | Amorcer mémoire, SMP, temps, entropie et contrats ABI en parallèle. Traiter les reliquats comptes/ACL, données surprotégées et cron. Terminer configuration, routage, DHCP/DNS opérationnels, NTP et pare-feu. Conditionner SSH/SFTP/SCP de .26.1 à la garde, aux droits et à la cryptographie. Lancer les dépendances USB et radio assez tôt. |
| .27 et .27.1 | SDK Rust/C/C++, documentation FR/EN, POSIX nécessaire, chargeur, instances et paquets. Amorçage croisé possible avant la chaîne native. Décider identité des objets P9 avant de figer droits persistants et restauration. |
| .28 | Distribution signée, installation autonome, secours, mise à jour atomique et retour vérifié avec droits et formats compatibles. Exercer les coupures. Chiffrement, sauvegarde et réenrôlement doivent fonctionner ensemble. |
| .29 | Intégrer le serveur et les connectivités obligatoires. Exécuter Rust, C et C++, Cargo, lieur et débogueur sous NovaOS sur les deux ISA. Reconstruire puis démarrer NovaOS depuis les sources installées. Geler les entrées de revue, répéter après correction pertinente. |
| .30 | Première pré-stable autonome seulement après S01–S16, DOC, SVC, CRON, matrice réseau, charge CPU, installation physique autorisée, reprise et auto-compilation. Archiver les clients par ISA et lancer le suivi de compatibilité binaire ascendante. La stable exige une décision ultérieure. |

Le serveur inclut aussi VLAN, agrégation, mDNS/DNS-SD, LDAP(S), Kerberos, HTTP/1.1 et 2, WebDAV, QUIC/HTTP3, 802.1X, WireGuard, IPsec/IKEv2, NFSv4.1/4.2, SMB 3.1.1, iSCSI, SNMPv3, Syslog TLS, SMTP, IMAP et MQTT. Conserver les rôles exacts de la matrice ratifiée. G10/H13, multi-interface, SDK bilingue, garde native et cryptographie hybride sont obligatoires. Le Secure Boot entièrement post-quantique et les compatibilités étendues gardent leur calendrier distinct.

## Dépendances à arbitrer tôt

1. **Temps et identité**. L’heure authentifiée peut dépendre du réseau et de certificats qui exigent déjà une date fiable. Décider une origine de temps bornée au démarrage et le refus explicite en son absence. Garder les délais de bail sur horloge monotone.
2. **Garde et récupération**. Séparer amorçage minimal de NovaKeyStore et authentification complète pour éviter une dépendance circulaire. Décider qui autorise la première clé, ce qui survit à la restauration et quand réenrôler. Refaire les contrôles d’identité sur un clone P9. Un retour logiciel ne doit pas restaurer des droits révoqués.
3. **CPU, mémoire et IRQ**. Le plafond de 16 et les masques fixes demandent une évolution avant le minimum de qualification de 1 024 CPU. Tester l’échec d’allocation partielle, l’équité SMT/NUMA, le retrait pendant acquittement et le petit profil 384 Mio. Ne pas déduire le placement de la seule présence de SRAT.
4. **Amorçage des outils**. Séparer SDK croisé, hôte de construction natif et produit reconstruit. Recenser générateurs, objets Git latéraux, outils de signature et licences avant de rendre l’hôte facultatif. Pour la cryptographie, arbitrer la refonte puis vérifier normes, bibliothèques et identifiants avant gel.
5. **Périmètre serveur**. Arbitrer les profils d’erreur matérielle, watchdog, veille et retrait dynamique. Proposer arrêt sûr si une plateforme ne permet pas une reprise bornée. Aucun élargissement de droit ni obligation de hot-plug universel n’en découle.

### Lecture des charges

P0 ouvre le prochain échange, P1 bloque l’autonomie ou une exigence approuvée, P2 demande un choix de profil, P3 reste hors chemin critique. Les cibles abrégées 25–30 désignent v0.25.0 à v0.30.0. Les dépendances portent sur la sortie du domaine dans la portée requise à chaque étape. Par exemple .25 exige un sous-ensemble IPC, pas la totalité du chantier CPU.

Fourchettes de travail restant en semaines-personne de cinq jours, pour une équipe connaissant le code, avec intégration, preuves et documentation, réemploi des bibliothèques compatibles et un cycle correctif. Confiance faible pour le matériel, les protocoles, la cryptographie et les compilateurs, moyenne au mieux ailleurs. Hors délais externes, nouvelle carte et réécriture imprévue. Une preuve matérielle impossible rend la durée indéterminée. Ne pas sommer les lignes qui partagent les mêmes travaux. Réestimer après le premier relais autonome, le choix de garde et un premier compilateur natif.

## Relecture et limites du comptage

14 domaines ont fait l'objet d'un examen ciblé et 31 d'un examen partiel. Les quatre dépôts réservés sans révision exploitable dans ce relevé (NovaCompatPOSIX, NovaCompatDarwin, NovaCompatWin32 et NovaToolchain) n'ont pas de source de fournisseur à citer. Vérifier de nouveau leurs références avant planification détaillée. Aucun état privé hors Git n'est inclus.

Depuis la racine, `python3 -B novaOS/docs/audit-architecture-030/termes.py | cmp - novaOS/docs/audit-architecture-030/termes.json` reproduit le [comptage](termes.json) par dépôt et mot, commentaires compris. Les zéros dépendent des extensions, des révisions et de l'orthographe. Les 140 passages cités dans 121 fichiers résultent de lectures ciblées complémentaires. Les empreintes seules ne démontrent aucune exécution.

Le contrôle compare le sous-arbre projeté CoreUtils au reçu. Une contre-épreuve substituant une identité incorrecte est refusée. Le contrôle ne remplace pas l'assembleur. Pour qualifier une nouvelle pointe, réexaminer les entrées modifiées et les lignes qui en dépendent. Cette proposition ne modifie aucune décision officielle.


---

# Matrice des dépendances et des preuves

[FR](matrice.md) · [EN](matrice.en.md) · [Plan](README.md)

Les flèches implicites vont des prérequis vers le critère de sortie de chaque ligne. Des travaux préparatoires peuvent commencer plus tôt. Les identifiants sont propres à cette proposition.

| Domaine | Dépend de | Cible proposée | Priorité | État | Revue | Semaines-personne |
|---|---|---|---|---|---|---|
| [PF](#pf) ACPI et Device Tree | - | 25 | P0 | I | P | 5-12 |
| [MEM](#mem) Mémoire, récupération et OOM | - | 25→30 | P0 | I | P | 8-20 |
| [PCI](#pci) PCI, ponts et BAR | PF | 25 | P0 | I+P | E | 4-10 |
| [IRQ](#irq) Interruptions et routage | PCI, MEM | 25→30 | P0 | I+G | E | 6-14 |
| [DMA](#dma) IOMMU et prêts DMA | PCI, MEM, IRQ | 25 | P0 | I+G | E | 8-22 |
| [EFI](#efi) Remise UEFI | DMA | 25 | P0 | I+G+P | E | 6-18 |
| [DRV](#drv) Cycle de vie des pilotes | IRQ, MEM, IPC | 25→30 | P0 | I+M+G | E | 5-13 |
| [BLK](#blk) Continuité NVMe et SATA | DMA, EFI, DRV | 25→30 | P0 | I+G | E | 9-22 |
| [TGP](#tgp) Dynabook I219-V13 | EFI, DRV, BLK | 25 | P0 | I+G+P | E | 6-18 |
| [ALX](#alx) MSI E2400 | EFI, DRV, BLK | 25 | P0 | I+G+P | E | 8-24 |
| [NET](#net) NovaNet de bout en bout | TGP, ALX | 25 | P0 | I+G | E | 5-15 |
| [PM](#pm) Énergie, reset et branchement à chaud | PCI, DRV | 25→30 | P2 | I | P | 5-16 |
| [CPU](#cpu) SMP, SMT et NUMA | PF, MEM, IRQ | 30 | P1 | I+G | P | 14-36 |
| [FP](#fp) FPU et SIMD | CPU | 27→30 | P1 | I | P | 3-9 |
| [TIME](#time) Horloges, RTC et synchronisation | PF | 26 | P1 | I | P | 5-12 |
| [RAS](#ras) Erreurs matérielles | PF, IRQ | 30 | P2 | ? | P | 5-16 |
| [WD](#wd) Watchdog système | TIME, RAS | 30 | P2 | ? | P | 3-8 |
| [FS](#fs) NovaFS, VFS et contrats fichiers | BLK, MEM | 28 | P1 | I+G | P | 10-25 |
| [USB](#usb) USB et xHCI | DRV, DMA, PM | 30 | P1 | I | P | 12-30 |
| [LINK](#link) Connectivité obligatoire | USB, NET, AUTH, CR | 30 | P1 | S | P | 22-60 |
| [FW](#fw) Routage et pare-feu | NET, TIME | 26 | P1 | S+I | P | 7-18 |
| [RNG](#rng) Entropie | PF | 26 | P1 | I | P | 4-10 |
| [KEY](#key) NovaKeyStore | RNG, DMA, MEM | 26→30 | P1 | S | E | 12-30 |
| [AUTH](#auth) Identité, autorisations et sessions | KEY, TIME, FS, VFS | 26→30 | P1 | I+G | P | 9-24 |
| [CR](#cr) Cryptographie obligatoire | RNG, KEY, AUTH | 26→30 | P1 | S+M | P | 14-35 |
| [IPC](#ipc) Capacités, processus et threads | MEM | 25→27 | P0 | I+G | E | 6-16 |
| [SVC](#svc) Supervision, configuration et planification | IPC, FS, TIME | 26→30 | P1 | I+G | P | 7-16 |
| [LOG](#log) Journaux et audit | SVC, AUTH | 26→30 | P1 | I+G | P | 4-12 |
| [SSH](#ssh) Administration distante | FW, CR, SVC, LOG | 26.1 | P1 | S | P | 10-24 |
| [BOOT](#boot) Chaîne vérifiée | CR, EFI | 28 | P1 | I+G | P | 8-20 |
| [BACK](#back) Sauvegarde et restauration | FS, KEY, AUTH | 28 | P1 | I | P | 6-16 |
| [INST](#inst) Installation native et secours | BLK, FS, BOOT, BACK | 28 | P1 | I+G | P | 9-24 |
| [UPD](#upd) Paquets, mise à jour et retour | INST, ABI, LOG, EXEC | 28 | P1 | S+I | P | 9-24 |
| [ABI](#abi) ABI, SDK et documentation | IPC | 27→30 | P1 | I+G | E | 10-25 |
| [CLI](#cli) Shell, console et utilitaires | ABI, SVC, AUTH | 27→29 | P1 | I+G | P | 10-28 |
| [POS](#pos) Sous-ensemble POSIX | ABI, FS, TIME | 27 | P1 | S | P | 8-24 |
| [TOOLS](#tools) Rust, C et C++ natifs | ABI, POS, FP, FS, EXEC | 27→30 | P1 | S | P | 30-90 |
| [SELF](#self) Auto-compilation | TOOLS, INST, UPD, CLI, BUILD | 29→30 | P1 | S | P | 8-24 |
| [PROTO](#proto) Services et protocoles serveur | SSH, FW, LINK, TIME, FS | 29 | P1 | S | P | 55-170 |
| [EXIT](#exit) Exploitation autonome | SELF, PROTO, LOG, BACK, CPU | 30 | P1 | S | E | 10-28 |
| [GUI](#gui) Graphique hors assemblage | - | — | P3 | I | P | 3-8 |
| [COMP](#comp) Compatibilité étendue | ABI | post | P3 | S | P | 2-6 |
| [VFS](#vfs) Identité de fichier et reprise des droits | FS, IPC | 26→28 | P1 | I+S | P | 7-20 |
| [EXEC](#exec) Chargement ELF, flux et paquets | ABI, AUTH | 27.1 | P1 | I+G | P | 7-20 |
| [BUILD](#build) Provenance et assemblage | - | 25→30 | P1 | I | E | 3-10 |

## PF

**ACPI et Device Tree**

MCFG/DMAR/IORT et structures SRAT/SLIT contrôlées. FDT virt limité à un hôte direct. Relier segments discontinus et ressources aux autorités réelles, refuser le reste.

[NovaKernel/novaOS/kernel/src/hardware/acpi/tables.rs L26](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/acpi/tables.rs#L26) · [NovaKernel/novaOS/kernel/src/hardware/virt_dtb.rs L195](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/virt_dtb.rs#L195)

## MEM

**Mémoire, récupération et OOM**

Cadres, reprise du chargeur, épinglage et sonde de pénurie. Qualifier pression concurrente, réserves noyau, quotas, retour des pages propres et maintien des pages incertaines. Aucun verdict global OOM.

[NovaKernel/novaOS/kernel/src/memory/mod.rs L427](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/memory/mod.rs#L427) · [NovaKernel/novaOS/kernel/src/memory/mod.rs L488](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/memory/mod.rs#L488) · [NovaKernel/novaOS/kernel/src/heap/probes.rs L236](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/heap/probes.rs#L236) · [NovaOS/novaOS/docs/principes-extensibilite.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/principes-extensibilite.md#L1)

## PCI

**PCI, ponts et BAR**

Inventaire, capacités, lectures passives des sept ponts. Exiger titre BAR, fenêtres, alias et décodeurs dans chaque sens. Pas d’attribution dynamique générale démontrée. Les 70 refus demeurent.

[NovaKernel/novaOS/kernel/src/hardware/pci_inventory.rs L100](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/pci_inventory.rs#L100) · [NovaOS/novaOS/docs/validation/v025-trajets/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-trajets/README.md#L1) · [NovaOS/novaOS/docs/validation/v025-bar-inactives/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-bar-inactives/README.md#L1)

## IRQ

**Interruptions et routage**

Q35 exerce MSI/MSI-X remappées, Arm virt a ses propres chemins GIC. Vérifier origine, masque INTx, affinité, drainage et retard par incarnation. Écart MSI 3/4 inexpliqué. Aucun transfert de preuve aux cartes.

[NovaKernel/novaOS/kernel/src/arch/aarch64/gicv2.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/aarch64/gicv2.rs#L1) · [NovaKernel/novaOS/kernel/src/arch/aarch64/gicv3.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/aarch64/gicv3.rs#L1) · [NovaKernel/novaOS/kernel/src/hardware/net_q35.rs L157](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/net_q35.rs#L157) · [NovaOS/novaOS/docs/validation/v025-courtier-ethernet/qualification.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-courtier-ethernet/qualification.md#L1)

## DMA

**IOMMU et prêts DMA**

Domaines, invalidations et quarantaine exercés sur profils Q35. Établir la garde dès le premier prêt, routes réelles, acquittements et rétention si doute. Vérifier séparément chaque architecture et groupe.

[NovaKernel/novaOS/kernel/src/hardware/physical_dma.rs L114](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/physical_dma.rs#L114) · [NovaKernel/novaOS/kernel/src/hardware/net_q35.rs L136](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/net_q35.rs#L136) · [NovaKernel/novaOS/kernel/src/hardware/physical_dma/tables.rs L285](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/physical_dma/tables.rs#L285) · [NovaOS/novaOS/docs/validation/v025-garde-efi/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-garde-efi/README.md#L1)

## EFI

**Remise UEFI**

Graphe passif sur PC, retrait coopératif en laboratoire. Résoudre images partagées, droits persistants, Stop partiel, générations et reprises de sortie EFI. Une ouverture observée ne prouve aucune exclusivité durable.

[NovaOS/novaOS/docs/validation/v025-retrait-efi/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-retrait-efi/README.md#L1) · [NovaOS/novaOS/docs/validation/v025-p25-2b/resultats/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-p25-2b/resultats/README.md#L1) · [NovaOS/novaOS/docs/validation/v025-p25-2/resultats/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-p25-2/resultats/README.md#L1)

## DRV

**Cycle de vie des pilotes**

Courtier générique à droits bornés testé sur modèle. Processus isolés et révocation IPC en invité. Relier la mort au registre privilégié des prêts, au drainage et à la réadmission sur chaque matériel.

[NovaKernel/novaOS/kernel/src/hardware/driver_resources.rs L186](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/driver_resources.rs#L186) · [NovaDrivers/novaOS/user/device_lifecycle.rs L1](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/device_lifecycle.rs#L1) · [NovaKernel/novaOS/kernel/src/sched/process/ipc/thread_probe.rs L942](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/ipc/thread_probe.rs#L942)

## BLK

**Continuité NVMe et SATA**

Lot 1, lectures avant relais puis stationnement Q35. Prochain critère proposé, lecture autonome fraîche sur chaque contrôleur, IRQ et compteurs rapprochés, aucune écriture, arrêt et reprise sur défaut. Exiger ensuite persistance et reprise après coupure pour le serveur.

[NovaOS/novaOS/docs/validation/v025-pcie-voisins/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-pcie-voisins/README.md#L1) · [NovaOS/novaOS/docs/validation/v025-pcie-voisins/valider.py L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-pcie-voisins/valider.py#L1) · [NovaKernel/novaOS/kernel/src/hardware/nvme_domain.rs L190](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/nvme_domain.rs#L190) · [NovaDrivers/novaOS/user/nvme_driver.rs L1](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/nvme_driver.rs#L1)

## TGP

**Dynabook I219-V13**

Graphe physique passif et port sur RAM. Prouver exclusivité BAR, NVMe, garde initiale, agents persistants, repos PHY/MAC et SWFLAG. Raccorder le courtier réel sans droit implicite.

[NovaDrivers/novaOS/user/ethernet-pci/phy.rs L28](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/ethernet-pci/phy.rs#L28) · [NovaDrivers/novaOS/user/ethernet-pci/port.rs L237](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/ethernet-pci/port.rs#L237) · [NovaOS/novaOS/docs/validation/v025-p25-2b/resultats/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-p25-2b/resultats/README.md#L1)

## ALX

**MSI E2400**

Graphe physique passif et port sur RAM. Isolement bidirectionnel, veto GM107, SATA, livraison MSI avec INTx masqué, arrêt sur délai sans recyclage incertain. Faisabilité matérielle ouverte.

[NovaDrivers/novaOS/user/ethernet-pci/silicium.rs L107](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/ethernet-pci/silicium.rs#L107) · [NovaDrivers/novaOS/user/ethernet-pci/port.rs L498](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/ethernet-pci/port.rs#L498) · [NovaOS/novaOS/docs/validation/v025-trajets/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-trajets/README.md#L1)

## NET

**NovaNet de bout en bout**

Double pile de laboratoire du lot 2. Relier les services et le courtier à la même file réelle. Exercer lien, renouvellement, perte et saturation puis confirmer sur les deux PC sous décision distincte.

[NovaNet/novaOS/user/ethernet/net_stack.rs L133](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/net_stack.rs#L133) · [NovaNet/novaOS/user/ethernet/udp_session.rs L191](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/udp_session.rs#L191) · [NovaNet/novaOS/user/ethernet/tcp_stream.rs L400](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/tcp_stream.rs#L400) · [NovaOS/novaOS/tests/ethernet_pci/net2/pile.rs L217](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/tests/ethernet_pci/net2/pile.rs#L217) · [NovaOS/novaOS/docs/reconciliation-v0300/connectivite.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/connectivite.md#L1)

## PM

**Énergie, reset et branchement à chaud**

Profils fermés et repos par famille. Pour .25 figer la population ou arrêter. Pour le serveur arbitrer retrait dynamique, domaines de reset partagés et réinstallation après veille. Gestion générale non retrouvée.

[NovaKernel/novaOS/kernel/src/hardware/pci_inventory/lab_resources.rs L103](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/pci_inventory/lab_resources.rs#L103) · [NovaDrivers/novaOS/user/ethernet-pci/variante.rs L121](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/ethernet-pci/variante.rs#L121) · [NovaOS/novaOS/docs/validation/v025-pcie-voisins/roadmap.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/validation/v025-pcie-voisins/roadmap.md#L1)

## CPU

**SMP, SMT et NUMA**

Identités discontinues, plafond logiciel 16 CPU et masque u64. SRAT/SLIT parsées. Remplacer tableaux et masques, qualifier placement SMT, classes, localité, contention, retrait et acquittements jusqu’à au moins 1 024 CPU.

[NovaKernel/novaOS/kernel/src/smp.rs L5](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/smp.rs#L5) · [NovaKernel/novaOS/kernel/src/hardware/acpi/tables.rs L32](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/hardware/acpi/tables.rs#L32) · [NovaKernel/novaOS/kernel/src/sched/equite.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/equite.rs#L1) · [NovaOS/novaOS/docs/fusion-smp-v0.17.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/fusion-smp-v0.17.0.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/cpu-prestable.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/cpu-prestable.md#L1)

## FP

**FPU et SIMD**

XSAVE ou FXSAVE64 côté x86, état de base Arm de 528 octets. Vérifier conservation, migration, signaux et refus des extensions non admises avec les compilateurs natifs.

[NovaKernel/novaOS/kernel/src/arch/x86_64/fpu.rs L86](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/x86_64/fpu.rs#L86) · [NovaKernel/novaOS/kernel/src/arch/aarch64/fpu.rs L3](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/aarch64/fpu.rs#L3)

## TIME

**Horloges, RTC et synchronisation**

Ticks monotones et lectures RTC par ISA. Synchronisation réseau de confiance non retrouvée. Borner dérive, sauts, absence de date et reprise des échéances. Séparer temps de bail et date civile.

[NovaKernel/novaOS/kernel/src/sched/mod.rs L22](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/mod.rs#L22) · [NovaKernel/novaOS/kernel/src/arch/x86_64/rtc.rs L32](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/x86_64/rtc.rs#L32) · [NovaKernel/novaOS/kernel/src/arch/aarch64/rtc.rs L11](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/aarch64/rtc.rs#L11) · [NovaOS/novaOS/docs/novaauth-horloge-signataire-v0.24.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/novaauth-horloge-signataire-v0.24.0.md#L1)

## RAS

**Erreurs matérielles**

Décodeur AER de préparation. Traitement global MCA/APEI/ECC non établi. Arbitrer plateformes, confinement de page, événements fatals, persistance du diagnostic et arrêt sûr.

[NovaOS/novaOS/boot/preparation-a8/extensions.rs L90](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/boot/preparation-a8/extensions.rs#L90) · [NovaKernel/novaOS/kernel/src/arch/aarch64/exceptions.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/arch/aarch64/exceptions.rs#L1)

## WD

**Watchdog système**

Un diagnostic désarme la minuterie UEFI. Supervision matérielle durable non retrouvée. Arbitrer source indépendante, seuil, conservation des transactions et limite des redémarrages.

[NovaOS/novaOS/boot/diagnostic-5w/entree.rs L81](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/boot/diagnostic-5w/entree.rs#L81) · [NovaKernel/novaOS/kernel/src/smp.rs L149](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/smp.rs#L149)

## FS

**NovaFS, VFS et contrats fichiers**

Moteur P9 distinct du service. Transactions T6 expérimentales. Décider VFS, identités stables, concurrence, saturation, réparation et migrations. Aucun passage implicite à P10.

[NovaFS/src/engine.rs L1](https://github.com/NovaOS-Foundation/NovaFS/blob/f38b6404a2b0a7b14dabf732706744b76b408ebc/src/engine.rs#L1) · [NovaFS/src/engine/admission.rs L1](https://github.com/NovaOS-Foundation/NovaFS/blob/f38b6404a2b0a7b14dabf732706744b76b408ebc/src/engine/admission.rs#L1) · [NovaFS/docs/vfs-architecture.md L1](https://github.com/NovaOS-Foundation/NovaFS/blob/f38b6404a2b0a7b14dabf732706744b76b408ebc/docs/vfs-architecture.md#L1) · [NovaOS/novaOS/user/novafs/files/transactions.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/user/novafs/files/transactions.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/dependances-p9.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/dependances-p9.md#L1)

## USB

**USB et xHCI**

Courtier de journal Live borné, entrée HID et inventaires. Qualifier gestionnaire de bus natif partagé, hubs, retraits, budget de courant et familles. Aucun support consulté.

[NovaKernel/novaOS/kernel/src/live_usb.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/live_usb.rs#L1) · [NovaDrivers/novaOS/user/input/hid.rs L1](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e947bc16119084809d6d51dbcbb82fbca7d7943e/novaOS/user/input/hid.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/connectivite.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/connectivite.md#L1)

## LINK

**Connectivité obligatoire**

Socle filaire partiel. Ethernet USB-A/C, Wi-Fi PCIe et CNVi WPA2/3, partages Android et iPhone appairé, sélection et basculement multi-interface à livrer. Inventorier firmwares et droits par variante.

[NovaOS/novaOS/docs/reconciliation-v0300/connectivite.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/connectivite.md#L1) · [NovaNet/novaOS/user/ethernet/config_hub.rs L1](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/config_hub.rs#L1)

## FW

**Routage et pare-feu**

Table et filtres de laboratoire. Qualifier politique persistante à états dans les deux sens, expiration, fragments, ICMPv6 et renouvellement sous changement de lien.

[NovaNet/novaOS/user/ethernet/routing.rs L1](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/routing.rs#L1) · [NovaNet/novaOS/user/ethernet/config_filter.rs L1](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/novaOS/user/ethernet/config_filter.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L32](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L32)

## RNG

**Entropie**

Époque de démarrage par RDRAND ou source EFI selon ISA. Service aléatoire cryptographique général non établi. Qualifier santé, indisponibilité, réensemencement, clones et séparation des usages.

[NovaKernel/novaOS/kernel/src/boot_id.rs L88](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/boot_id.rs#L88) · [NovaKernel/novaOS/kernel/src/boot_id/efi.rs L120](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/boot_id/efi.rs#L120) · [NovaOS/novaOS/docs/bootid-phase1-v0.21.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/bootid-phase1-v0.21.0.md#L1)

## KEY

**NovaKeyStore**

Deux contrats importés. Aucune garde qualifiée. Construire isolation mémoire/DMA, lecture, usage et administration distincts par clé, service et opération, non-export et restauration selon politique. Root sans droit implicite.

[NovaKeyStore/novaOS/docs/novakeystore/contrat.fr.md L1](https://github.com/NovaOS-Foundation/NovaKeyStore/blob/435c7db3051354460eed9dd3ee752c371e109763/novaOS/docs/novakeystore/contrat.fr.md#L1) · [NovaKeyStore/novaOS/docs/novakeystore/contrat.en.md L1](https://github.com/NovaOS-Foundation/NovaKeyStore/blob/435c7db3051354460eed9dd3ee752c371e109763/novaOS/docs/novakeystore/contrat.en.md#L1)

## AUTH

**Identité, autorisations et sessions**

Politiques et sessions NovaAuth, preuves QEMU historiques. Préserver R2/H19. Finir garde, révocation, ACL par objet, groupes, surprotection et récupération persistante. Vérifier incarnation et cache après restauration.

[NovaAuth/novaOS/user/novaauth/service/src/sessions.rs L1](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/novaOS/user/novaauth/service/src/sessions.rs#L1) · [NovaAuth/novaOS/user/novaauth/src/policy.rs L1](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/novaOS/user/novaauth/src/policy.rs#L1) · [NovaOS/novaOS/user/novafs/files/policy_directory.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/user/novafs/files/policy_directory.rs#L1) · [NovaOS/novaOS/docs/novaauth-qualification-globale-v0.24.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/novaauth-qualification-globale-v0.24.0.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/contrat-autorisations.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/contrat-autorisations.md#L1)

## CR

**Cryptographie obligatoire**

Audit et mesures de primitives. Arbitrer avant refonte. Exiger agilité, ML-KEM-768 + X25519, ML-DSA-65 + Ed25519 pour binaires et mises à jour, certificats PQ, SSH et TLS 1.3 hybrides sans rétrogradation. Conserver FIDO2, PIV, YubiKey. Revalider normes et identifiants avant gel.

[NovaOS/novaOS/docs/reconciliation-v0300/cryptographie/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/cryptographie/README.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/cryptographie/mesures.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/cryptographie/mesures.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/jalon-prestable.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/jalon-prestable.md#L1)

## IPC

**Capacités, processus et threads**

Espaces distincts et droits directionnels exercés. Inventorier limites de canaux et attentes, qualifier révocation, équité, propagation de pression et arrêt concurrent sur SMP.

[NovaKernel/novaOS/kernel/src/sched/process/ipc/mod.rs L402](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/ipc/mod.rs#L402) · [NovaKernel/novaOS/kernel/src/sched/process/threads.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/threads.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/contrat-rust-threads.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/contrat-rust-threads.md#L1)

## SVC

**Supervision, configuration et planification**

Instances, contrôle et réglages existants. Compléter dépendances, reprise bornée, métriques, cron authentifié par utilisateur et CLI service. Vérifier droits à chaque relance.

[NovaKernel/novaOS/kernel/src/sched/process/supervision.rs L28](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/supervision.rs#L28) · [NovaOS/novaOS/user/service_manager.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/user/service_manager.rs#L1) · [NovaOS/novaOS/user/services/configuration.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/user/services/configuration.rs#L1) · [NovaOS/novaOS/docs/cloture-v0.22.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/cloture-v0.22.0.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/exigences-serveur.md L37](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/exigences-serveur.md#L37)

## LOG

**Journaux et audit**

Service et stockage de journal existants. Relier identité, époque, temps fiable et incidents matériels. Tester saturation, rétention, confidentialité et lecture après redémarrage.

[NovaOS/novaOS/user/services/journal.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/user/services/journal.rs#L1) · [NovaOS/novaOS/user/novafs/files/journal_store.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/user/novafs/files/journal_store.rs#L1) · [NovaOS/novaOS/docs/journalisation-v0.22.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/journalisation-v0.22.0.md#L1)

## SSH

**Administration distante**

Critères serveur et client SSH, SFTP. Parcours natif complet non retrouvé. Qualifier identité du pair, révocation, droits des fichiers et reprise des sessions.

[NovaOS/novaOS/docs/reconciliation-v0300/exigences-serveur.md L55](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/exigences-serveur.md#L55) · [NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L35](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L35)

## BOOT

**Chaîne vérifiée**

Diagnostics EFI et essais de distribution bornés. Lier image, politique, clés et refus de repli sur deux ISA. Distinguer Secure Boot, authenticité de paquet et confinement initial. Secure Boot entièrement PQ après .30.

[NovaOS/novaOS/docs/secure-boot-5g/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/secure-boot-5g/README.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/contrat-plateforme.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/contrat-plateforme.md#L1) · [NovaOS/novaOS/scripts/esp_installation.py L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/scripts/esp_installation.py#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/cryptographie/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/cryptographie/README.md#L1)

## BACK

**Sauvegarde et restauration**

Export et récupération partiels. Rejouer hors original une restauration complète des données, droits, clés autorisées, politiques et versions. Tester aussi le refus ou réenrôlement si secret non exportable.

[NovaFS/src/secure_export.rs L1](https://github.com/NovaOS-Foundation/NovaFS/blob/f38b6404a2b0a7b14dabf732706744b76b408ebc/src/secure_export.rs#L1) · [NovaAuth/novaOS/user/novaauth/src/recuperation.rs L1](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/novaOS/user/novaauth/src/recuperation.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L1)

## INST

**Installation native et secours**

Installation UTM historique. Exiger sélection sans ambiguïté, préservation des autres volumes, démarrage sans média, secours et retour vérifié sur matériel autorisé.

[NovaOS/novaOS/docs/installer-v0.15.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/installer-v0.15.0.md#L1) · [NovaOS/novaOS/scripts/paquet_installation.py L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/scripts/paquet_installation.py#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/jalon-prestable.md L16](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/jalon-prestable.md#L16)

## UPD

**Paquets, mise à jour et retour**

Prototype paquet et distribution proposée. Définir transaction système, compteur anti-rejeu, retour signé compatible avec schéma et droits. Couper à chaque borne et vérifier la reprise.

[NovaOS/novaOS/user/novafs/files/package_lab.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/user/novafs/files/package_lab.rs#L1) · [NovaAuth/novaOS/user/novaauth/src/paquet_elf.rs L1](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/novaOS/user/novaauth/src/paquet_elf.rs#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/proposition.md L62](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/proposition.md#L62)

## ABI

**ABI, SDK et documentation**

SDK Rust historique, interfaces C et registre contrôlé. Compléter SDK Rust/C/C++, contrats IPC distincts, exemples et erreurs FR/EN. Dès .30 rejouer les anciens ELF sur deux ISA. Dépréciation au moins 24 mois calendaires avec migration.

[NovaSDK/novaOS/libs/nova-system/src/lib.rs L1](https://github.com/NovaOS-Foundation/NovaSDK/blob/df8e59aafca7ca75aa57413f09644721fd7a99ec/novaOS/libs/nova-system/src/lib.rs#L1) · [NovaSDK/novaOS/abi/native.rs L1](https://github.com/NovaOS-Foundation/NovaSDK/blob/df8e59aafca7ca75aa57413f09644721fd7a99ec/novaOS/abi/native.rs#L1) · [NovaOS/novaOS/docs/cloture-rust-v0.20.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/cloture-rust-v0.20.0.md#L1) · [NovaOS/novaOS/docs/api-publiques/contrat.fr.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/api-publiques/contrat.fr.md#L1) · [NovaOS/components/check_sdk_registry.py L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/components/check_sdk_registry.py#L1)

## CLI

**Shell, console et utilitaires**

nsh, vi, nova-cli intégrateur et commandes importées. Vérifier flux, Unicode, NovaTUI, aide FR/EN et administration avec droits minimaux. Ne pas réactiver OD ni les suspensions.

[NovaShell/components/shell/executor.rs L1](https://github.com/NovaOS-Foundation/NovaShell/blob/b9e283e801f67ebc536d7ae235f768375cd03da3/components/shell/executor.rs#L1) · [NovaCoreUtils/components/coreutils/cp.rs L1](https://github.com/NovaOS-Foundation/NovaCoreUtils/blob/543aeb997dc2edca011e4ed5123c615a3c9eeb27/components/coreutils/cp.rs#L1) · [NovaOS/components/libraries/lib.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/components/libraries/lib.rs#L1) · [NovaOS/novaOS/docs/cloture-v0.23.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/cloture-v0.23.0.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/inventaire-commandes.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/inventaire-commandes.md#L1)

## POS

**Sous-ensemble POSIX**

Correspondances de catalogue et proposition source. Dériver la liste minimale des besoins du serveur et des compilateurs, valider sémantique fichiers, processus, erreurs et temps. Extensions ultérieures hors gel.

[NovaOS/novaOS/docs/api-publiques/registre.csv L209](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/api-publiques/registre.csv#L209) · [NovaOS/novaOS/docs/reconciliation-v0300/exigences-serveur.md L67](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/exigences-serveur.md#L67)

## TOOLS

**Rust, C et C++ natifs**

Construction croisée et build.rs hôte. Aucun ensemble natif qualifié retrouvé. Amorcer compilateurs, bibliothèques, Cargo, assembleur, lieur, débogueur, gestion des dépendances hors ligne. Exécuter trois témoins par ISA.

[NovaKernel/novaOS/kernel/build.rs L27](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/build.rs#L27) · [NovaOS/novaOS/docs/reconciliation-v0300/exigences-serveur.md L33](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/exigences-serveur.md#L33) · [NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L122](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L122)

## SELF

**Auto-compilation**

Éliminer les dépendances implicites à Python, générateurs, outils EFI et hôte de l’assembleur. Construire depuis une révision et neuf apports vérifiés sous NovaOS installé, démarrer le produit et recommencer hors ligne.

[NovaOS/components/novacoreutils.py L54](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/components/novacoreutils.py#L54) · [NovaOS/novaOS/docs/reconciliation-v0300/jalon-prestable.md L18](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/jalon-prestable.md#L18)

## PROTO

**Services et protocoles serveur**

Matrice approuvée bien au-delà des sockets. Chiffrage très incertain par familles. Qualifier rôles, interopérabilité, erreurs, certificats, révocation et reprise pour chaque ligne. Inventaire par protocole encore incomplet.

[NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L146](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L146) · [NovaOS/novaOS/docs/reconciliation-v0300/exigences-serveur.md L5](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/exigences-serveur.md#L5)

## EXIT

**Exploitation autonome**

Rejouer S01–S16 sur les mêmes candidats, DOC, SVC, CRON, trois langages, réseau et restauration. Mesurer capacité et épuisement. Usage quotidien et décision explicite avant toute stable.

[NovaOS/novaOS/docs/reconciliation-v0300/acceptation-serveur.md L42](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/acceptation-serveur.md#L42) · [NovaOS/novaOS/docs/reconciliation-v0300/jalon-prestable.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/jalon-prestable.md#L1)

## GUI

**Graphique hors assemblage**

NovaUI, NovaWM et NovaGPU ont des sources locales hôtes. Session, widgets et cible logicielle privée. Vérifier versions croisées avant tout port. Estimation de cadrage seul. Aucun bureau natif déduit.

[NovaUI/src/widgets.rs L139](https://github.com/NovaOS-Foundation/NovaUI/blob/303e22692eb9739357115225773755124c454f42/src/widgets.rs#L139) · [NovaWM/src/lib.rs L63](https://github.com/NovaOS-Foundation/NovaWM/blob/cf27aeb40243bbb492da9d947131c32a517f6f98/src/lib.rs#L63) · [NovaWM/NovaUI.rev L1](https://github.com/NovaOS-Foundation/NovaWM/blob/cf27aeb40243bbb492da9d947131c32a517f6f98/NovaUI.rev#L1) · [NovaGPU/src/lib.rs L95](https://github.com/NovaOS-Foundation/NovaGPU/blob/8b336f02cadd2e4265cbd114059dfc2d3d886e68/src/lib.rs#L95) · [NovaGPU/README.md L1](https://github.com/NovaOS-Foundation/NovaGPU/blob/8b336f02cadd2e4265cbd114059dfc2d3d886e68/README.md#L1)

## COMP

**Compatibilité étendue**

Darwin, Win32 et extension POSIX restent des propositions. Chiffrage de cadrage seul. Aucun exécutable étranger promis.

[NovaOS/novaOS/docs/api-publiques/registre.csv L210](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/api-publiques/registre.csv#L210) · [NovaOS/novaOS/docs/api-publiques/registre.csv L211](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/api-publiques/registre.csv#L211) · [NovaOS/novaOS/docs/reconciliation-v0300/jalon-prestable.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/jalon-prestable.md#L1)

## VFS

**Identité de fichier et reprise des droits**

P9, espace de noms et politiques séparés. Décider identité après clone et restauration, coupler transaction de données et politique. Vérifier temporaire privé, quota et révocation après incident.

[NovaOS/novaOS/docs/reconciliation-v0300/dependances-p9.md L11](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/dependances-p9.md#L11) · [NovaOS/novaOS/user/novafs/files/namespace.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/user/novafs/files/namespace.rs#L1) · [NovaOS/novaOS/user/novafs/files/tmp_store.rs L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/user/novafs/files/tmp_store.rs#L1) · [NovaOS/novaOS/docs/contrat-tmp-prive-v0.21.0.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/contrat-tmp-prive-v0.21.0.md#L1)

## EXEC

**Chargement ELF, flux et paquets**

Témoins de lancement, instantanés et pipes. Fermer le lien entre manifeste signé, octets mappés, version ABI, instance et droits délégués. Tester annulation et retour de pression avant le débogueur natif.

[NovaKernel/novaOS/kernel/src/sched/process/ipc/exec_snapshot_lab.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/ipc/exec_snapshot_lab.rs#L1) · [NovaKernel/novaOS/kernel/src/sched/process/ipc/pipe.rs L1](https://github.com/NovaOS-Foundation/NovaKernel/blob/2c0514f9728c33ad496d31cd902027ce5a7c259c/novaOS/kernel/src/sched/process/ipc/pipe.rs#L1) · [NovaOS/novaOS/docs/lancement-generique-courtier-qemu.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/lancement-generique-courtier-qemu.md#L1) · [NovaOS/novaOS/docs/reconciliation-v0300/applications.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/novaOS/docs/reconciliation-v0300/applications.md#L1)

## BUILD

**Provenance et assemblage**

Neuf verrous, reçus et index privé. Prévoir restauration des magasins hors ligne, objets historiques, notices et générateurs. Vérifier avec une installation vierge. Une somme locale ne signe rien.

[NovaOS/components/novacoreutils.py L54](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/components/novacoreutils.py#L54) · [NovaOS/components/successor_lock.py L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/components/successor_lock.py#L1) · [NovaOS/components/consolidation/README.md L1](https://github.com/NovaOS-Foundation/NovaOS/blob/52ee1d16665d118038d2b009beda8d1a4f6589cf/components/consolidation/README.md#L1)


---

# Examens complémentaires des 31 domaines partiels

[FR](complements.md) · [EN](complements.en.md) · [Audit](README.md)

Proposition pour arbitrage. Le rapport et la matrice du lot 2 restent datés à leur révision. Chaque ligne précise la prochaine vérification à effectuer et la pièce attendue. Les liens renvoient aux sources, dépendances, priorités et hypothèses de charge existantes. Aucune campagne supplémentaire ni modification de la feuille officielle ne découle de cet inventaire.

| Domaine | Examen et critère à documenter |
|---|---|
| [PF](matrice.md#pf) | Croiser MCFG, DMAR, IORT et Device Tree avec les ressources réellement revendiquées. Exiger une attribution unique par segment discontinu et un refus documenté pour tout chevauchement. |
| [MEM](matrice.md#mem) | Tracer une pénurie simultanée de cadres, tables et objets IPC, avec prêts actifs. Vérifier la réserve noyau, les erreurs propagées, les soldes et la quarantaine à chaque point d’échec. |
| [PM](matrice.md#pm) | Inventorier les domaines de reset et d’alimentation partagés. Définir les transitions admises et la preuve de réinstallation des protections avant reprise. Arbitrer le retrait dynamique requis sur serveur. |
| [CPU](matrice.md#cpu) | Recenser chaque tableau, masque et identifiant limité. Relier topologie SMT/NUMA, affinités et placement. Mesurer équité, contention et épuisement de 384 Mio au seuil prévu de 1 024 CPU avec identifiants discontinus sur des profils adaptés. |
| [FP](matrice.md#fp) | Établir la matrice des états autorisés par ISA. Comparer les registres de deux tâches après préemption, migration, signal et faute. Qualifier les options des compilateurs et le refus des extensions absentes. |
| [TIME](matrice.md#time) | Rapprocher sources RTC, compteurs monotones et horodatages du journal. Simuler dérive, date inconnue, saut arrière et veille. Définir la politique NTP et vérifier les échéances et certificats. |
| [RAS](matrice.md#ras) | Distinguer AER, MCA, ECC et APEI par plateforme. Définir erreurs corrigées, page à isoler et arrêt obligatoire. Vérifier journal durable et non-réemploi après faute simulée. |
| [WD](matrice.md#wd) | Documenter le propriétaire du watchdog avant et après EFI. Soumettre source indépendante, délais et limite des redémarrages. Exiger un essai d’arrêt de progression avec transaction ouverte. |
| [FS](matrice.md#fs) | Comparer les garanties P9, du service et du prototype T6 pour chaque opération durable. Tester saturation, concurrence, coupure, réparation et relecture. Soumettre séparément toute évolution du format. |
| [USB](matrice.md#usb) | Cartographier xHCI, hubs, budgets de courant et d’adresses, classes et autorité sur les transferts. Spécifier les soldes après retrait en vol sur modèle avant toute campagne autorisée. |
| [LINK](matrice.md#link) | Construire la matrice par variante Ethernet USB, Wi-Fi PCIe/CNVi et partage Android/iPhone. Identifier firmware, droits, appairage et dépendances de garde. Vérifier choix et basculement multi-interface. |
| [FW](matrice.md#fw) | Suivre les flux IPv4/IPv6 entrants et sortants à travers routage et filtres. Exercer fragmentation, ICMPv6, expiration, changement d’interface et épuisement des états. Vérifier la politique restaurée. |
| [RNG](matrice.md#rng) | Recenser les consommateurs avant et après disponibilité d’entropie. Caractériser chaque source et la politique de réensemencement. Exiger le refus si la qualité est inconnue et la séparation après clone ou reprise. |
| [AUTH](matrice.md#auth) | Relier identité, session, ACL, révocation et garde par opération. Vérifier délégation minimale, expiration et restauration sans résurrection de droits. Conserver les suspensions R2/H19. |
| [CR](matrice.md#cr) | Après arbitrage de refonte, établir versions, licences, identifiants et vecteurs des primitives et protocoles approuvés. Vérifier interopérabilité, signatures hybrides, refus de rétrogradation et coût sur petit profil. |
| [SVC](matrice.md#svc) | Tracer le graphe réel des services, leur identité, configuration, arrêt et reprise. Tester dépendance absente, boucle de redémarrage, limites et tâche cron manquée sans double exécution. |
| [LOG](matrice.md#log) | Distinguer console, traces de laboratoire et audit exploitable. Définir ordre, horodatage, rétention, occultation et accès. Vérifier rotation, disque plein, reprise et perte de collecteur distant. |
| [SSH](matrice.md#ssh) | Décliner les rôles SSH/SFTP/SCP, droits et dépendances cryptographiques. Vérifier identité du serveur, garde, révocation, négociation approuvée, reprise et audit sur deux implémentations compatibles. |
| [BOOT](matrice.md#boot) | Suivre les octets vérifiés depuis le chargeur jusqu’aux images mappées et à la récupération. Vérifier signatures, révocations et retour signé. Séparer confiance firmware, OS et migration post-quantique. |
| [BACK](matrice.md#back) | Définir l’unité cohérente données, métadonnées, droits et secrets. Restaurer sur cible distincte, vérifier modes, liens et applications. Recenser secrets non exportables, réenrôlement, pertes et délai de reprise. |
| [INST](matrice.md#inst) | Tracer sélection et confirmation de la cible, partitionnement, amorçage et secours. Préparer témoins des autres volumes et interruptions sur image isolée. Réserver la validation native à une autorisation distincte. |
| [UPD](matrice.md#upd) | Définir le point de validation atomique et les compatibilités de schéma. Couper à chaque étape sur copie. Exiger ancien ou nouveau système cohérent, politique de révocation conservée et secours utilisable. |
| [CLI](matrice.md#cli) | Inventorier les commandes réellement livrées, lecteurs nova-cli et interfaces vi_wire. Vérifier flux, Unicode, erreurs, aide bilingue et droits minimaux sans reprendre les portages suspendus. |
| [POS](matrice.md#pos) | Déduire des constructions serveur et compilateurs le sous-ensemble POSIX requis. Pour chaque API, cartographier sémantique native, erreurs, annulation et test de portage sur les deux ISA. |
| [TOOLS](matrice.md#tools) | Inventorier compilateurs, assembleur, éditeur de liens, bibliothèques, Cargo et débogueur réellement résolus. Définir les étapes d’amorçage Rust, C et C++ et exiger l’exécution native de chaque outil indispensable. |
| [SELF](matrice.md#self) | Tracer toutes les entrées de construction, générateurs, outils EFI, objets auxiliaires et signatures. Reconstruire sous NovaOS sans hôte de secours puis comparer et démarrer le produit reconstruit. |
| [PROTO](matrice.md#proto) | Décomposer S01–S16 par rôle approuvé. Pour chacun exiger compatibilité externe, contrôle des droits, panne, reprise, charge concurrente et seuils acceptés. Réestimer par famille. |
| [GUI](matrice.md#gui) | Comparer les versions locales UI, WM et GPU, leurs dépendances hôtes et les contrats natifs. Délimiter les preuves de rendu logiciel et le travail de portage sans en faire une dépendance serveur. |
| [COMP](matrice.md#comp) | Séparer le minimum POSIX obligatoire des extensions et des propositions Darwin/Win32. Recenser les besoins source, droits et tests de compatibilité prévus sans promesse binaire supplémentaire. |
| [VFS](matrice.md#vfs) | Arbitrer identité persistante, espace de noms et liaison des politiques P9. Vérifier clone, renommage concurrent, temporaires privés, quotas et restauration sans ambiguïté de propriétaire. |
| [EXEC](matrice.md#exec) | Relier manifeste, signature, octets mappés, ABI et capacités par instance. Vérifier flux bloqués, annulation, retour des ressources et compatibilité des anciens exécutables sur les deux ISA. |
