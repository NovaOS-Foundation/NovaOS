# v0.25.0 · Notifications des anneaux sous bail

[English](README.en.md) · [Provenance](provenance.md) · [Recette](reproduire.md) · [Résultats et empreintes](resultats.json) · [Base des anneaux](../v025-pages-anneaux/README.md)

## Décision du 11 décembre 2026

À la base `980572e6d0690d574ea6475a566f40876cf6e84e`, le pilote de test calculait sa cause après le retour du crédit, d’après la longueur annoncée par le pair. Le courtier observe désormais la progression des pages du bail, notifie le pilote isolé et vérifie l’état des livraisons avant le retrait. Le pilote décode le message et récolte la case. Le crédit TX et la fin du prêt RX restent conditionnés par les contrôles du descripteur et le solde privilégié.

| Entrée mesurée | Révision ou SHA-256 |
|---|---|
| NovaOS | `5c907112ac6237ef5c0733d3e652aea2e5863f29` |
| NovaKernel | `db59f6da6b7187e3448488669130d39ebae37146` |
| NovaDrivers | `a06e57caa4de18776c406208b76339e7399a2721` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |
| Reçu commun, neuf verrous | `6ee52aff93d1ab98b651c6e8e07bc1ec5d2ebf16fa01a1c068bbd1de6652feef` |

## Chemin exécuté

- Dans NovaKernel, `novaOS/kernel/src/sched/process/ipc/thread_probe.rs`, `commun::appel` traite les dépôts du pair par PORTAL. Après le dernier fragment des opérations 23/27, `Livraison::verifier` et `publier` contrôlent l’origine du bail, le rôle et la clé du titulaire, la racine RECEIVE privée, le masque INTx, la phase, le lien et les traductions. Le courtier relit la case engagée et le consommateur ALX. Les rangs TX et RX sont indépendants. Une opération par sens, 256 cases, TGP 16 octets, ALX TPD/RRD 16 et RFD 8.
- Le modèle produit TX/RX TGP 1/128 avec effacement à la lecture ICR, ALX 32768/65536 avec effacement des bits observés au retour de lecture (W1C). Le pilote vérifie le décodage de `Port::irq` de NovaDrivers. L’état cause conservé pour rapprochement reste distinct du registre. INTx reste masqué. Aucune réception MSI de carte ni fin d’interruption APIC/GIC attribuable à ces événements.
- L’IPC et l’ordonnanceur de l’invité exécutent `Domain::add_notification`, `signal_heads`, `Core::flush_ipc` et RECEIVE. Le [pilote du banc](../../../tests/ethernet_pci/net2/courtier.rs) reçoit une racine sans droit SEND, vérifie le format et attend au plus 2 500 ticks sur le chemin notifié. Les opérations 24/28 relisent les pages. Le courtier accepte 32/33 seulement dans l’état attendu. La longueur de réponse sert toujours au dialogue avec le pair logiciel.
- Le retrait normal vérifie les bits, la cause, le registre, les comptes et les prêts. Sous la même exclusion, la mort du pilote retire les attentes et détruit sa racine. `verifier_retrait` exige la disparition de l’objet et de ses attentes et le refus de l’ancienne clé avant `Suivi::sceller`. Le modèle n’installe aucune route d’interruption matérielle. L’exclusion et la purge portent sur le traitement logiciel synchrone et son réveil.

## Résultats par démarrage

TCG, un processeur, `-nic none`. Chaque ligne est obtenue séparément sur Q35 x86_64 Ring 3 et ArmVirt/GICv2 AArch64 EL0, pour les deux familles réunies. Les six démarrages du candidat se distinguent des quatre précontrôles.

| Profil | Baux purgés | Réveils bloqué → prêt contrôlés | Délais sans annonce | Récoltes TX + RX | Baux rendus | Cadres conservés à la fin |
|---|---:|---:|---:|---:|---:|---:|
| NET3 384 Mio | 12 | 6 | 4 | 3 270 | 8 | 1 038 |
| NET4 384 Mio | 37 | 10 | 10 | 8 140 | 6 | 8 045 |
| NET4 4 Gio, mêmes acteurs et noyaux | 37 | 10 | 10 | 8 140 | 6 | 8 045 |

Les totaux comptent les opérations soldées. Une annonce supprimée et un doublon reçu se compensent numériquement sur un dialogue long. Le [lecteur](../../../tests/vtd_natif/lire_notifications.py) impose donc l’ordre des événements avec les cases et les soldes, les identités, les bits et les acquittements. Les rangs 1 à 5 et 255 à 257 sont détaillés par sens, les autres opérations contrôlées dans l’invité avec comptes globaux. Les nombres de réveils ne représentent que les transitions explicitement instrumentées.

| Cas | Observation et portée |
|---|---|
| Premier TX | Ancienne génération et source de l’autre sens refusées avant dépôt. Le bit précède RECEIVE. La génération proposée est celle d’un bail précédent de même famille lorsqu’il existe. |
| Deuxième TX | Le pair attend le blocage avec une borne de 4 096 reprises. Même fil, même cookie IPC, passage réel de bloqué à prêt sous verrou et traitement dans le pilote. |
| Troisième TX | Masque injecté, cause pendante. La première lecture valide déclenche le démasquage et renvoie WOULD_BLOCK sans crédit. Récolte après réception. |
| Quatrième TX | Annonce supprimée par le modèle, expiration réelle de RECEIVE après deux ticks, dette maintenue. Le pilote scrute le descripteur déjà disponible. |
| Cinquième TX | 64 répétitions du bit gardent un rang unique. L’IPC agrège les bits, sans file FIFO de notifications à remplir. Un second bit après solde est consommé sans nouveau crédit, second solde refusé, nouvelle attente expirée. |
| NET3 | Zéro trafic, une paire ARP, trois TX sans réponse par famille. Deux pertes avec dettes et deux altérations de case non courante empêchent la restitution. |
| NET4 | Quatre arrêts réels imposés avec une dette par sens, dont deux avec un bit supplémentaire en attente et une traduction perturbée (16/17). Le bit injecté avant la mort n’indique aucune nouvelle complétion. Purge et conservation. Les 27 refus de programmation ou d’admission restent terminaux dans ce profil. |

Chaque dialogue long exerce Ethernet, IPv4/IPv6, DHCP, DNS, UDP et TCP (410 TX et 404 RX, 71 434 et 71 066 octets). Les 20 altérations de notification par trace sont des contrôles hors ligne. S’y ajoutent les lecteurs existants, par trace, avec 30 refus d’isolation, 31/54 des pages et 196/783 du dialogue NET3/NET4 respectivement, ainsi que 12/10 d’ordre. Aucune altération de journal n’est comptée comme une faute de matériel.

## Non-régression et limites

Darwin ARM64 et x86_64 sous Rosetta, 54 tests généraux réussis chacun. Les deux tests réservés aux entrées privées sont traités séparément avec les inventaires et rapports passifs. Relecture de 36 cas de programmation, 76 retraits courts et 103 cas historiques. Contrôles des soldes, verrous, 70 refus PCIe, veto GM107, 48 sélecteurs et 12 paires de fiches. Le profil autonome compilé ne vaut pas exécution du chemin invité.

Le seul delta fournisseur touche le module de test, sous `ethernet-net3-ram` ou `ethernet-net4-ram`. L’acteur est inclus sous `net3_ram`. Aucun changement du code IPC/IRQ commun, des consommateurs 82574L, NVMe ou AHCI, ni des huit autres verrous. [Témoins historiques](../v025-pages-anneaux/temoins.json) conservés à NovaOS `977c8c8bbdd65d0ab706d3fa3932a08a3f6259f3` et Kernel `fe9c48d1a1f8d05d3f32aa0ac161600309d32844` par identité des chemins concernés. Aucun nouveau résultat binaire de ces témoins. 16, 32, 64 et 128 Gio omis car aucun calcul d’adresse, allocateur ou géométrie modifié. Les deux tailles testées ne prouvent ni placement haut ni tenue en pression. L’écart historique de reconstruction reste ouvert.

Le progrès porte sur la notification et le retrait dans l’invité. Restent ouverts le raccord à une source de carte effectivement admise, le drainage réel et les [garanties de plateforme](../v025-retrait-court/plateformes.md). Dynabook exige la garde DMA initiale, l’exclusivité PI/GCD et BAR, la maîtrise des agents persistants, la remise UEFI, la protection NVMe et le repos MAC/PHY avec SWFLAG. MSI exige en plus de la garde initiale et de la remise la séparation bidirectionnelle DMI/PEG et locale, la non-interférence GM107, la préservation SATA, le repos ALX et la purge MSI avec INTx masqué. Le MSI 3/4 reste inexpliqué. La mort entre consommation TX et DD et un DMA ou une IRQ tardive après scellement restent non exercés. Aucun essai physique. A8 fermé, v0.25.0 ouverte.
