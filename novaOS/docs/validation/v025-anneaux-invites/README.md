# Ethernet v0.25.0 · Programmation des anneaux dans l’invité

10 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Résultats](resultats.json)

**Avancée de clôture.** À la [base](../v025-raccord-famille/README.md), seul l’hôte exerçait la séquence complète de programmation. Le pilote isolé propose maintenant les dix mots par PORTAL. Le courtier invité exécute le même validateur sur les deux ISA. L’échange consomme les adresses relues. La fermeture vérifie les dettes et décide du sort du cadre. La production de garanties de plateforme et les accès physiques sous bail restent ouverts.

| Dépôt / Repository | Base | Mesure / Measured |
|---|---|---|
| NovaOS | `b0077a6557794f903c1c1323864e31c6615c4744` | `cac662c34a73ac439cf387af4ed9ce9aa67074cd` |
| NovaKernel | `c05bd53625aeaa4c105df13bcbb33488677d3a75` | `d029d9da121fd9a48b459d91e6b0f387e899865c` |
| NovaDrivers | `e4f86417a1c883184ce6ae2ea537f3563861a077` | `a06e57caa4de18776c406208b76339e7399a2721` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | = |

SHA-256 · Foundation · `032bca010b6a244d9cdc0405100bb2b21336fe979a80b09e9bf362c172d386b1`

Seuls les verrous Kernel et Drivers avancent. La documentation et les outils de relecture ultérieurs ne changent aucune entrée invitée. Les chemins ci-dessous sont relatifs à novaOS dans l’assemblage.

## Limites d’autorité et d’exécution

- Dans `user/ethernet-pci/acteur.rs`, le port produit le plan. Le pilote exige un retour de 128 octets identique. Dans `kernel/src/sched/process/ipc/thread_probe.rs`, le courtier contrôle identité, capacité SEND, nœud, incarnation, rôle, état et mémoire du demandeur. Le verrou du domaine sérialise la décision. Après validation du titulaire, le bail passe à l’état incertain avant la tentative de programmation. Seule la relecture complète suivie du retour copié autorise l’armement.
- Dans `hardware/physical_dma/suivi_irq.rs` du noyau, `files::anneaux::programmer` contrôle le lot entier contre les bases fournies par le canal privilégié, la géométrie, les bornes et la garde. Il relit chaque dépôt puis l’ensemble. TGP utilise dix mots. ALX relit neuf mots puis exige la charge conforme après impulsion. Le port hôte conserve ses propres contrôles de régie. Arm partage le calcul et la séquence sans importer les accès physiques x86. Le témoin BAIL historique reste distinct.
- Les processus, espaces, capacités, appels, copies et le cadre privé de 4 Kio sont réels dans l’invité. `Banque` représente sous l’identité génération, canal, cadre et famille les traductions, registres, masque et causes. Les IOVA 0x1000/2000 et 0x3000 (retour ALX) sont locales à chaque banque. La résolution vérifie sens, page unique, droits et décalage sur 256 cases de 16 octets. Un seul échange peut être engagé. Seule la case courante de chaque file est matérialisée. Le pair produit les complétions. Le consommateur TX ALX reste séparé de la soumission en lecture seule. La charge utile transite dans le cadre privé. Aucune table VT-d physique, page d’anneau DMA complète ou IRQ de carte ne découle de ce modèle.
- Après sortie et révocation, `Suivi::sceller` exige fermeture, masque, routes, absence de cause, de fragment, de dette et de case engagée, et rapprochement du journal. Il désarme le modèle. Un solde certain supprime les cartes du modèle avant effacement et restitution du cadre. Sinon le bail et son cadre restent privés jusqu’à l’arrêt. Les anciennes demandes sont rejetées dans le contexte du titulaire courant. Aucun transfert de capacité, aucune coexistence de titulaires. Les reprises démontrent une distinction avec les cadres retenus. Aucune identité de page rendue puis réallouée n’est revendiquée.

## Observations et contre-épreuves

Les traces série rapprochent PID, génération, écritures, lectures, charge, ordre et octets de la première paire, puis rangs 256 et 257. Le lecteur historique recalcule le dialogue aux trois processus et les comptes. Les 384 répétitions UDP supplémentaires par sens sont rapprochées par empreinte cumulée et soldes. Chaque génération armée atteint 410 TX et 404 RX soldés, 71 434 et 71 066 octets, avec Ethernet, IPv4/IPv6, DHCPv4/v6, DNS A/AAAA, ICMP, UDP et TCP. Le pair est logiciel. Les exécutions NET3/4 ont `-nic none`.

| Générations | Observation et décision |
|---|---|
| 10–19 NET4 | Six restitutions. Quatre sorties imposées du pilote avec un TX et un prêt RX encore dus (12, 13, 16, 17). Quatre reprises distinctes (14, 15, 18, 19). |
| 20–21 | Garde absente dans le modèle, zéro dépôt. |
| 22–23 | Le pilote altère le dernier mot sur le fil de laboratoire. Zéro dépôt. |
| 24–25 | Garde perdue après le troisième dépôt. Deux lectures. |
| 26–27 | Deuxième lecture indisponible. Arrêt après deux dépôts. |
| 28–29 | Un mot déjà relu change au cinquième dépôt. La seconde passe le détecte avant toute charge ALX. |
| 30–31 | Réponse supprimée avant copie par injection du courtier. Le pilote reçoit une erreur. Aucune perte de transport réelle déduite. |
| 32–33 | Cause résiduelle injectée après programmation. Aucun armement. |
| 34 | Charge ALX absente malgré l’impulsion. INTx reste masqué dans le modèle. |

Les paires alternent TGP puis ALX. Les quinze échecs de programmation utilisent chacun trois processus. La station est refusée comme tiers, le pilote présente une ancienne génération puis son lot courant. Un second dépôt local est interdit et deux rappels PORTAL sont révoqués. Chaque échec conserve exactement un cadre et deux allocations, en tenant compte des pages du tas. Les cadres antérieurs restent distincts et leurs octets témoins sont contrôlés. Les quinze emplacements terminaux de NET4 correspondent aux quinze injections après le parcours ordinaire. Aucun ne peut servir à une admission ordinaire. Au-delà, refus. Ce plafond du banc évoluera seulement si sa liste de cas change. Aucune ressource incertaine ne finance la reprise.

## Qualification à la révision mesurée

| Profil par ISA | Mémoire | Décisions par démarrage | Altérations refusées hors ligne |
|---|---|---|---|
| NET4, Q35 Ring 3 puis ArmVirt/GICv2 EL0 | 384 Mio puis 4 Gio | 10 échanges, 6 restitutions, 4 pertes avec dettes, 15 refus terminaux | 783 NET4, 30 isolation, 22 raccord, 10 ordre |
| NET3, mêmes ISA | 384 Mio | 4 échanges, 2 restitutions, 2 conservations sans arrêt imposé | 166 NET3, 30 isolation, 11 raccord, 4 ordre |

Six démarrages mesurés. Au total, 48 générations avec trafic, 28 restitutions, 20 conservations avec dettes, dont 16 arrêts imposés, et 60 refus de programmation conservés. Les 1 771 lignes BAIL de chaque démarrage concordent avec leur empreinte historique par architecture. Les interruptions d’architecture nécessaires à l’exécution de l’invité restent distinctes des causes de carte modélisées. Le minimum mémoire exerce la réservation et la rétention. Le second placement vérifie NET4 à 4 Gio. Aucune modification du traducteur mémoire, de l’allocateur général ni du traitement des adresses hautes. Les points 16/32/64/128 Gio sont omis pour ce raccord. Aucune conclusion de pression mémoire ou de performances.

Darwin ARM64 et x86_64 sous Rosetta, par ISA, 54 tests réussis puis les deux entrées privées exercées séparément. Relecture conforme de 36 cas de programmation, 76 retraits courts et 103 cas historiques. Les deux tests de chaîne des verrous refusent notamment le blob retiré de leur fixture. Les diagnostics Git correspondants sont attendus. Les 9 + 5 contrôles du registre couvrent 900 chemins, 257 fonctions, 17 domaines, 48 sélecteurs et 12 paires FR/EN. Les 70 refus PCIe restent identiques. Construction du courtier autonome vérifiée séparément.

[Comparaison](comparaison.json) avec la base. Pour les deux noyaux standard, Q35 générique et les deux profils passifs, les segments exécutables concordent. Les différences après retrait des symboles se limitent à des positions de lignes décalées de six lignes dans le module IPC. Le petit modèle autonome est identique. Pour les témoins dédiés les segments exécutables du noyau concordent également, mais les images diffèrent et cette explication limitée ne s’étend pas à toutes leurs données embarquées. Ils ont donc été rejoués. Des avertissements de compilation subsistent, dont deux réexportations du banc inutilisées dans certains profils.

[Témoins rejoués](temoins.json) à 384 Mio. Pour chacun de NVMe et AHCI, huit scénarios conformes, dont la lecture nominale, erreur, IRQ absente, délai, interruption, contenu incohérent et deux refus EFI. Sur 82574L émulé, douze scénarios et 30 altérations refusées. La séquence longue rapproche 611 TX locaux, 608 livraisons et 319 RX des captures. Les trois pertes ne retirent aucun crédit TX local. Les IRQ de cette carte émulée ne qualifient aucune des deux cartes physiques.

Incident de procédure. Après la production des preuves 82574L, zsh a quitté en erreur de syntaxe en fin de fichier. Une ligne SPDX avait été ajoutée au lanceur en cours de lecture. Le contrôle final a été repris séparément, les résultats reconstruits à l’identique et les magasins vérifiés. La recette fournie charge désormais la commande principale vérifiée en mémoire, contrôle le manifeste avant et après, et inclut une régression synthétique. Ce lanceur a été testé séparément. Les VM ont utilisé les scripts initiaux. Aucun rejeu VM pour ce seul changement de lancement.

Trois précontrôles NET4 sur les deux ISA ont précédé la mesure. Ils restent attribués à leurs assemblages intermédiaires. Le premier lancement a été refusé avant VM sur un répertoire mal nommé. Le chemin imposé a été rétabli. Une lecture Arm lancée avant la fin de la copie a été reprise sur le journal clos. Le lecteur de comparaison initial exigeait à tort que toutes les différences des témoins dédiés soient des positions de lignes. La comparaison et le rejeu sont séparés. Aucune de ces erreurs de préparation ne compte comme résultat invité. Aucune régression fonctionnelle reproduite ni premier commit fautif établi.

Le décalage de lecture de zsh est reproduit sur une fixture locale sans VM. Les validations de traces sont des recoupements dans un même laboratoire. Elles ne constituent pas une observation externe des machines physiques.

Précontrôles dans l’ordre · `55e3a4206f1a041c837cf14106e300d94b4037c9` · `4a37f8d7bd7333044a4b2f3f4de0f7400f455f73` · `f1993d876d1d9bf5b995f3316819dbb742a09d42`

## Reste physique

Les [conditions par plateforme](../v025-retrait-court/plateformes.md) demeurent. Pour Dynabook, établir la garde initiale, le titre PI/GCD et l’exclusivité BAR, les agents persistants, la remise et la continuité NVMe, le repos MAC/PHY et SWFLAG. Pour MSI, établir la garde et la remise, les trajets DMI/PEG bidirectionnels et la non-interférence GM107, SATA, livraison et purge MSI sous masque INTx, repos ALX. Il reste à raccorder les observations privilégiées et les véritables ressources admises, puis à qualifier sous décision distincte la prise, l’échange et la restitution sur chaque machine. Les deux fenêtres tardives (mort entre consommation TX et DD, ancien DMA ou IRQ achevé après scellement) restent non exercées matériellement. MSI 3/4 demeure inexpliqué. Aucun changement de droit, de menu, d’ABI publique ou de modèle QEMU. A8 fermé, v0.25.0 ouverte.
