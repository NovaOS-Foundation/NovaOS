# Dynabook I219-V13 et NVMe déjà détenu

13 décembre 2026 · [English](README.en.md) · [Recette, révisions et preuves](reproduire.md)

**Prise physique toujours refusée, même sans trame.** Le contrôle à froid sur hôte sait maintenant vérifier qui détient le voisin NVMe et chaque page de son BAR avant la préparation du relais, à la transition, à la décision et au retour. Pour le Dynabook, les pièces disponibles ne permettent toujours pas d'établir la source du périmètre antérieur, sa continuité ni cette détention. La capacité du firmware à les fournir reste inconnue.

## Ce qui a été exécuté

Le [relais](../../../tests/vtd_natif/relais_dynabook.rs) emprunte les informations du [superviseur de test](../../../tests/vtd_natif/nvme_froid.rs) sans bail Ethernet préalable. Le contrôle réutilise le code de NovaKernel, aux chemins de l'assemblage vérifié.

| Étape | Source et confrontation | Portée |
|---|---|---|
| Avant préparation | `Stockage::detenu` possède déjà le `Domaine` RAM, sa page PCI figée et le détenteur. `RegistresBar::bases` relit la base. Le stockage donne séparément l'affectation PCI, la longueur mappée et les titres ordonnés. | L'index et la destination sont une affectation de test. Aucune IRQ publiée à cette borne. |
| Quatre contrôles | `hardware/physical_dma.rs`, `relais_froid::PeriodeSuivie::couvrir` réemprunte `Superviseur::observer` hors de la garde de `UNITES`. Il vérifie la période avant et après, le producteur, le propriétaire et la longueur mappée, puis `Detention::confronter`. | Les pièces de continuité du NVMe, le recouvrement et la Chronique restent exigés. Des états identiques ne prouvent aucun intervalle. |
| Passage au registre | `Stockage::proteger` déplace une seule fois le même domaine dans le registre du banc. `peupler` représente l'état protégé. La page PCI préexiste à la racine RAM placée à 8 Kio. | Ni installateur ni modification de barrière. La transition est simulée. La source des titres est propre au banc. |
| Sous `UNITES` et au retour | `registre` vérifie le domaine Ethernet vide, les alias, le contexte, la route et les traductions. L'emprunt du superviseur copie les scalaires sous une garde distincte, sans autre verrou imbriqué. Les titres restent empruntés au stockage. | Le contrôle n'engage aucune ressource réseau. Un refus consomme le passage et conserve le stockage. Le retour vérifie la décision, sans restituer le lot. |

Dans `boot/diagnostic-5u/remise_plateforme.rs`, `partage::voisin::Ressources::decrit` partage le contrôle de classe, d'unité et de consommateur. L'ancien `Suivi::attribue` exige toujours le bail, le producteur, une fonction et un DID distincts du réseau, le BAR, la route et un mapping du voisin. La confrontation froide privée Darwin exige la classe 010802h. Elle contrôle la largeur d'adresse, la géométrie PCI, les bornes inclusives, le préfixe mappé et la couverture exacte de l'affectation par des titres de même fonction, DID, propriétaire et génération. Le contrat emprunte une tranche sans quota de pages. Il refuse trous, recouvrements et conflits avec DRHD, racine connue ou réservations. Le banc utilise une traduction PCI vers CPU identique et vérifie aussi IOVA, cadres et tables hors BAR. La complétude du registre fourni reste une obligation de l'autorité.

### Résultats par architecture hôte

Les [26 cas](../../../tests/vtd_natif/contre_nvme_froid.rs) traversent le même relais sur Darwin ARM64 et Rosetta x86_64. Le jeu synthétique fixe SID 24, DID 3, propriétaire 0x423e, génération 1, index 5, vecteur 0x51 et destination 3. Ces valeurs ne décrivent aucun PC. Une base identique de 0x90000000 et 8 Kio mappés ne dispensent jamais de vérifier la dernière page du BAR.

| Issue | Cas | Contrôle décisif |
|---|---:|---|
| Retour complet | 3 | BAR de 16 puis 32 Kio, et titre tiers strictement adjacent |
| Refus avant préparation | 15 | Référence absente, dernière page étrangère ou périmée, trou, recouvrement, étendue ou mapping discordant, identité, génération, DID, route, démarrage, producteur ou débordement |
| Refus à la transition | 1 | Dernière page devenue étrangère |
| Refus à la décision | 1 | Génération remplacée |
| Refus au retour | 6 | Dernière page, propriétaire, route, référence absente et deux désaccords présentés au registre sur copie |

Les tests contrôlent le domaine conservé, l'entrée de contexte et les deux mots de routage lorsque présents. Deux tests directs couvrent les limites d'adressage et les conflits de traduction. Les 22 cas du [relais antérieur](../v025-relais-dynabook/README.md) et les contrôles historiques NVMe et AHCI restent séparés. Les compteurs de passage sont des résultats du banc. Aucune décision ne dépend de leur valeur attendue.

## Où le stockage est enregistré aujourd'hui

1. **NVMe de laboratoire.** Dans `kernel/src/main.rs:171-173,279-281`, seul `nvme-lab` appelle `hardware/nvme_domain.rs::discover` puis `sched/process/nvme.rs::run`. `pci_inventory/lab_resources.rs::qualify_nvme` impose le Q35 1b36:0010 en 00:06.0 et un BAR0 de 16 Kio selon ce profil. Cette constante n'entre pas dans le contrôle froid. `Domain::new` et `Bar::map` mappent deux pages. Table MSI-X et PBA restent hors de l'alias. `session` puis `exercise` donnent le numéro du processus à `Domain::prepare`. `vtd_lab::Engine::attach` crée le bail propriétaire/époque, puis viennent `map_nvme`, `publish` et `exact_nvme`. SID 48 et DID 1 sont propres à ce moteur. Aucun lien établi avec `UNITES`, aucun titre complet de pages ou route IRQ exploitable par le relais. Ce trajet a été vérifié en types uniquement.
2. **Autres bancs.** Le [témoin hybride](../../../tests/efi_cooperation/hybride.rs) utilise `executer`, `Session::identite_stockage` et `hardware::relais::route` avec sa propre remise EFI/NVS et deux baux distincts. Le [constat historique](../../../tests/ethernet_pci/voisin_oem.rs) travaille avec un bail réseau. L'appel de `net_q35/gestionnaire.rs::enregistrer_double` dans le raccord 4F relève d'un autre banc. Aucun de ces parcours ne fournit un superviseur NVMe préexistant du PC.
3. **Nouvelle installation.** `physical_dma/natif.rs:544-548` choisit 0x56 pour 020000h et 0x51 pour 010000h. Dans `physical_dma/banc_q35.rs:427,464,688-710`, le NVMe est rejeté en amont et le second domaine actif concerne le témoin VirtIO 1af4:1042 au RID 0x40. Ni 010802h ni 010601h ne sont convertis en 010000h. Aucun lien démontré entre cette entrée et le NVMe du Dynabook. Les ponts derrière une racine neuve restent refusés.

## Décision pour le premier essai sans trame

- **Dynabook prioritaire.** Les archives redonnent 18 fonctions sur l'unité partagée et deux ponts. Premier arrêt avant installation, source du périmètre absente. La plateforme ou son moniteur doit attester la garde antérieure à l'exposition et son maintien, la délégation exclusive de l'enfant et de ses pages, la fin des usages Boot et l'exclusion des agents persistants dont ME/SMM. Le superviseur de stockage doit relier le même démarrage et le même intervalle au propriétaire et à sa génération, aux SID/alias, unité et DID, à l'affectation PCI intégrale et ses titres, aux mappings, à la route et au maintien du NVMe jusqu'au retour.
- **MSI.** Trente refus sur alias, veto GM107 maintenu, aucune nouvelle preuve de continuité AHCI. Les quarante refus Dynabook restent aussi en vigueur.
- **Prochain raccord logiciel proposé.** Sous mandat distinct, exposer en lecture seule les champs déjà détenus par `nvme_domain::Domain`, `Bar` et `vtd_lab::Lease`, uniquement tant que le bail est courant. Séparer étendue PCI établie, pages réellement mappées et données indisponibles. Vérifier la concordance propriétaire/époque et refuser le bail révolu, la quarantaine, l'absence de titres ou de route. Un état partiel doit laisser `Superviseur::observer` sans référence complète. Le passage au PC dépendra encore du producteur et du rattachement à la vraie unité partagée. Aucun changement de pilote dans cette tranche.
