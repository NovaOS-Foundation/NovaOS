# Ethernet v0.25.0 · Plan I219 confronté au domaine NVMe de l’invité

13 décembre 2026 · [English](README.en.md) · [Recette, révisions et preuves](reproduire.md)

**Le domaine NVMe du pilote invité a été contrôlé avec une proposition de pages I219 aux trois bornes de chacun des quatre baux.** Dans les douze cas le plan disjoint a été accepté géométriquement, les deux conflits ont été refusés et la référence Ethernet est restée indisponible. Le seul détenteur de périphérique de ce rapprochement est celui du NVMe émulé.

- Dynabook I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.
- MSI E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.

## Résultats du même produit

Candidat NovaOS `23a7ed91`, NovaKernel `947f7d3f`. Quatre démarrages Q35 x86_64 séquentiels, deux vCPU, 256 Mio, sans NIC. Support RAW fictif en lecture seule. La dernière ligne contrôle l’absence du NVMe. Les colonnes de pages comptent les deux phases de projection CPU du stockage.

| Scénario | PID pilote/bloc/client, époque | Admin | READ / fins QEMU / livrées | Plans testés | Pages posées / retirées / conservées | Sort du bail |
|---|---|---:|---:|---:|---:|---|
| Lecture | 3/4/5 à 1 puis 6/7/8 à 2 | 16 | 6 / 6 / 6 | 6 | 4 / 4 / 0 | Deux retraits confirmés |
| Retrait | 3/4/5 à 1 | 6 | 1 / 1 / 0 | 3 | 4 / 2 / 2 | Quarantaine, exclusion maintenue |
| Sortie client | 3/4/5 à 1 | 8 | 0 / 0 / 0 | 3 | 4 / 4 / 0 | Retrait confirmé |
| Sans contrôleur | Aucun | 0 | 0 / 0 / 0 | 0 | 0 / 0 / 0 | Aucune vue |

Le contrôleur lit 10 752 octets. Le client vérifie 10 240 octets sur les six livraisons des deux baux de lecture, aux LBA 0, 2047 et 1024, par blocs de 512, 512 et 4 096 octets. La fin de 512 octets observée en quarantaine ne crédite aucune livraison. Les 30 commandes administratives et sept READ sont identiques à [eea73837](../v025-alias-nvme/README.md). Zéro WRITE, FLUSH ou commande ajoutée.

La fonction NVMe 00:06.0, SID 48, réserve les 16 Kio de BAR0 à `0xc000000000` dans le registre du banc. Le préfixe CPU fait 8 Kio. Les 24 contrôles de feuilles NVMe portent sur les deux mêmes pages à chaque borne. Le contrôle historique du registre refuse aussi les douze demandes concurrentes pendant le bail et les quatre demandes aux bornes de fin. Les conclusions portent sur les vérifications exécutées à ces instants.

## Ce qui est comparé

Le profil privé `nvme-vues-lab` dépend de `nvme-registre-lab`. Le pilote fournit toujours les décalages par `lecture_bornee.rs::Mac::pages`. Dans le noyau, `physical_dma::plan_tgp` sélectionne TGP et vérifie l’étendue minimale. Le candidat décrit une fonction fictive à la base alignée `0x81000000`, sur 128 Kio, avec les seuls décalages `0` et `0x5000`. La fenêtre parente proposée n’atteste aucun pont. Le [lecteur](../../../tests/vtd_natif/vues_nvme_q35.py) vérifie que les fonctions proposées sont absentes de l’inventaire QMP et que le plan est disjoint des plages mémoire PCI observées, y compris le BAR5 AHCI. La base du témoin hôte `0x80000000` recouvrait ce BAR sur la série de référence. Une contre-épreuve conserve ce cas.

1. Dans `sched/process/nvme.rs::exercise`, la première vérification de vues termine `EpreuveRegistre::verifier` après le contrôle historique de préparation et avant `Controller::prepare`. Les autres bornes actives sont `actif` et `avant_fin`.
2. `Domain::verifier_vues` emprunte simultanément `registre_nvme` et `emprunter_voisin`. Il contrôle le pilote du bail, l’époque, la fonction, le BAR0 et les longueurs. `Registre::separer_vues` vérifie la provenance dans la même instance, compare les réservations PCI entières puis les pages proposées. Le plan ne modifie aucune entrée.
3. La seconde adresse virtuelle TGP est d’abord adjacente au préfixe NVMe, puis proposée sur la seconde page NVMe. Le refus attendu est `ConflitVirtuel`. Un tiers fictif de 4 Kio ne recouvre que la dernière page du BAR NVMe à `base + 0x3000`. Il est refusé pour `ConflitPci` avant la comparaison virtuelle. L’alignement du BAR TGP de 128 Kio interdit de lui attribuer cette prétention. Le tiers ne dépose aucune réservation.
4. `memory::vue_io_exacte` ne reçoit que les deux adresses du domaine issues de la pose NVMe contrôlée. La vérification x86 relit les feuilles et le type de cache. Aucune adresse de tiers n’est interrogée. Les 8 Kio de suffixe NVMe restent sans projection. Aucune feuille Ethernet n’est posée, lue ou validée.
5. Les contrôles de fin distinguent l’indisponibilité des vues du pilote, la conservation de l’exclusion en quarantaine et les derniers retraits CPU du domaine. Sur le deuxième bail de lecture, l’ancien couple et les deux croisements PID/époque ne fournissent aucune vue. Les identifiants sont locaux à chaque démarrage.

La correspondance entre la réservation et l’emprunt provient du même domaine. QMP apporte un contrôle extérieur de la topologie. La lecture des feuilles renseigne la traduction CPU effective. Aucune de ces sources ne fournit les titres par page, la corroboration indépendante de l’affectation, l’origine ou une route. `Dossier::exiger` reste inchangé. Le premier refus est `TitresAbsents` aux trois bornes de chacun des quatre baux. La scrutation NVMe n’établit aucune route d’interruption.

## Deux titulaires

Le [témoin hybride](../v025-voisin-autonome/README.md) détenait un lot réseau OEM RAM avec un véritable processus et un bail de stockage issu de la remise EFI/NVS du lot PCIe 2. Sa branche NVMe utilisait le DID 3, le vecteur 227 et trois lectures noyau de 512 octets sur les LBA 13, 13 et 14. La dernière mesure QMP conditionnait le rendu réseau. La réservation du stockage persistait. Ici, le pilote NVMe, le bloc et le client opèrent sur la voie en scrutation. Il n’existe aucun second titulaire réseau. Les deux séries ne peuvent pas être réunies pour prouver leur simultanéité.

Le prochain raccord utile, soumis à décision MOE, consiste à extraire la revalidation du [titulaire à froid](../v025-froid-invite/README.md) dans `sched/process/ipc/mod.rs` (`titre_froid`, `controler_froid`) et à la lier, sous emprunt, au domaine NVMe vivant. Un véritable second `Child` et son titre SEND doivent rester distincts du pilote de stockage. Contrôler le domaine réseau vide, libérer UNITES avant la décision sous Core et réexaminer les deux titulaires au retour. Aucune composition directe des profils aujourd’hui exclus. Le test décisif doit rendre le constat inutilisable à la perte de SEND, au changement de génération NVMe ou à la quarantaine et préserver les lectures. Aucun droit de publication n’en découle.

Q35 ne possède ici ni I219, ni E2400, ni la topologie partagée du Dynabook. Il faudrait encore une garde de plateforme authentifiée depuis avant la première exposition, la délégation exclusive de l’enfant et des pages, la maîtrise des agents persistants ainsi que la continuité NVMe et la route sur l’unité partagée. Sur MSI restent notamment les alias, l’isolement DMI/PEG, INTx, GM107 et la continuité du voisin AHCI. Les résultats passifs de `e61efb0e` restent distincts des prises physiques.
