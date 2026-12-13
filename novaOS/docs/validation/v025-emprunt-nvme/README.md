# v0.25.0 · Emprunt du domaine NVMe avant la prise Ethernet

13 décembre 2026 · [English](README.en.md) · [Recette, révisions et preuves](reproduire.md)

**Dynabook TECRA A50-J, I219-V13. La prise sans trame reste refusée.** Le contrôle froid sait désormais consulter les structures du superviseur NVMe du laboratoire. Sur les entrées préparée et active, il trouve un propriétaire et une époque concordants, ainsi qu'un préfixe mappé de deux pages pour un BAR de quatre pages. Il manque la route du contrôleur, les titres couvrant l'affectation complète et l'origine du suivi de stockage. Le premier refus de cette jonction est `reference NVMe absente`, avant préparation. Le premier blocage sur PC reste antérieur, faute de source indépendante de la période de garde.

## Provenance et limites

Dans NovaKernel `ef70e4e4`, les chemins ci-dessous sont relatifs à `novaOS/kernel/src`. Les valeurs sont celles des entrées Q35 représentées sur hôte. Aucun contrôleur n'a été exécuté dans cette campagne.

| Fait | Producteur et vérification | Limite |
|---|---|---|
| Segment, SID, identifiant et classe | `hardware/nvme_domain.rs::Bar::admitted` reprend l'inventaire passé à `qualify_nvme`. 0000:00:06.0, SID 48, 1b36:0010, 010802h. | La sélection vise le profil NVMe Q35. Elle n'identifie aucun NVMe du Dynabook. |
| Affectation PCI | BAR0 à `0xc000000000`, étendue 16 Kio issue du profil vérifié par `pci_inventory/lab_resources.rs`. Contrôles de largeur, alignement, fin et dépassement. | La taille provient de la géométrie de ce profil. Le contrôle commun n'impose aucune taille NVMe fixe. |
| Vue CPU | `Domain::emprunter_voisin` compare le compteur de `Bar` à `Memory.bar` et `len`, au mode du support et à l'époque. Deux pages dès `0xffffc90000144000`, soit 8 Kio. | La table MSI-X et le PBA restent hors de l'alias. La comparaison utilise la longueur du préfixe depuis la base PCI. La VA reste distincte. |
| Bail | `vtd_lab::Engine::emprunter_nvme` confronte le bail du domaine, le bail courant et celui de la publication. Propriétaire 83, époque 7. Domaine préparé ou actif, moteur publié, aucune invalidation en file. | Le moteur conserve la dernière identité après retrait. Le contrôle exige aussi l'état et la publication de la même époque. Aucun nouvel examen matériel de faute ou d'activité. |
| Unité et contexte | `Engine::initialize` conserve base, SID et largeur du DRHD. Le jeu DMAR fournit `0xfed90000` et 48 bits. `Engine::publish` associe au bail le DID 1 tiré des mots déjà relus par `lire_did`. | Les états sont fournis au test. Seuls le décodage et la relecture du contexte en RAM sont exécutés ici. Aucune appartenance à l'unité partagée du PC ou à `UNITES` n'en découle. |
| Route, titres et origine | `hardware/physical_dma.rs::Attribution::du_domaine` conserve trois absences. Le vecteur de faute DRHD `0x53` ne désigne aucune route NVMe. | Aucun index, vecteur ou destinataire NVMe établi. Aucun titre exclusif pour toutes les pages. Aucun couple démarrage et producteur du suivi continu. Une valeur zéro disponible reste distincte d'un champ absent. |

## Raccord exécuté

Le [sélecteur hôte](../../../tests/vtd_natif/emprunt_nvme.py) réutilise les structures et corps de méthodes du noyau dans l'assemblage contrôlé. Les [entrées inertes](../../../tests/vtd_natif/source_emprunt.rs) reprennent les jeux PCI et DMAR des tests existants. La fabrication de l'état préparé ou actif, des valeurs du bail et des mots de contexte est explicite. Aucun appel à `Domain::new`, `prepare`, `Engine::initialize`, `publish`, aux mappings ou aux destructeurs matériels.

Le [test](../../../tests/vtd_natif/emprunt_nvme.rs) injecte le domaine emprunté dans [le relais](../../../tests/vtd_natif/relais_dynabook.rs). Dans `Avant::verifier`, `PeriodeSuivie::couvrir` appelle une fois `Superviseur::observer` hors de `UNITES`. La sonde compte cet appel. Le test lit les champs séparément pour les assertions. `Attribution::reference` exige DID, route, titres non vides et origine avant la confrontation indépendante de `Detention`. La sélection commune avec le domaine existe uniquement dans cette projection privée hôte. L'emprunt interdit la mutation concurrente du bail ou de l'état par les références testées. Aucune seconde source ne complète une vue lacunaire.

- Sur chaque ISA, les [19 cas](../../../tests/vtd_natif/contre_emprunt_nvme.rs) rendent 2 vues partielles et 17 vues indisponibles. Le retrait, la quarantaine, la fermeture, une publication ancienne et les désaccords de propriétaire, d'époque, d'unité ou de mapping échouent. Toujours zéro préparation, registre vide et bilan des E/S simulées nul.
- Le témoin complet retire séparément titres, route, DID ou origine. Une liste de titres vide échoue aussi. Un index et une destination présents de valeur zéro passent la construction descriptive. La confrontation de la route reste obligatoire.
- Le [montage complet antérieur](../v025-voisin-froid/README.md) emprunte la même règle de complétude. Trois retours sur 26 cas NVMe, avec sa propre unité, SID 24 et DID 3. Les 22 cas du relais donnent deux retours. Ces retours de contrôle ne restituent aucune ressource matérielle et ne valident pas le domaine Q35.

## Étape suivante pour le Dynabook

Dans le profil `nvme-lab`, `main.rs:171-173,279-281` appelle `discover` puis `sched/process/nvme.rs::run`. Ce dernier reçoit `Admission`, puis construit le domaine. Dans `exercise`, `domain.prepare(peers.pids[0].number)` rattache le titulaire via `Engine::attach`. Ce trajet invité est contrôlé en types uniquement.

**Raccord local proposé sous mandat distinct.** À la sortie de `domain.prepare(pid)` et avant `Controller::prepare`, confronter l'emprunt au PID du processus, à l'identité PCI conservée depuis l'admission et aux ressources effectivement retournées. Vérifier la période jusqu'au retrait, puis l'indisponibilité de la vue après révocation ou quarantaine. Le critère de sortie est la concordance sur le titulaire effectivement créé et le refus systématique du bail périmé sans reconstituer de route ni de titres. Ce contrôle interne ne constitue pas une source indépendante de garde.

**Prérequis extérieurs.** La plateforme ou son moniteur doit établir la garde avant première exposition, sa continuité et la délégation exclusive de l'enfant I219, avec fin des usages Boot et exclusion des agents persistants. Le gestionnaire du stockage doit attester sur le même démarrage la couverture de l'unité partagée et des alias, le propriétaire, le DID, l'affectation intégrale, les titres, la route et le maintien du NVMe jusqu'au retour. La disponibilité d'un tel fournisseur reste inconnue.

**MSI E2400.** Les contrôles AHCI historiques, les 30 refus sur alias et le veto GM107 restent en vigueur. Aucune nouvelle preuve de continuité SATA. Les 40 refus Dynabook demeurent. L'entrée 010000h de `natif::installer`, les ponts, le Live et les droits des deux machines restent inchangés.
