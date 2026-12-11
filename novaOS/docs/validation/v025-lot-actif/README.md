# NET4 · Un lot par pilote jusqu’au retrait après activité

11 décembre 2026 · [EN](README.en.md) · [Recette](reproduire.md) · [Mesures](resultats.json) · [Segments ELF](segments.json)

**Critère atteint en invité pour le profil `ethernet-net4-ram` uniquement.** Le même dépôt accompagne réservation, programmation, armement du modèle, échanges, purge et décision de fin. Aucun de ces parcours ne passe par une réservation OEM native. Le retrait après trafic sur les PC reste ouvert.

## Révisions et portée

| Entrée | Révision mesurée |
|---|---|
| NovaOS | `c3adc7ca2f104fa8e3f8c357883d04838ca05a6e` depuis `f418f6fd53e4b42d0ada1b73b062abc07b47662e` |
| NovaKernel | `0614080cacdba128928cdac3e0678b4a7b15fc59` depuis `94768b06a992f1ad3d3f16d9659a90aa1d41c20b` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Un seul fichier fournisseur modifié, `novaOS/kernel/src/sched/process/ipc/thread_probe.rs`. Seul le verrou NovaKernel évolue sur neuf. La révision documentaire ajoute les lecteurs et le présent dossier. Le registre de l’assemblage vérifié couvre 903 chemins, 257 fonctions, 17 domaines, 48 sélecteurs et 12 paires FR/EN.

Auparavant le pilote actif pouvait passer sans dépôt. Le superviseur NET4 réserve désormais dans `Suivi::reserver_lot` un `Depot<Lot>` même pour une admission qui échouera. Le titre vient du noyau. Le lot conserve génération, clé du canal, alias du cadre de contrôle, famille et identité de l’allocation du registre de pages. Cette adresse n'est jamais déréférencée par le contrôle et peut revenir après libération. La banque vérifie le contenu et les traductions des pages. La pile, le pilote et le pair ont des espaces séparés.

- `Lot::publier` ouvre la programmation du modèle après contrôle de la banque. Les traductions RAM sont déjà représentées. Puis le programmateur contrôle les dix écritures, 20 lectures TGP ou 18 lectures ALX et l’image ALX distincte. `Lot::programme` vérifie les routes. Aucune publication VT-d.
- Après copie de la réponse PORTAL, `actif::armer` reprend le titre et vérifie lot, phase, pages, routes et absence d’avis. Il consomme une seule fois l’accord privé du superviseur. Pas de droit fourni par le pilote. Pas de verrou ou d’emprunt maintenu pendant RECEIVE.
- `verifier_actif` lie les opérations et les avis au titulaire courant même pour une demande du pair. La première récolte TX précède un prêt RX encore ouvert. La récolte RX a sa propre cause et sa propre case. INTx reste masqué dans le modèle ALX.
- `Suivi::sceller` rapproche sorties, purge, banque, journal, dettes et fragments. `terminer_lot` exige la même identité, un lot fermé, une sortie certaine et un accord déjà consommé. La seconde reprise du dépôt échoue. Toute fin incertaine garde le lot. Les refus privés avant activation ont leur propre contrôle de non-exposition.

## Observations par architecture

Deux démarrages antérieurs à la pause, Q35 x86_64 Ring 3 puis ArmVirt/GICv2 AArch64 EL0, TCG, 384 Mio, un processeur, `-nic none`. Chaque colonne décrit une série entière et indépendante. Les processus, allocations, copies, IPC, réveils et arrêts sont exécutés. La carte, ses causes, registres, traductions, autorité d’armement et le pair réseau sont logiciels. Les perturbations du superviseur sont ordonnées sous verrou.

| Observation | Q35 | ArmVirt |
|---|---:|---:|
| Dépôts suivis dont privés / actifs / refus de programmation ou d’admission | 8 / 10 / 27 | 8 / 10 / 27 |
| TX engagés / soldés / dus | 4 104 / 4 100 / 4 | 4 104 / 4 100 / 4 |
| RX prêtés / soldés / dus | 4 044 / 4 040 / 4 | 4 044 / 4 040 / 4 |
| Récoltes / doublons contrôlés / purges | 8 140 / 12 / 37 | 8 140 / 12 / 37 |
| Cadres actifs rendus / retenus | 1 557 / 1 038 | 1 557 / 1 038 |
| Cadres privés rendus / cadres des refus conservés | 2 076 / 7 007 | 2 076 / 7 007 |

Les cadres incluent le cadre de contrôle en plus de 258 pages TGP ou 259 ALX. Les 8 045 cadres conservés par série restent réservés jusqu’à l’arrêt invité. Les 27 refus ne portent pas les dettes des quatre pilotes arrêtés.

| Générations | Scénario et décision |
|---|---|
| 2–9 | Accès inhibé, aucun dépôt dans les registres. Fermeture demandée, sortie, mort ou révocation. Retour privé certain. |
| 10–11 | TGP puis ALX. Copie de 128 octets, armement unique, second refusé, 410 TX et 404 RX soldés par lot, fermeture et rendu. |
| 12–13 | Coupure avec un TX et un RX engagés, pilote bloqué puis arrêté par le noyau avec code 125. Appels tardifs refusés. Conservation. |
| 14–15 et 18–19 | Nouvelles générations sur cadres distincts, anciennes demandes refusées, échanges repris et rendus certains. Aucun réemploi de cadre retenu. |
| 16–17 | Perte de traduction RX imposée, doublon en attente et fermeture réelle du nœud avant arrêt imposé. Le dépôt garde le motif révocation. Un TX et un RX dus par lot. Ce scénario combine les fautes. |
| 20–46 | 27 refus conservateurs, dont garde perdue, plan incorrect, relecture incohérente, charge ALX absente et cause résiduelle. Les quatre voisins retenus restent intacts. Réserve pleine refusée. |
| 30–31 inclus ci-dessus | Les 128 octets sont copiés mais le retour réussi est interrompu. Le nœud est révoqué avant consommation. État Programme, aucun armement, aucun trafic. `reponse_possible=false` décrit le retour refusé. L’ancien cas de suppression avant copie n’est pas rejoué à cette borne. |

Les dialogues Ethernet, IPv4/IPv6, DHCPv4/v6, DNS, UDP et TCP sont rapprochés aux trois processus par les lecteurs existants, y compris les frontières 255/256/257. Par ISA, les lecteurs refusent 793 altérations NET4, 30 d’isolation, 54 de pages et 20 de notifications. Le [lecteur du dépôt](bilan.py) recoupe les séquences et refuse ses 24 mutations supplémentaires en mémoire. Ce sont des contrôles de lecture, sans autant de démarrages ni de fautes physiques. Les mesures de temps de la série ne constituent pas une qualification de débit.

## Limites de réception

Voir la [recette](reproduire.md) pour les produits chargés, incidents, réserves et comparaisons. Une seule taille mémoire suffit ici pour la transition de propriété et les défauts de protocole. Les géométries, conversions d’adresse et quotas sont inchangés. Aucun rejeu à 4, 16, 32, 64 ou 128 Gio, aucune conclusion de pression générale ni de concurrence SMP. Pas de suite matérielle hôte Darwin/Rosetta relancée. Le changement porte sur le profil invité. Aucun changement de code d’admission, du consommateur 82574L, du gestionnaire IRQ commun ou du stockage. Leurs preuves antérieures restent limitées aux anciennes révisions. Le [tableau des trajets](../v025-trajets/trajets.json) vérifié à l’identique conserve 40 refus Dynabook, 30 MSI et le veto GM107. Les deux fenêtres historiques de mort après consommation TX avant DD et de DMA ou IRQ achevé après scellement restent ouvertes, comme l’écart MSI 3/4.

| Fonction restante | Dépendance et preuve attendue |
|---|---|
| Détention OEM persistante | Décider d’une autorité exclusive conservée par le noyau hors de `UNITES` entre appels. Revalider sous sérialisation aux frontières d’exposition, d’engagement et de fermeture, sans attente IPC sous verrou. Garantir la conservation si le titulaire disparaît. |
| Admission et droit d’activation | Producteur réel de garde initiale et continue, authentification 16/32 octets, titres BAR, maîtrise des agents et de la remise UEFI, DMA et IRQ des voisins. Aucun accord RAM ne les satisfait. |
| Transport et observation par famille | Raccorder le port au matériel admis, repos MAC/PHY et SWFLAG TGP, masque INTx, MSI et charge ALX. Établir la continuité NVMe sur Dynabook et SATA et l’isolement GM107 sur MSI. |
| Retrait OEM après activité | Raccorder les prêts et notifications réels, la fin des effets, le drainage IRQ/DMA et les acquittements au lot persistant. `RecuPrive`, `Publication`, `FinProgrammee`, `UNITES` et `port_oem::terminer` restent hors de ce parcours NET4. Les essais hôtes sans trafic sont distincts. |
| Qualification physique | Autorisation distincte après établissement des préconditions sur chacun des deux PC. Aucune intervention ou image physique engagée. |

A8 fermé. v0.25.0 ouverte. Mandat 3 non engagé.
