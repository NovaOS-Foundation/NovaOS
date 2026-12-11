# 82574L Q35 — De l’interruption au retrait du bail

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Observations filtrées](resultats.json)

## Raccord effectivement exécuté

À `470c46a8`, le modèle TGP/ALX publiait à partir du pair dans `thread_probe.rs`. Le 82574L émulé disposait déjà du remappage et du compteur du vecteur Ethernet. Le pilote récoltait via PORTAL sans recevoir d’avis. Ce changement est limité au banc x86 Q35 et à son acteur natif. Aucune modification du pair, de QEMU, de l’ABI, des routes autorisées ou du gestionnaire LAPIC.

1. Depuis le port admis, NovaKernel associe processus et titre PORTAL, incarnation, SID 56, index de remappage et mode MSI ou MSI-X. Il installe une racine privée de réception seule dans la case de configuration 11. Le pilote n’a aucun droit d’émission sur ce point de réception.
2. Le port relève le compteur juste avant la sonnette TDT. QEMU traite les descripteurs et produit les interruptions. Sur le BSP, le gestionnaire existant contrôle le vecteur 0x56 et l’état ISR, actualise le suivi atomique puis effectue l’EOI. Il ne prend aucun verrou de port ou d’IPC supplémentaire. L’ordre EOI puis traitement différé découle du code sur ce BSP. Le lecteur ne sonde pas l’écriture EOI séparément.
3. Le chemin de soumission et le parent qui attend la fin du pilote relèvent cette progression. Le passage du parent sans progression ne produit rien. Le traitement différé garde des identités et des compteurs, sans pointeur vers une file DMA. L’état sous exclusion de l’ordonnanceur est vérifié avant `add_notification`, `signal_heads` et `flush_ipc`. En MSI-X, le banc retarde la publication jusqu’au blocage observé sur le bon cookie IPC, puis vérifie l’état prêt. Cette barrière logicielle ne retarde pas l’émission MSI-X par la carte.
4. Le pilote Ring 3 exécute `receive_for(config(11), 2500)` et valide le type, le bit 1 et les autres champs. Un avis invite à examiner la file. Il ne désigne pas un descripteur. Le courtier refuse la collecte prématurée ou répétée des échanges combinés. Seule la réussite de PORTAL 3 après contrôle des DD, indices et causes permet un solde. Dans la suite réseau, l’avis couvre TX. La récolte RX séparée par PORTAL 6 vérifie sa propre progression. L’acquittement de carte, l’EOI et la consommation du bit sont distincts.
5. Avant le retrait normal, aucune demande engagée, aucun avis restant, bit ou attente sur la racine ne sont admis. Le courtier ferme la racine et vérifie sa disparition avant le retrait matériel existant. En cas de mort, le nettoyage du processus purge le destinataire. Une purge réussie ne justifie jamais la libération DMA. Les contrôles de gel, des files, des routes, du domaine et des invalidations restent nécessaires. Le profil de point de réception requiert au moins une opération soldée pour cette fermeture nominale.

Sources propriétaires à leurs révisions mesurées, sous `novaOS/` — NovaKernel `kernel/src/hardware/physical_dma/port_82574.rs`, `kernel/src/sched/process/ipc/liaison_ethernet.rs` (module `avis`), `ipc/mod.rs` et `syscall.rs` sous `kernel/src/sched/process/`, NovaDrivers `user/ethernet-pci/natif.rs`. Le profil explicite `irq82574` du lecteur garde distinct le profil historique `bail5`.

## Preuves et limites

Les deux générations des profils doubles sont observées par arrêts TCG et lecture des registres, du message de 160 octets, du compteur privilégié et des préfixes série, QEMU et capture. Le lecteur recoupe ces points avec les routes relues et les jalons des lots 5 et 6. Les arrêts modifient les temps. Aucun chiffre de performance n’en est déduit. Le rejet de la génération précédente est un appel interne au traitement différé pendant la nouvelle soumission. Le premier pilote rappelle la fermeture puis tente une réception sur son ancien droit avant de sortir. Aucun transfert de capacité, aucun ancien titulaire vivant durant le deuxième bail.

| Dépôt / Repository | Révision mesurée / Measured commit |
|---|---|
| NovaOS | `ef834e2ea041f020f3eba5ad908b073146604091` |
| NovaKernel | `a419c3b953520d7e4a10a2dd74a0ae15193342de` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

| SHA-256 | |
|---|---|
| Foundation | `60577e6a1149f54508a8e643af315d6dce610f1c48ae023e9599286c45faf8d4` |
| ELF NovaKernel | `f822512bb236eeb4c6bad6b47787cd6a406be93c29f3e98dc239912c36dd7358` |
| NovaKernel chargé / loaded | `c3c3589af5ed6a810e221f80e6c6e4e1a9c19dc75ce3c39964a0e78a76a4af58` |
| ELF Ring 3 | `d832fa3fbdbbbb6656bf5ee32ef2dbf10a64a613fcfd7dc7f310222d186b2814` |

Sur cette révision, 25 démarrages Q35 x86_64 sous TCG, dont 12 profils principaux et 3 tardifs à 384 Mio. Les dix autres démarrages rejouent les deux politiques de cadres à 4, 16, 32, 64 et 128 Gio. Mêmes exécutables contrôlés. Les quantités configurées ne disent rien de la pression réelle ni de l’usage de toutes les pages hautes.

| Scénario | Observation et décision |
|---|---|
| multi-msi | Deux avis publiés avant attente. À DD, 4 IRQ pour 4 remappages puis 2 pour 2. Contrat local par cycle de 1 à N pour N remappages. |
| multi-msix | Deux réveils de threads bloqués. À chaque cycle, deux remappages à la sortie de RECEIVE, puis quatre IRQ au bilan. Drainage à 2 puis 4. Un solde par échange. |
| multi-reprise, multi-neuf | Chaque cycle rend huit cadres. Huit communs entre incarnations dans le premier profil, zéro dans le second, aux six tailles. Identités 1 puis 2, domaines 1 puis 3. À 384 Mio, WAIT 8/9/10 puis 15/16/17. Rappel de fermeture refusé (10), ancien RECEIVE refusé (5). |
| multi-piloteperdu, retard | Instruction invalide volontaire, mort effective du processus Ring 3. Pour chaque cas, purge d’un bit non lu, zéro solde, huit cadres conservés et réadmission refusée. Dans retard le compteur passe de 2 à 3 après révocation et avant coupure. |
| multi-attente | TX désactivé par le banc, demande soumise, aucune consommation TX, aucun DD, avis ou solde. Mort réelle, huit cadres retenus. |
| multi-pendant-msix | Après solde, le banc masque le vecteur et demande TXQ0 via ICS. PBA émulé pendant avant scellement, sans nouvel avis. Huit cadres retenus. |
| multi-scelle | Après solde, trame du pair et appel logiciel distinct au suivi après scellement. Quarantaine, huit cadres retenus. Aucune ancienne IRQ matérielle démontrée. |
| multi-faute, irqinattendue | Faute DMA et interruption inattendue sans installation du point de réception ni avis. |
| icmp, udp4, delai | Deux échanges réussis. Dans le troisième, avis et DD TX, aucun DD RX, aucun solde combiné et aucune restitution. |
| suite | ARP, NDP, IPv4/IPv6, écho, DHCPv4/v6, DNS, UDP et TCP avec le pair local. 611 TX soldés, 608 livrés après filtrage des rangs 7, 8 et 25, 319 RX distincts, 930 trames capturées. |

Le témoin de stockage des profils multiples progresse par lectures de 512 octets, sans écriture ni FLUSH supplémentaire. Volumes interne et de démarrage inchangés aux bornes contrôlées. Les 30 et 42 mutations des deux lecteurs historiques et 24 contre-épreuves du nouveau lecteur sont rejetées hors VM. Le double appel de récolte est exécuté en invité. Le double solde forgé est une mutation hors ligne.

Sur Darwin ARM64 et x86_64 Rosetta, par architecture, 54 tests réussis, deux témoins privés exclus de cette invocation puis traités par les recettes DMAR et trajets. Les lecteurs rapprochent 36 cas de programmation, 76 retraits courts et 103 historiques. Les deux tests de chaîne, neuf tests ABI et cinq contrôles de catalogue passent. Neuf verrous contrôlés, seuls Kernel et Drivers avancent. Le registre conserve 48 sélecteurs et 12 paires de fiches. Le courtier autonome est également compilé.

### Provenance des corrections

Les cinq amorçages préparatoires à `3299a95ce37000a2f02e168774d526c1e59d6dc0` et les 25 du premier candidat `ec2fe27240cbc01970922a5ea8d408b5acbeeb90` sont séparés du bilan final. Le premier changement Kernel `4e6a4fa6e64fb1a0bfe990cc03ab31ff59396992` a décalé deux liens générés de `syscall.rs` (0x10043, 0x10045). Échec de régénération conservé. La commande privée déplacée dans `avis` rétablit les liens sans changement de SDK. La recette vérifie le registre avant chaque groupe. La collision d’import entre le lecteur hôte et `campagne.py` du lot 6 est reproduite puis corrigée hors ligne. Le lecteur vérifie maintenant le chemin chargé. L’avertissement de suppression des symboles du script de construction hôte (`rust-objcopy`, libLLVM introuvable) n’a pas empêché la construction des ELF contrôlés. Aucune modification de la chaîne d’outils.

## Portée de clôture

La liaison IRQ remappée, ordonnancement, réception et solde du pilote progresse sur le 82574L émulé. Les preuves historiques [TGP/ALX](../v025-notifications/README.md) et [stockage](../v025-pages-anneaux/README.md) restent attribuées à leurs révisions. Les chemins ArmVirt, les fournisseurs de stockage autonome, les modes EFI correspondants et le gestionnaire d’interruptions commun ne consomment pas cette adaptation Q35. Aucun nouveau démarrage ArmVirt, NVMe/AHCI autonome, menu physique ou test de pression mémoire. Aucune qualification de MSI Arm.

Restent hors preuve la perte ou la duplication physique d’une MSI, la mort après consommation TX avant DD et une ancienne écriture DMA ou IRQ achevée matériellement après scellement. Le rapport MSI historique 3/4 reste inexpliqué. Aucun retrait n’est admis sur la seule foi d’un délai. TGP exige encore origine et continuité de la garde DMA, titre BAR, maîtrise des agents et de la remise, préservation NVMe et observations spécifiques MAC/PHY/SWFLAG. ALX exige notamment séparation bidirectionnelle, non-interférence GM107, protection SATA et preuve de MSI avec INTx masqué. Conserver les 70 refus, le veto GM107 et l’absence de voie Live. A8 fermé, v0.25 ouverte.
