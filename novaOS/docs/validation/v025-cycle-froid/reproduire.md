# Rejeu hors ligne · Offline replay

[FR](README.md) · [EN](README.en.md) · [Recette / Runner](../../../tests/vtd_natif/qualifier_froid.py)

Utiliser deux dépôts locaux propres aux révisions indiquées, avec leurs propres lecteurs et verrous. Le chemin réel du laboratoire doit rester identique entre passages pour comparer les ELF. Fournir `REPOS` (neuf magasins), `BASE`, `TECH`, `HISTORY` (histoire NovaOS complète avec les objets auxiliaires du registre), `REPORT` (ce dossier) et `BUILD` (racine OS-build), tous absolus et physiques. Ne pas déplacer un checkout actif. Réserver au moins 30 Gio en permanence et vérifier la marge avant chaque campagne. Le lanceur exige 36 Gio libres au départ. Utiliser uniquement des sorties privées neuves.

Use clean local repositories at both revisions with their own readers and locks. Keep the real lab path constant between runs for ELF comparison. Provide absolute physical paths for `REPOS` (nine stores), `BASE`, `TECH`, `HISTORY` (full NovaOS history including local registry objects), `REPORT` (this directory) and `BUILD` (OS-build root). Leave active checkouts in place. Maintain 30 GiB free and check headroom before each run. The runner requires 36 GiB initially. Use fresh private outputs only.

Darwin ARM64, Rosetta x86_64, Python 3.15.2, rustc 1.99.1 `58cf8f9c3`, Cargo 1.99.1, LLVM 23.1.7, Apple Clang 21.0.0 pour le registre / for the registry. Cibles installées nécessaires / required installed targets include `aarch64-apple-darwin`, `x86_64-apple-darwin`, `x86_64-unknown-none`, `aarch64-unknown-none-softfloat`. Aucune installation automatique. No automatic installation.

```sh
set -eu
umask 077
: "${REPOS:?}" "${BASE:?}" "${TECH:?}" "${HISTORY:?}" "${REPORT:?}" "${BUILD:?}"
test "$(git -C "$BASE" rev-parse HEAD)" = 941c7f1a532104a71449913b8993732c537f9555
test "$(git -C "$TECH" rev-parse HEAD)" = 8c1633f6ed988a1efc002f7accfeed663f6fa10f
L="$BUILD/NovaOS/natif-20261209"
mkdir -p "$BUILD/NovaOS"
mkdir "$L"
mkdir "$L/tmp"
export TMPDIR="$L/tmp" NOVAOS_TMPDIR="$L/tmp" CARGO_NET_OFFLINE=true
export RUSTUP_AUTO_INSTALL=0 PYTHONDONTWRITEBYTECODE=1
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
py=$(command -v python3)
runner=novaOS/tests/vtd_natif/qualifier_froid.py
assemble() {
  "$py" -B "$1/components/novacoreutils.py" assemble "$REPOS/NovaCoreUtils" "$L/system" \
    --novafs-repo "$REPOS/NovaFS" --novasdk-repo "$REPOS/NovaSDK" \
    --novakernel-repo "$REPOS/NovaKernel" --novadrivers-repo "$REPOS/NovaDrivers" \
    --novashell-repo "$REPOS/NovaShell" --novanet-repo "$REPOS/NovaNet" \
    --novaauth-repo "$REPOS/NovaAuth" --novakeystore-repo "$REPOS/NovaKeyStore"
}
run() {
  (cd "$L/system" && "$py" -B components/novacoreutils.py run -- "$py" -B "$runner")
}
assemble "$BASE"
test ! -e "$L/system/$runner" && test ! -L "$L/system/$runner" || exit 1
git -C "$TECH" show "HEAD:$runner" > "$L/system/$runner"
rc=0
run > "$L/base.log" 2>&1 || rc=$?
test "$rc" = 1
grep -F 'error[E0425]: cannot find function `interruption`' "$L/base.log"
test -f "$L/OS-build/passif/photo-decodeurs"
test ! -e "$L/OS-build/passif/live-admission-a8"
mkdir "$L/before"
mv "$L/system" "$L/products" "$L/cargo" "$L/OS-build" "$L/before/"
assemble "$TECH"
cmp "$L/before/system/$runner" "$L/system/$runner"
run > "$L/candidate.log" 2>&1
"$py" -B "$REPORT/comparer.py" "$L/before" "$L" > "$L/pairs.json"
cmp "$REPORT/comparaison.json" "$L/pairs.json"
"$py" -B "$TECH/components/test_novakernel_successor.py" "$REPOS/NovaKernel" "$L"
"$py" -B "$TECH/components/test_novacoreutils.py" "$REPOS/NovaCoreUtils" "$L" \
  --novafs "$REPOS/NovaFS" --novasdk "$REPOS/NovaSDK" --novakernel "$REPOS/NovaKernel" \
  --novadrivers "$REPOS/NovaDrivers" --novashell "$REPOS/NovaShell" --novanet "$REPOS/NovaNet" \
  --novaauth "$REPOS/NovaAuth" --novakeystore "$REPOS/NovaKeyStore"
PATH="/usr/bin:/bin:$PATH" "$py" -B "$L/system/components/check_sdk_registry.py" "$HISTORY"
(cd "$REPORT" && shasum -a 256 -c SHA256SUMS)
```

Le seul ajout au témoin jetable est le lanceur exact du candidat. Il appelle les compilateurs sous le contrôle du reçu, reprend les pilotes d’identification et le gestionnaire passif des recettes historiques et s’arrête aux ELF. Aucune modification du témoin Git. Le défaut attendu est isolé sur la dernière construction, Cargo 101, lanceur et entrée contrôlée 1. Un essai exploratoire sans les trois entrées embarquées donnait aussi des erreurs d’environnement. Seul le rejeu complet fonde la comparaison.

The sole addition to the disposable baseline is the exact candidate runner. It invokes compilers under the receipt check, uses the identification drivers and passive manager from historical recipes and stops at ELF files. The Git baseline is untouched. The expected defect is isolated to the last build, Cargo 101, runner and checked entry 1. An exploratory attempt without the three embedded inputs also produced environment errors. Only the complete replay supports the comparison.

Le comparateur exige les différences localisées de cette chaîne précise. Un autre chemin, outil ou résultat appelle une revue. Une divergence du JSON reste visible. Aucun résultat de performance ou de démarrage. Archiver les relevés minimaux et vérifier leurs empreintes et dépendances avant nettoyage des seuls temporaires.

The comparator requires the localized differences for this exact toolchain. Review a different path, tool or result. JSON divergence stays visible. No performance or boot result. Keep minimal records and check their digests and dependencies before removing only disposable outputs.
