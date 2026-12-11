# Reproduction hors matériel / Offline replay

11 décembre 2026 · [FR](README.md) · [EN](README.en.md)

| Dépôt / Repository | Témoin / Baseline | Mesuré / Measured |
|---|---|---|
| NovaOS | `44ffe6dcd4f0de629f6fa2e35c8fe46acce67a4e` | `4c040d120710fff9a0dc04d2aa9a077cc9e3e7cd` |
| NovaKernel | `0ba3c14ae30ef643833912215eaeffddab92cc09` | `ecffd2ac6f36e5bd0c86c276f683efe614f26202` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` | Identique / unchanged |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | Identique / unchanged |

Depuis NovaOS au commit documentaire, sur Darwin ARM64 avec Rosetta, les neuf dépôts locaux et les [outils vérifiés](../v025-pcie-autonome/outils.sha256). Aucun téléchargement. Renseigner les chemins absolus TOP (parent des dossiers de travail), ARCHIVE (nouveau répertoire de preuves privées), LAB et LIM (interpréteur et archive Limine vérifiés par l'environnement commun), OEM et RAPPORTS (relevés privés existants DMAR et trajets). LOT est un nouveau nom simple. Conserver 30 Gio libres, la recette contrôle 50 Gio avant les phases lourdes. Ne jamais modifier les scripts en cours d'exécution.

From the NovaOS documentation commit on Darwin ARM64 with Rosetta, nine local stores and pinned tools. No downloads. Provide absolute paths for TOP (workspace parent), ARCHIVE (new private evidence directory), LAB and LIM (interpreter and Limine archive checked by the common environment), OEM and RAPPORTS (existing private DMAR and route reports). LOT is a new simple name. Preserve 30 GiB free, with 50 GiB checked before major phases. Keep running scripts unchanged.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${TOP:?} ${ARCHIVE:?} ${LOT:?} ${LAB:?} ${LIM:?} ${OEM:?} ${RAPPORTS:?}
export TOP ARCHIVE LOT LAB LIM OEM RAPPORTS
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=file
export PYTHONDONTWRITEBYTECODE=1
D=novaOS/docs/validation/v025-retrait-non-arme
J=novaOS/docs/validation/v025-liaison-remise
C=novaOS/docs/validation/v025-reservation-oem/elf.py
(cd "$D"; shasum -a 256 -c SHA256SUMS)
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
controle
assemble 44ffe6dcd4f0de629f6fa2e35c8fe46acce67a4e "$b/temoin" >"$a/assemblage-avant"
cp "$b/temoin/components/.novacoreutils.json" "$a/recu-avant.json"
(cd "$b/temoin"; "$py" -B components/novacoreutils.py check) >"$a/check-avant" 2>&1
shasum -a 256 "$D/"*.zsh "$J/"{construire,passif}.zsh "$C" "$I/env.zsh" "$V"/reservation{.py,_cas.rs,_hote.rs,_ipc.rs} >"$a/fige"
zsh "$J/construire.zsh" avant
zsh "$D/qualifier.zsh" >"$a/qualification" 2>&1
zsh "$J/passif.zsh"
zsh "$D/chaine.zsh"
shasum -a 256 -c "$a/fige"
zsh "$J/construire.zsh" apres
"$py" -B "$C" "$b" >"$a/produits.json"
"$py" -B "$D/bilan.py" "$a" >"$a/resultats.json"
shasum -a 256 -c "$a/fige"
(cd "$D"; shasum -a 256 -c SHA256SUMS)
controle
```

## Portée

Les commandes ci-dessus sont séquentielles. Les tests de chaîne sur copies isolées ont pu se chevaucher avec les constructions indépendantes. Les deux tests retirent intentionnellement un objet en fin de cas. Les diagnostics Git correspondants ne sont attendus qu'avec le verdict final OK. Conserver les deux reçus, les séries, les états, les journaux et les contre-exemples. Vérifier leurs empreintes, la restauration des commits et les dépendances avant le nettoyage des seuls temporaires de ce lot. Les durées, chemins et empreintes de reconstruction peuvent varier.

* Par ISA, 36 tests du banc de réservation et dépendances, 51 VT-d, 32 passifs, 55 Ethernet ordinaires. Le rejeu ciblé de prise sous remise est compris dans les 55. Les deux cas à entrées privées sont exécutés séparément. Vérifier les refus E0405 et E0603 pour le sceau hors test et E0502 pour l'emprunt. Le lecteur contrôle 118 lignes de cycle et deux de changement d'époque par ISA et refuse quatre mutations hors ligne par ISA. Neuf verrous, huit voisins identiques, deux chaînes successeurs, 48 sélecteurs, 12 paires FR/EN, 40 refus Dynabook, 30 MSI et veto GM107.
* Aucune VM. Le lecteur compare les segments source hors réservation et raccord privé du dépôt. Le changement IPC se limite au raccord x86 sans appel de production. Les signaux communs et le solde de sortie, la recherche historique de domaine et les chemins 82574L et NVMe/AHCI restent inchangés. Les [cinq démarrages antérieurs](../v025-publication-oem/README.md) restent attachés à leur révision. Aucun nouveau placement de pages ni calcul d'adresse selon la RAM. Aucun rejeu des 384 Mio, 4, 16, 32, 64 ou 128 Gio, ni essai de pression.
* Sur six produits comparés, seul `modele.elf` garde les mêmes segments et octets contrôlés. Arm, x86, Q35, live-admission-a8 et photo-decodeurs ont été compilés, sans équivalence binaire ni démarrage revendiqué. Avertissement de rust-objcopy sur libLLVM.dylib sur les deux bases. La passe explicite llvm-objcopy réussit.
* Avant mesure, l'extraction du contrôle des pages n'avait pas transmis la base de l'unité (E0425). Le contrôle reçoit désormais cette base. L'essai de changement d'époque réutilisait un témoin privé exigeant la file vierge après cinq WAIT. Cette assertion a interrompu le test et empoisonné le mutex de la fixture. La régression contrôle désormais la progression 208/5 et la vacuité des entrées retirées. L'attente 0/0 reste exigée pour la réservation sans publication. Ces erreurs de préparation précèdent les commits mesurés.

## Scope

The replay is sequential. Independent chain tests on isolated copies could overlap builds during measurement. Both chain tests intentionally remove an object and require a final OK despite the expected Git diagnostics. Preserve both receipts, logs, states and counterexamples. Check hashes, commit restoration and dependencies before removing this run's temporary files. Timing, paths and rebuild hashes may vary.

* Per ISA, 36 reservation and dependency tests, 51 VT-d, 32 passive, 55 ordinary Ethernet including the targeted handoff replay. Two private-input cases run separately. E0405 and E0603 check the non-test seal, E0502 the borrow conflict. The reader checks 118 cycles and two epoch changes and rejects four offline mutations per ISA. Nine locks, eight unchanged peers, two successor chains, 48 selectors, 12 FR/EN pairs, 40 Dynabook and 30 MSI refusals and GM107 veto.
* No VM. The reader compares source regions outside the reservation and private deposit changes. IPC changes stay in an x86 path without a production caller. Common signals, exit settlement, legacy domain lookup, 82574L and NVMe/AHCI paths are unchanged. The five earlier boots remain attributed to their original revision. No change in page placement or RAM-size-dependent arithmetic. No replay at 384 MiB or 4, 16, 32, 64 or 128 GiB. No pressure test.
* Only `modele.elf` matches across six products. Arm, x86, Q35, live-admission-a8 and photo-decodeurs were compiled without claiming binary equivalence or boot execution. Both revisions report the rust-objcopy libLLVM.dylib warning. Explicit llvm-objcopy processing succeeded.
* Before measurement the extracted page check was missing the unit base (E0425), now passed explicitly. The epoch test used an empty-queue witness after five WAITs. This assertion poisoned the fixture mutex. The regression checks 208/5 and cleared entries, preserving the private reservation's original 0/0 check. Both preparation errors predate the measured commits.
