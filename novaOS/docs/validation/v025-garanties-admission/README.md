# Admission Ethernet · décision du 11 décembre 2026

[English](README.en.md) · [Recette et résultats](reproduire.md) · [Dossier de départ](../v025-retrait-court/plateformes.md)

**Aucun des deux contrôleurs n’est admissible.** La revue et la correction logicielle du mandat 1 sont terminées. La garde de chaque plateforme reste à établir. A8 fermé, v0.25.0 ouverte. Aucun raccord actif, essai ou contact engagé.

## Ce que le correctif change

Dans NovaKernel, sous `novaOS/boot/diagnostic-5u`, **R** désigne `remise_plateforme.rs` et **P** `ponts.rs`. Sous `novaOS/kernel/src`, **M** désigne `memory` et **N** `hardware/physical_dma`. Révisions complètes dans la recette.

* **Origine (D1/M3).** R, `Chronique::ajouter` (601) impose quatre pièces inédites par intervalle et lie la sortie à la dernière carte EFI. Le consommateur `Protegee::controler` (1238), joignable par `Inventaire::reprendre_protegee` (1367), pouvait recevoir directement une observation de `Surveillance`. Un préfixe intact et des références non nulles laissaient passer une pièce répétée ou une dernière carte discordante. Le témoin acceptait cinq mutations, y compris après réservation. L’ancien test nominal répétait lui-même la même pièce.
* Les deux côtés utilisent maintenant `pieces_fraiches`. Chaque nouvelle ligne est confrontée aux trois autres pièces de la ligne et à tout son préfixe, y compris les ajouts du même lot. À la sortie EFI, la carte doit égaler celle de la dernière tentative. Une reprise légitime peut changer la carte. Quatre refus avant réservation, une quarantaine après, aucune étape sur ces cinq erreurs. Préfixe immuable, phases, génération, couverture jusqu’à l’instant courant et plafond de journal inchangés. Coût quadratique cumulé de comparaison des pièces, sans nouvel index ni relèvement du budget.
* Le contrôle établit une cohérence interne. Des identifiants distincts n’authentifient ni les mesures ni leur origine. La clé EFI et les incidents bruts restent contrôlés chez le producteur. Les bancs `novaOS/tests/ethernet_pci/production.rs` et `novaOS/tests/efi_cooperation/src/modele.rs` passaient déjà par la chronique. Aucune acceptation erronée d’une machine réelle n’a été observée.

## Frontières qui restent fermées

**Garde.** Pour chaque PC séparément, faire correspondre carte et stepping, image firmware mesurée, réglages, segment/RID, unité, maître et alias, pages et routes, génération, tentative EFI et carte finale. Exiger filtrage ou inhibition avec drainage antérieur dès la première exposition, y compris des allocations, pendant Stop, chaque reprise et le recouvrement, jusqu’au drainage terminal. Il faut une chaîne vérifiable ancrée avant l’exposition, fournie par l’intégrateur de plateforme ou par un mécanisme technique équivalent. Un état final ne reconstruit pas cet intervalle. R, `Inventaire::partage` (965), `garder` (1382) et le journal vérifient des entrées de laboratoire. N, `natif.rs::installer` (452) traite les origines froide et dormante sous conditions. Aucune conversion automatique entre ces chemins.

**Titre.** `admission_a8.rs` appelle M, `mac_passif.rs::relever_mac` (43) avec remise absente dans l’appel suivant. Si les contrôles antérieurs passent, `sonder_mac` refuse « delegation exclusive absente » avant le premier mot. Un diagnostic terminé ne prouve aucune lecture MAC. M, `delegation_mac.rs` (`Gel::recevoir`, `reprendre`, `ouvrir`, `verifier`) et `mmio_passif.rs::verifier_page_titree` exigent une délégation liée au démarrage et à la carte, puis contrôlent toutes les pages. La voie native revalide à la même époque la sortie des services, la fin du producteur de démarrage, l’exclusion des agents, la continuité mémoire et l’exclusivité de route et de cache. Ni producteur physique raccordé ni droit actif déduit de cette lecture.

**Transfert et retrait.** R, `cooperation::Graphe::exact` (1493), `produire`, `recouper_sorties` et `reprendre_cooperative_ram` (1778) traitent un profil réduit avec enfant terminal unique. Les graphes OEM restent à établir intégralement. N, `natif.rs::prendre_et_rendre_oem_ferme` (1541) suppose déjà la garde. N, `port_oem.rs` (`lier`, `verifier_commande`, `repos`, `cycle_ferme`, `terminer` à 959) distingue prise fermée et restitution du bail. Après exposition, toute incertitude sur les prêts, la purge des causes, le retrait IRQ, le drainage ou les invalidations DMA interdit de rendre les ressources et de réadmettre sur celles-ci.

## Dynabook TECRA A50-J · I219-V13 · 00:1f.6 · 8086:15fc rév. 20 hex

BIOS 2.90 rapporté. [Inventaire](../v025-courtier-passif/physique.md), [P25-1](../v025-passif-cible/resultats/README.md), [P25-2B](../v025-p25-2b/resultats/README.md) et [références Intel](../v025-obstacles/sources.md). Les démarrages sont distincts. Les handles sont locaux à chaque relevé.

| Porte | Établi et limite | Pièce manquante, contrôle et décision pour le mandat 2 |
|---|---|---|
| D1 · Origine | FED91000 partagé, dix maîtres autorisés, RTPS observé, TES nul à cet instant. | Firmware et régie de plateforme doivent établir la garde ci-dessus, NVMe compris. Vérifier ses transitions et acquittements au lieu de déduire une origine froide ou dormante. Sans chaîne, refuser la prise. |
| D2 · BAR | Les 32 pages [0x84400000, 0x84420000) sont dans la fenêtre parente. LGMR inactif lors du relevé. | Obtenir du gestionnaire PI/GCD la délégation enfant sans concurrence, carte des décodeurs fixes et secondaires, alias et attributs de cache. Recouper parent, enfant et pages à chaque usage jusqu’au retour. Bloque même la lecture titrée. Maintenir 40 refus. |
| D3 · Retrait et NVMe | H82, B117=D117=I117, H61. A137 et A162 partagent I162. 1 153 lignes comptées, 129 hors comptes, GET extérieur A117 indéterminé. | DXE doit permettre d’authentifier les images et borner les usages. Avant Stop, épingler les tampons et établir tous les parents. Après chaque arrêt ciblé, vérifier graphe, droits et drainage. Garder H406/B172/I175 et H72. Exiger domaines, IRQ et lectures NVMe intègres sans écriture ni FLUSH supplémentaire jusqu’au noyau autonome. Aucun retrait global. |
| D4 · Agents | Aucun constat ne borne SMM, ME, Runtime et réveil. | Obtenir les règles d’accès et de verrouillage du firmware et du silicium. Vérifier les exclusions ou la médiation effective pendant toute la garde, reprises comprises. Sans elles, refuser l’exclusivité même après sortie EFI. |
| D5 · Repos | Séquence TGP testée sur modèle. La révision PCI seule ne résout pas Intel 630747-015, erratum 14. | Vérifier stepping et historique D3, conditions de gestion du cuivre, acquisition et restitution SWFLAG, MDIC, MAC/PHY, anneaux et IRQ sous garde à la prise et au retrait. Le sémaphore seul ne rend ni le bail ni les tampons. |

## MSI GE62 6QC · E2400 · 03:00.0 · 1969:e0a1 rév. 10 hex

BIOS historique E16J5IMS.11D. [P25-2](../v025-p25-2/resultats/README.md), [P25-1](../v025-passif-cible/resultats/README.md) et [trajets Intel](../v025-trajets/sources.md). Comme sur Dynabook, le BIOS reste à lier au démarrage à qualifier.

| Porte | Établi et limite | Pièce manquante, contrôle et décision pour le mandat 2 |
|---|---|---|
| M1 · Trajets | A110/A113 annoncent ACS 000f, contrôle nul, PEG sans ACS observé. Intel 332692-015 erratum 23 et 332986-012 §2.2 laissent notamment ouverte l’écriture postée VC0 DMI vers PEG0. | Intégrateur et silicium doivent documenter transferts locaux et DMI/PEG, requêtes et retours, alias, MMIO, DMA et IRQ dans les deux sens. Vérifier réglages maintenus du premier accès au drainage. P, `Carte::{verifier,trajet,decodeur,redirection,lecture_non_postee}` et `CommutateurRam::verifier` ne produisent pas cette preuve. Garder les 30 refus. |
| M2 · GM107 | Fenêtres ordinaires disjointes au relevé. R, `partage` refuse une classe opaque ou GPU même hors unité. | Obtenir la carte des décodages spéciaux et des accès initiés ou reçus par le GPU, vérifier coupure ou médiation pendant tout M1. Même après preuve il faudrait une décision MOE sur le profil. Ne jamais omettre le GPU. Veto maintenu. |
| M3 · Origine | FED91000 partagé avec SATA et GPU, neuf maîtres autorisés au relevé. | Exiger la chaîne MSI propre, y compris agents persistants, allocation, tentatives EFI et maintien des voisins. Aucun héritage du Dynabook. Bloque la prise avant activité. |
| M4 · Retrait et SATA | BAR0 0xdf100000. H32, B51=D51=I51, H6, GET A234, BY_HANDLE A335. Treize marqueurs de stockage attestent une présence. | Obtenir le titre PI/GCD et vérifier tous les décodages comme en D2 sur cette carte. Authentifier les images et solder les usages DXE. Maintenir les tampons avant et après Stop, H219/B72/I73 et H23, domaines, routes et lectures SATA sans écriture ni FLUSH supplémentaire. Pas de déconnexion globale. |
| M5 · IRQ et repos | INTx non masqué au relevé P25-1. Table et PBA MSI-X désactivée à +0x2000 et +0x3000, hors page +0x1000. | Établir la livraison MSI remappée avec INTx maintenu masqué, puis purge et synchronisation sans cause résiduelle. Contrôler MAC/PHY, MDIO, files et prêts ALX à la prise et au retrait. Aucun repli INTx. Délai ou silence ne soldent rien. |

Les 70 verdicts observés sont tous `refus_alias_non_etablis`. Ils indiquent le premier refus du lecteur, sans valider les conditions suivantes. Le veto GM107 est distinct. Ces grilles reprennent les exigences existantes. La forme de la preuve et l’ordre proposé ci-dessous restent à arbitrer.

## Décision proposée

1. **Mandat 1.** Conserver les refus et demander en priorité l’accès à une pièce de plateforme existante vérifiable pour chaque PC. À défaut, arbitrer la faisabilité d’une origine mesurée antérieure à la première exposition. Ni forme OEM imposée ni impossibilité matérielle déduite. Une nouvelle photo finale ne résoudrait pas la question. Toute sollicitation externe ou mesure physique exige une autorisation distincte.
2. **Mandat 2, en attente.** Après arbitrage, raccorder les preuves recevables, le titre et le transfert ciblé au courtier puis les opérations sous bail aux ressources réelles de chaque famille. Aucune activation tant que les portes correspondantes restent ouvertes. Les maintiens NVMe et SATA [sous QEMU](../v025-pcie-autonome/README.md) ne tranchent pas D3/M4.
3. **Mandat 3, en attente.** Après preuve et autorisation physique distincte, vérifier sur chaque PC la prise et la restitution sans émission, puis les échanges Ethernet, IPv4/IPv6, DHCP, DNS, UDP/TCP, le retrait et les voisins. Thierry garde toute intervention PC et USB. Aucun changement de périmètre ni de feuille officielle.
