# v0.25.0 — Réservation privée et fin du processus pilote

11 décembre 2026 · [English](README.en.md) · [Recette et révisions](reproduire.md) · [Soldes et empreintes](resultats.json)

**Fonction 5 partielle.** Le noyau peut conserver un reçu non publié et interdire toute nouvelle opération avec ce titre dès le premier événement de fermeture. Les deux parties de la preuve ont des fournisseurs différents. Sur Darwin, une unité représentée alimente la vraie réservation native. Sur Q35 et ArmVirt, de vrais processus isolés utilisent le dépôt commun avec les pages du banc NET4. Aucune VM ne crée un reçu natif OEM. Aucun PC n'est admis.

## Qui décide

* NovaKernel, `sched/process/ipc/mod.rs::depot_prive`. Le superviseur confie un reçu non clonable avec un `Child`. Le numéro non réutilisé et la case viennent du noyau. Le processus doit être vivant avec son espace. La capacité dédiée doit porter exactement SEND, être disponible et désigner la racine de l'extrémité du titulaire. Le dépôt lie PID complet, clé et référence de nœud avec génération. Un échec rend le reçu au superviseur. Le processus ne détient jamais le reçu natif.
* Un seul emplacement OEM dans le domaine IPC x86, conformément au vecteur exclusif 0x56 de la [réservation](../v025-reservation-oem/README.md). Il ne duplique pas les tables. Une seconde association est refusée tant que l'emplacement est occupé. Le constructeur dangereux reste limité à `hardware`. Seuls le type opaque, sa confirmation et son annulation conditionnelle traversent cette frontière dans le noyau.
* `IPC_CLOSE` après validation du titre dans `traffic.rs`, `Domain::death` ou retrait du nœud par `unlink` font passer le dépôt ouvert en attente. Le premier motif reste acquis. Un tiers, une autre génération du nœud ou un ancien titulaire ne soldent rien. Aucun rendu par destructeur.
* `Child::join` appelle le solde supervisé sur x86 après collecte. Le superviseur peut aussi solder une révocation avec l'enfant exact. Sans consommation par le superviseur, le reçu reste suivi et bloqué. Pendant le contrôle, le dossier reste occupé. La vérification native examine sous UNITES le jeton, l'époque, les structures non publiées, les tables et les cadres avant tout rendu. La garde de l'ordonnanceur est relâchée avant ce mutex. Aucune attente PORTAL sous UNITES. Si les IRQ sont fermées au solde ou si le contrôle échoue, le dépôt conserve le reçu. Aucun passage automatique vers un domaine actif.
* Le constructeur exige toujours la garde préalable. Aucun appel de production ne dispose aujourd'hui de cette garde pour passer le reçu OEM à `confier_oem`. Aucune liaison nouvelle entre les identités de 16 et 32 octets. Ni publication, ni nouveau droit, titre actif, accès BAR/MAC ou armement matériel.

## Ce qui a été exécuté

**Hôte.** Darwin ARM64 et x86_64 sous Rosetta. Le banc compile le texte de `natif.rs` et le corps de `depot_prive` du fournisseur, en adaptant quatre conditions de cible du dépôt. Le processus, le nœud, la garde IRQ, l'allocateur et l'unité sont représentés. Le code de réservation, de confirmation, d'association et d'annulation est exécuté. À chaque fin certaine, TGP rend 263 cadres et ALX 264, dont cinq de tables par famille. Réouverture sous une époque différente et refus de l'ancien jeton. L'ancien numéro sur la même case, une clé erronée, des droits supplémentaires, un nœud périmé, le mauvais superviseur et le double solde échouent. Un mot altéré en fin de dernière table après signal de sortie garde tous les cadres, bloque la réouverture et préserve le voisin. Même retenue TGP avec IRQ fermées et mutex déjà pris. Ces signaux hôtes ne prouvent aucun décès invité.

Par architecture, 27 essais du banc natif dont 13 de réservation et quatre nouveaux, 51 VT-d, 32 passifs et 55 Ethernet réussis. Les deux cas privés exclus de cette dernière suite ont leurs contrôles DMAR et trajets dédiés. Le rejeu ciblé de prise sous remise est inclus dans les 55. E0502 est le refus de compilation attendu pour l'annulation pendant l'emprunt. Deux contrôles des chaînes de verrous réussis, neuf sources verrouillées, seul NovaKernel révisé. Registre bilingue et 48 sélecteurs préservés. Les rapports privés reproduisent 40 refus Dynabook et 30 MSI, veto GM107 maintenu.

**Invités.** À 384 Mio, Q35 Ring 3 et ArmVirt GICv2 EL0 exécutent chacun les lignes suivantes. Le titre vient du vrai domaine IPC. Le banc NET4 garde son reçu RAM dans le bail et passe par le même dépôt générique et les mêmes signaux. Un tiers et une ancienne origine sont refusés. Le pilote soumet le plan sur PORTAL. L'inhibition est volontaire avant le premier dépôt de registre. Les appels périmés sont refusés. Le superviseur vérifie mort, purge, absence de prêts et d'engagement, autorité, intégrité des pages et absence de programmation. Les compteurs de pages libres encadrent chaque rendu certain.

| Générations TGP / ALX | Événement | Rendus TGP / ALX | Retenus TGP / ALX |
|---|---|---:|---:|
| 2 / 3 | IPC_CLOSE par le titulaire, deuxième appel refusé, sortie 0 | 259 / 260 | 0 / 0 |
| 4 / 5 | Sortie normale sans fermeture préalable | 259 / 260 | 0 / 0 |
| 6 / 7 | Arrêt imposé par stop_process à la borne 19, sortie 125 observée par join | 259 / 260 | 0 / 0 |
| 8 / 9 | Nœud fermé par le superviseur avant la sortie 0, sans appel utilisateur IPC_REVOKE | 259 / 260 | 0 / 0 |
| 20 / 21 | Perte de garde injectée, conservation terminale et ancienne admission refusée | 0 / 0 | 259 / 260 |

Chaque lot invité inclut les 258 ou 259 pages du modèle et un cadre de contrôle. Par ISA, 2 076 cadres rendus sur huit cycles, 519 retenus dans les deux cas de perte. Totaux cumulés des dix cas seulement. Les 27 refus terminaux conservent leurs propres dossiers et les quatre voisins antérieurs. Aucun réemploi de ces ressources incertaines. Le refus de l'ancienne génération est distinct du refus natif de rouvrir le groupe en quarantaine, exercé sur hôte.

**Non-régression.** En plus des cas ci-dessus, dix cycles NET4 par ISA, 410 TX et 404 RX par cycle avec le pair logiciel, mêmes empreintes de dialogue, IPv4/IPv6, DHCP, DNS, UDP et TCP. Dans chaque série, 793 mutations NET4, 30 d'isolation, 54 de pages et 20 de notifications refusées hors ligne. Ces mutations ne sont pas des démarrages. Trois autres démarrages Q35 exercent le 82574L émulé et le témoin SATA. Deux retraits de huit cadres par scénario nominal, huit communs pour multi-reprise et huit nouveaux pour multi-neuf. Pour retard, une attente purgée, dette conservée, huit cadres retenus et reprise refusée. Aucun transfert de ces résultats aux cartes OEM.

## Limites et reste du mandat 2

1. **Origine et autorité active.** La remise vérifie des pièces. Leur authenticité, la protection continue et une délégation active applicable au démarrage restent absentes. Le chemin A8 appelle toujours `relever_avec_titre(None)` avant tout accès MAC.
2. **Ressources réelles.** Réservation privée disponible sous préconditions. Publication active des pages, du domaine et de la route OEM et relectures correspondantes encore à raccorder sous autorité.
3. **Transport par famille.** Les plans et validations de laboratoire existent. Les opérations actives sur ressources effectivement admises restent à implémenter.
4. **Acquittements.** Les lecteurs existent. Il manque la production réelle et ordonnée des observations de repos MAC/PHY, DMA et IRQ.
5. **Vie du pilote.** Propriété et fermeture du lot privé couvertes dans les périmètres ci-dessus. Il reste à lier le titre actif aux attentes, notifications, prêts et révocations du pilote OEM pendant l'exposition.
6. **Parcours complet.** Pas de prise et restitution OEM de bout en bout, ni d'échange physique. Leur qualification relève d'une décision distincte.

[Garanties par machine](../v025-garanties-admission/README.md). Dynabook requiert toujours la garde initiale, l'exclusivité du BAR, la maîtrise des agents et de la remise avec NVMe préservé, le repos MAC/PHY et SWFLAG. MSI requiert sa propre garde, les trajets bidirectionnels incluant GM107, l'exclusivité, le maintien SATA, le repos ALX et la livraison et purge MSI avec INTx masqué. Aucun constat nouveau sur MSI 3/4, le décès entre consommation TX et DD ou une ancienne opération DMA/IRQ achevée après scellement. A8 fermé, v0.25.0 ouverte. Mandat 3 non engagé.
