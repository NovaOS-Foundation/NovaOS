# Qualification et rejeu / Qualification and replay

[Français](README.md) · [English](README.en.md) · [Sources](sources.md) · [Outils mesurés](outils.sha256)

## Révisions / Revisions

| Dépôt | Départ conservé / retained base | Mesure / tested revision |
|---|---|---|
| NovaKernel | `5f328e364a001ea29331cfc5d058ac54bbba502b` | `4e28428996139e07cd8da9f5fc9a58bcde0bdacb` |
| NovaDrivers | `ef90309b6b94b69d01ef506e2a084f2c1fd08acb` | `a2e6093b33826036e8c3f98362233be273d988d0` |
| NovaOS | `cf003c0d8d9d12326a31bb3a1144828764404a3b` | `c757b9e95d428e989c7e7bedc89a1b60d43bad81` |

La livraison suivante ajoute uniquement ce dossier, ses lecteurs hors ligne et le rejeu. Les démarrages sont attribués à la mesure. Only the two successor locks changed. All other provider pins and the public ABI stand.

```text
b4f64d1854994e77b8b33a98d29b65a96d455d9158c97ca921af093047da8de8  components/novakernel.lock.json
f369d394092667719858db73f9e85dd0e954fbd4ee0788915985bd09b0c92273  components/novadrivers.lock.json
```

## Exécutions distinctes / Separate runs

| Parcours / path | Portée / scope |
|---|---|
| [Q35 VT-d](mesures.json) | 7 × 384 Mio. 2 fermetures avec rétention et 5 quarantaines. Même PE du cas 3 à 4, 16, 32, 64 et 128 Gio. 10 observations par démarrage. 4 222 refus hors VM sur copies en mémoire, incluant omissions, désactivation transitoire, tables, droits, routes, témoins, registres et contenu. 12 actual boots, 120 snapshots. Offline mutations are separate. |
| Q35 retrait EFI RAM | 15 nouveaux démarrages à 384 Mio, 2 fermés avec rétention et 13 quarantaines, rapprochés par le lecteur historique. Separate RAM fixture without this VT-d profile. |
| [Q35 Ring 3, ArmVirt GICv2 EL0](isolation.json) | 384 Mio, une exécution par ISA, 9 cycles, 18 processus, 2 restitutions et 7 rétentions par ISA. 30 rejets de traces altérées par ISA. Each new 1,771-line BAIL stream matches its counterpart at NovaOS 4d965cef5b96d13dc2a78cd4ffa49e1eaf94cf72. These private IPC fixtures model device state. |
| Darwin ARM64 natif et x86_64 Rosetta | Par ISA, 47 tests Ethernet ordinaires, 2 cas privés lancés séparément avec DMAR et rapports passifs, 8 contrôles passifs, 5 de remise, 51 de l’unité. Private inputs reproduce all 70 denied directions. |
| Foundation | 9 contrôles communs, 2 suites de succession, 9 contrôles ABI et 5 des fiches. 257 entrées, 17 domaines, 48 sélecteurs, 12 paires FR/EN. No extension of rights. |

La matrice porte sur l’allocation et la traduction x64 modifiées. Les cinq tailles supplémentaires exercent la même page basse et la demande anticipée. Aucune charge exhaustive de la RAM haute. Le profil VT-d est propre à x64. La non-régression des acteurs couvre les deux ISA au point bas. Aucune nouvelle exécution UTM, des menus généraux, de la reprise à clé EFI périmée ou des PC. Les six cas de sortie EFI antérieurs gardent leur portée historique. Les menus et critères physiques restent à revalider avant toute intégration concernée.

The memory sweep varies guest size with the same low pages and early request. It does not stress high memory. VT-d is x64 only. Both actor ISAs ran at the low point. No new UTM, full menu, stale EFI key or physical campaign. Earlier EFI exit cases remain historical. Relevant boot and physical validation still precede integration.

## Contre-exemples conservés / Retained counterexamples

- a1a62683 a mal construit le GUID CPU (E0061), corrigé dans 958a7249. Le démarrage suivant refuse BME déjà posé. fe5764e5 impose la fermeture et la vérification du repos sur les seuls EDU neufs, puis refuse ECAP.C absent. 1837c01e publie les lignes explicitement. Final builds and all twelve runs exercise these paths. No inference to arbitrary prior owners.
- 8df7e2c5 attendait à tort un statut inchangé après injection du bit en attente. 8cd835ab exige que le bit injecté reste présent. The driver must refuse without clearing the witness.
- La trace exploratoire à entrées mixtes (reçu 958a7249, producteur en développement), exclue du bilan, avec le format sans SHV signalait un vecteur incohérent et une classification IOAPIC. 9dd81824 a ensuite rencontré un octet inattendu sur le port partagé avant le premier relevé. Origine de cet octet inconnue. c757b9e9 sépare le port 0x5e0 et impose SHV avec sous-index nul. The final reader requires MSI classification, correct vectors, ten ordered samples and no unexpected engine events.
- Une première contre-épreuve confondait lectures GSTS adjacentes. Le PE attend, vérifie et journalise avant la lecture QMP. Le lecteur exige ces trois lectures minimales avant la série complète et refuse sa troncature. This offline reader fix changes no guest result.
- Une tentative d’assemblage pendant un changement de verrou et une invocation d’isolation sous un nom de dossier non admis ont été écartées. Fresh verified assembly and the required system layout were used. No failed attempt counts as a pass.

## Bornes / Bounds

Un vCPU, deux EDU, une génération fixe, pages de 4 Kio, onze pages de contrôle et trois de données à adresses imposées, file de 256 entrées et table de 256 routes. Le profil fermé exige ses capacités exactes. L’arène EFI sans recyclage de 4 Mio, les 32 interfaces bloc et les 16 ouvertures par interrogation sont des limites du banc. Allocation impossible, épuisement ou divergence interrompent le parcours sans restitution. Avant généralisation, dimensionner sur inventaire, résoudre la contention et renouveler les générations.

One vCPU, two EDU functions, one fixed generation, fixed 4 KiB pages, eleven control and three data pages, 256 queue slots and 256 interrupt entries delimit this fixture. The 4 MiB non-recycling EFI arena, 32 block handles and 16 openings per query are implementation bounds. Exhaustion or mismatch stops acceptance and release. Discover resources, handle contention and renew generations before generalisation.

## Relecture des pièces privées / Offline evidence

Depuis ce dossier, Z désigne la preuve courante et OLD la preuve du retrait précédent. Use absolute evidence directories. Checksums are unsigned.

```sh
set -eu
set -o pipefail
shasum -a 256 -c SHA256SUMS
(cd "$Z" && shasum -a 256 -c MANIFESTE)
python3 -B valider_garde.py "$Z" | cmp - mesures.json
python3 -B invites.py "$OLD" "$Z" | cmp - isolation.json
```

## Nouveau laboratoire autorisé / Fresh authorised lab

Depuis la racine NovaOS, fournir TOP (parent physique de OS-build et OS-worktrees), ID neuf, LAB (Python virt-firmware), LIM (archive vérifiée Limine 10.8.5), OEM (inventaires ACPI privés), RAPPORTS (relevés passifs) et OLD. Exporter ces variables. Vérifier les outils et les magasins locaux, le verrou partagé et la réserve de 30 Gio avant, pendant et après. Le lanceur exige au départ 50 Gio disponibles. Rust/Cargo 1.99.1 hors ligne, LLVM 23.1.7, Python 3.15.2 et 3.12.16 pour les magasins, QEMU 11.1.4. Les empreintes de python et python3 correspondent aux commandes sélectionnées.

```sh
zsh novaOS/docs/validation/v025-garde-efi/rejouer.zsh
```

La [recette](rejouer.zsh) rassemble les commandes exercées par étapes. Syntaxe vérifiée, sans seconde campagne monolithique. Chaque campagne utilise sa copie de magasin inactif sous verrou partagé, contrôle PK/KEK/db/dbx et les seules variations autorisées autour de chaque démarrage, retire la copie et contrôle l’original. En cas d’écart, arrêter, préserver les journaux et vérifier le retrait sous verrou. Comparer les verdicts et les entrées de chaque nouvelle construction. Les adresses de handles, chemins, binaires et empreintes de traces peuvent varier. Archiver les preuves minimales hors du temporaire et vérifier leur relecture et les dépendances avant nettoyage.

Export the physical project parent TOP, fresh ID, firmware Python LAB, verified Limine archive LIM, private ACPI inventory OEM, passive reports RAPPORTS and prior evidence OLD. Run from NovaOS with local locked stores and the measured offline tools. Keep 30 GiB free throughout, starting with at least 50 GiB. The syntax-checked recipe consolidates commands run in stages. Each campaign uses one locked inactive-store copy. Check protected variables and allowed differences around every boot, retirement and original identity. Stop on discrepancies. Compare new inputs and decisions separately since paths, handle addresses and hashes can vary. Preserve and verify minimal evidence outside the temporary directory and check dependencies before cleanup.
