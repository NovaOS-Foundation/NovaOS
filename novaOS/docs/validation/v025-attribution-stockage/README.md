# Attribution du BAR NVMe et première prise I219

13 décembre 2026 · [English](README.en.md) · [Parcours et références](parcours.md) · [Recette et empreintes](reproduire.md)

**Dynabook TECRA A50-J I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.** Le noyau détient maintenant la réservation complète du stockage et peut confronter des titres indépendants au domaine courant. Le seul appelant qui possède aujourd’hui le domaine est le superviseur NVMe du laboratoire. Le Live ne dispose ni du fournisseur de garde ni d’une source habilitée pour ces titres. Aucune image active produite.

**MSI GE62 E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.** Le veto GM107 et les conditions propres à AHCI, aux alias, à DMI/PEG et à INTx restent en vigueur. Les observations passives rapportées sur `e61efb0e` conservent leur portée initiale.

## Où naissent les droits

| Responsable | Fait vérifié | Limite |
|---|---|---|
| NovaKernel, `pci_inventory::attribution_pci::Source` | Instance unique par démarrage. Refus des conflits de fonction, de plage entière ou de page du remappeur. Un jeton identifie la réservation retenue. | Exclusivité entre demandeurs de cette source. Aucun droit sur les agents du firmware ou sur une page non mappée. |
| `nvme_domain::discover` et `Stockage::reserver` | Après les exclusions de l’inventaire et la relecture PCI, avant le premier alias. La réservation traverse `Admission` et la création du domaine, sans PID anticipé. | Cette entrée Q35 connaît la translation nulle. Le gestionnaire n’établit aucune égalité générale entre adresse bus et adresse CPU. |
| Moteur NVMe et `Domain::prepare` | Après vérification du contexte publié par le stockage, `Stockage::lier` emprunte le propriétaire, le DID et la génération attestés par ce moteur. | Le PID ou le bail seul ne crée aucun titre. |
| `superviseur_nvme::Constat::dossier` | Emprunt de l’attribution actuelle. Vérification du démarrage, de l’identité PCI, de BAR0 intégral, de l’unité, du DID, du propriétaire et de l’époque. | Les identités relues du même domaine ne sont pas deux sources. La preuve de BAR, l’origine et la route demeurent absentes. |
| `Source::recevoir` et `Emprunt::confronter` | Dépôt unique d’une délégation opaque lié au jeton. L’émission et la couverture sont vérifiées aux consultations, la perte reste mémorisée. | Le seul constructeur de délégation disponible est sous `cfg(test)`. Le contrôle `couverture_bar` de 5U est maintenant compilable en x86_64 natif. |
| Retrait du bail et fin du domaine | `fin_stockage` ferme l’emprunt après retrait confirmé. La réservation demeure entre deux titulaires. La quarantaine la conserve et interdit une reprise. | `Drop` conserve le gestionnaire avec les cadres retenus. Le banc n’a pas libéré BAR0 vers un autre service. |

Le gestionnaire accepte BAR0 de classe NVMe `010802h` sans exiger d’identifiant Q35. Il contrôle taille PCI, alignement, dernier octet inclus et largeur de l’unité. La table croît par réservation distincte avec échec explicite et réutilise la génération mémorisée par fonction. Les compteurs ne bouclent pas. Une seule source de démarrage peut arbitrer cette interface, même après abandon. Le constructeur natif du gestionnaire ne permet pas de produire une délégation.

## Preuves nouvelles

Deux démarrages de `nvme-registre-lab`, Q35 x86_64, 256 Mio, deux vCPU, sans NIC. Même ELF et quatre acteurs identiques à ceux des deux cas correspondants de [eea73837](../v025-alias-nvme/README.md). La réservation couvre les 16 Kio PCI à `0xc000000000` avant la première projection des 8 Kio CPU. Le registre historique reste responsable des demandes concurrentes de son banc. Les conflits du nouveau gestionnaire ont été exercés sur hôte.

| Cas | Pilote / bloc / client et époque | Commandes | Fin |
|---|---|---|---|
| Lecture | 3/4/5 à 1 puis 6/7/8 à 2 | 16 administratives, 6 READ, 10 240 octets livrés | Deux retraits confirmés, 5 pages restituées par bail, 8 cadres de service retenus |
| Retrait interrompu | 3/4/5 à 1, autre démarrage | 6 administratives, 1 READ de 512 octets, une complétion QEMU, rien livré | 5 cadres en quarantaine, 13 au total, aucune réadmission |

Aucun WRITE ou FLUSH. Les octets et les séquences concordent avec la référence. Aux trois bornes de chaque bail, `prepare`, `actif` et `avant_fin`, l’emprunt local existe et `Dossier::exiger` renvoie `TitresAbsents` neuf fois. Après fin, les trois emprunts sont fermés. Le [lecteur](relire.py) rejette 90 et 43 altérations sur copies. Ces permutations, omissions et substitutions ne sont pas des pannes injectées en VM.

Sur Darwin ARM64 et x86_64 sous Rosetta, chaque ISA a exécuté 535 passages réussis avec recouvrements, dont 13 nouveaux tests distincts. Onze occurrences ignorées concernent les fixtures privées exclues des suites ordinaires. Les deux tests ciblés de la frontière passive sont inclus. Le compilateur refuse la mutation pendant l’emprunt avec `E0502`. Sur les seuls témoins hôtes, un DID absent donne `Domaine`, une couverture tronquée, étrangère ou révoquée donne `TitresInvalides`. La couverture complète de test atteint `SansAffectation`, avec zéro accès matériel. Aucun témoin n’obtient l’éligibilité.

Huit profils typés, 68 exclusions de composition, ABI 48 inchangée, 40 et 30 refus sur dossiers inchangés. Construction des ELF passifs `photo-decodeurs` et `live-admission-a8`, sans exécution. Aucun autre point mémoire, scénario de coexistence ni essai ArmVirt. Le changement porte sur le contrat de détention x86_64 et le cycle existant de deux cas READ. Aucune nouvelle fenêtre mémoire physique n’est demandée.

## Incidents et suite

- La première adaptation de test `fc76e5d0` tentait une mise à jour Rust de structure entre deux types de dossier différents. `E0308` est conservé. `3adffbc6` construit explicitement la description générique et refuse d’effacer une source existante. Les tests de dossier le vérifient.
- Le premier typage Live omettait les variables des trois acteurs embarqués. La recette passive les construit avant les deux ELF. Le lecteur initial comparait à tort les justificatifs Git de deux révisions différentes. Les deux reçus complets sont désormais épinglés séparément et les révisions des huit autres fournisseurs sont comparées.
- Le prochain raccord utile consiste à transmettre au même gestionnaire les observations PCI indépendantes d’une passe complète et de sa période, puis à confronter les mots du BAR, le chemin du pont et les fenêtres à l’attribution détenue jusqu’au retour. Refuser toute visite inconnue ou substitution. Avec des titres fournis par leur autorité, le contrôle doit pouvoir franchir `SansAffectation` uniquement sur accord effectif. La pièce R05 5725 seule reste insuffisante.
- Le gestionnaire de plateforme ou son moniteur authentifié doit corroborer la garde avant exposition, les agents persistants et le recouvrement jusqu’au retour. Le gestionnaire de ressources doit déléguer l’enfant I219 et les 32 pages de BAR0. Le stockage natif doit maintenir son propre domaine, ses titres et sa route sur l’unité partagée. Une remise après la sortie EFI est compatible si elle préserve cette histoire. La décision sur le fournisseur et le canal reste extérieure au noyau. Aucun nouvel inventaire tardif ne peut reconstruire cette période.
