# Ethernet v0.25.0 · P25-2 · Identifier les gestionnaires EFI

[English](README.en.md) · [Procédure et récupération](operateur.md) · [Interprétation](lecture.md) · [Lectures et effets indirects](references.md) · [Reproduction](reproduire.md)

**Image de laboratoire prête pour revue. Aucun démarrage physique autorisé.** PE x64 non signé. Secure Boot a été réactivé après P25-1 selon la MOA. Suspendre si aucune voie déjà autorisée ne permet ce fichier exact. Aucune modification de la politique. A8 fermé, v0.25.0 ouverte.

## Livraison unique

Fichier privé P25-2.img.gz, 3 975 227 octets. [Empreintes et tailles](identite.json). Deux constructions séparées ont donné le même PE et le même disque brut. La décompression intégrale a retrouvé longueur et empreinte. Une ESP FAT32 contient uniquement le programme de démarrage et les notices. Le générateur GPT historique conserve son espace de noms interne P25-1 et dérive les identifiants du PE. Identifier le contenu par sa somme.

| Objet | SHA-256 |
|---|---|
| Archive | `d67bdb4d76c1f4f502d14572ec514c1e4002cd2a497cb96513367a3df7e3f97e` |
| Brut, 4 005 560 320 octets | `13b46b8c80f082c20efd349e6cdf43069ec389b7f1ad5cb0b8300e375502bf2f` |
| EFI/BOOT/BOOTX64.EFI | `1ffcd95b1a4261b56319c5d8edff1c8f4ac66fe390be0fd7d71f6b6e0d454d3a` |

NovaOS mesuré `f21839d5db7aeabb408db93c433eec0e4dd889a7` depuis `3e1c9eda93d0bdc2b00c16ce3bab88096d7e3729`. Application autonome et banc sous [passif-gestion](../../../boot/passif-gestion/). Seul verrou modifié, NovaDrivers `57cb9e550a2b9efadfbc969928fd54fc7d04700a`, enfant de `37907fdeb4781d5cc3971580b7fd35d9f7acc920`. Seule source fournisseur modifiée, selection.rs. Le rapprochement passif commun des deux lectures contrôle classe, révision, type et sous-système. Aucun changement de MAC, PHY, anneau, bail ou droit. NovaKernel inchangé à `ccd2d20b7d363c9298a47f24ea80fe9200d0226b`. Les documents et lecteurs de revue suivants ne sont pas embarqués.

## Ce que décideraient les photos

| PC et empreinte PCI attendue, segment 0 | Question nouvelle | Limites maintenues |
|---|---|---|
| D · Tecra A50-J, 00:1f.6 Intel 8086:15FC rév. 20, SS 3100/0001 | Séparer gestionnaire I219-V13, enfant, bus et source de l’image. Examiner les autres ouvertures et le stockage avant de proposer une cible précise. | LGMR inactif aux mesures P25-1 seulement. Exclusivité BAR, décodeurs, continuité DMA initiale, agents persistants et drainage restent ouverts. |
| M · GE62 6QC, 03:00.0 Killer 1969:E0A1 rév. 10, SS 1462/115A | Vérifier si le gestionnaire E2400 partage des bindings, des enfants ou des ressources avec le bus et les disques. Écarter toute déconnexion de racine. | Localisation MSI-X P25-1 sans preuve d’isolation. Refus ACS/P2P et veto GM107 maintenus, y compris si le graphe EFI est simple. |

Les sommes d’ouvertures P25-1 (43 et 15) et les relations unitaires antérieures sont des observations datées. Les identités des gestionnaires physiques restent inconnues. Le profil de carte distingue les deux configurations prévues sans authentifier le PC. Aucune déconnexion. Il faudra encore établir la provenance fiable du gestionnaire, ses effets de retrait, la garde continue des premières pages aux invalidations terminales, la fin des anciens droits DMA/IRQ et la préservation des voisins avant toute proposition d’échange. Une photo ne couvre aucun intervalle passé.

## Qualification nouvelle

Q35 TCG x64, OVMF inactif, 384 Mio, VGA, disque virtio en lecture seule, sans carte réseau. [Mesures de laboratoire](mesures.json). Services EFI réels. D, M, X et Y chargent en mémoire le même PE vérifié dans un lanceur distinct réservé à TCG. Les fonctions PCI, les ouvertures ajoutées et les bindings Ethernet sont fictifs. Aucun traitement de paquet ni retrait. L’agent de laboratoire déclare aussi un lien enfant sur la vraie racine virtuelle. Sa différence avec le gestionnaire du bus et la source BOOT nulle du chargement mémoire sont signalées.

| Démarrage | Résultat observé | Pages |
|---|---|---:|
| Image livrée seule, sans cible | STOP PROFIL PCI ABSENT | 1 |
| D simulé | Un enfant, binding distinct de son image, gestionnaire réel du bus reconnu par métadonnées, réserves visibles | 3 |
| M simulé | Deux enfants, deux bindings de même image, lien auxiliaire vers un handle BlockIO virtuel, réserves visibles | 4 |
| X simulé | STOP POSITION DOUBLE | 1 |
| Y simulé | STOP SOUS-SYSTEME HORS CIBLE | 1 |

Cinq extinctions guest-shutdown observées par QMP. Dix captures relues visuellement, sans ligne coupée. Concordance des cellules de 42 glyphes distincts avec les transcriptions, de 17,96 à 18,03 s par page observée côté hôte. Deux transcriptions complètes vérifiées et cinq altérations refusées pour chacune. Lisibilité photographique physique, refus Secure Boot réel, panne de console, blocage firmware, saturation de l’arène et échec réel de l’arrêt non exercés. Les deux séries préparatoires de quatre démarrages chacune restent à leurs révisions antérieures.

* Darwin ARM64 natif et x86_64 sous Rosetta, par architecture, neuf tests P25-2 réussis dont variantes, relations, bornes, ambiguïtés et troncature. Banc Ethernet hôte, 44 succès et deux entrées privées réservées, plus huit contrôles historiques P25-1. Les entrées privées sont traitées séparément dans leur portée au témoin intermédiaire.
* Assemblage hors ligne à neuf fournisseurs, reçu vérifié. Registre sur index privé, neuf contrôles ABI et cinq contrôles des fiches réussis. 257 fonctions, 17 domaines, 48 sélecteurs, 12 paires FR/EN. Aucune extension publique.
* Les exécutables d’isolation reconstruits différaient de la campagne précédente. Nouveau passage distinct [Q35 Ring 3 et ArmVirt/GICv2 EL0](isolation.json) à 384 Mio. Pour chaque ISA, neuf cycles, 18 processus, deux restitutions, sept rétentions et 30 altérations de traces refusées hors VM. Les 1 771 lignes BAIL par ISA concordent avec la précédente qualification. Les ressources Ethernet y sont modélisées.
* Copies temporaires des magasins inactifs sous verrou partagé, une par campagne et profil. Contrôles avant/après, bases protégées conservées, retrait et libération vérifiés. Aucune exécution UTM. Pas de diagnostic AArch64 sur ces deux cibles x64. Points 4, 16, 32, 64 et 128 Gio non exécutés. Le diagnostic utilise une arène bornée, sans changement de traduction ni d’allocateur système. Aucun nouveau résultat pour les grandes mémoires, le menu système inchangé ou le transport 82574L.
* Ni intervention physique, ni accès aux supports de la MOA, ni publication. Gel 33bfa7c6 maintenu. Revue obligatoire avant toute suite.
