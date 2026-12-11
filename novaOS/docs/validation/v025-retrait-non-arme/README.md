# v0.25.0 — Cycle supervisé immédiat sans armement

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Résultats et empreintes](resultats.json)

**Fonction 2 du mandat 2, portée partielle.** Le noyau peut rendre une réservation publiée dans le même appel, si la garde a couvert tout le cycle, si l'absence de toute activité passée est établie et si toutes les confirmations aboutissent. Le banc hôte exécute ce chemin avec un fournisseur de laboratoire. Aucune autorité de production n'existe. Un lot déjà rendu au dépôt par la [publication séparée](../v025-publication-oem/README.md), partiellement publié ou conservé ne peut jamais reprendre cette voie.

## Ordre et responsabilité

Sous `novaOS/kernel/src` de NovaKernel, `sched/process/ipc/mod.rs::depot_prive::publier_oem` reçoit le mode privé `Cycle::Immediat`. Le dépôt noyau exige un enfant vivant et le titre de son canal. Il garde sa place occupée et le reçu hors de portée du pilote. Les emprunts exclusifs de l'autorité et du lot couvrent la publication et le retrait. Dans `hardware/physical_dma/natif.rs`, seul le succès des contrôles de publication jusqu'à la route permet à `Recu::publier` d'appeler `retirer_immediat`, sous la même acquisition de UNITES. Aucun nouveau droit PORTAL.

Le fournisseur scellé doit vérifier à douze bornes choisies par le noyau le droit de retrait, l'origine authentifiée et la continuité de la garde, la maîtrise du périphérique et des agents, l'absence historique d'armement, de trafic et de prêt. La clé, le lot, le canal, la cible, la destination, les mappings et la plage BAR sont ceux de la publication. Le noyau rapproche le démarrage, le titre, l'incarnation, les pages, les tables et les droits. Le suivi IRQ doit rester vierge. Il n'est jamais ouvert artificiellement. Les compteurs nuls ne suffisent pas. Aucun appel fournisseur ne peut attendre un IPC, reprendre UNITES ou inverser l'ordre des verrous.

| Étape | Observation requise avant la suite | Queue en octets et WAIT sur le banc |
|---|---|---|
| Publication | Contexte puis route relus, contrôles d'autorité, aucun moteur démarré | 48 / 1 puis 80 / 2 |
| Entrée et révocation | Valider l'histoire, révoquer les délégations CPU, masquer, drainer les accès et écritures postées, purger les livraisons | 80 / 2 |
| Retrait IRQ | `FileRetrait` retire l'IRTE. `acquits::retirer_irq` valide IEC, la séquence et la relecture. Nouvelle purge après IEC | 112 / 3 |
| Drainage DMA | `acquits::retirer_dma` invalide le contexte et l'IOTLB avec contexte encore présent. `FileBornee` revalide l'autorité et le titulaire avant de l'enlever | 160 / 4 |
| Retrait DMA | Contexte nul, invalidation ciblée et deuxième relecture | 208 / 5 |
| Scellement et solde | Corroborer, exclure les producteurs, confirmer la synchronisation, vérifier le reçu final, solder les prêts, recouper le constat, les tables et le titre | Pas de nouveau WAIT |

Ces positions décrivent une file initialement vide avec un seul RID. Elles ne fixent aucun quota de production. Les cinq commandes avec WAIT sont émises par le code natif. L'unité en RAM vérifie leurs mots, leur ordre, l'adresse de statut et les états de contexte et de route avant de fournir les réponses. Les agents, la régie, les observations d'activité, le suivi des prêts, l'ordonnanceur et les interruptions sont représentés. Aucun accès MAC/PHY, BME ou BAR du PC.

Le marqueur OEM, le jeton, l'index, le vecteur et tous les cadres restent réservés jusqu'à la dernière décision. Toute fermeture ou révocation constatée pendant l'exposition impose la conservation. La dernière vérification du titulaire bascule le dépôt en `Controle` sous la garde courte de l'ordonnanceur. Cette borne ordonne la fermeture avec le rendu. Il ne reste ensuite aucune opération déléguée faillible. Le noyau restitue les cadres et les tables sous UNITES, libère les occupations du lot puis retire le reçu du dépôt. Le domaine de base et son DID restent gérés par l'unité. Toute incertitude avant ce point après exposition interdit l'annulation privée, même si les tables ne désignent déjà plus le lot.

## Mesures

Par famille et par ISA hôte, **59 cas de cycle et un cas de changement d'époque**. Les mêmes comptes sont observés sur Darwin ARM64 et x86_64 sous Rosetta. Le module natif provient du fournisseur. Le banc adapte dix conditions de compilation du dépôt pour l'hôte et ajoute une sonde privée à l'essai. Les injections sont ordonnées, sans course concurrente réelle.

| Cas | Nombre | Décision |
|---|---:|---|
| Cycle immédiat nominal | 1 | Un seul rendu, 263 cadres TGP ou 264 ALX, dont cinq tables |
| WAIT de publication absent | 2 | Conservation dès le contexte ou la route |
| Origine, garde, agents ou droit insuffisants, histoire inconnue ou activité passée soldée | 8 | Conservation avant retrait IRQ |
| Dette TX, dette RX, incident IRQ, constats contradictoires | 4 | Conservation à la borne concernée |
| Veto puis fermeture à chacune des douze bornes | 24 | Conservation au stade atteint |
| Une réponse du fournisseur absente à chacun des onze appels contrôlés | 11 | Conservation |
| WAIT absent, relecture altérée ou fermeture à chacune des trois commandes de retrait | 9 | Conservation au stade atteint |
| Ancien reçu annulé présenté à l'époque suivante | 1 distinct | Ancien reçu refusé, cycle du titulaire courant réussi |

Les 58 échecs par famille dans la série principale ne rendent aucun cadre. Les 258 pages TGP ou 259 ALX et leurs cinq tables demeurent réservées. Les contrôles portent aussi sur la seconde demande, l'annulation antérieure, la réouverture et le retrait fermé. Le témoin voisin conserve son contexte SID 24, DID 3, sa route d'index 5 et ses données. Le chemin de publication seule conserve ses refus et son état terminal après fermeture. Les mutations du lecteur restent des essais hors ligne.

## Limites d'admission

L'autorité de test n'est disponible que dans le banc. Le noyau n'a ni fournisseur de garde authentifiée dès la première exposition, ni liaison démontrée entre identités de 16 et 32 octets. L'entrée A8 refuse toujours avant le premier accès MAC. Restent l'utilisation sur unité admise, le transport MAC/PHY, les observations physiques d'arrêt et les acquittements réels, la gestion des notifications et prêts actifs, le retrait après activité et l'échange de bout en bout.

Les [garanties de plateforme](../v025-garanties-admission/README.md) restent ouvertes. Sur Dynabook, titre et exclusivité BAR, agents persistants, remise avec NVMe préservé, repos MAC/PHY et SWFLAG. Sur MSI, séparation bidirectionnelle avec GM107, maintien SATA, repos ALX, livraison et purge MSI avec INTx masqué. Garde initiale exigée pour les deux. Cause MSI 3/4 inconnue. Mort entre consommation TX et DD et ancienne opération DMA/IRQ terminée après scellement non exercées. A8 fermé, v0.25.0 ouverte, mandat 3 non engagé.
