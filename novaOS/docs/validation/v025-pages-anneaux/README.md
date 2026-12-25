# v0.25.0 · Anneaux complets sous bail en invité

[English](README.en.md) · [Recette](reproduire.md) · [Soldes et empreintes](resultats.json) · [Témoins](temoins.json)

## Portée du 11 décembre 2026

À partir de NovaOS `904642adccf18a82eba0938f4101dee6ff4c7a65`, le courtier est passé de la seule case courante à des pages complètes. Sur les deux ISA, le pilote isolé propose son plan par PORTAL, le noyau valide les ressources, programme et relit le modèle puis copie la réponse avant armement. La station, le pilote et le pair logiciel ont des espaces distincts. Les appels, pages, échanges et sorties sont exécutés dans l’invité. Les registres, traductions de carte, causes et acquittements de ces profils restent simulés. Les deux profils utilisent `-nic none`.

| Révision exécutée | Identité |
|---|---|
| NovaOS | `977c8c8bbdd65d0ab706d3fa3932a08a3f6259f3` |
| NovaKernel | `fe9c48d1a1f8d05d3f32aa0ac161600309d32844` |
| NovaDrivers | `a06e57caa4de18776c406208b76339e7399a2721` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |
| Reçu SHA-256, neuf verrous | `f33c771b923079c734e5b7018cd01fac2903d9d253efa3e1ec15ab7669deadfa` |

Seul le verrou Kernel avance. Les changements de NovaOS portent aussi sur l’acteur de laboratoire, les scénarios, les lecteurs et leurs contre-épreuves. Les profils et le pilote de NovaDrivers fournissaient déjà les dimensions nécessaires.

## Contrat contrôlé

Dans NovaKernel, `novaOS/kernel/src/sched/process/ipc/thread_probe.rs` contient le registre de `KernelFrame`, `Banque::{plage,complet,case,pret,mouvement,solder,vide}` et la clôture. Les ressources appartiennent à une génération, un canal, un cadre privé et une famille. Le courtier vérifie titulaire et capacité. Les alias CPU réservés au noyau sont contrôlés par lots de 24 dans les trois espaces (`memory/user.rs`). Les traces encodent les suites d’alias contigus et leurs ruptures. Le lecteur les redéploie et contrôle les collisions avec les cadres retenus. Ce sont des alias invités.

| Modèle | Anneaux de 256 cases, droits vus de la carte | Cadres de 4 Kio |
|---|---|---|
| TGP | TX et RX de 16 octets, lecture et écriture | 2 + 256 + 1 privé |
| ALX | TPD de 16 et RFD de 8 en lecture, RRD de 16 en écriture | 3 + 256 + 1 privé |

Les 256 cadres de données couvrent deux fois 256 tampons de 2 048 octets, TX en lecture et RX en écriture. Le registre de 259 entrées au maximum suit cette géométrie. Un prêt par sens. Avant exposition, origine zéro vérifiée, addition contrôlée, alignement, fin exclusive, rôle et traduction de chaque page. En cours de prêt, contrôle du rang, de l’adresse du descripteur et des droits de la plage de 2 048 octets. Les descripteurs et données occupent les cadres du registre. Le consommateur TX ALX reste distinct de la mémoire TPD. Le descripteur normalisé de 16 octets dans le message PORTAL de 128 octets reste inchangé.

Le solde vérifie le retour avant crédit et efface les zones soldées. Après sortie et révocation, la restitution exige également le contrôle de toutes les pages, remplissage compris, et le retrait des traductions. Un doute conserve les cadres et le registre. Le tas NET4 compte trois allocations par bail conservé. NET3 réserve quatre places de conservation et NET4 quatre cas engagés puis 27 refus terminaux. Ces bornes de scénario ne définissent aucune capacité matérielle. Une réserve pleine interdit la suite. Aucune identité de réallocation supposée.

## Correction de géométrie

Dans `d029d9da121fd9a48b459d91e6b0f387e899865c` (Kernel) et `1bd33d4189aa1f8608e046cd0ec7b4b6a614a380` (lecteur NovaOS), le pas de 16 du fil était appliqué au RFD ALX. Les adresses divergeaient dès l’indice 1 et sortaient de la zone utile dès l’indice 128. L’ancien modèle gardait une case. Aucun débordement physique observé. Les conclusions historiques d’adressage RFD sont remplacées ici. Les identités, contrôles IPC et comptes indépendants restent attribués à leur révision.

Référence indépendante du calcul noyau, `novaOS/user/killer-e2400/profil-cpu.toml` lignes 10–15 de NovaDrivers. [Le lecteur](../../../tests/vtd_natif/lire_pages.py) recalcule les mots, rangs et adresses. Aux rangs 255, 256, 257, les deux invités produisent en hexadécimal TPD `1fe0/1ff0/1000`, RFD `27f0/27f8/2000`, RRD `3fe0/3ff0/3000`. La dernière RFD occupe [0x27f8, 0x2800). Le noyau refuse 16 octets à cet endroit et tout départ à 0x2800. Le rang 1 est refusé quand 257 réoccupe l’indice zéro.

## Résultats par démarrage

Q35 x86_64 Ring 3 et ArmVirt/GICv2 AArch64 EL0, TCG, un processeur. NET3 et NET4 à 384 Mio, NET4 aussi à 4 Gio, d’abord reconstruit puis apparié avec les mêmes noyaux et acteurs par ISA. La seconde taille contrôle les placements réellement obtenus. Aucun essai de pression ou d’adressage haut imposé. 16, 32, 64 et 128 Gio omis car les populations sont bornées par les profils, les conversions vérifiées et les algorithmes généraux de traduction et d’allocation inchangés.

| Parcours | Résultat dans chaque VM concernée |
|---|---|
| Tous, générations 10 et 11 | Épuisement injecté après 129 prises réelles. 129 rendues avant publication, puis réservation complète. |
| NET3, 10–13 | Quatre dialogues longs, deux retours et deux conservations avec dettes. |
| NET3, 14–19 | Par famille, zéro trafic, un échange ARP, puis trois émissions sans réponse. Six retours. |
| NET3, 20–21 | Une paire puis altération de la case RX 200 après fermeture. Deux conservations malgré des dettes nulles. Total NET3 de 1 038 cadres retenus avec les cadres privés. |
| NET4, 10–19 | Dix dialogues longs. Arrêt réel imposé du pilote en 12, 13, 16, 17 avec TX et RX dus. En 16 et 17, retrait ou redirection de traduction RX au rang 405 et refus. Reprises sur ressources distinctes en 14, 15, 18, 19. Six retours. |
| NET4, 20–34 | Quinze refus avant armement, couvrant garde, plan, perte partielle, relectures, réponse supprimée, cause et charge ALX. INTx masqué. |
| NET4, 35–46 | Pour chaque famille, page RX médiane ou finale absente, mauvais droit final, adresse décalée, fin débordante, alias vers un cadre retenu. Zéro dépôt. Deux rappels révoqués par refus. Total NET4 de 8 045 cadres retenus, quatre voisins préservés, admission supplémentaire refusée. |

Par dialogue long, 410 TX et 404 RX soldés, 71 434 et 71 066 octets. Ethernet, ARP/NDP, IPv4/IPv6, DHCPv4/v6, DNS A/AAAA, ICMP, UDP et TCP. Le lecteur rapproche les trois processus, l’empreinte cumulée des répétitions UDP et les soldes. Les dettes injectées en plus restent séparées. Les 1 771 lignes BAIL de chaque démarrage concordent avec le témoin par ISA.

Par journal NET4, 54 mutations des pages, 783 du dialogue, 30 de l’isolation et 10 de l’ordre refusées. NET3 donne 31, 196, 30 et 12. Il s’agit de copies altérées hors ligne. Sur Darwin ARM64 et x86_64 Rosetta, 54 tests ordinaires par ISA et les deux tests privés séparés, dont 36 cas de programmation, 76 retraits courts et 103 historiques relus. Contrôles de succession Kernel/Drivers et du registre conformes, 257 fonctions, 48 sélecteurs, 12 paires FR/EN. Les 70 refus PCIe et le veto GM107 restent en vigueur.

## Comparaison, anomalies et témoins

La construction indépendante à 4 Gio (`grand`) a les mêmes acteurs et le même reçu que celle à 384 Mio, mais des ELF noyau différents, y compris après retrait des symboles sur Q35. Cause non établie. Le contrôle strict a refusé la comparaison binaire. Les deux journaux restent identifiés séparément. Deux nouveaux démarrages à 4 Gio (`paire`) reprennent les binaires exacts de 384 Mio. Leur concordance est obligatoire, y compris les décisions par génération. Les huit démarrages des familles cumulent 84 baux armés, 52 restitutions, 32 conservations après armement dont 24 arrêts imposés, et 162 refus conservés avant armement. Chaque VM repart de zéro.

Le préessai 3 a échoué sur Q35 à la génération 16 (sortie 255). La trame d’essai artificielle était refusée par le filtre. Le cas négatif permanent vérifie le refus sans engagement, puis la voie positive utilise une vraie demande ARP de la pile. Préessais et candidats figurent dans [la provenance](provenance.md). La relecture Arm nécessite le Python LAB. Le lecteur hors ligne charge sa recette sous un nom distinct pour éviter la collision avec le module historique `campagne` du lot 6. Les deux erreurs de relecture ont été corrigées sur les mêmes traces.

Après reconstruction, les noyaux voisins diffèrent du lot précédent. Rejeu Q35 distinct à 384 Mio. Huit cas par contrôleur NVMe et AHCI, avec lecture autonome, erreur, IRQ absente, délai, interruption, contenu incorrect et deux refus EFI. Douze cas 82574L, 30 mutations rejetées. Série longue de 611 TX dont 608 livrées et 319 RX. MSI 2/2 puis 4/4, MSI-X 4/4 puis 4/4. Le 3/4 MSI historique reste inexpliqué. Aucun de ces témoins n’exerce du DMA TGP ou ALX.

## Limites

Deux fenêtres restent hors preuve, disparition entre consommation et DD, puis achèvement matériel d’un ancien DMA ou d’une IRQ après scellement. Le raccord de laboratoire ne donne aucun titre matériel. Sans [garanties de plateforme](../v025-retrait-court/plateformes.md), maintenir le refus. Dynabook requiert garde DMA initiale, titre PI/GCD et BAR exclusif, maîtrise SMM/ME/Runtime, remise UEFI, NVMe préservé et repos MAC/PHY avec SWFLAG. MSI requiert la garde initiale et la remise, la séparation DMI/PEG et locale bidirectionnelle, la non-interférence GM107, SATA préservé, la purge MSI avec INTx masqué et le repos ALX. Les communications physiques et le démarrage physique n’ont pas été essayés. A8 fermé, v0.25.0 ouverte.
