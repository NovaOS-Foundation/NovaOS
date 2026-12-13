# NovaOS v0.25.0 · Ce que DXE attribue au disque de démarrage Q35

13 décembre 2026 · [English](README.en.md) · [Recette, révisions et empreintes](reproduire.md) · [Résultats par démarrage](resultats.json)

**Le BAR1 du contrôleur VirtIO-blk est identifié et couvert sur les douze relevés. Son attribution à l’enfant reste inconnue.** DXE renvoie un descripteur de 1 Mio avec un `DeviceHandle` nul. Le BAR mesure 4 Kio. L’image désignée par `ImageHandle` ne correspond à aucun des deux handles PCI comparés. Rien n’établit l’exclusivité. Le noyau ne reçoit aucun droit sur le disque par cette voie.

## Du volume chargé à l’arrêt du BSP

1. Dans le [PE de laboratoire](../../../tests/efi_cooperation/src/amont.rs), avant les deux cartes du producteur et avant `StartImage`, [identifier](../../../tests/efi_cooperation/src/observation_dxe/pci.rs) part du chemin du volume chargé. Il rapproche les préfixes des handles du pont et de l’enfant, puis `GetLocation`, le segment du pont et les mots PCI aux offsets 0, 8, 12, 16 et 20. Le chemin direct Q35 a ses propres contrôles de topologie.
2. `GetBarAttributes(1)` fournit la ressource mémoire enfant. `Configuration` permet de vérifier son inclusion dans une fenêtre racine unique. La copie du premier appel est libérée. La seconde appartient au pont. Le [lecteur GCD](../../../tests/efi_cooperation/src/observation_dxe/gcd.rs) contrôle la signature, le CRC et l’entrée de service avant deux parcours des intersections par leur premier et dernier octet. Il compare les handles avant de coder leur relation, puis revérifie l’adresse PCI, l’identité, la classe et les deux BAR. Les contrôles reprennent les principes de [ressources_mmio.h](../../../boot/preparation-a8/ressources_mmio.h) sans modifier A8. Le témoin n’effectue aucune lecture du contenu du disque ou de registres opérationnels, aucune écriture de configuration et aucune prise de pilote. Limine et le démarrage gardent leurs propres lectures.
3. [Le conteneur v4](../../../tests/efi_cooperation/liaison.rs) associe au lancement un relevé de stockage distinct dans la première des deux pages NVS. Aucune page supplémentaire. Le [BSP](../../../tests/vtd_natif/amont_bsp.rs) le retire une seule fois après contrôle des cartes. [examiner](../../../tests/vtd_natif/constat_dxe.rs) interprète le relevé sans utiliser les services EFI. Son verdict ne décide ni de l’éligibilité réseau, ni d’un transfert, ni des cinq protections. La sélection v3 sans témoin garde son format.
4. Le [lanceur](../../../tests/vtd_natif/isolation_q35.py) interroge `query-pci` sur le canal du processus QEMU après l’arrêt normal du BSP et avant sa terminaison. Le [lecteur](../../../tests/vtd_natif/lire_dxe.py) rapproche commande, image, génération, phase, inventaire, chronologie et champs des deux copies. QMP ne renseigne ni les handles de DXE, ni l’historique de l’attribution.

| Élément | EFI et relecture BSP | Comparaison indépendante |
|---|---|---|
| Chemin et fonction | Racine ACPI PNP0A03 UID 0, `0000:00:05.0`, `1af4:1001`, classe `010000`, révision 0 | QMP retrouve le bus, la fonction, les deux identifiants et la classe `0100`. Pas d’interface ni de révision dans ce contrôle QMP |
| BAR0 | Mot `0x6001`, ports à `0x6000` | 128 octets selon QMP, sans dimensionnement par écriture |
| BAR1 | Index 1, offset `0x14`, mémoire 32 bits non préchargeable, base hôte et PCI `0x80000000`, 4 096 octets, traduction et attributs de ressource à zéro | Même base, même taille et même type QMP |
| GCD | Un descripteur MMIO type 3, `[0x80000000, 0x80100000)`, attribut actif 1, capacités `0xc700000000026001`, image 3, appareil 0 | Toute la page est couverte. L’image « autre » est non identifiée. Aucun détenteur enfant déductible, même à géométrie stable |

**Contre-exemple observé.** La [projection réseau](../../../tests/vtd_natif/projection_fermee.rs) désigne `00:01.0` et une plage fictive de 128 Kio à cette même base. QMP ne voit aucune NIC. Dans `Bus::insert`, les adresses du modèle indexent des mots RAM copiés dans la fenêtre privée. Les lectures MAC n’atteignent pas la page du disque. Le [test de non-substitution](test_verifier.py) remplace la fonction dans les deux copies et tente de promouvoir le verdict en attribution enfant. Les deux mutations sont refusées.

## Réception

Un seul PE, un seul noyau et le même acteur Ring 3 sur 18 démarrages Q35 x86_64 TCG mono-vCPU sans NIC. Chaque ligne s’applique séparément à TGP et ALX. Les six éligibilités concernent le contrôle fermé. Les douze autres verdicts sont des refus attendus.

| Édition et RAM | Sélection par famille | Décision réseau par famille | Mots MAC interceptés TGP / ALX |
|---|---|---|---|
| v4, 384 Mio | ok | Éligible | 16 / 10 |
| v4, 384 Mio | concurrent, route | Deux refus avant lecture | 0 / 0 |
| v4, 384 Mio | rupture | Continuité perdue après lecture, refus à la décision | 16 / 10 |
| v4, 384 Mio | retrait-retour | Décision favorable puis retrait réel de SEND, refus au retour | 16 / 10 |
| v4, 4 Gio | ok | Éligible, premier cadre `0x140043000` | 16 / 10 |
| v3, 384 Mio | ok | Éligible sans relevé de stockage | 16 / 10 |
| v3, 384 Mio | autre, attribut-temoin | Deux refus en amont du rattachement | 0 / 0 |

À chaque démarrage, PID 1, canal SEND 4611686018427387905, incarnation 1, époque 1. Le PID 2 sur le canal suivant ne récupère pas le titre. Dix-huit générations et repères distincts. Dans `Domain.oem`, 258 pages TGP ou 259 ALX, cinq tables, voisin intact, aucun dépôt DMA/IRQ, aucune activation, trame ou restitution. La contre-épreuve `autre` s’arrête avant la trace de carte Limine. Une première tabulation exploratoire supposait ce champ toujours présent. La reprise tient compte de cette absence.

En v4, les deux lectures NVS amont concordent par démarrage. À 384 Mio, cartes de 5 904 puis 6 000 octets côté Limine. À 4 Gio, 5 712 puis 5 904 pour TGP et 5 616 puis 5 808 pour ALX. Pas de 48 octets, version 1. Les deux pages sont dans la même étendue de 8 192 octets à `0x06100000`, type 10 et attributs 15. Le BSP confirme NVS et une copie en lecture seule non exécutable. Ces constats aux bornes ne prouvent ni continuité temporelle, ni dernière clé acceptée à la sortie, ni authenticité du firmware.

### Contrôles et limites

- Darwin ARM64 et Rosetta x86_64, par ISA. 31 tests du PE, 16 d’import, 45 du gestionnaire, 19 de séparation des usages, 19 de la sonde d’import et 110 projections v3. Les suites se recouvrent. Les 4 095 découpes intérieures possibles d’une page sont vérifiées sur hôte, ainsi que l’absence, la confusion de démarrage ou d’usage, l’autre fonction, les trous, recouvrements, attributs et rôles incohérents. Aucun défaut GCD n’a été injecté dans le firmware.
- Par ISA, 62 tests de réservation, 51 d’unité, 33 de parcours, 76 cas de continuité et 69 tests à froid. Les deux entrées privées écartées du passage général sont rejouées sur pièces par les recettes DMAR et trajets. Les neuf tests de dossiers, les 40 + 30 refus et le veto GM107 restent inchangés. Filiations 3/3, ABI 9 + 5, 48 sélecteurs, 257 fonctions. Les 13 + 13 compositions noyau et six configurations PE interdites sont refusées.
- Par ISA, 42 tests des lecteurs et lanceurs, puis six du lecteur consolidé. 5 294, 1 056 et 2 528 mutations rejetées respectivement en v4 à 384 Mio, v4 à 4 Gio et v3 à 384 Mio, soit 8 878 par relecture. Ce sont des copies hors ligne. Les 119 anciens démarrages sont relus à leur révision avec 13 tests, sans les recompter. La relecture historique depuis l’arbre v4 refusait à juste titre la différence de lanceur.
- Les cinq noyaux dépouillés à froid ont le même texte externe que leurs références. Des données chargées et certains ELF incorporés diffèrent. Le modèle autonome compilé séparément diffère aussi, y compris quatre chemins de source. L’équivalence globale n’est pas établie. Vérifications de construction et d’exclusion uniquement sur ces produits. Aucun rejeu actif OEM, NET4, EDU, NVMe/AHCI, ArmVirt, UTM ou des menus. Le collecteur est limité au relais privé Q35. Les seuils de 16 à 128 Gio ne modifient ni les deux pages existantes ni le format. Le cas au-delà de 32 bits pour le lot a été exécuté à 4 Gio. Le BAR observé reste sur 32 bits.
- Premiers échecs conservés dans le lot privé. Ajout du champ `dxe` manquant dans la projection de test, sonde sans bibliothèque standard réorientée vers le manifeste noyau qui demande déjà `sha2/force-soft`, variable zsh réservée remplacée, méthode `tracer` exercée par une régression sous `-D warnings`. Les échecs de montage précèdent le candidat intégré. Aucun premier commit fournisseur fautif établi. L’avertissement historique de `rust-objcopy` persiste, faute de résolution de `@rpath/libLLVM.dylib`. Le `llvm-objcopy` figé a reproduit chaque ELF chargé. Aucune installation. Aucun échec des 18 VM.

## Clôture du banc

Environ 36 minutes actives sur 180, trois apports en parallèle. Trois séries séquentielles, une copie inactive temporaire par série. Contrôles de PK, KEK, db, dbx et du journal avant et après chacun des 18 démarrages. Originaux identiques, trois copies retirées et verrou libéré. Les avertissements de dépréciation des outils déjà présents n’ont pas interrompu la lecture.

L’archive privée `OS-archives/v025-dxe-1213` contient 399 fichiers au manifeste. Les trois chemins du noyau chargé partagent un exemplaire. Quatre produits sur 21 référencent une copie historique vérifiée. Les sondes conservent 53 contenus pour 117 références. Aucune image de VM archivée. Croissance mesurée d’OS-archives de 53,38 Mio, total 135,58 Gio. Le dépassement du budget initial de 100 Gio reste à examiner par chaîne de dépendances lors de la prochaine revue de conservation. Aucune archive ancienne retirée.

Après examen des dépendances de 337 QCOW, 936 liens et des configurations locales, retrait des 37 dérivés comprenant les 18 images synthétiques. Les deux assemblages temporaires propres au lot ont été contrôlés contre 9 211 et 9 202 objets avant retrait. OS-build à 9,99 Gio avant et après. Espace libre relevé de 236,12 Gio au début, minimum échantillonné de 232,03 Gio, environ 235 Gio en fin de campagne.

Ordre NovaOS, NovaKernel, NovaDrivers, NovaNet. Branches locales 33/14/8/5, worktrees 17/6/7/4, références distantes locales hors HEAD 1/1/1/0. Le nombre actuel sur GitHub n’a pas été vérifié en l’absence de contact distant. Un chantier coordonné, trois worktrees existants réutilisés et laissés propres. Conservation des filiations, des chantiers suspendus et de la branche documentaire. Pas de publication ni de fusion. A8 fermé, mandat physique 3 non engagé.

## Frontière d’admission

| Cible | Première pièce externe et suite nécessaire |
|---|---|
| Dynabook TGP/I219 `00:1f.6` | Historique de garde DMA/IRQ du même démarrage depuis avant exposition, provenant du firmware et du moniteur précoce authentifié. Puis titre de l’enfant par le gestionnaire PI/GCD, exclusion ME/SMM et continuité NVMe `58:00.0` sur l’unité partagée. |
| MSI E2400 `03:00.0` | Même origine attestée sur ce MSI. Puis preuves des alias et routes bidirectionnelles locales, DMI/PEG, titre enfant, INTx masqué, non-interférence GM107 et préservation du bail AHCI `00:17.0`. |

**Prochain développement local proposé.** Réutiliser [racine et ouverts](../../../boot/passif-cible/transport.rs) et [l’inventaire des ouvertures EFI](../../../tests/efi_cooperation/src/retrait.rs) pour confronter, sur la même fonction émulée, les relations `BY_CHILD_CONTROLLER` et `BY_DRIVER` du pont et de PCI I/O avec les handles GCD. Critère de sortie proposé, distinguer l’agent du bus, l’utilisateur du contrôleur et les ouvertures propres au collecteur, refuser une attribution ambiguë et conserver un détenteur inconnu si le lien manque. Cette étape reste à autoriser. Elle ne délègue pas le BAR et ne remplace aucune [garantie d’admission](../v025-garanties-admission/README.md).
