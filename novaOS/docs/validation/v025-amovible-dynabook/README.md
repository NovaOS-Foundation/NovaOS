# Dynabook · Démarrage amovible en laboratoire · Lot 7

[English](README.en.md) · [Décision MOE](decision.md) · [Recette](reproduire.md) · [Relecture](relire.py) · [Lot 6](../v025-unique-dynabook/README.md)

**13 décembre 2026. Q35 a lancé le fichier du lot 6 depuis l’unique ESP du disque USB émulé.** La préparation du support en laboratoire s’arrête ici. Le firmware du TECRA A50-J n’a pas été essayé. Aucun support de terrain n’a été produit.

## Provenance et contenu

| Élément | Valeur |
|---|---|
| NovaOS, reconstruction | `66e4e69a53bcce70437810c34970455e04bb7b3e` |
| Générateur et banc | `057410c7a4d745eaa2833ae609fb823a863dec7c` |
| Relecture corrigée et campagne | `35d326b5ca259282ccd1448fbe71ad4437fe5bff` |
| EFI/BOOT/BOOTX64.EFI | 37 888 octets, SHA-256 `6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b` |
| LICENCES.TXT | 278 433 octets, SHA-256 `cb3cccc75709db3704a1e401a96c4243d142d3afb77b220f4faad2703df156a3` |
| Disque brut | 71 303 168 octets, SHA-256 `67150890450aeee2f323102f11b120b69d5ae8ff042437eb98d912bfccc7253f` |
| ESP | SHA-256 `57e9c53ad42fa782cb4a38f80ba2f397f31016f2a760b4635b2641f56c3a8070` |
| Preuves privées | `OS-archives/v025-amovible-dynabook-1312`, 36 pièces, manifeste SHA-256 `7c7e2f097b68a0c36510b0b50ea36179ba3e46de5a4b66827f873ac64e9510aa` |

Le [générateur](../../../boot/dynabook-remise/amovible.py) réutilise la géométrie GPT et le volume FAT32 du [support passif 5N](../../../boot/diagnostic-5n/support.py). Le format de cette recette fixe 68 Mio et des secteurs de 512 octets. L’unique partition couvre les LBA 2 048 à 69 631 inclus, soit 33 Mio. Le reste hors tables est nul. Aucun volume de journaux. Les bornes et les GUID identifient cette édition du banc et ne limitent aucun pilote. Création exclusive dans un répertoire privé, refus si ambiguïté et transmission du même fichier ordinaire ouvert en lecture seule.

Le [lecteur indépendant](../../../boot/dynabook-remise/lire_amovible.py) contrôle le MBR protecteur, les deux en-têtes et tables GPT, les CRC, les copies FAT et secteurs de service, les entrées, les chaînes et les espaces libres. Les deux fichiers réextraits concordent aussi avec le lecteur passif. Un seul PE, 12 pages en mémoire, sans certificat intégré, aucun autre chargeur, OS ou repli. La bannière reste **LAB 6**. Le contrôle de structure et l’identité binaire permettent de réutiliser les conclusions du lot 6 sur le diagnostic autonome.

## Mesures

- Darwin ARM64 et x86_64 sous Rosetta. L’import immédiat de `tomllib` dans `qualifier.py` empêchait le lecteur d’atteindre ses tests avec Python 3.9.6. Premier échec conservé dans `import-initial`. L’import se fait désormais uniquement pour les contrôles Cargo. Même disque avant et après correction. Les [régressions](../../../boot/dynabook-remise/essai_amovible.py) rejettent par architecture 24 copies altérées et 7 cas de sortie ou de sélection. Les deux relectures rejettent également 16 mutations de traces chacune. La reconstruction a reproduit les traces du PE du lot 6 sur les deux ISA.
- Un seul démarrage Q35 TCG x86_64, 384 Mio, un processeur, sans NIC, SATA ni CD. Aucun périphérique physique transmis. Le changement de support ne modifie ni l’allocation du PE ni le noyau. Aucun point mémoire supérieur, essai Live, A8 ou essai de prise sur Dynabook ou MSI. Les preuves existantes restent à leur portée.
- Le [banc](../../../boot/dynabook-remise/laboratoire_appel.py) a confronté la configuration QMP au journal série. OVMF charge et démarre `Boot0001` sur `PciRoot(0x0)/Pci(0x5,0x0)/USB(0x0,0x0)`. QMP identifie le contrôleur qemu-xhci, le périphérique USB MSD sur le port 1 et le seul volume de données amovible en lecture seule. 65 opérations de lecture, 560 640 octets. Zéro écriture comptabilisée, y compris échec ou commande invalide, zéro vidage et zéro désallocation. Réextraction et empreintes inchangées après arrêt.
- À 2,747 s le programme attend. Le clavier virtuel envoie D à 3,854 s puis V à 6,142 s, après la seconde invitation à 5,038 s. Chaque touche est relâchée. Une seule décision, produit et BIOS discordants, avant lecture PCI par le diagnostic. 41 captures identiques à 1 280 × 800 sur 14,585 s pour 15 s demandées. Les invitations, le résultat et l’expiration sont identiques au pixel près au lot 6. L’écran de retour identifie cette fois le support USB.
- À 22,265 s le firmware rapporte le retour attendu `EFI_ABORTED`. OVMF rappelle l’application. Sans saisie, cette seconde invitation expire à 35,407 s puis OVMF signale l’absence d’option amorçable. Aucun deuxième diagnostic, appel de chargement, redémarrage ou sortie des services par le programme. Comportement de ce firmware uniquement.

## Intégrité et retrait

Neuf verrous identiques. NovaKernel `1125e002`, NovaDrivers `af574708`, NovaNet `bf3f5920` inchangés. Sous verrou exclusif, une copie 5M inactive. Originaux et PK, KEK, db, dbx vérifiés avant et après. Initialisations OVMF admises `certdb=04000000` et `VendorKeysNv=01`. Copie retirée sous verrou puis verrou libéré.

Pic échantillonné de 2 549 108 Kio. Trois assemblages vérifiés (9 488, 9 491, 9 491 fichiers). Contrôle des ouvertures, consommateurs et dépendances dans le périmètre du lot, sans inspection des chantiers exclus. Retrait de ces assemblages, du disque et des autres temporaires du lot. Ajout privé de 1 280 Kio, archives à 89,005 Gio. Volume partagé à 389,298 Gio libres au départ et 389,062 Gio au scellement. La variation globale n’est pas attribuable au seul lot.
