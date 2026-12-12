# NovaOS v0.25.0 · Sélection automatique de la vitesse Ethernet

12 décembre 2026 · [English](README.en.md) · [Recette et révisions](reproduire.md) · [Résultats et SHA-256](resultats.json)

**Les sept vitesses passent en laboratoire sur les deux architectures.** Sur chaque invité, deux ports logiques NET4 ont échangé des trames sous dix baux. Le modèle fixe leurs capacités et fait varier les annonces du partenaire. Le pilote et le courtier calculent le meilleur mode commun autorisé. Le lecteur hors ligne vérifie le choix et la chronologie. Aucun chiffre de cette matrice ne mesure la capacité physique du Dynabook ou du MSI.

La décision MOA du 12 décembre est à `cec5392de0f4d9f8e2fce2cf439a0edfd13dcb88`, section « Vitesses Ethernet » de `novaOS/docs/reconciliation-v0300/connectivite.md`, `proposition.md` et note `novaOS/docs/architecture-ethernet/vitesses.md`. La branche de décision reste indépendante.

## Matrice du candidat

Dans chaque cellule, les quatre coches désignent, dans l’ordre, la sélection, la configuration relue et activée, le TX vérifié et le RX vérifié. **g** désigne l’incarnation du bail. ¹ Soldes par architecture, cumulés quand deux baux négocient la même vitesse. Les dettes conservées en fin de scénario sont exclues de ces soldes.

| Mbit/s | Q35 x86_64 · Ring 3 | ArmVirt/GICv2 AArch64 · EL0 | g | TX / RX¹ |
|---:|:---:|:---:|:---:|---:|
| 10 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 16 | 410 / 404 |
| 100 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 12, 17 | 820 / 808 |
| 1 000 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 13 | 410 / 404 |
| 2 500 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 18 | 410 / 404 |
| 5 000 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 11, 19 | 820 / 808 |
| 10 000 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 14 | 410 / 404 |
| 100 000 | ✓ ✓ ✓ ✓ | ✓ ✓ ✓ ✓ | 10, 15 | 820 / 808 |

### Un même port au fil des baux

Même noyau et même acteur par architecture, capacités locales et du support constantes à 127. Les masques de sept bits désignent les modes du tableau en ordre croissant, duplex intégral. À chaque bail une première observation sans mode commun est refusée avant configuration. Le partenaire présente ensuite son annonce. La vitesse attendue du lecteur ne participe jamais au choix.

| Port logique | Géométrie seule | g | Masques partenaire | Résolutions successives en Mbit/s |
|---|---|---|---|---|
| 1 | TGP | 10, 12, 14, 16, 18 | 127, 3, 63, 1, 15 | 100 000 → 100 → 10 000 → 10 → 2 500 |
| 2 | ALX | 11, 13, 15, 17, 19 | 31, 7, 127, 3, 31 | 5 000 → 1 000 → 100 000 → 100 → 5 000 |

Les deux ports baissent puis remontent en changeant de bail et de processus. Les générations 12 et 13 subissent une coupure avec TX et RX dus, 16 et 17 une révocation avant la perte du pilote. Les générations 14, 15, 18 et 19 reprennent respectivement sur le même port avec de nouveaux titres. Les opérations du bail précédent et les avis périmés sont refusés. Aucun réarmement du lot retenu. La renégociation sur place et la détection d’une coupure invisible entre deux observations restent hors preuve.

### Circulation et fin

Les trois processus de chaque cycle, les passages PORTAL, les attentes et réveils, les pages et les journaux sont exécutés dans QEMU TCG, Ring 3 sur Q35 et EL0 sur ArmVirt/GICv2. La carte, l’observation du lien, la configuration MAC et les causes de progression sont représentées en RAM. Il n’y a ni commande PHY de carte, ni preuve MSI ou VT-d sur ces ports. Les géométries d’anneaux n’attribuent aucune vitesse supplémentaire à I219, E2400 ou 82574L.

Le lecteur `lire_net2.py` compare le dialogue de référence aux octets reçus par les acteurs, dans les deux sens, puis contrôle les compteurs et l’empreinte des répétitions. Chaque bail solde 410 TX et 404 RX, soit 71 434 et 71 066 octets. Les échanges couvrent les témoins ARP, IPv4/IPv6, DHCP, DNS, UDP et TCP du dialogue. Par ISA, 4 100 TX et 4 040 RX soldés, 8 140 récoltes, 12 doublons et 10 réveils. Les 37 purges englobent aussi les contre-épreuves de NET4.

Six rendus uniques par ISA. Chacun des quatre baux interrompus conserve un engagement TX et un prêt RX. Les comptes des dix premiers baux aboutissent à 1 038 pages retenues, avec les pages de suivi. Les 27 cas de refus complémentaires restent séparés. Une notification et une fin locale ne rendent pas le prêt de l’autre sens.

**Débit utile observé par sens.** Pour chaque taille et bail, 3 × 64 allers-retours UDP, horloge invitée à 250 Hz. Calcul en bit/s par sens avec `3 × 64 × octets × 8 × 250 / somme(ticks)`. Plages sur dix baux en Mbit/s, arrondies au millième.

| Charge UDP | Q35 | ArmVirt |
|---|---:|---:|
| 16 octets | 0,293–0,341 | 0,293–0,341 |
| 256 octets | 2,809–3,072 | 2,657–2,891 |

Le modèle n’impose aucune cadence de transmission correspondant à la vitesse négociée. Ces durées dépendent de TCG et de la granularité des ticks. Les mesures détaillées par bail sont dans `resultats.json`.

## Chemin et compatibilité

- NovaDrivers, `silicium::Lien`, `phy::meilleur`, `preparer`, `Configuration::confirmer` et `Port::lier_ram_auto`. Le pilote choisit le maximum de l’intersection port, support et partenaire. Il vérifie résolution, duplex et relecture. Le calcul cuivre respecte les priorités et les refus Clause 22 propres aux profils historiques. Un bit inconnu ou une annonce contradictoire empêche la préparation.
- NovaKernel, `thread_probe.rs` et [dialogue commun](../../../tests/vtd_natif/vitesses.rs). La variante privée `ethernet-vitesses-ram` dépend de NET4. Après le plan, les opérations privées 6 à 9 contrôlent offre, proposition, confirmation et reprise du résultat par le pilote. Message de 128 octets, numéro de port en octet 1 et génération en 8..16. Les annonces occupent 16..22, le mode 22..31 dans l’offre et 16..25 dans les échanges suivants. Le courtier contrôle titulaire SEND, port et incarnation. Après copie réussie, il revalide le dépôt et la configuration pour un armement unique. Le trafic reste conditionné à la confirmation. Le mauvais port, l’ancienne génération, un duplex inversé, la confirmation discordante et la répétition sont exercés avant ou autour de l’activation.
- 100 Gbit/s donnent 100 000 Mbit/s sur huit octets de poids faible d’abord, puis un octet de duplex. OUVRIR transporte 200 001 en duplex intégral. SET_LINK/LINK conserve 100 000 000 000 bit/s sur 64 bits. Zéro, mode absent, duplex invalide et dépassement de `u64::MAX / 1_000_000` Mbit/s sont refusés à la conversion. Sept modes sont attribués dans ce profil. Les autres demandent une attribution explicite et des capacités correspondantes. Le contrôle hôte à 1 600 000 Mbit/s porte uniquement sur la représentation.
- Le diagnostic historique NovaNet `user/ethernet/service.rs:87` refuse dès 65 536 Mbit/s par conversion contrôlée avant sérialisation de `PortStatus`. La réponse REFUSED ne contient pas de statut. Dans NovaDrivers, `acteur.rs` refuse par `vers_etroit` avant la proposition OEM sur deux octets. La lecture de statut et l’ouverture sont deux opérations distinctes. Les essais hôtes interceptent les IPC des fonctions du service et exercent séparément le véritable Endpoint. La chaîne de service entière à 100 Gbit/s n’a pas été exécutée dans l’invité.

## Régressions, incidents et limites

- Darwin ARM64 et Rosetta x86_64, par hôte, 3 tests de conversion et service, 4 du profil fixe et 6 du profil automatique. Les 2 097 152 combinaisons de masques connus, les bits inconnus et les refus de configuration ont été testés. 55 tests de réservation, 67 tests communs et 2 contrôles privés séparés par ISA. Registre ABI inchangé à 48 sélecteurs. Les combinaisons avec admission, décodeurs passifs, VT-d natif et OEM RAM échouent à la construction. Le verrou NovaFS reste à `f38b6404a2b0a7b14dabf732706744b76b408ebc`.
- Premier candidat Q35, arrêt en panique. Le nouveau contrôle de prêt exigeait l’accord NET4 sur le témoin BAIL antérieur. Correction limitée au profil `LAB-PRIVE-RAM-01`, 0x88b5, sans filtre NET4 et avec lien fixe 1 Gbit/s intégral. Le test ajouté échoue avant correction et réussit après sur les deux hôtes.
- Deuxième candidat Q35, sortie 255 au rang 4. La sonde de saturation imposait directement le lien sur un port local. Elle emploie désormais sa propre identité, vérifie le refus du prêt initial puis valide le plan cuivre local. Ses 8 TX et 255 RX restent une épreuve de saturation indépendante. Les deux arrêts initiaux sont conservés avec leurs contrôles de fermeture.
- Le lecteur d’altérations confondait `port=1` et la fin de `support=127`. Le ciblage d’un champ entier unique est testé, puis les mêmes séries ont été relues. Par ISA, 152 mutations de chronologie, 27 de série, 793 de NET4 et 30 d’isolation rejetées. Les 54 refus de pages et 20 d’avis ont leur propre périmètre. Les contrôles se recouvrent.
- Les deux témoins NET4 fixes ont réussi sur leurs ELF distincts. Q35 OEM à 1 Gbit/s, 18 scénarios des deux familles, avec trames variables, 100 Mbit/s refusé dans ce profil, relecture discordante, fermeture, reprise et perte avec dette. Q35 82574L émulé, 5 scénarios, dont MSI et MSI-X. Le lecteur antérieur a refusé la nouvelle implantation avant démarrage. Quatre appels ont reculé de 22 octets et UD2 a avancé de 19 octets. Le nouveau profil fixe séparément les points et les empreintes. Ancienne lecture reproduite, profils croisés refusés. Le scénario tardif purge l’attente et conserve sa dette. Canari VirtIO-blk. MSI 3/4 et fenêtres tardives matérielles restent ouverts.
- Total de 27 démarrages du candidat reçu et 2 arrêts des premiers candidats. À chaque démarrage, contrôle des quatre bases EFI avant et après, magasins inactifs, retrait des copies et libération du verrou. 384 Mio et un vCPU suffisent pour ces changements de mode et de format à allocation inchangée. Aucun balayage 4, 16, 32, 64 ou 128 Gio, aucune conclusion de pression mémoire ou de concurrence générale. Le profil hybride de stockage, les longues séries OEM et les menus ordinaires n’exercent pas la sélection NET4. Pas de nouvelle preuve NVMe ou AHCI.
- L’avertissement hôte `rust-objcopy` (SIGABRT, libLLVM indisponible) reste distinct de la compilation réussie et du passage explicite vérifié de `llvm-objcopy`. Les neuf ELF comparés à la campagne précédente ont des segments chargés différents. Tous les écarts des deux noyaux ordinaires se situent dans les plages d’ELF incorporés, 16 sur 29 en Arm et 10 sur 30 en x86. Leur incidence reste inconnue. Les noyaux ordinaires, le modèle isolé et les deux diagnostics passifs sont limités à la construction et l’analyse. Aucune équivalence binaire générale.
- Le banc ne fournit ni preuve de garde au démarrage ni titre physique. Les 40 refus Dynabook, les 30 refus MSI et le veto GM107 subsistent. Aucune connexion externe, intervention PC ou USB, modification de firmware physique ou publication. Qualification physique des PC toujours à établir dans les capacités de chaque carte. La v0.25.0 reste ouverte.

## Coordination, conservation et stockage

Trois volets simultanés, un intégrateur, une seule VM à la fois. Environ 17 minutes pour la représentation, 16 pour la négociation, 16 pour les transitions. Les temps se chevauchent. Environ 64 minutes écoulées sur 180, clôture comprise. Les agents ont vérifié leurs régressions sans lancer de VM. La première copie de travail de négociation ne préservait pas les modes des fichiers, dont NovaAuth/LICENSE. La copie corrigée avec conservation des modes a passé les contrôles. Les lecteurs sont compatibles avec le Python 3.9 du poste après retrait de `zip(strict=True)` et vérification distincte des cardinalités.

Huit, cinq, quatre et une branches locales pour NovaOS, NovaKernel, NovaDrivers et NovaNet. Respectivement 7, 4, 3 et 1 arbres de travail, copies principales comprises. Un chantier d’intégration actif, quatre arbres d’agents propres conservés avant publication, six précédents également conservés et une décision documentaire indépendante. Les références distantes connues localement sont respectivement 1, 1, 1 et 0 hors HEAD. Aucun décompte GitHub actualisé, toute opération distante étant exclue. L’ancien OS reste à `accf28479ba381577ac6ab9e572b28e95fdbc26c`, avec 67 branches locales, 47 suivies, 11 arbres et ses quatre entrées locales antérieures. Aucun changement de la feuille officielle, du gel `33bfa7c6`, des suspensions, de Time Machine ou de la pause CodexGUI.

Réserve minimale requise de 30 Gio. De 293,58 Gio libres à l’ouverture à 286,51 Gio au contrôle après retrait, minimum échantillonné de 278,86 Gio. Estimation initiale de moins de 22 Gio de sorties. Pic observé de la cible privée de 8,01 Gio, quatre arbres d’agents d’environ 1,49 Gio et archive du lot de 272 Mio environ. L’occupation globale des archives inclut les travaux antérieurs et dépasse le repère initial de 100 Gio. Aucun retrait d’autres dossiers sans revue de leurs dépendances. Les variations du volume complet ne sont pas imputables au seul mandat.

Les trois manifestes des agents, 614 fichiers avant retrait, les ELF, les journaux et les synthèses ont été relus. Contrôle de 933 liens, 337 QCOW, 39 fichiers image du lot et 267 417 configurations et recettes de proximité jusqu’à 1 Mio. Aucun consommateur identifié. L’avertissement `lsof` concerne un partage SMB distinct du volume local. Retrait du seul répertoire temporaire `OS-build/NovaOS/vitesses-v025-1212`. Verrou partagé libre et aucune VM du banc active. Les mesures et le manifeste final sont conservés dans l’archive privée.
