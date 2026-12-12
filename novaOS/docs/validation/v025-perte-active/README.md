# v0.25 · Perte du lien sur un bail Ethernet déjà armé

**12 décembre 2026 · Q35 x86_64, 384 Mio, un vCPU, TGP et ALX.** Le premier échantillon de perte ferme définitivement le bail aux nouveaux engagements. Après un retrait certain, un second pilote Ring 3 a pu échanger dans le même démarrage. Avec un prêt RX encore dû, le noyau a annulé l’attente et conservé le lot. Cette preuve couvre le profil privé `ethernet-oem-ram` à 1 000 Mbit/s duplex intégral. Les processus, l’IPC, les pages et le registre sont ceux du noyau invité. La carte, la garde, le lien et les retours des invalidations réseau sont représentés.

[Recette bilingue](reproduire.md) · [Résultats et SHA-256](resultats.json) · [Rapport anglais](README.en.md)

## Ce qui a changé

Le [contrôle avant armement](../v025-lien-oem/README.md), introduit dans NovaOS `d106f131533f2eda95c5ec7ec652b764aff1d42e`, s’arrêtait à `Regie::armer_modele → Dialogue::consomme`. Sur la base `039d164ab764ef2adfe53f79c7e8ae592182e224`, `verifier_activite` revalidait l’intervalle d’autorité, la vue du lot, la programmation, les compteurs et l’état d’armement. Aucun de ces contrôles ne relisait le lien après activation. Les scénarios antérieurs de coupure avant décision gardent leur portée.

- Dans [lien_oem.rs](../../../tests/vtd_natif/lien_oem.rs), `Detention::operation_lien` contrôle la vue publiée et le journal puis appelle `Dialogue::suivre` avant un geste actif ou une vérification d’attente. Le modèle produit le premier BMSR, le courant et le dernier dans l’ordre. Le courtier rapproche les identités PHY et utilise `Instantane::interpreter` pour la résolution favorable. La première lecture basse, même suivie de deux `0x24`, marque `Perdue`. Le compteur d’injection ne sert pas au verdict. Une observation manquante ou contradictoire après exposition impose la conservation.
- Après perte certaine et sans dette, seule la fermeture peut poursuivre le retrait actif. Le terminateur exige encore ses preuves de repos, de purge, de neutralisation, de scellement et les retours des invalidations. Une dette interdit le rendu. Le pilote de NovaDrivers, dans `novaOS/user/ethernet-pci/acteur.rs`, fait lui-même les appels refusés, vérifie les réponses et le résultat de RECEIVE.
- Dans NovaKernel, `novaOS/kernel/src/sched/process/ipc/thread_probe.rs`, le superviseur vérifie l’attente différée dans sa boucle, avec `sleep(1)` entre passages et une borne de `480 × HZ` ticks. Il observe `Blocked(Ipc(cookie))` sous Core, garde l’épingle du titulaire, puis sonde hors de Core. Aucune attente IPC sous UNITES. Au retour, il rapproche de nouveau le titre, la racine, l’endpoint, le lot, les générations et l’attente avant livraison ou fermeture. Le pilote attend au plus `TIMEOUT=250` dans le contrat existant. L’annulation observée intervient avant expiration. Le lanceur borne chaque essai court à 150 s.
- Dans [invite_oem.rs](../../../tests/vtd_natif/invite_oem.rs), `libre_apres_rendu` et `reattribuer` réservent la succession au domaine RAM explicitement rendu. Le premier pilote doit avoir été collecté, ses racines, attentes et avis purgés et le dépôt vidé. Le contrôle sérialisé sous UNITES exige l’identité d’origine, les occupations libérées et le dernier WAIT 5. Le superviseur transfère la source de lien existante et incrémente l’incarnation et l’époque du bail sans bouclage. `installer` conserve son exigence de registre vide. La file continue de 208 à 416 octets avec les rangs absolus 6 à 10. Les deux séries de cinq sont une borne de scénario, sans généralisation au matériel. Une troisième attribution est refusée.

## Observations du candidat 2

Chaque ligne a été exécutée pour chacune des deux familles. Le stockage de démarrage de cette série est VirtIO-blk. Le voisin RAM est contrôlé séparément par sa page témoin, son contexte, son DID et sa route.

| Cas | Observation et décision par famille |
|---|---|
| `perte-active` | Après une paire soldée, perte imposée avant le second TX. BMSR en hexadécimal `0/0/0`, puis `0/24/24`, puis `24/24/24`. Deux demandes TX, une offre RX et un avis refusés. Un seul rendu pour ce bail. Même démarrage et même unité, PID 1 puis 4, époques et incarnations 1 puis 2. Anciennes capacités SEND/RECEIVE, ancienne identité et ancien avis refusés. Nouvelle réception vide, nouvelle programmation, relecture à l’époque de source 3, un armement et deux paires soldées puis second rendu. |
| `perte-breve` | Descente et remontée imposées avant le second dépôt. Le premier mot bas de `0/24/24` suffit. Quatre refus et un retrait certain. |
| `perte-due` | Perte imposée après le blocage réel en RECEIVE et avant livraison de l’avis RX différé. Attente annulée, fil prêt, `CANCELLED` vérifié dans le pilote, zéro bit restant. Triplets dépôt, fin, solde de TX `1/1/1` et RX `1/0/0`. Aucun crédit créé par la cause RX. Conservation à la séquence 2 avec contexte et route. |
| `suivi-incomplet` | Dernier BMSR indisponible, marqué `ffffffff`. Malgré une paire soldée, conservation avant le second dépôt. |
| `perte-wait` | Le premier bail est rendu. Après deux paires du second bail, retour 5 de la première séquence à la place du 10 demandé. Conservation à `Retrait(DmaAvant)`, même après suppression du contexte et de la route. |
| `trames`, `mort-trames`, `wait-avis`, `ferme-avis` | Deux paires IPv4 unicast puis rendu au nominal. Conservation après perte du pilote, absence du WAIT final ou fermeture avant remise. |

Les deux trames du profil variable occupent 60 et 157 octets sur le modèle. La première contient 47 octets utiles et 13 zéros. Les données, les empreintes des récoltes et les soldes sont rapprochés par le [lecteur](../../../tests/vtd_natif/oem_avis_q35.py). Chaque conservation maintient 258 pages TGP ou 259 ALX, cinq tables et l’index 6, vecteur 86. La tentative de réadmission sur le lot retenu échoue. Les premières et dernières adresses relevées diffèrent entre les deux réservations. Aucun réemploi de cadre particulier n’est requis ou déduit.

La surveillance intervient aux gestes et à la remise différée observée par le superviseur. Elle ne couvre pas une attente arbitraire sans avis différé. Une coupure qui ne laisse aucun mot bas observable peut échapper à la détection. Plusieurs pertes entre deux sondages peuvent donner le même résultat. Le banc impose l’ordre des événements. Il ne mesure ni latence physique ni concurrence SMP générale.

## Réception et provenance

| Candidat / Candidate | NovaOS | NovaKernel | NovaDrivers |
|---|---|---|---|
| 1 | `3932877fbeac3c41aeaaaf424c04363a27096265` | `5b30c587059b496db58bd8f453d69708d4e3f775` | `a5aef7de207ccf3a7bcd1805c27b6e4aceb0e57e` |
| 2 | `fe8ace81777fb1837a5676cac8b30ab852fcc964` | `66c4b910e1679df8a330f41092d2c07b024ad9dd` | `4feabb25744863fe227baf87d0b1dba310f74f05` |

NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`. Les deux assemblages ont passé le contrôle des neuf verrous. Le commit de remise ne contient que ce dossier de preuves.

- **Candidat 1.** 14 démarrages, 16 baux, huit rendus et huit conservations. La première version de la supervision dans NovaKernel `5b30c58` ne sondait l’attente que pour le scénario 25. Ce choix aurait laissé les autres remises différées sans sondage. Ses 14 résultats restent attachés à ce comportement.
- **Candidat 2.** NovaKernel `66c4b91` place le contrôle sur toutes les remises différées du profil autonome. Après réacquisition de Core, le même cookie est vérifié. 18 démarrages, 22 baux, dix rendus et douze conservations. Les deux campagnes ont rejeté respectivement 32 et 52 altérations hors ligne des traces. Ces altérations vérifient le lecteur. Les scénarios invités constituent les preuves de comportement du noyau.
- **Témoins hybrides.** Le contrôle commun de l’attente a changé. Les deux nominaux ont donc été rejoués sur des produits dédiés au candidat 2 avec l’acteur antérieur épinglé par leur contrat. Une VM NVMe/TGP et une AHCI/ALX, trois lectures de 512 octets par VM, commandes et données rapprochées pour les LBA 13, 13 et 14. La dernière soumission suit le début du retrait. Le noyau reçoit la mesure QMP avant de rendre le réseau. Aucune écriture ni FLUSH supplémentaire. Le stockage émulé conserve son bail. Les dix refus du [mandat hybride](../v025-voisin-autonome/README.md) restent historiques. Le nouvel essai de coupure et la succession de pilotes concernent uniquement le profil autonome.
- **Hôtes.** Darwin ARM64 et Rosetta x86_64 ont chacun exécuté 59 tests avec succès. Deux entrées privées sont ignorées par ISA, les rapports passifs et les déclarations privées. Cinq contrôles du registre ABI et deux de sélection sont passés. Les tests hôtes couvrent les primitives partagées. Le nouveau parcours de processus a été exercé en invité.
- **Incidents et limites.** L’étape de suppression des informations de débogage par `rust-objcopy` signale SIGABRT, avec `@rpath/libLLVM.dylib` introuvable. Les compilations ont abouti et la passe explicite distincte `llvm-objcopy --strip-all` a produit les ELF mesurés. L’avertissement de dépréciation de `pkg_resources` du lecteur firmware est conservé. Aucune installation. Aucune conclusion d’équivalence entre les produits.
- **Échantillonnage.** Toutes les VM ont utilisé 384 Mio. Aucune nouvelle conversion d’adresse ni extension du nombre de pages simultanées. Les points 4, 16, 32, 64 et 128 Gio et la pression mémoire ne sont pas exercés. Les profils physiques, ArmVirt, 82574L et les entrées générales de démarrage n’emploient pas cette branche privée x86. Les 513 échanges et les autres variantes de la matrice hybride restent à leurs révisions antérieures. Le changement concerne les bornes du bail et de la remise, sans modification du calcul des rangs ni du veto stockage.

## Matrice unique de clôture des quatre blocs

Portée des [critères existants](../v025-pcie-voisins/roadmap.md) et des [preuves initiales](../v025-quatre-blocs/README.md).

| Bloc | Acquis | Code ou raccord restant | Pièce physique manquante et action décisive |
|---|---|---|---|
| Admission et remise | Réservation, titre de processus, retrait et succession avec contrôle des générations au même démarrage en RAM. | Alimenter la remise UEFI et le titre actif du lot depuis une origine authentifiée, avec la liaison 16/32 octets. | Établir la garde DMA/IRQ dès la première exposition, l’exclusivité BAR et la maîtrise des agents pour les deux PC. Documenter aussi l’exclusion des alias et de GM107 sur MSI. |
| MAC/PHY | Plan relu sur Port intercepté, identification 2/3 sur hôte, lien représenté avant et après armement, ancien bail fermé malgré le retour. | Raccorder le fournisseur d’observations et le transport actif par famille, les résolutions requises et la gestion du changement de lien avec les droits admis. | Vérifier SWFLAG et la fin des effets TGP sur Dynabook, l’image chargée et INTx masqué pour ALX sur MSI. Qualifier ensuite les transitions et les protocoles sur chaque plateforme autorisée. |
| Interruptions | ICR TGP et W1C ALX interceptés. Notification réelle au bon processus, annulation et refus de l’ancien avis. | Relier la source native, le masque et la route admise à la synchronisation, aux avis et à la purge. Deux assertions du même bit peuvent rester indistinguables. | Établir les causes et la fin de livraison par famille. Les résultats du 82574L émulé restent séparés. Réserves ouvertes sur MSI 3/4, décès entre consommation TX et DD, ancienne DMA/IRQ après scellement. |
| Retrait et voisin | Retrait sur lien perdu sans dette, conservation sur dette, incertitude ou ancien WAIT. Témoins distincts de lectures NVMe et AHCI émulées. | Raccorder le terminateur aux observations admises de repos et de drainage Ethernet ainsi qu’au stockage réel désigné. | Prouver l’extinction ciblée, les invalidations et la continuité NVMe sur Dynabook, SATA sur MSI. Le banc hybride ne démontre aucun partage d’unité physique. |

## Banc et conservation

34 démarrages séquentiels, contrôles PK, KEK, db et dbx avant et après chacun. Originaux inchangés, copies retirées et verrou libéré. L’archive privée `v025-perte-active-1212` conserve les séries, les exécutables mesurés, les reçus et les contre-épreuves. Après vérification de 294 pièces avant nettoyage, des lecteurs et des dépendances, 38 images temporaires et le dossier de construction ont été retirés. L’avertissement de `lsof` concernait un montage SMB distinct du volume de travail.

Volume libre en Gio, de 299,77 à l’entrée à 299,54 après nettoyage, minimum relevé de 297,11. Pic du lot relevé à 2,44 Gio pour moins de 8 prévus. OS-build revient à 4,38 Gio. OS-archives totalise 133,64 Gio dont environ 48 Mio pour cette réception. Le dépassement de l’objectif initial de 100 Gio concerne le fonds historique conservé. Revoir les dépendances lors de la prochaine revue d’archives avant tout retrait.

Un chantier sur `codex/ethernet-pcie-v025`. NovaOS, NovaKernel, NovaDrivers et NovaNet ont respectivement 2/2/2/1 branches locales et un checkout chacun. Les références distantes locales hors HEAD sont au nombre de 1/1/1/0. Le dépôt historique conserve 67 branches locales, 47 références distantes hors HEAD et 11 worktrees, dont les suspensions hors mandat. Aucun contact GitHub. Les 40 refus Dynabook, 30 MSI, le veto GM107, les 48 sélecteurs et le gel `33bfa7c6` demeurent. A8 fermé, v0.25 ouverte et mandat physique 3 non engagé.

**Budget cumulé** · Environ 128/180 minutes actives, dont 30 pour ce complément après les 98 minutes déjà comptabilisées. Aucun mandat supplémentaire engagé.
