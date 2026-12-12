# Retrait Ethernet et interruptions tardives · v0.25.0

12 décembre 2026 · [English](README.en.md) · [Recette et révisions](reproduire.md) · [Mesures et SHA-256](resultats.json)

**Réception de laboratoire partielle.** Sur 30 démarrages Q35 x86_64 à 384 Mio, 29 scénarios distincts ont un verdict final conforme. Le premier passage de `tx-avant-tgp`, écarté à la suite d’une erreur de lecture, reste identifiable séparément. La sortie du pilote avec un TX dû n’a produit aucun crédit. Les essais hôtes de fin tardive ont tous gardé le lot. La cause historique des trois IRQ pour quatre remappages reste inconnue.

| Réserve | Décision sur ce candidat | Limite et prochaine action décisive |
|---|---|---|
| Attribution MSI 82574L | Les deux cycles MSI et les deux cycles MSI-X sont attribués aux intervalles observés sous QEMU. | Conserver la réserve du cycle 1 de `2dec6d85`. Seule une pièce contemporaine reliant le compteur après DD au même bail pourrait le préciser. Lors d’une récidive, conserver les rappels, livraisons et compteurs aux mêmes bornes. |
| Sortie entre consommation et fin TX | Fenêtre exercée dans le profil OEM RAM fixe pour TGP et ALX. Les trois contrôles de comparaison par famille gardent aussi la dette. | Sur 82574L, il faudrait un point d’arrêt contrôlé **après** consommation et **avant** écriture de la fin. Les points locaux ne l’établissent pas. |
| Ancienne opération terminée après scellement | Le drainage inconnu bloque avant scellement. Le banc hôte a séparément injecté deux contradictions après scellement sur des lots réservés. | Exiger un producteur fiable du drainage DMA et de la purge IRQ du périphérique visé. Aucune garantie de détection d’une lecture silencieuse si le fournisseur dissimule toujours l’opération. |

Ces réserves interdisent de conclure à une restitution physique sûre. La v0.25.0 reste ouverte. A8 fermé, mandat physique 3 non engagé.

## 1. Interruptions du 82574L émulé

`attribuer_msi.py` suit les préfixes des traces série, QEMU et des captures du pair, la table de remappage et le mot de suivi du noyau. La source réseau est le SID 0x38, entrée 6, vecteur 0x56, destination APIC 0. Les deux baux utilisent respectivement PID/incarnation/époque/DID `1/1/2/1` puis `2/2/4/3`. Le voisin VirtIO-blk reste à 0x40, entrée 5, vecteur 0x51. Son compteur de lectures progresse sans écriture ni FLUSH supplémentaire.

Chaque triplet donne les annonces immédiates, les remappages et les IRQ relatives au début du bail lors de la collecte DD. Le compteur à ce point provient du message du noyau. Les appels de livraison APIC et les rappels sont relevés séparément.

| Mesure | MSI 1 | MSI 2 | MSI-X 1 | MSI-X 2 |
|---|---|---|---|---|
| `2dec6d85`, relecture | 2/4/3 | 1/2/2 | 2/4/4 | 2/4/4 |
| `298dc25f`, relecture | 1/2/2 | 1/2/2 | 2/4/4 | 2/4/4 |
| `e7285990`, exécution | 1/2/2 | 1/2/2 | 2/4/4 | 2/4/4 |
| Rappels ITR ou EITR / appels APIC du candidat | 1/2 | 1/2 | 2/4 | 2/4 |
| Compteur cumulé admission → avant clôture → gel → retour → sortie | 0→2→2→2→2 | 2→4→4→4→4 | 0→4→4→4→4 | 4→8→8→8→8 |

En MSI, les deux remappages sont déjà présents au jalon actif de chaque cycle. En MSI-X, deux précèdent ce jalon et les deux suivants se situent entre la livraison et l’appel PORTAL 4. Le gel est lu après retrait de route et attente du vecteur vide. Le retour de PORTAL 4 est la première borne lue **après** scellement. Aucun compteur atomique à l’instruction de scellement n’est revendiqué. Aucun incrément depuis DD jusqu’à la sortie dans ces quatre cycles.

ICR vaut `0x80000083` en MSI et `0x80500002` en MSI-X. Par bail, un TX et un RX récoltés, un solde, huit cadres rendus, zéro réveil bloqué en MSI et un en MSI-X. Une cause peut couvrir plusieurs faits. Appel APIC, entrée du gestionnaire, réveil et récolte mesurent des événements distincts. Aucune règle générale d’égalité des comptes.

Au premier cycle historique, les quatre remappages précèdent déjà le jalon actif. L’absence de compteurs à la fermeture et au gel et de traces de rappel empêche de départager regroupement, traitement ultérieur ou autre écart. Le deuxième cycle et les démarrages modernes ne peuvent restituer ces mesures. Le lecteur garde les champs inconnus à `null`. Les suites ont refusé 40 mutations historiques, 56 de référence et 80 du candidat.

## 2. Départ du vrai titulaire avec TX dû

Le pilote `acteur.rs` soumet le rang 2 par PORTAL dans `ethernet-oem-ram` fixe et se termine volontairement avec le code 125. Le noyau constate la sortie du processus Ring 3, purge la liaison et attend sa collecte. Le PID 1, incarnation et époque 1, a effectué le premier échange avec RECEIVE réel et réveil RX. Le TX contient 47 octets utiles portés à 60 par bourrage, le RX 60. Le second TX IPv4/ICMP occupe 157 octets à l’index 1, sans deuxième prêt RX. Le modèle relit la trame et la compare octet par octet. Le lecteur recompose la trame indépendamment et vérifie l’empreinte FNV-1a `a841f2be616c313d` du pair lorsque la consommation est attendue.

Les trois valeurs des cases correspondent au dépôt observé avant la sortie, à la lecture après collecte du processus, puis à l’état final. TGP utilise DD à l’octet 12. ALX conserve le descripteur en lecture seule et fait progresser son consommateur.

| Cas de chaque famille | Pair au rang 2 | DD TGP | CONS ALX | Avis TX du rang 2 |
|---|---|---|---|---|
| `tx-avant` | sans consommation | 0/0/0 | 1/1/1 | aucun |
| `tx-sans-fin` | exact | 0/0/0 | 1/1/1 | aucun |
| `tx-tardif` | exact | 0/0/1 | 1/1/2 | aucun |
| `tx-apres` | exact | 1/1/1 | 2/2/2 | bit en attente purgé, 1 ou 0x8000 |

Dans `invite_oem.rs`, `apres_collecte_tx` vérifie le domaine RAM, le démarrage, le titulaire et les pages conservées avant l’effet tardif. Aucune fin n’est effacée. Seule la fin de la commande déjà consommée progresse dans `tx-tardif`. Sous Core, le noyau vérifie la purge IPC et relève les six compteurs du reçu conservé. Entre les deux relevés du journal, il examine la case sous UNITES après avoir libéré Core. Aucune attente IPC sous UNITES.

Dans les huit cas, les triplets dépôt/fin reconnue/solde du journal privilégié restent TX `2/1/1` et RX `1/1/1` après collecte puis après relecture. Le pilote ne récolte jamais le rang 2. Aucun avis n’est transmis au processus suivant, PID 4. Les anciennes capacités sont refusées et la nouvelle racine est vide. Le dépôt conserve 258 pages TGP ou 259 ALX, cinq tables, contexte et route. Deux invalidations de publication seulement. Voisin intact, zéro rendu, réadmission refusée. Le lecteur refuse 284 mutations, dont la suppression du contrôle de réattribution prématurée.

Sur le 82574L émulé, `retard` montre DD TX déjà visible à la borne active et à la perte, RX tardif, compteur 2→3 avant coupure, bit purgé, zéro solde et huit cadres conservés. Dans la [série historique](../v025-irq82574/README.md) `ef834e2e`, `multi-attente` désactive TX sans consommation, `multi-scelle` est un appel logiciel tardif et `multi-pendant-msix` concerne une interruption en attente. Le catalogue local QEMU 11.1.4 expose `e1000e_tx_disabled` et `e1000e_tx_descr`. Ni le catalogue ni les sources installées disponibles ne fournissent le point de suspension requis. L’indivisibilité de l’émulation reste indémontrée. Aucun démarrage aléatoire supplémentaire.

## 3. Opération engagée avant fermeture

Le banc hôte `reservation_scellement.rs` réutilise le terminateur et le suivi privilégiés. Il mémorise avant le premier avis TX une lecture supplémentaire déjà traduite du tampon de 64 octets ou un second envoi de la cause observée avec l’entrée IRQ déjà résolue. PID 8, incarnation 1, époque 1, SID 8, DID 1, entrée 6, vecteur 86. La livraison conserve cette origine, sans rechercher un nouveau destinataire. Ce sont des ordres imposés dans des fils hôtes joints, sans démonstration SMP générale.

| Fin de l’opération supplémentaire | Lecture DMA représentée | IRQ représentée |
|---|---|---|
| Avant scellement | 64 octets exacts, contrôles jusqu’à `Rendre`, veto de fermeture indépendant avant décision | Suivi gelé, incident sans augmentation du compte 2, refus à `Repos` |
| Inconnue | `drainer` refuse à `Repos`, aucun scellement | Même refus avant scellement |
| Après scellement | Le fournisseur omet le vol, la lecture revient sur les pages retenues et une seconde corroboration contradictoire provoque le refus à `Sources` | La cause déjà en vol arrive sur `scelle_avec(2)`, incident sans crédit, refus à `Sources` |

Le veto de sécurité du banc est préparé avant la décision pour tous ces témoins. Seul le premier cas DMA l’atteint. Les positions observées de la file sont 48 et 80 au refus précoce, puis 112, 160 et 208 si le scellement est atteint. La paire initiale est soldée, deux avis comptabilisés. L’opération supplémentaire n’ajoute aucun crédit. La dette de trafic est éprouvée séparément. Les 24 chronologies (deux ISA, deux familles, deux canaux, trois bornes) gardent 263 ou 264 cadres avec tables, l’ancien propriétaire et le voisin. Reprise, demande étrangère et double rendu refusés. Aucun accès sur un cadre rendu à l’allocateur. Aucune observation après une restitution réussie.

## 4. Réception et incidents

| Série Q35, un vCPU | Scénarios distincts | Décisions par bail |
|---|---:|---|
| OEM fixe, deux familles | 18 | 20 baux, 6 rendus et 14 conservations |
| OEM automatique | 4 | 6 baux, 4 rendus et 2 conservations |
| 82574L | 5 | 4 doubles retraits de 8 cadres par bail, 1 conservation de 8 cadres |
| Hybride NVMe puis AHCI | 2 | 2 rendus réseau après 3 lectures de 512 octets par contrôleur émulé |

Témoins fixes par famille, en plus des quatre scénarios TX, `trames` et `perte-active` avec rendu, `mort-trames` et `perte-due` avec RX dû, `wait-avis` avec comptes soldés et acquittement manquant. `perte-active` exige un nouveau bail au même démarrage. `auto-descente` passe de 1 000 à 100 Mbit/s sur une seconde incarnation, `auto-due` conserve. Le 82574L couvre aussi `multi-reprise` et `multi-neuf`. Les deux transports hybrides autonomes utilisent un bail stockage et un bail réseau distincts, réseau représenté. Les canaris ordinaires sont VirtIO-blk.

- `e7285990` a omis dans le lecteur TX la ligne obligatoire `LIEN reprise prematuree refusee`. L’invité avait terminé normalement. `74a9c07f` exige la ligne et rejette sa suppression. Trace originale avec contrôle firmware sans verdict rétroactif, relecture hors ligne, puis nouveau passage sur le même ELF. Les deux témoins `trames` déjà valides sont conservés. Les deux erreurs de développement du lecteur MSI (comparaison tuple/liste et dernière ligne prise pour l’admission) ont été corrigées avant son commit. Reproduction dans `msi/contre-lecture.*`.
- Darwin ARM64 et x86_64 sous Rosetta, par ISA, 56 tests de réservation réussis, 67 communs réussis et 2 ignorés traités avec leurs entrées privées, 4 fixes, 6 automatiques, 10 de renégociation, 3 OEM, 7 OEM automatiques, 3 service et 3 statut. Dialogues fixe et automatique. ABI 9 + 5 contrôles, 48 sélecteurs, 3 tests de filiation, 6 exclusions de profil. Les 70 refus PCIe (40 TGP, 30 ALX) et le veto GM107 demeurent.
- Les avertissements SIGABRT pendant le retrait des informations de débogage par `rust-objcopy` apparaissent une fois par construction OEM et six fois dans la construction commune. Le chargeur dynamique signale que `@rpath/libLLVM.dylib` est introuvable. Les compilations ont réussi. Les dérivés de `llvm-objcopy` ont été comparés aux chargeables. Aucune cause des écarts ELF attribuée à ces avertissements.
- Les modifications concernent les scénarios privés Q35, l’acteur OEM et les lecteurs. Les témoins NET4 fixe, NET4SVC1, ArmVirt/GICv2 et la couverture antérieure des modes restent à [leur révision](../v025-auto-oem/README.md). Ni rejeu 513 tours, ni autres points 4/16/32/64/128 Gio, ni menu complet ou diagnostic physique. Les tests ne modifient ni géométrie mémoire, ni calcul des vitesses, ni interface publique. Les écarts binaires et la portée des seuls produits exécutés sont détaillés dans la recette.

## 5. Limite d’admission

| Niveau | TGP/I219 | ALX/E2400 |
|---|---|---|
| 1. Identité | Profil RAM TGP, 40 refus maintenus | Profil RAM ALX, 30 refus maintenus |
| 2. BAR | Mappings interceptés, titre physique absent | Même limite, exclusion GM107 maintenue |
| 3. Passif | Aucune nouvelle lecture PC | Aucune nouvelle lecture PC |
| 4. DMA | DD et fin représentés, garde et drainage physiques inconnus | Consommateur représenté, mêmes limites |
| 5. IRQ | Cause 1 représentée, preuve de purge cible absente | Cause 0x8000 représentée, INTx masqué, purge cible non établie |
| 6. Remise | Pas de producteur de garde initiale et continue authentifiée | Même manque, maîtrise des agents et du voisin non prouvée |
| 7. Activation | Laboratoire uniquement | Laboratoire uniquement |

Les preuves du [retrait Q35](../v025-retrait-q35/README.md), de la [prise fermée](../v025-prise-fermee/README.md) et des [quatre blocs](../v025-quatre-blocs/README.md) conservent leurs limites. Aucun changement de droit, d’installation, d’accès PC ou USB, de publication ou de fusion.

## 6. Conservation et charge

- Les trois travaux ont partagé la même fenêtre. Environ 137 min comptées prudemment à la suspension, interruption de session antérieure incluse. Pause explicite exclue. Environ 150 min sur 180 à la préparation de la remise. Le relevé final accompagne le commit. Le volet MSI a pris environ 12 min en parallèle. Pas de temps fiable par agent pour les deux tours interrompus.
- Contrôles PK, KEK, db et dbx avant et après chacun des 30 démarrages, originaux inchangés, copies temporaires inactives retirées sous verrou, banc libre. Le premier contrôle de nettoyage a buté sur un fichier de comparaison absent pour un diagnostic de `lsof`. Sa cause originale reste indéterminée. À la reprise, aucune alerte, aucun lecteur signalé. La vérification a examiné 933 liens, 337 QCOW, 59 fichiers image du lot et 277 958 configurations ou recettes de proximité, sans dépendance signalée. Les 547 pièces du manifeste avant retrait ont été relues. La cible `OS-build/NovaOS/tardif-v025-1212` de 3,94 Gio a été retirée. Aucun autre chantier nettoyé.
- Espace disponible relevé de 277,09 Gio en entrée à 258,33 Gio juste après retrait. Le volume est partagé. La variation de l’espace libre ne mesure pas l’occupation propre au mandat. OS-build à 4,38 Gio avant et après. Archives locales de 134,41 à 134,55 Gio, dont environ 143 Mio pour cette réception. Conservation prioritaire des pièces historiques au-delà de la cible d’archivage initiale de 100 Gio, à réexaminer lors de la prochaine revue de conservation.
- Un chantier Ethernet. Dans l’ordre NovaOS, NovaKernel, NovaDrivers et NovaNet, branches locales de 11/6/6/3 à 14/6/6/3, arbres de 10/5/5/2 à 13/5/5/2, références distantes locales 1/1/1/0. Nombre GitHub actuel non vérifié, aucun contact distant. Les trois arbres créés pour le parallélisme sont propres et conservés (2,23 Gio), en attente de revue des filiations et de publication autorisée. Ancien OS préservé avec 67 branches locales, 47 références de suivi et 11 arbres. Aucun changement de la branche documentaire, du gel `33bfa7c6`, des suspensions, de CodexGUI, de curl, de NovaCoreUtils ou de Time Machine.
