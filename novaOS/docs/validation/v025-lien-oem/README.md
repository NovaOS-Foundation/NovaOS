# v0.25.0 · Lien cuivre vérifié avant armement OEM

**12 décembre 2026. Les 30 scénarios Q35 du candidat final passent.** Sur le même bail TGP ou ALX, le pilote Ring 3 reçoit l’observation du courtier, propose la résolution et obtient la réponse de configuration avant l’armement unique. Chaque famille transmet ensuite deux trames IPv4 unicast puis rend le lot une fois. Le contrôleur, le lien et la garde sont représentés en RAM. [Rapport anglais](README.en.md) · [Résultats par scénario et SHA-256](resultats.json) · [Recette](reproduire.md)

## Correction et ordre observé

L’opération 5 armait le modèle immédiatement après la réponse de programmation. Le pilote appliquait ensuite des constantes favorables pour le lien. L’origine de cet ordre est retrouvée dans NovaKernel `b875773a` et NovaDrivers `6c4c30c8`. Il ne permettait pas de refuser un lien devenu inconnu avant activation.

1. `portail_oem` vérifie le processus, son titre SEND et l’incarnation. L’opération 5 programme et relit les dix mots des anneaux. Dans `Detention::operation_lien`, le courtier conserve l’époque et l’observation sur la même régie et le même Port. La réponse de 128 octets contient l’époque de lien en 32..40, l’identité PHY représentée en 40..44 et treize mots de 32 bits en 44..96, en little-endian. Le lot est encore désarmé.
2. Le modèle lit l’identité 2/3, BMSR deux fois, les mots 0/4/5/9/10, puis STATUS TGP ou le mot ALX 17. Il relit l’identité et lit BMSR une dernière fois. Le premier BMSR consomme la perte mémorisée, le second donne l’état courant. Une coupure puis un retour avant la lecture finale donne `0/24/0` en hexadécimal et fait passer l’époque de 1 à 3. Ces événements sont ordonnés par le banc.
3. `Port::sonder_initial` vérifie le bail et l’absence de trafic antérieur. Son calcul partagé avec `phy::negocie` et `Cycle::sonder_negocie` contrôle les identités, les annonces locales et distantes, les défauts et la résolution de famille. La sous-opération privée 6 contient l’époque, le débit en Mbit/s et le duplex en 32..43. Le courtier réinterprète son original. Ce profil accepte **1 000 Mbit/s, duplex intégral**. Une résolution cohérente à 100 Mbit/s demeure valable pour le calcul général et est refusée par ce profil.
4. Le droit de préparation est propre à cette détention RAM. Le courtier relit chaque mot déposé. TGP écrit 0x8000 sous masque 0x8000 à +0x5008, 0x04000000 à +0x0100 et 0x000400f8 à +0x0400. IMS reste masqué. ALX écrit 0x00201ce0 sous masque 0x0630fcef à +0x1480. RX/TX, les files et le DMA restent fermés et INTx masqué. Aucune sonnette dans la préparation.
5. Après la copie de réponse, le courtier reprend le reçu, contrôle le titulaire, les mappings, l’époque, la fermeture et les champs MAC. Dans le profil mono-vCPU, la garde de l’ordonnanceur sérialise la décision RAM avec la fermeture sous UNITES. Le droit est consommé une fois. Le chemin générique `Geste::Armer` est refusé pour cette branche. L’attente du processus et les copies utilisateur restent hors UNITES.

## Réception

| Candidat final Q35 à 384 Mio, un vCPU | Résultat observé |
|---|---|
| `trames` et `avis`, deux familles | Quatre rendus uniques, zéro cadre restant et voisin intact. Les deux trames IPv4 ont 47 puis 157 octets utiles en TX. La première occupe 60 octets après bourrage. Le témoin historique utilise 64 octets. |
| Dix refus avant armement par famille | BMSR final absent, 100 Mbit/s hors profil, proposition discordante, relecture altérée, échec de copie injecté, rupture suivie d’un retour, annonces/résolution incompatibles, coupure après copie, fermeture après copie, coupure mémorisée avant BMSR final. Zéro prise et zéro dépôt TX/RX. |
| Capacité RX insuffisante, longueur incohérente, mort du titulaire avec RX dû | Six conservations après armement. Le crédit TX et le prêt RX gardent leurs soldes propres. |
| Ensemble des refus | 26 lots conservés, 258 pages TGP ou 259 ALX et cinq tables par lot. Réadmission refusée, voisin préservé. |

Darwin ARM64 et x86_64 sous Rosetta ont exécuté **56 tests réussis, deux ignorés chacun**. Les deux ignorés requièrent des pièces privées d’inventaire physique. Le témoin cuivre historique, qui appelle également le calcul de négociation, a exécuté un démarrage Q35 Ring 3 et un ArmVirt/GICv2 EL0 à 384 Mio. Chacun a compté neuf cycles, 18 processus, deux restitutions, sept conservations et 30 altérations de série refusées. Ces deux ELF sont distincts des produits OEM. L’assembleur a vérifié les neuf verrous et le registre ABI a retrouvé 48 sélecteurs.

Les tailles 4, 16, 32, 64 et 128 Gio et les séries 257/513 sont omises pour ce delta de protocole et de configuration. La géométrie des anneaux, l’allocateur et la conversion des adresses sont inchangés. Les anciens résultats de tours restent attachés à leurs produits. Le contrôleur 82574L, NVMe, AHCI, les diagnostics physiques, le menu complet et DHCP n’ont pas été rejoués. Les moyens de démarrage Q35 de cette campagne utilisent VirtIO-blk.

## Provenance et incidents

| Composant | Révision mesurée finale |
|---|---|
| NovaOS | `271b0522d2089b8ed78a3dbebd3898f25b774c58` |
| NovaKernel | `d2bed1728ac64de550e3fda9e54b7a66b78f787d` |
| NovaDrivers | `623aa23274634f0c746f048121b37cbb0dbe33de` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

La première compilation OEM (`73de7d26`) a échoué sur l’import de la borne FRAME. La correction utilise la même définition dans les compositions hôte et invitée. Le candidat intermédiaire `589ba40c` a passé 28 démarrages, avec le lecteur `3ee8e964`. Sa source RAM préparait la dernière valeur BMSR avant la résolution et reprenait l’identité initiale. La correction de l’ordre et la régression `bmsr-final` ont été qualifiées sur le candidat final. Le premier modèle présentant cette limite figure dans `73de7d26`. Les avertissements de l’outil rust-objcopy concernent sa recherche de libLLVM. La construction réussie puis la dérivation explicite par llvm-objcopy sont identifiées séparément.

## Conservation et ressources

Environ 32 minutes actives sur 120. Espace disponible relevé de 304,40 Gio au départ, 300,10 Gio au point le plus bas et 303,78 Gio après nettoyage. Les deux sorties de ce mandat occupaient ensemble 3,70 Gio au plus grand relevé. Après contrôle de 337 images QCOW du voisinage, des dépendances, des processus et des liens, ces deux sorties ont été retirées. OS-build a retrouvé sa mesure initiale de 4 589 980 Kio. Les deux magasins originaux ont conservé leurs empreintes. Banc et verrou libérés.

L’archive privée conserve 416 pièces vérifiées, environ 55 Mio, sans image de démarrage. SHA-256 du manifeste : `7a2486f014b82755a6f200bcb3735a7c8bf431844c9a41d11b7fcd7fa2849a56`. Le contrôle du manifeste intermédiaire a détecté deux lignes de mesure d’espace ajoutées par la clôture du banc. Le préfixe et tous les autres fichiers ont été vérifiés avant retrait, puis le manifeste final a été relu. Le contrôle historique complet exige son lecteur figé. La comparaison séparée des dix verdicts historiques a retrouvé les dix reçus.

Un chantier de développement sur la branche `codex/ethernet-pcie-v025` dans les trois dépôts concernés. NovaOS, NovaKernel et NovaDrivers comptent chacun deux branches locales et un worktree, NovaNet une branche locale et un worktree. Les références de suivi GitHub locales comptent respectivement 1/1/1/0. L’inventaire distant n’a pas été actualisé. Aucune création de worktree, publication ni fusion.

## Portée de sortie

Le lien vérifié avance la ligne « configuration avant armement » de la chaîne invitée. Pour le Dynabook, les producteurs de garde initiale, de remise UEFI et de titre BAR, la maîtrise des agents et la préservation NVMe restent à établir. Pour le MSI, les trajets DMI/PEG et locaux bidirectionnels, l’isolement GM107, la préservation SATA et la livraison/purge MSI restent à établir. Pour les deux, le fournisseur natif doit observer le lien sur la bonne variante, couvrir les vitesses admises pour le matériel et prouver le repos et le drainage. Les 70 refus, le veto GM107, la réserve MSI 3/4 et les deux fenêtres tardives gardent leur portée. A8 fermé, v0.25.0 ouverte. [Bilan de sortie](../v025-identification-phy/bilan-sortie.md) · [Références cuivre et MAC par famille](../v025-producteur/sources.md) · [Références de plateforme](../v025-obstacles/sources.md)
