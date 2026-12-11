# Prise sous remise protégée · 11 décembre 2026

[English](README.en.md) · [Révisions, recette et empreintes](reproduire.md) · [Trace ciblée](prise.txt) · [Garanties D1–D5 et M1–M5](../v025-garanties-admission/README.md)

**Mandat 2 partiel.** La prise de responsabilité par le port OEM est désormais contrôlée dès sa première opération dans le banc des deux familles. Le chemin destiné aux PC reste fermé. Aucun essai physique n’est prêt.

## Ce qui a changé

Dans NovaKernel, les chemins ci-dessous sont relatifs à `novaOS`. Dans NovaOS, le banc est sous `novaOS/tests/ethernet_pci`.

1. **Avant publication.** Auparavant le banc prenait le port avant de le confier à la régie de retrait. Dans `partage.rs::sequence`, après la remise et avant `poste.armer`, le demandeur doit maintenant fournir la liaison complète du démarrage, le bail et toutes les traductions. Dans `boot/diagnostic-5u/remise_plateforme.rs`, `Protegee::verifier_pour` les compare aux pièces gardées et contrôle la continuité. Un échec entraîne perte persistante et isolement. `GardeRam` relaie ce contrôle sans livrer de titre matériel. Les reprises EFI et voisins du banc repassent par le contrôle existant.
2. **Prise.** Dans `kernel/src/hardware/physical_dma/port_oem.rs`, `retrait::Retenue::prendre` exige sous exclusion une autorité de programmation déjà admise, des vues valides et des réservations externes maintenues même sur échec. Avant de lier le port, la régie confronte clé, lot, identité PCI, plage BAR, garde, cible DMA, alias et route présente. Elle renouvelle ces contrôles autour de `Port::prendre_sous_garde`, partagé avec le cycle fermé. La destination doit rester identique et la séquence ne peut reculer. La prise ouvre atomiquement le suivi IRQ depuis le mot nul. Le titre n’a pas de destructeur libérateur. L’ancien constructeur après prise ne suffit plus à engager le cycle actif.
3. **Activité et retrait.** Le banc relit la cible du courtier, vérifie le voisin et rapproche la remise au long du parcours. Le modèle fournit les pages, les lectures et la progression. Le port contrôle le plan avant programmation, les relectures et la charge ALX. `cycle_modele` et `terminer` contrôlent révocation, masque, gel, repos, drainage, deux purges autour du retrait IRQ, invalidations DMA, comptes des files TX/RX, prêts, scellement et corroboration avant rendu. Pour TGP, SWFLAG n’est rendu que sous garde. Pour ALX, INTx reste masqué. Une perte de garde bloque le suivi et isole le lot sans écriture compensatoire. Un crédit TX ne solde jamais un prêt RX.
4. **Chemin natif fermé, compilé seulement.** Sous le verrou des unités, `natif.rs::prendre_et_rendre_oem_ferme` recoupe désormais démarrage, unité, groupe, détenteur, incarnation, époque, jeton, SID et alias à chaque borne. Il faut toujours un domaine sans moteur, emprunt, DID présent, page, feuille, route ni IRQ. Aucun appelant ajouté. Ce domaine ne peut porter tel quel le lot actif du banc.

## Deux défauts reproduits sur les deux ISA hôtes

* **Suivi gelé.** La première prise de `59258734` confondait fermé sans incident et disponible. À l’état DRAIN, le premier profil TGP atteignait quatre contrôles et SWFLAG 32 avant le refus. Depuis `199454df`, vérification préalable et répétée, puis ouverture conditionnelle atomique. Zéro contrôle de garde de prise et SWFLAG 0 dans cette injection après publication. Le suivi générique conserve ses règles historiques.
* **Retrait sans programmation.** La prise introduite dans `59258734` mémorisait la route, mais le retrait direct la perdait avant `terminer`. Sur `199454df`, une deuxième vue discordante à l’entrée du retrait laissait passer trois ordres et les retraits IRQ/DMA de modèle avant isolement, sans restitution constatée. Depuis `10ddef3f`, la route reste exigée jusqu’au reçu IRQ même sans activité. Seules les obligations propres à l’activité dépendent de son démarrage. Deux vues puis seul isolement, refus répété et pages retenues. Sur les témoins fautifs le test s’arrête au premier profil, sans déduire un échec ALX. Les deux régressions passent pour TGP et ALX sur le candidat.

## Résultats et limites

Par architecture Darwin, 51 essais VT-d, 32 essais du parcours passif synthétique et 55 essais Ethernet ordinaires. Les deux cas privés exclus de cette dernière suite ont leurs lecteurs dédiés. Le rejeu ciblé de `prise_sous_remise` est compris dans les 55. Les rapports de trajets reproduisent les 40 refus Dynabook et 30 MSI, avec veto GM107. Le contrôle ABI conserve 48 sélecteurs. Aucun changement de NovaDrivers ou NovaNet.

| À 384 Mio représentés, par famille et ISA | Résultat observé |
|---|---|
| 8 refus avant publication | Liaison absente, octet 31 du démarrage, périmètre, dernière carte EFI, génération, incarnation, longueur BAR, dernière page manquante. Garde perdue même sur nouvelle demande correcte, traductions non publiées, réservations conservées. |
| 6 quarantaines après publication | Route altérée, suivi gelé, deuxième destination discordante à la prise ou au retrait, perte de génération avant ou après le premier ordre. Aucun dépôt d’anneau ni échange. Après le premier ordre TGP, SWFLAG reste à 32. |
| 1 cycle normal | TGP 258 pages et 512 cases, ALX 259 pages et 768 cases. Dix dépôts chacun, 20 ou 18 relectures, une charge ALX. Une trame par sens. TX 1/1/1, RX 2/1/1 (offert, terminé, soldé), dernier prêt sans trame réglé au retrait. Quatre lectures de bilan, zéro page conservée, témoin voisin intact et second rendu refusé. |

Les exécutions utilisent les vrais contrôles Rust du fournisseur et le port pilote sur l’hôte. `fin_bail.rs::Gestion` fournit l’autorité du banc. PCI, pages de carte, BME, DMA, IRQ, relais UEFI, acquittements et voisins sont simulés. Le compteur IRQ du suivi reste nul dans le nominal. Les notifications du modèle ne mesurent aucune livraison APIC. Ni processus isolé ni purge IPC réelle dans ces essais.

## Limites du chemin jusqu’aux PC

* **Première porte commune.** Dans `kernel/src/admission_a8.rs`, `relever_mac` transmet `None` à `memory/mac_passif.rs::relever_avec_titre`. Si les contrôles antérieurs passent, `sonder_mac` refuse « delegation exclusive absente » avant la première lecture MAC. `memory/delegation_mac.rs::Gel` et `Lecture` limitent l’accès aux mots passifs. Une concordance d’identité ne donne aucun droit actif. Aucun titre réel ni producteur de garde continue n’est disponible. `natif::installer` reste limité aux origines froide et dormante.
* **Raccord non implémenté.** Il manque l’autorité active issue de cette remise, les vues et lectures des pages, du domaine et de la route réellement accordés, le transport actif de famille et les acquittements observés. Il manque aussi la liaison du retrait de cette autorité aux attentes, notifications, prêts et révocations du vrai processus PORTAL. Le contrôle de retrait dans `sched/process/ipc/thread_probe.rs` concerne NET3/4 sur RAM. `liaison_ethernet.rs::Avis` concerne le 82574L Q35. Aucun des deux ne certifie une purge physique OEM. Ce lot ne convertit aucun titre ni aucune origine.
* **Décision.** Exiger, pour chaque machine, une origine et une délégation vérifiables pour le démarrage effectif avant de raccorder le transport réel. Une preuve technique équivalente est recevable. Une photo finale ne reconstruit pas l’intervalle passé.

| Machine | Prise puis restitution sans émission | Premier échange, après satisfaction des conditions précédentes |
|---|---|---|
| Dynabook I219-V13, TGP | D1–D4. Garde dès la première exposition, titre PI/GCD et décodeurs exclusifs, agents SMM/ME/Runtime/réveil bornés, arrêt DXE ciblé et maintenu pendant les reprises EFI, NVMe préservé. D5. Stepping et historique D3, repos MAC/PHY et SWFLAG prouvés. | Attribuer et relire anneaux, tampons, traduction, route et causes réels sous bail. Vérifier liaison, octets au pair et au retour, retrait et maintien NVMe. |
| MSI E2400, ALX | M1–M4. Garde propre, trajets locaux et DMI/PEG bidirectionnels incluant écritures postées, alias et GM107, titre BAR, arrêt ciblé et SATA préservé. M5. Repos ALX et maîtrise des interruptions. | Confirmer la charge des pointeurs, la livraison et la purge MSI avec INTx masqué, les deux sens de trafic, le retrait et le maintien SATA. Aucun repli INTx. |

Les essais réseau et stockage invités antérieurs restent attribués à leurs révisions. Aucun nouveau démarrage. Réserve MSI 3/4 inexpliquée, décès après consommation TX avant DD et ancienne opération DMA/IRQ achevée après scellement toujours hors preuve. A8 fermé, v0.25.0 ouverte. Mandat 3 non engagé.
