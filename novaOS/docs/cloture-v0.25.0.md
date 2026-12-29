# NovaOS v0.25 — Dossier de clôture

[English](cloture-v0.25.0.en.md) · [Journal des versions](../../CHANGELOG.md) · [Essais de la 0.25.3](essais-v0.25.3.md) · [Protection DMA](protection-dma-permanente.md)

**Décision de Théo du 25 décembre 2026.** La v0.25 se clôt sur le réseau essayé sous QEMU, sans nouvel essai sur PC. Cette décision remplace, pour la clôture seulement, celle du 4 décembre 2026, qui la faisait dépendre de l'Ethernet PCIe natif. L'Ethernet sur un vrai PC reste exigé avant la pré-stable.

La bannière et les manifestes gardent le numéro 0.25.3 : le noyau et les programmes x86_64 sont ceux de la 0.25.3, octet pour octet. L'envoi et l'étiquette demandent chacun un accord de Théo.

## Références

| Dépôt | Commit | Changement depuis la 0.25.3 |
|---|---|---|
| NovaKernel | `459faffb439b6102a27668637a337c023e1f6eb0` | protections des programmes ARM, contrôles de construction |
| NovaDrivers | `cc635bc378eafa766ddf6071678c545af26a0baf` | pilote de démonstration |
| NovaSDK | `ca8613f0bf78a061f9947aa7c456cb26cc867c2b` | amorce des services et programme de test |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` | aucun |
| NovaOS | `0c5d3f911ead32b1945357ddc4947b7b9005b577` | verrous, assembleur, chargeur ARM, bancs |

Le commit NovaOS cité est celui des sources essayées. Ce dossier le suit et ne change que la documentation. Les autres composants sont inchangés ; `components/*.lock.json` donne leurs commits.

## Essais du 25 décembre 2026, sous QEMU

| Essai | Processeur | Résultat |
|---|---|---|
| Réseau ARM : trame, IPv4/ICMP, IPv6/ICMPv6, UDP, TCP IPv4 et IPv6, `netctl` et routes, DHCP/DHCPv6/DNS | `max` ou cortex-a76 selon la recette | 10 recettes sur 10 |
| Réseau x86_64 Q35, mêmes recettes | `max` | 10 recettes sur 10 |
| Carte Ethernet 82574L émulée, pannes et retraits compris | `max` | 12 verdicts attendus sur 12 |
| Démarrages de l'image ARM | `max` | 14 sur 14 |
| Démarrages de l'image ARM | cortex-a76 | 6 sur 6 |
| Suite de démarrage ARM complète, stockage, shell, instances, IPC | `max` | réussi |
| Suite de démarrage ARM complète, shell, IPC, stockage | cortex-a76 | réussi |
| Démarrage, stockage, shell, instances, IPC x86_64 | `max` | réussi |
| `make net-host` | hôte ARM | 82 tests réussis |
| `make net-profile` | profils `arm`, `q35`, `pci` | 3 constructions sur 3 |

Les bancs réseau Q35 et 82574L ont tourné juste avant le changement du chargeur ARM. Ce changement ne touche aucun fichier x86_64.

## Défauts trouvés et corrigés

- **Programmes ARM arrêtés sur un processeur récent.** Le noyau exige des pastilles BTI, qu'aucun programme livré ne portait. `nsh` et NovaFS étaient arrêtés à leur premier saut indirect. Tous les programmes ARM les portent maintenant. La construction refuse un programme sans pastille, et `proc-test` vérifie qu'un saut vers une cible non marquée est toujours arrêté.
- **Mémoire incomplète au démarrage ARM.** Le chargeur Limine pouvait oublier la fin de la mémoire vive. Sur `-cpu max`, environ un démarrage sur deux était refusé. Le chargeur ARM livré est [reconstruit avec un correctif](../boot/limine-arm/README.md).
- **Applications C et C++ de laboratoire.** Elles ne se construisaient plus sur x86_64 depuis la 0.25.2, faute de `-fPIE`. La construction le vérifie désormais.
- **Recettes `net-host` et `net-profile`.** Elles emploient le compilateur daté du noyau.
- **Banc de démarrage.** L'aléa matériel attendu dépend du processeur émulé. Un processeur hors de sa table doit être déclaré.

## Déjà validé sur PC

Ces essais datent des 23 au 25 décembre 2026 et ont été validés par Théo :

- protection DMA permanente et journal sur clé USB, sur le Dynabook et le MSI GE62 ;
- noyau ordinaire 0.25.3, huit processeurs et clavier, sur le Dynabook ;
- noyaux de laboratoire de la carte réseau I219 du Dynabook, une à deux trames par essai : une trame émise, une trame reçue, une lecture et une écriture interdites bloquées par VT-d.

## Limites

- **Réseau coupé sur PC.** Le noyau ordinaire n'a pas de pilote réseau pour un vrai PC. La carte y reste bloquée.
- **Protection DMA et réseau.** Les noyaux réseau de laboratoire ont leur propre protection. Ils n'exercent pas la protection DMA permanente du noyau ordinaire.
- **ARM** n'a jamais été essayé sur une machine physique.
- **`net-host` pour x86_64** n'a pas été exécuté : il demande un hôte x86_64 ou Rosetta.
- **SDK 0.2.1 sur ARM.** Une application ARM faite avec ce SDK n'a pas de pastilles BTI. La construction de l'image la refuse. Un SDK 0.2.2 est prêt, hors de cette clôture. x86_64 n'est pas concerné.
- **Chargeur Limine x86_64.** Il contient le même code que le chargeur ARM corrigé. Aucun blocage n'y a été vu. Il n'est pas modifié ici, pour garder l'image essayée ; à traiter avec le prochain essai sur PC.
- **Clé PAC commune.** Sur ARM, le noyau et les programmes signent leurs adresses de retour avec la même clé.
- **Profil de test des threads.** Il refuse `-cpu max`, à cause d'un registre (FPMR) hors de son profil.
- **Image plate.** Pour un programme ARM sans format ELF, seule la pastille de l'entrée est vérifiée.
- Les limites de la [protection DMA](protection-dma-permanente.md#limites) restent valables.

## Reporté à la v0.27

- Essai n° 11 de la carte I219 : échanges répétés avec interruptions. Il n'y a jamais eu de trafic continu sur PC.
- Accès direct entre cartes, sans passer par VT-d : aucune preuve d'Intel ni de Linux pour cette carte.
- Sortie du firmware : 73 ms au plus sans protection prouvée.
- Intégrité du SSD : NovaOS n'y écrit pas, mais aucune comparaison avant et après n'a été faite.

L'ordre des versions est dans la [feuille de route](../../README.md#feuille-de-route). La v0.24.0 restait ouverte à cette date : voir son [dossier de clôture](cloture-v0.24.0.md).
