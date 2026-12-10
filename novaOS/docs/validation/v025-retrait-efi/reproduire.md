# Qualification et rejeu · Qualification and replay

[FR](README.md) · [EN](README.en.md) · [Recette](rejouer.zsh) · [Sources](sources.md)

## Provenance

| Dépôt / repository | Départ conservé / retained base | Mesure / measured revision |
|---|---|---|
| NovaKernel | `ccd2d20b7d363c9298a47f24ea80fe9200d0226b` | `5f328e364a001ea29331cfc5d058ac54bbba502b` |
| NovaDrivers | `16341b839b10859e6d8778e13ea8354c943c44a2` | `ef90309b6b94b69d01ef506e2a084f2c1fd08acb` |
| NovaOS | `abf9d949d481ce79071f8a9870fd0fa301623efb` | `4d965cef5b96d13dc2a78cd4ffa49e1eaf94cf72` |

Seul le lancement des cinq tailles supplémentaires utilise `959fd1660f55b8968d4a38bd6e3012bdfb36b6c3`. Delta limité à laboratoire.py et memoire.py. L’image du cas 3 provient de la mesure initiale. La livraison suivante ajoute ce dossier et ses lecteurs. Les neuf provenances sont contrôlées à l’assemblage. Seuls deux verrous changent. Only the extra memory runs use the later launcher and the original case 3 image. The report adds offline checks. The two updated lock hashes follow.

```text
f80125b4bc1e3285d990450c9b23f377000a094384bf85d63f3b65f69caba253  components/novakernel.lock.json
7703d2f2c08e4ed2fddfbc3d0d89ee25814d4efe66a00e6cfed62d2d3e50c049  components/novadrivers.lock.json
```

## Exécutions distinctes / separate runs

| Chemin / path | Résultat et portée / result and scope |
|---|---|
| [Q35 TCG x64 autonome](mesures.json) | 15 × 384 Mio. 2 fermés sur RAM, 13 retenus / 2 model closures, 13 refusals. 1 082 omissions et 90 substitutions rejetées hors VM / offline mutations rejected. |
| Même image / same image | Cas 3, 4/16/32/64/128 Gio. Réserve basse conservée / low reservation retained. SHA-256 `a90fd090838c9e4826d2ebf5f97035c63aa43709fbb21700808ca7c75b76d0e1`. |
| [Ancien relais EFI](historique.json) | 6 nouveaux démarrages, dont reprise sur clé périmée / fresh boots including stale-key retry. 2 fermés, 4 refus attendus. 257 omissions et 2 substitutions hors VM. |
| [Acteurs RAM](invites.json) | Q35 Ring 3 et ArmVirt GICv2 EL0, 384 Mio. Par ISA / per ISA 9 cycles, 18 processus, 2 restitutions, 7 rétentions, 30 mutations refusées hors VM. Les 1 771 lignes BAIL par ISA concordent avec le témoin / lease lines match witness `69fa3c357a5f4a412f1f8dc8d82f0d86245e6a2f`. |
| Darwin ARM64 natif et x86_64 Rosetta | Par ISA / per ISA 47 Ethernet, 2 cas privés séparés (DMAR, trajets), 8 passifs P25-1, 5 remise, 51 unité VT-d. 40 + 30 directions refusées comme avant / unchanged refusals. |
| Foundation | 9 tests communs, 2 suites de succession, 9 ABI, 5 fiches. Index privé, 257 fonctions, 17 domaines, 48 sélecteurs, 12 paires FR/EN / private index, selectors unchanged. |

Le premier producteur `50a34d1f` ne compilait pas (import c_void et largeur entière), corrigé à `47413654`. Le premier démarrage s’arrêtait avant Stop car la lecture des parents utilisait encore les GUID de l’ancien graphe. `f5347c02` sélectionne les identifiants de chaque site. Les treize essais intermédiaires restent séparés. Le parcours final exige les ouvertures des deux parents et contrôle les refus en supprimant chaque ligne à tour de rôle. Le test permanent `arret_series_conserve_les_prets_incoherents` couvre le refus de soldes incohérents. Les avertissements d’outils, notamment le dépouillement d’un auxiliaire hôte, sont conservés. L’extraction ELF demandée avec LLVM a réussi.

The draft needed a type/import fix. Stale protocol GUIDs then stopped the first boot before Stop. Per-site lookup fixed the graph. Final replay requires both parents and rejects missing lines. Preliminary trials are excluded. The host regression checks mismatched loan accounting. Tool warnings remain in the logs. Explicit ELF extraction succeeded.

Un processeur virtuel, une génération, deux pages basses, arène sans recyclage de 4 Mio, au plus 32 interfaces bloc et 16 ouvertures par interrogation. Ces limites de banc rendent la trace contrôlable. Une allocation impossible ou un inventaire hors borne interdit la validation. Avant extension, dimensionner sur inventaire vérifié, gérer l’épuisement et la concurrence. La variation de RAM cible uniquement le nouveau passage de pages x64. Aucun changement de traduction ou d’allocation générale Arm. Aucun essai supplémentaire des menus, UTM, Live, Secure Boot ou 82574L dédié. Aucune intégration de démarrage autorisée.

One vCPU, one generation, two low pages, a 4 MiB non-recycling arena, at most 32 block handles and 16 openings per query bound this fixture. Reject exhaustion or overflow. Size from inventory and handle contention before expansion. Only x64 has the new page handover. Arm allocation is unchanged. Menus, UTM, Live, Secure Boot and dedicated 82574L were outside this run. Boot integration remains gated.

## Relecture des pièces privées / offline private evidence

Depuis ce dossier, définir Z pour la campagne et OLD pour le témoin P25-2B. Le fichier photo.sha256 couvre l’original privé, la somme à l’écran couvre le message. From here set Z and OLD to absolute evidence directories. The photo and display checksums cover different bytes.

```sh
set -eu
set -o pipefail
shasum -a 256 -c SHA256SUMS
(cd "$Z" && shasum -a 256 -c MANIFESTE && shasum -a 256 -c photo.sha256)
python3 -B verifier.py "$Z" | cmp - mesures.json
python3 -B invites.py "$OLD" "$Z" | cmp - invites.json
python3 -B ../../../tests/efi_cooperation/relire.py "$Z/efi" "$Z/images.json" | cmp - historique.json
```

## Nouveau laboratoire / fresh authorized lab only

Depuis la racine propre du rapport, conserver les objets auxiliaires et les neuf magasins voisins. Exporter TOP (parent physique de OS-build et OS-worktrees), ID (nom neuf), LAB (Python virt-firmware), LIM (archive Limine 10.8.5 vérifiée), OEM (inventaires ACPI), RAPPORTS (relevés passifs) et OLD. Utiliser les outils locaux vérifiés, Rust et Cargo 1.99.1, cibles Darwin et nues installées, Python 3.15.2 et 3.12.16 pour LAB, LLVM, xorriso, QEMU 11.1.4 et les dépendances hors ligne. Empreintes dans la preuve privée. Prévoir 20 Gio temporaires en plus de la réserve de 30 Gio et surveiller l’espace. Ne jamais utiliser un magasin actif.

Use a clean report checkout with auxiliary history and nine sibling repositories. Export the physical project parent TOP, unused run name ID, firmware Python LAB, verified Limine archive LIM, private ACPI inventory OEM, passive reports RAPPORTS and witness OLD. Use the pinned local tools and offline caches. Monitor free space and keep 30 GiB beyond the 20 GiB working estimate.

```sh
zsh novaOS/docs/validation/v025-retrait-efi/rejouer.zsh
```

La recette rassemble les commandes exercées par étapes. Syntaxe vérifiée, aucun second lancement monolithique. Chaque campagne distincte utilise sa copie de magasin inactif sous verrou partagé, vérifie PK, KEK, db, dbx et les seules variations admises à chaque démarrage, retire la copie et contrôle l’original. Si un contrôle échoue, interrompre, contrôler le verrou et conserver le contre-exemple. Comparer les invariants lors d’un nouveau calcul, les chemins, adresses et reçus peuvent varier. Archiver et relire les pièces minimales de `$TOP/OS-build/NovaOS/$ID/evidence` et les sorties de commande avant retrait ciblé des intermédiaires sans dépendance.

Commands ran in stages. The consolidated script was syntax checked. Each separate campaign uses one locked copy of the inactive store, checks protected databases and allowed changes around each boot, retires the copy and verifies the original. Stop on discrepancies, check the lock and retain the evidence. Compare invariants across rebuilds as paths, addresses and receipts may differ. Preserve and verify minimal evidence and command output before removing unused intermediates.
