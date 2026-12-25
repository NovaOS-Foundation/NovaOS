# Rejouer le contrôle du cycle actif OEM persistant / Reproducing the active OEM lifecycle checks

11 décembre 2026 · [FR](README.md) · [EN](README.en.md)

## Contrôle hors ligne / Offline checks

Depuis la racine Foundation NovaOS, garder les deux archives en lecture seule. Définir les chemins absolus `PREUVES` vers `OS-archives/v025-activite-oem-1211`, `ANTERIEUR` vers `OS-archives/v025-fin-detention-1211` et `LAB` vers le Python qualifié. Placer les versions mesurées de `llvm-objdump` et `llvm-nm` en tête du `PATH`. Ce bloc ne lance aucune VM. Les lecteurs rapprochent aussi les anciennes branches, les séries des deux hôtes, les témoins invités et les ELF bruts.

At the NovaOS Foundation root with NovaKernel alongside, keep both archives read-only. Set the three absolute paths above and prepend the recorded LLVM tools to PATH. The first block compares original artifacts, previous branches, host results and guest logs without running any VMs.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
: ${PREUVES:?} ${ANTERIEUR:?} ${LAB:?}
V=novaOS/docs/validation
D=$V/v025-activite-oem
(cd "$D"; shasum -a 256 -c SHA256SUMS)
(cd "$PREUVES"; shasum -a 256 -c FIN.sha256; shasum -a 256 -c MANIFESTE)
cmp "$ANTERIEUR/recu.json" "$PREUVES/tech-avant.json"
diff -rq "$ANTERIEUR/candidatBuild" "$PREUVES/corrigeBuild"
PYTHONPATH="$D" python3 -B "$PREUVES/mutations-2.py" "$PREUVES" | cmp - "$PREUVES/mutations-2.log"
python3 -B "$D/verifier.py" "$PREUVES" | cmp - "$D/resultats.json"
python3 -B "$V/v025-detention-oem/mesurer.py" "$PREUVES" | cmp - "$D/invites.json"
python3 -B "$V/v025-reservation-oem/elf.py" "$PREUVES" | cmp - "$D/produits.json"
python3 -B "$V/v025-reception-elf/analyser.py" "$PREUVES/corrigeBuild" \
  "$PREUVES/candidatBuild" "$D/produits.json" | cmp - "$PREUVES/segments.json"
PYTHONPATH="$V/v025-reception-elf" python3 -B "$PREUVES/analyse-x86.py" "$PREUVES" "$ANTERIEUR" ../NovaKernel | cmp - "$PREUVES/detail-x86.json"
PYTHONPATH="$V/v025-reception-elf" python3 -B "$PREUVES/arm.py" "$PREUVES" ../NovaKernel | cmp - "$PREUVES/localisations.json"
PYTHONPATH="$V/v025-reception-elf" python3 -B "$PREUVES/arm-net4.py" "$PREUVES" ../NovaKernel "$ANTERIEUR" | cmp - "$PREUVES/lignes-net4.json"
"$LAB" -B "$PREUVES/lecture.py" "$PREUVES" | cmp - "$PREUVES/temoin82574/resultats.json"
"$LAB" -B "$V/v025-lot-actif/recus.py" "$PREUVES" "$PREUVES/reprise" | cmp - "$D/net4.json"
PYTHONPATH="$V/v025-reception-elf" "$LAB" -B "$PREUVES/comparer-actif.py" "$PREUVES" "$ANTERIEUR" | cmp - "$PREUVES/segments-net4.json"
```

## Hôtes / Hosts

Variables et prérequis de la [recette précédente](../v025-fin-detention/reproduire.md). Utiliser un identifiant `LOT` neuf sous OS-build/NovaOS et une destination `ARCHIVE` privée neuve. La chaîne d'outils est celle du manifeste `v025-pcie-autonome/outils.sha256`. Les preuves historiques ne sont jamais une destination d'écriture. Préserver 30 Gio disponibles.

Use the previous recipe's tools, a fresh lot name under OS-build/NovaOS and a fresh private destination. Never direct output to an existing archive. Maintain 30 GiB free.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${LOT:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT ARCHIVE LAB LIM GIT_ALLOW_PROTOCOL=file
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
assemble 3837f98f3d0a1782f5db2303b6aed276c3155270 "$S" >"$a/assemble"
(cd "$S"; "$py" -B components/novacoreutils.py check)
run "$py" -B "$V/reservation.py" "$b/OS-build/reservations" >"$a/reservations" 2>&1
grep 'test result:' "$a/reservations"
grep 'OEM actif' "$a/reservations"
run "$py" -B "$F/hotes.py" "$b/OS-build/host" >"$a/host.log" 2>&1
grep -E 'partage::restitution_courte|bilan_par_famille_et_reemploi|test result:' "$a/host.log"
"$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/tmp"
```

## Réception / Acceptance

Pour les résultats hôtes complets, utiliser les commandes archivées de `qualifier.zsh` et le test local de succession des verrous, en plus de la suite ciblée ci-dessus. `sans_activite` exige E0277 et la mention de `ActivitePersistante`. Les 54 contre-épreuves de `mutations-2.py` altèrent en mémoire soit une ligne de trace, soit une seule référence de fournisseur. Les deux appels via `RefMut` doivent passer dans `fin_bail::partage::restitution_courte` et `fin_bail::partage::bilan_par_famille_et_reemploi`. `analyse-x86.py` exige l’identité octet par octet du segment exécutable et rapproche les enregistrements de localisation avec les deux révisions du noyau. Vérifier les listes `autres` vides et l’identité de chaque ligne visée. Aucun déplacement de fonction n’est présupposé.

For all host checks also use the archived `qualifier.zsh` commands and the local lock succession tests. The negative probe must reject the missing trait with E0277. The reader rejects 48 individual trace mutations and six provider mismatches in memory. The two shared bus calls are covered by the short lifecycle and reuse regressions. The x86 analysis checks executable bytes directly. Confirm empty residual lists and matching source text at both locations.

Les scripts figés de l'archive sont des pièces de provenance. `qualifier.zsh` et `construire.zsh apres` ont servi pour la construction générale, `construire-2.zsh` pour NET4. Le témoin provient de l'archive antérieure. Les chemins de travail réutilisés après vérification de leur disponibilité sont `detention-v025-1211/comparaison/system` et `finprog-v025-1211-net4/system`. Le profil ordinaire smp-test utilise `detention-v025-1211-smp`. Un autre chemin peut modifier les octets. Vérifier les empreintes avant toute comparaison.

The original frozen scripts identify inputs and execution order. The reference comes from the previous archive. A new build at a different location may produce different bytes. Verify all hashes before comparing.

La passe NET4 x86 chargée est `llvm-objcopy --strip-all` conformément à `isolation_q35.py`. Pour toute nouvelle campagne autorisée, préparer les entrées dans un espace neuf, contrôler la provenance, figer les lanceurs, puis respecter l'ordre de `verification.zsh` avec verrou QEMU partagé et magasins inactifs qualifiés. Contrôler PK, KEK, db et dbx avant et après chaque démarrage. Retirer les copies et libérer le verrou même sur erreur. Ne jamais déplacer les preuves dans un dossier de compilation.

Use the exact NET4 x86 strip command above. A newly authorized run requires fresh outputs, frozen launchers, the shared QEMU lock, verified inactive stores and per-boot PK, KEK, db and dbx checks in the order recorded by `verification.zsh`. Remove temporary copies and release the lock even on failure. Keep the original evidence outside the build tree.
