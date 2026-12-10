# Ethernet v0.25.0 · Remise exécutée sous OVMF

[English](README.en.md) · [Mesures](mesures.json) · [Rejeu](reproduire.md) · [Décisions par PC](plateformes.md) · [Sources](references.md)

**Deux remises fermées et quatre refus attendus sur six démarrages Q35 x64, 384 Mio, sans carte réseau.** OVMF exécute deux gestionnaires de laboratoire. Après sortie EFI, le consommateur NovaKernel lié à l'application s'exécute au niveau privilégié et vérifie une garde RAM fermée. Le banc s'arrête là. Le démarrage d'un noyau autonome avec remise de matériel, le trafic et la continuité DMA physique restent hors preuve. A8 fermé, v0.25.0 ouverte.

## Révisions mesurées

| Dépôt | Commit | Portée |
|---|---|---|
| NovaOS | `97c4006fab37ed66eff582da926129fb88190e3d` | [Banc](../../../tests/efi_cooperation), régressions et deux verrous |
| NovaKernel | `ccd2d20b7d363c9298a47f24ea80fe9200d0226b` | Remise RAM consommable une fois, rapprochement ordonné clé, empreinte et résultat, notification finale unique dans ce profil |
| NovaDrivers | `37907fdeb4781d5cc3971580b7fd35d9f7acc920` | Réponse privée TGP/ALX intégralement contrôlée avant reconnaissance IRQ et restitution des crédits |

Les bases respectives 0b440f17, f7f3c5a3 et bc1e1d82 restent ancêtres. Les sept autres verrous, les parcours historiques froid et dormant et l'ABI publique restent inchangés. Consulter les mesures à cette révision. La pointe de rapport ajoute uniquement les pièces de revue.

## Services exécutés et décisions

Deux PE de type pilote résident sont chargés depuis des tampons mesurés puis démarrés par OVMF. Le banc rapproche parent, handles DriverBinding et LoadedImage, étendue et adresses des trois rappels. La mesure porte sur les entrées PE. Elle ne signe ni le firmware ni le code relogé. Les contrôleurs et leur protocole sont privés et synthétiques. Le bus crée la cible et son pilote crée un enfant terminal. Les relations BY_DRIVER et BY_CHILD_CONTROLLER sont de véritables ouvertures UEFI. Les deux images et les deux ensembles d'ouvertures Block I/O sont relus autour de l'unique déconnexion ciblée. Le lecteur hors VM vérifie les valeurs, le graphe, les cartes brutes et les bornes. Il dépend des observations consignées par l'invité.

| Cas | Observation | Décision |
|---|---|---|
| 0 | Arrêt enfant puis gestionnaire, sortie directe | Garde fermée, 11 étapes du modèle |
| 1 | Enfant retiré, Stop(0) rend DEVICE_ERROR, le répartiteur rend NOT_FOUND. Gestion et droit auxiliaire encore ouverts | Refus avant sortie |
| 2 | Les deux Stop et Disconnect réussissent. Une ouverture auxiliaire BY_DRIVER persiste | Refus avant sortie |
| 3 | Allocation d'une page après la carte, INVALID_PARAMETER sans notification finale, nouvelle carte et nouvelle clé, sortie réussie | Garde fermée, 11 étapes |
| 4 | Après le refus de clé, perte transitoire injectée sur la route du voisin RAM puis valeur restaurée | Perte mémorisée, aucune seconde tentative |
| 5 | Sortie réelle après reprise, altération volontaire de la copie de contrôle de la première empreinte | Refus après sortie, avant consommation |

La reprise ne rappelle que GetMemoryMap et ExitBootServices. Une sortie réussie est suivie du contrôle CPL0, du pointeur BootServices nul et d'une notification unique. La page témoin EFI reste réservée par le banc, relue intacte jusque sur refus. Chaque carte obtenue la couvre en EfiLoaderData. Aucun FreePages, aucun réemploi et aucune prétention de conservation après destruction de la VM. L'image bloc virtuelle est en lecture seule et son empreinte intégrale est contrôlée avant et après. L'égalité des ouvertures est observée aux bornes avant sortie. Elle ne prouve aucune absence universelle de transaction intermédiaire.

Le gel, la portée des agents, les domaines, la route, la réservation du stockage, les cinq soldes et les invalidations DMA/IRQ sont **modélisés**. Le moniteur ne couvre que ses transitions représentées. La fin de dette déterministe est une hypothèse du modèle fermé. Aucun capteur réel de première page, aucune programmation VT-d ni aucun titre Live. L'appel du consommateur lié ne traverse pas une seconde frontière de confiance. La copie de contrôle des cartes et le producteur partagent le même transport. Leur rapprochement détecte une divergence, sans authentifier une source hostile.

## Régressions, provenance et limites

- Premier passage à 4dd5c152, Drivers 7ea11fa2. Le lecteur Python a résolu un homonyme puis, invoqué explicitement, a confondu le statut du rappel et celui du répartiteur. Les six traces conservées ont été relues séparément. Le lecteur courant charge son voisin par chemin, exige les deux statuts et refuse les substitutions. La campagne finale complète ajoute la page témoin, les retours des rappels et le contrôle après sortie. Les deux séries ne sont pas cumulées.
- La première règle Drivers à 7ea11fa2 exigeait un écho inchangé. Panique Q35 au cas TGP 4, sortie pilote 12 au lieu de 0. Le pair privé inverse les stations et transforme les 38 derniers octets. La correction exige exactement cette transformation, la génération, la série, les descripteurs et la cause avant acquittement. Régression sur les deux familles, indices 1/255/256/257, écho brut refusé et altération indépendante de chaque octet. Cette règle appartient au banc privé. Aucun filtre de trafic général ajouté.
- Rejeu final distinct des pilotes isolés sous Q35 Ring 3 et ArmVirt/GICv2 EL0 à 384 Mio. Pour chaque invité, 4 cycles TGP et 5 ALX, 18 processus, 2 restitutions et 7 rétentions. Les 1 771 lignes BAIL concordent avec le témoin par ISA. Trente altérations rejetées par lecteur et par ISA. Les contrôleurs restent représentés en RAM. Aucun passage intégré depuis le banc EFI jusqu'à une émission.
- Darwin ARM64 natif et x86_64 sous Rosetta, par ISA, 44 tests et 8 tests de relecture passive, deux tests privés exercés séparément avec leurs entrées, 5 contrôles de retour et 51 tests VT-d. Le sous-ensemble ciblé recoupe ces comptes. Les modèles des deux profils couvrent 384 Mio puis 4, 16, 32, 64 et 128 Gio. Les grandes tailles ne sont pas rejouées en VM. Le changement traite la remise bornée et la validation de messages, sans changer l'allocateur système ou la traduction selon la taille de RAM. EFI x64 uniquement. UTM, démarrage Live, menus, matériel et réexécution 82574L hors campagne. Aucune nouvelle qualification de ces chemins.
- Neuf tests communs, deux chaînes de succession, neuf contrôles ABI, 48 sélecteurs, cinq contrôles des fiches. Le lecteur EFI refuse les omissions ligne par ligne et deux substitutions de statut. Ces contre-épreuves sont synthétiques. Avertissements de dépouillement LLVM du build historique et de dépréciation Python conservés. Les exécutables mesurés sont ceux effectivement démarrés.
- Bornes de banc, sans valeur normative pour les PC. Un enfant, deux agents, un CPU, deux tentatives, tampon de carte de 512 Kio, arène sans recyclage de 4 Mio, 32 handles bloc et 16 ouvertures par protocole au maximum. Dépassement, incohérence ou épuisement empêchent le succès. Le noyau borne le journal par son budget d'inventaire et refuse l'échec de réservation. Avant extension de profil, dimensionner sur inventaire vérifié, réexaminer ces plafonds et la concurrence. Aucun élargissement de droit par configuration.

Aucune modification de firmware, de politique, de référence distante ou du gel 33bfa7c6. Arrêt pour arbitrage.

## Lecture des preuves

Sur la pointe mesurée, 257 suppressions de ligne et deux substitutions de statut sont refusées. La carte rejetée du cas 3 porte la clé 2232 et la suivante 2233 dans ce démarrage seulement. Les deux gardes acceptées traversent respectivement 43 et 44 intervalles logiques. Les six pages témoins ont été vérifiées dans leurs VM respectives. Deux handles Block I/O ne signifient pas deux disques indépendants. La seconde campagne corrige deux défauts du lecteur introduits dans 4dd5c152. Le code EFI exécuté est distinct des campagnes complètes des pilotes. Le profil de déconnexion ne couvre ni les bindings multiples, ni les réattachements concurrents, ni la persistance d'un agent caché. La vérification de la page témoin échantillonne des bornes. Elle ne surveille pas chaque écriture.

Les deux campagnes Q35 ont des objets distincts, chacune avec sa copie inactive sous verrou. Les six scénarios de remise partagent la même copie. Les originaux et bases protégées ont été contrôlés, les copies retirées. Les preuves privées conservent aussi le premier passage et les contre-exemples. Aucun support physique préparé.
