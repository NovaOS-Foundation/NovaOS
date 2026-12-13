# Contrôle du voisin sur le domaine NVMe de l’invité

13 décembre 2026 · [English](README.en.md) · [Recette et preuves](reproduire.md) · [Relecture](relire.py)

**Q35 a fourni quatre baux de stockage et aucune référence utilisable par Ethernet.** Au cours des quatre démarrages, le noyau a interrogé trois fois chaque bail courant. Le premier refus est toujours `TitresAbsents`. Le pilote et les clients ont conservé leur fonctionnement en lecture. Trois retraits confirmés et une quarantaine rendent les quatre vues indisponibles.

**Dynabook I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.** Même constat pour le MSI E2400. Les résultats passifs rapportés sur `e61efb0e` concernent un autre produit et n’étaient pas une tentative de prise.

## Ce qui a été exécuté

NovaOS `1c47985d`, NovaKernel `6100be4e`. Q35 x86_64 TCG, 2 vCPU, 256 Mio, sans NIC. Un même ELF pour les quatre démarrages. Le support de test est un RAW de 1 Mio attaché en lecture seule, secteurs de 512 octets. La cellule `absent` démarre sans périphérique NVMe. Les identifiants sont locaux à chaque démarrage.

| Scénario | PID pilote / bloc / client et époque VT-d | Refus de référence | READ / complétions QEMU / lectures client | Fin |
|---|---|---:|---|---|
| lecture | 3 / 4 / 5 à 1, puis 6 / 7 / 8 à 2 | 6 | 6 / 6 / 6 | Deux retraits, huit pages de service restent épinglées |
| retrait | 3 / 4 / 5 à 1 | 3 | 1 / 1 / 0 | Fermeture de BROKER_SEND après soumission. Aucune récolte. Cinq pages conservées en plus des huit, réadmission refusée |
| client | 3 / 4 / 5 à 1 | 3 | 0 / 0 / 0 | Sortie du client après demande. Aucune commande de lecture soumise. Retrait confirmé, huit pages de service |
| absent | Aucun | 0 | 0 / 0 / 0 | Admission refusée avant la remise du firmware. Aucun bail à interroger |

Les clients de lecture comparent les octets du premier et du dernier secteur et de la page médiane. Ils valident 2 × 5 120 octets. QEMU trace 10 752 octets en comptant la soumission non livrée. Une complétion mise en file par QEMU ne prouve ni sa récolte ni son ordre exact par rapport à la révocation IPC. Les contrôles QMP retrouvent le contexte vide après retrait et le contexte avec ses cinq feuilles après quarantaine. Le journal noyau sépare les deux retraits du premier démarrage.

## Provenance et portée

Chemins dans NovaKernel `6100be4ea2f4ca708a97bd2d76df752effedfefb` sous `novaOS/kernel/src`.

| Donnée | Producteur et vérification | Limite |
|---|---|---|
| Fonction, BAR | `hardware/nvme_domain.rs`, `discover`, `Bar::admitted` et `Origine::relever`. PCI 0000:00:06.0, 1b36:0010, 010802h, SID 48, BAR0 64 bits à `0xc000000000`. `pci_inventory/lab_resources.rs::profile_extent` fournit les 16 384 octets du profil. QMP corrobore la fonction, la classe sur deux octets et le BAR | La relecture de l’admission ne fournit aucune attestation indépendante de l’affectation par un gestionnaire |
| Propriétaire et époque | `sched/process/nvme.rs::exercise` compare le Child et le PID du pilote, puis vérifie les capacités du groupe sous Core. `hardware/vtd_lab.rs::Engine::attach` attribue l’époque. `publish` associe le DID relu au bail. `Domain::emprunter_voisin` et `Engine::emprunter_nvme` vérifient le bail courant et l’état | DRHD `0xfed90000`, largeur 48, DID 1. Le PID sert d’époque IPC. La génération VT-d a sa propre source. Aucune identité commune entre démarrages |
| Mapping | `Bar::map` et `Domain::prepare` établissent deux pages CPU, 8 192 octets. `Emprunt::concorde` rapproche la vue, les ressources retournées et l’admission | Deux copies du résultat de préparation. Ni ces fenêtres ni les cinq feuilles DMA ne confèrent de titre sur les quatre pages PCI |
| Interruptions | `Bar::snapshot` contrôle la configuration PCI, INTx masqué, MSI absent, MSI-X désactivé. `nvme/queue.rs` crée la CQ en scrutation, IEN nul | La MSI de faute du remappeur a une autre fonction. Aucune route NVMe établie |
| Durée | `tracer_voisin` entre `Domain::prepare` et `Controller::prepare`, après ouverture puis au retour de la supervision. `fin_suivi` vérifie la fermeture et l’indisponibilité par un nouvel appel | L’emprunt est local à chaque borne. La disparition seule ne prouve pas le drainage. La fermeture d’un canal laisse au moteur la responsabilité de ses ressources |

Dans `hardware/physical_dma.rs`, l’invité appelle `superviseur_nvme::observer` puis `Constat::completude`. Le relais hôte appelle `Superviseur::observer`, le même emprunt et `Attribution::examiner_avec`. Les deux passent par `Dossier::exiger`. Le domaine précède les titres, puis viennent la couverture complète, l’affectation indépendante, l’origine, la corroboration et la route. Sur le trajet NVMe inspecté, aucun registre indépendant de titres ni preuve d’affectation du gestionnaire n’alimente le dossier. Le diagnostic invité emploie `Infallible` pour les deux types de preuve. Il ne peut donc pas produire ces pièces. Les contrôles favorables de ces pièces restent sur hôte. Les quatre manques sont rapportés séparément. Le refus de référence reste sans effet sur la décision du stockage.

Le profil invité n’importe ni le fournisseur d’essai, ni le relais d’installation, ni un droit Ethernet. L’absence de préparation réseau résulte de la composition sans NIC et du trajet appelé. Le compteur de préparations est mesuré dans le relais hôte, hors invité.

## Décision pour le premier essai sans trame

- **Dynabook en premier.** Décider avec l’intégrateur de plateforme quel gestionnaire possède effectivement l’affectation et les titres de chaque page BAR du NVMe et de l’enfant I219, avec quel canal de transfert et de fin. Exiger une source qui puisse attester la garde de toute l’unité partagée, alias compris, avant la première exposition, puis le recouvrement des protections, la fin des usages Boot et l’exclusion des agents persistants dont ME/SMM jusqu’au retour. Aucune source correspondante identifiée dans les pièces disponibles. Un logiciel lancé ultérieurement ne reconstitue pas cette histoire.
- **Raccord logiciel conditionné par ce choix.** Consommer la référence du gestionnaire sous emprunt auprès du superviseur natif, la confronter à la [passe PCI](../v025-passe-nvme/README.md), au titulaire, à la génération, au domaine, à la route et à la continuité NVMe. La valider par `Dossier::exiger` et `Detention::confronter` avant tout effet et jusqu’au retour. Le critère est une attribution intégrale vérifiable, invalidée dès une substitution ou perte, y compris sur la dernière page. Le domaine Q35 est distinct du registre natif. L’entrée `physical_dma/natif.rs::installer` pour 010000h ne couvre pas le NVMe 010802h. Aucune extension implémentée.
- **MSI.** Restent entre autres la garde d’origine, les alias, les trajets DMI/PEG, la non-interférence GM107, le masquage INTx et la continuité du voisin AHCI. Les 40 et 30 refus sur dossiers demeurent identiques. Aucun constat Q35 ne leur confère de droit.
