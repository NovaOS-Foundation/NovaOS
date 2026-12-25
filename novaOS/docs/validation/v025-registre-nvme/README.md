# Réserver le BAR du voisin NVMe dans l’OS

13 décembre 2026 · [English](README.en.md) · [Recette, révisions et preuves](reproduire.md) · [Relecture](relire.py)

**Le gestionnaire Q35 refuse une seconde réservation qui ne porte que sur la dernière page du BAR, hors du mapping CPU.** Ce refus vient de la liste de plages conservée depuis l’admission. Le superviseur continue à refuser la référence Ethernet au motif `TitresAbsents`.

**Dynabook I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

**MSI E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.** Les contrôles passifs rapportés sur `7fde4fa2` ne constituaient pas une tentative de prise.

## Ce qui a changé

Dans NovaKernel `6100be4e`, `pci_inventory/lab_resources.rs::check_bars` vérifiait les intersections et détruisait `occupied` au retour. `physical_dma::natif::reserver` réserve un domaine et `viommu_partage::reserver` arbitre un SID. Aucun des deux ne maintient cette liste des BAR pour traiter une seconde demande. Le nouveau profil privé `nvme-registre-lab` conserve le résultat du même parcours. Les profils historiques continuent à l’abandonner.

Les sources suivantes sont sous `novaOS/kernel/src` chez NovaKernel `93a05b10`. Le candidat assemblé est NovaOS `f2f2a78e`.

| Borne | État et décision |
|---|---|
| `hardware/pci_inventory/lab_resources.rs` | `admission_nvme` vérifie les emplacements et les géométries du profil Q35. `inscrire` arbitre les BAR et les demandes logicielles avec les mêmes bornes inclusives. Les espaces ports et mémoire restent disjoints. Une demande mémoire valide et libre est inscrite dans le même vecteur. Une intersection renvoie `Bar` avant insertion. Les erreurs de demandeur, intervalle et capacité ont leurs propres motifs. |
| `hardware/nvme_domain.rs::discover` | Sur le BSP, l’admission unique reçoit le registre avant toute liaison au pilote. La fonction 0000:00:06.0, l’identité 1b36:0010, la classe 010802h et le BAR0 proviennent de l’inventaire. La taille vient de `profile_extent` pour ce modèle. QMP corrobore la fonction et la région dans le banc. |
| `Domain::new`, `prepare` | Déplacement du registre de l’admission au domaine. Après `Engine::attach`, le PID et l’époque du bail sont vérifiés avant `map_nvme`. Le registre confronte la fonction, l’index, l’identité et toute l’étendue au domaine. Les consultations exigent aussi le bail publié et la vue courante du moteur. |
| `sched/process/nvme.rs::exercise` | Le noyau présente une demande logicielle au nom du PID distinct du service bloc. Le pilote et le service sont les acteurs de la même session. Aucune requête IPC supplémentaire n’a été émise par ce service. Le superviseur vérifie le motif exact puis réemprunte la réservation à chaque borne courante. |
| `cancel_prepared`, `enable`, `retire` | Revalidation avant la transition. Le retrait confirmé termine la liaison au bail. L’affectation PCI reste réservée au stockage, y compris pendant le stationnement entre deux époques. Seul un bail ultérieur à époque strictement supérieure peut se lier de nouveau. |
| Doute ou sortie | La quarantaine interdit la réouverture et rend la vue indisponible. `Drop` conserve le registre avec le moteur dans `RETAINED`. Si l’admission est abandonnée avant construction du domaine, le tampon reste retenu jusqu’à l’arrêt du banc et `DISCOVERED` interdit une seconde acquisition. Il n’existe alors aucune voie de reprise de ce tampon. |

L’arbitrage est séquentiel sous emprunt Rust exclusif. L’exclusivité se limite aux demandes soumises à ce registre d’admission. Une réservation n’installe aucun mapping et n’attribue aucune capacité. L’inscription utilise `try_reserve` selon les données admises, avec erreur `Budget` en cas d’épuisement. Les débordements de fin d’intervalle sont refusés. Le test à l’époque maximale de `u64` vise le registre seul. Le moteur conserve sa propre borne de génération. Aucune panne d’allocateur n’a été provoquée.

## Réception

Un seul ELF x86_64 Q35, deux vCPU, 256 Mio, sans NIC. Mêmes quatre scénarios et supports de lecture fictifs que [ece95771](../v025-superviseur-nvme/README.md). La géométrie du banc est fixe. Le registre n’ajoute ni page de périphérique ni plage CPU. Les points 384 Mio et 4, 16, 32, 64 et 128 Gio, ArmVirt, les autres entrées de démarrage et le matériel restent hors de cette réception ciblée.

| Scénario | PID pilote / bloc / client, époque VT-d | Conflits | READ / CQE QEMU / lectures client | Fin |
|---|---|---:|---|---|
| Lecture | 3/4/5, 1 puis 6/7/8, 2 | 8 | 6 / 6 / 6 | Deux retraits confirmés |
| Révocation après dépôt | 3/4/5, 1 | 4 | 1 / 1 / 0 | Aucune récolte. Quarantaine, cinq cadres conservés en plus des huit cadres de service |
| Sortie client | 3/4/5, 1 | 4 | 0 / 0 / 0 | Retrait confirmé |
| Sans contrôleur | Aucun | 0 | 0 / 0 / 0 | Refus à l’admission |

Le BAR0 couvre 16 384 octets à partir de `0xc000000000`. Le mapping CPU couvre les 8 192 premiers octets. Les pages de la table MSI-X et de son PBA restent hors mapping. Chaque ligne du tableau suivant est vérifiée quatre fois. Les plages sont données avec leur dernier octet inclus.

| Moment | Demande au registre | Observation |
|---|---|---|
| Préparé, avant `Controller::prepare` | `0xc000000000…0xc000003fff` | Refus de la plage entière, même bail relu |
| Actif | `0xc000003000…0xc000003fff` | Refus de la dernière page seule, même bail relu |
| Avant la fermeture du domaine | `0xc000002000…0xc000003fff` | Refus sur les deux pages non mappées, même bail relu |
| Après retrait ou quarantaine | `0xc000003000…0xc000003fff` | Vue du bail absente, conflit toujours établi |

Les 16 refus sont des résultats du gestionnaire. Les quatre lignes terminales séparent la fin d’accès du pilote de la conservation de la plage. La révocation IPC après dépôt laisse une fin visible par QEMU sans récolte par le superviseur. Sur les quatre démarrages, 30 commandes administratives et sept READ ont produit les mêmes séquences que la référence. 10 752 octets lus par le modèle, 10 240 vérifiés au client. Les deux sessions réussies relisent chacune les secteurs 0 et 2047, puis huit secteurs à partir de 1024. Zéro WRITE, FLUSH ou commande supplémentaire.

Sur Darwin ARM64 et Rosetta, les tests séquentiels du même gestionnaire acceptent des demandes libres adjacentes, puis refusent toute intersection avec ces inscriptions. Ils couvrent notamment le dernier octet, les débordements, l’identité et le remplacement de génération, l’abandon et la perte mémorisée après retour aux mêmes valeurs. La transition du domaine y est représentée. La séquence invitée établit séparément le changement réel de bail de stockage. Les altérations du lecteur sont appliquées hors ligne à des copies.

## Limite et prochaine décision

`hardware/physical_dma.rs::superviseur_nvme::Dossier::exiger` reste intact. Douze examens courants ont le motif `TitresAbsents`. Le superviseur connaît le propriétaire et l’époque du domaine de stockage. Il manque toujours les titres indépendants par plage, l’affectation corroborée, l’origine de période et la route vérifiée. Le fonctionnement en scrutation ne prouve aucune route. Aucune conversion de `ReservationNvme` en `TitreBar`, aucune préparation Ethernet, aucune nouvelle autorité.

**Prochain raccord logiciel proposé pour le Dynabook.** À l’entrée de `Domain::new`, confronter avant `Bar::map` la plage réservée par l’admission aux seules pages CPU demandées. Maintenir cette relation jusqu’au dernier `unmap_lab_io` dans `finish`. Le test décisif serait le refus avant le premier mapping sur une réservation absente ou étrangère, puis la conservation de l’exclusion si le dernier retrait est incertain. Cette évolution resterait privée et ne vaudrait aucun droit d’accès. Elle n’a pas été engagée dans ce mandat.

Pour le Dynabook, le producteur de plateforme doit encore établir la garde de l’unité partagée I219/NVMe avant la première exposition, sa continuité et celle du voisin jusqu’au retour, puis la délégation exclusive de chaque enfant et de ses pages par le gestionnaire de ressources. Les agents persistants et la route restent à justifier. Pour le MSI, ne rien transposer de Q35 au voisin AHCI, aux alias, à INTx ou à la non-interférence GM107. Aucun fournisseur de ces preuves n’a été établi par ce lot. Aucun contact extérieur.
