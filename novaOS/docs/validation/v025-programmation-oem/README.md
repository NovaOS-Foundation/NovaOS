# v0.25.0 — Programmation des anneaux du lot publié

11 décembre 2026 · [English](README.en.md) · [Recette](reproduire.md) · [Résultats et empreintes](resultats.json)

**Fonction 3 du mandat 2, partielle.** Sur les deux architectures hôtes, le vrai port NovaDrivers soumet son plan à la transition de production du dépôt. Le nouveau raccord initialise en RAM les dix mots du lot que le noyau vient de publier. Il conserve toutes ses ressources, y compris au succès. Le [cycle immédiat](../v025-retrait-non-arme/README.md) reste une autre branche. Aucune reprise d'une publication antérieure.

## Chaîne de décision

1. Dans NovaDrivers, `port.rs::soumettre_anneaux` propose le plan produit par `registres.rs::bases`. Le banc compare les dix triplets dans l'ordre à un attendu indépendant et les pages à la carte du pilote. Le retour synchrone est celui d'une façade hôte. L'état local Actif du port ne donne aucun droit au demandeur.
2. Dans NovaKernel, `sched/process/ipc/mod.rs::depot_prive::publier_oem` vérifie le processus et le titre du canal. Le superviseur choisit `Cycle::anneaux` avant la publication. Le constructeur spécialisé impose `ProgrammationAnneaux<K>: Publication<K>` scellé. Seul le banc implémente cette autorité. Les emprunts exclusifs du lot et de la régie couvrent le cycle. Le reçu reste au noyau.
3. Dans `hardware/physical_dma/natif.rs`, `Recu::publier` publie puis confirme contexte et route. `programmer_lot` vérifie la cible d'origine, le démarrage, le titulaire, l'incarnation, l'époque, les alias, le DID, la route et les traductions. La vue publiée emprunte les mappings du reçu. Le registre et les tables sous UNITES restent la référence. `bases_publiees` contrôle les rôles et les deux étendues de 128 pages de tampons de 2 Kio, 256 par sens. Les adresses sont celles des feuilles validées. Aucun autre lot ne fournit de base.
4. Le noyau compare intégralement le plan à `suivi_irq::files::anneaux::prescription` avant la prise. La régie doit établir indépendamment le droit de prendre le port, la garde continue, la provenance du plan, le drainage antérieur, les pages initialisées, la maîtrise des agents et le droit d'initialiser les anneaux. Les vérifications du port imposent aussi BME fermé, moteurs au repos et INTx masqué. La prise TGP reste responsable de SWFLAG. Les pages actives UC/NX sont contrôlées séparément. La liste passive reste identique.
5. Le même `anneaux::programmer` effectue les dépôts et les relectures. Le canal reçoit des bases figées. Le noyau vérifie les bornes du titre avant et après les contrôles du fournisseur, sans attente IPC ni allocation dans la transition sous UNITES. La garde entre ces observations reste une obligation distincte. Un contrôle final ne prouve pas sa continuité.
6. La branche exclut le retrait immédiat avant la prise. Au succès, le dépôt passe à Publie avec le domaine toujours retenu en quarantaine. Après exposition, tout doute conserve aussi le reçu et interdit le rendu privé. Aucun accès de trafic, armement ou retrait après activité. Le zéro initial des queues TGP ne donne aucun droit ultérieur de progression.

## Observations par architecture hôte

| Profil | Dépôts et relectures au nominal | Cas | Maintien des ressources dans chaque cas |
|---|---|---:|---|
| TGP I219 | 10 mots de 32 bits, 20 lectures, pages BAR +0x2000 et +0x3000, SWFLAG contrôlé | 94 | 258 pages + 5 tables |
| ALX E2400 | 9 mots, 18 lectures, puis impulsion 0x1534 et observation de 9 mots chargés sur la page +0x1000 | 96 | 259 pages + 5 tables |

Chaque ISA exécute deux succès et 188 refus avec zéro rendu. Deux WAIT de publication aboutissent dans ces cas. Aucun WAIT de retrait n'est déduit. Les tests vérifient le témoin SID 24, DID 3, route 5 et ses données, les demandes répétées, l'annulation privée et le refus du cycle immédiat. Les 118 cycles immédiats et deux changements d'époque sont rejoués séparément par ISA.

- Cible ou époque étrangère, dernière base d'anneau erronée, dernier mot modifié, largeur, dernière page ou permission attendue discordante, titre de prise, vue active, agents, état initial, BME ou moteur en défaut donnent zéro dépôt d'anneau.
- Après le premier dépôt, une inversion du droit de la dernière feuille RX représentée bloque même la première relecture. Une fermeture pendant le contrôle de page et la perte de SWFLAG ou du masque INTx bloquent le deuxième dépôt. Une relecture erronée bloque après cinq mots. Un premier mot modifié ultérieurement est détecté au second passage.
- Faute de source d'image ALX, aucun dépôt. Si elle disparaît juste avant l'impulsion, neuf dépôts. Si la capture est absente ou divergente après l'impulsion, dix dépôts et conservation. La capture RAM est distincte de l'écho de commande.
- Veto et fermeture du titulaire sont injectés selon un ordre déterminé à chaque borne d'accès, ainsi qu'au plan, à la prise, à la détention et aux deux contrôles terminaux. Aucun essai concurrent réel. Le lecteur compare les comptes exacts par scénario et rejette cinq altérations hors ligne par ISA.

## Limites et suite à décider

Le banc adapte les dix conditions de compilation du dépôt pour l'hôte et ajoute une sonde privée. L'unité, le transport des registres, les titres et les observations sont représentés. La RAM alignée du port permet d'exécuter les contrôles de prise réels. Aucun processus invité, service PORTAL réel, matériel ou IRQ physique dans cette mesure.

1. L'origine continue et le lien authentifié des identités de 16 et 32 octets restent à fournir pour le démarrage réel.
2. La réservation, la publication et le retrait immédiat ont une preuve hôte. Le retrait du lot programmé reste à développer.
3. Le plan traverse le dépôt et le programmateur. Manquent le fournisseur légitime, le transport MAC/PHY physique et l'activation sous garde.
4. La charge ALX, le repos, le drainage DMA et la synchronisation IRQ exigent des observations applicables au matériel.
5. Le processus et son dépôt ont leurs preuves antérieures distinctes. Les prêts, notifications, révocations et la remise du plan du pilote isolé au lot OEM réel restent à raccorder.
6. La prise/restitution sans émission puis l'échange physique exigent les [garanties de plateforme](../v025-garanties-admission/README.md) et une autorisation distincte.

Dynabook conserve ses exigences d'exclusivité BAR, d'agents, de remise avec NVMe et de SWFLAG. MSI conserve celles des trajets bidirectionnels, du veto GM107, de SATA et de la purge MSI avec INTx masqué. Cause MSI 3/4 inconnue. Mort entre consommation TX et DD et ancienne opération DMA/IRQ terminée après scellement non exercées. A8 fermé, v0.25.0 ouverte, mandat 3 non engagé.
