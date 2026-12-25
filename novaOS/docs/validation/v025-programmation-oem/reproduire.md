# Reproduction hors matériel / Offline replay

11 décembre 2026 · [FR](README.md) · [EN](README.en.md)

| Dépôt / Repository | Témoin / Baseline | Mesuré / Measured |
|---|---|---|
| NovaOS | `75660c0872477d5db949e64617e9b04d4b05af7f` | `71ef01bc2332e98efe9422043973636f9819fe10` |
| NovaKernel | `ecffd2ac6f36e5bd0c86c276f683efe614f26202` | `a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3` |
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
D=novaOS/docs/validation/v025-programmation-oem
J=novaOS/docs/validation/v025-liaison-remise
C=novaOS/docs/validation/v025-reservation-oem/elf.py
(cd "$D"; shasum -a 256 -c SHA256SUMS)
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
controle
assemble 75660c0872477d5db949e64617e9b04d4b05af7f "$b/temoin" >"$a/assemblage-avant"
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

Les commandes sont séquentielles. Les deux tests des chaînes sur copies isolées ont pu se chevaucher avec les constructions indépendantes. Ils retirent volontairement un objet Git en fin de cas. Exiger le verdict OK des deux tests après les diagnostics de pièce manquante. Conserver les reçus, preuves et contre-exemples, vérifier la restauration et l'absence de consommateurs avant de retirer uniquement les temporaires de ce lot. Chemins, temps et empreintes de reconstruction susceptibles de varier.

- Par ISA, 38 tests du banc de réservation et dépendances, 51 VT-d, 32 passifs, 55 Ethernet ordinaires dont la prise sous remise, deux entrées privées exécutées séparément. Le refus E0599 interdit à une autorité de publication seule de construire la branche anneaux. E0405 et E0603 protègent le sceau hors test, E0502 l'emprunt. Le lecteur contrôle 190 parcours de programmation, 118 cycles immédiats et deux changements d'époque par ISA. Il refuse cinq mutations hors ligne par ISA. Neuf verrous, huit voisins inchangés, deux chaînes successeurs, 48 sélecteurs, 12 paires FR/EN, 40 refus Dynabook, 30 MSI et veto GM107.
- Aucune VM. Le lecteur vérifie l'identité des sections historiques hors raccord privé. Dans suivi_irq, seule la visibilité interne de prescription change. Dans port_oem, deux contrôles privés s'ajoutent et la prise existante est visible dans son module parent. Aucun changement de comportement des anciens appelants. Les signaux communs de fermeture, le port 82574L et les chemins NVMe/AHCI restent inchangés. Le code exécuté sous ArmVirt n'appelle pas cette branche x86. Les preuves invitées restent à leur révision. Aucun changement de placement ni calcul dépendant de la quantité de RAM. Aucun rejeu à 384 Mio, 4, 16, 32, 64 ou 128 Gio, aucune mesure de pression.
- Les six produits du témoin et du candidat sont comparés séparément dans resultats.json. Seul modele.elf est identique. Pour Arm, x86, Q35, live-admission-a8 et photo-decodeurs, ni les segments ni les produits dépouillés ne concordent. La cause reste indéterminée. Ne pas déduire une exécution d'une compilation. Même avertissement rust-objcopy pour libLLVM.dylib des deux côtés. Le traitement explicite llvm-objcopy est contrôlé par la recette de construction.
- Préparation avant les commits mesurés. Une copie de travail partielle omettait le module partagé 5I. Le banc de préparation a ensuite utilisé l'arbre boot assemblé. La liaison Rust ne trouvait pas la dépendance transitive ethernet_v1 (E0463), corrigée avec un répertoire de dépendances par ISA. Le nom Faute du test entrait en conflit avec le type du noyau (E0659), corrigé par self::Faute. Le banc permanent compile les deux bibliothèques et les deux profils. Les essais préparatoires ne sont pas la mesure.

## Scope

Commands above run sequentially. The two isolated successor tests could overlap independent builds. Each deliberately removes a Git object near the end. Require final OK for both tests after the missing-object diagnostics. Preserve receipts, evidence and counterexamples, verify restoration and check consumers before removing only this run's temporary outputs. Paths, times and rebuilt hashes may vary.

- Per ISA, 38 reservation and dependency tests, 51 VT-d, 32 passive, 55 ordinary Ethernet including handoff replay, two private inputs checked separately. E0599 prevents publication alone from constructing the ring branch. E0405 and E0603 protect the non-test seal, E0502 the borrow. The reader checks 190 programming paths, 118 immediate cycles and two epoch changes per ISA. It rejects five offline mutations per ISA. Nine locks, eight unchanged peers, two successor chains, 48 selectors, 12 FR/EN pairs, 40 Dynabook and 30 MSI refusals and the GM107 veto.
- No VM. The reader checks source identity outside the private transition. Only prescription visibility changes in suivi_irq. port_oem adds two private checks and exposes the existing takeover to its parent module. Existing caller behavior, common closure signals, 82574L and NVMe/AHCI paths are unchanged. ArmVirt does not call this x86 branch. Prior guest evidence stays with its original revision. No change in placement or RAM-size-dependent arithmetic. No replay at 384 MiB or 4, 16, 32, 64 or 128 GiB, no pressure measurement.
- The six baseline and candidate products are compared separately in resultats.json. Only modele.elf matches. Neither loaded segments nor stripped products match on Arm, x86, Q35, live-admission-a8 or photo-decodeurs. The cause remains unknown. Compilation does not establish execution. Both revisions report the rust-objcopy libLLVM.dylib warning. The build recipe checks explicit llvm-objcopy processing.
- Before measurement a partial staging copy lacked shared module 5I. Staging then used the assembled boot tree. The missing transitive ethernet_v1 dependency (E0463) was resolved with a per-ISA dependency directory. Qualifying self::Faute resolved an ambiguous test import (E0659). The permanent harness builds both libraries and profiles. Preparatory runs are excluded from measurement.
