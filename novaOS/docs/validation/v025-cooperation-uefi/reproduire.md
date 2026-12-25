# Qualification v0.25.0 · Replay

Depuis ce dossier, vérifier les pièces versionnées puis les archives privées originales. OLD est la preuve du lot transfert UEFI mesuré à ef2ae123. E est celle de cette campagne. Z contient les archives passives. Vérifier leurs manifestes privés avant lecture. Ne pas publier les journaux. Le lecteur compare les lignes BAIL et les résultats des deux invités à leur portée. Les chemins de construction et les identifiants locaux peuvent changer lors d’un nouveau passage. Examiner chaque différence avant réemploi.

Use verified private evidence roots OLD (previous transfer), E (this run) and Z (passive archives). The exact comparison below applies to retained evidence. Explain any differences on a fresh replay. The model tests and guest runs exercise distinct paths.

```zsh
set -eu
set -o pipefail
shasum -a 256 -c SHA256SUMS
python3 -B ../v025-transfert-uefi/archives.py "$Z" | cmp - "$E/archives.json"
python3 -B verifier.py "$OLD" "$E" | cmp - mesures.json
```

## Rejouer le laboratoire / replay the laboratory

Commandes exécutées par étapes, regroupées ci-dessous. Ouvrir une session zsh propre à la racine de NovaOS **à la révision mesurée** avec ses références auxiliaires et les neuf magasins voisins complets. REPORT pointe vers ce dossier à la révision de rapport. Chemins physiques absolus. TOP contient OS-build et les reprises OS-worktrees. ID est neuf. LAB désigne le Python virt-firmware qualifié, LIM l’archive Limine, OEM les inventaires ACPI, RAPPORTS les rapports du courtier passif. Vérifier les outils par les empreintes de mesures.json, Rust et Cargo 1.99.1, QEMU 11.1.4. Voir aussi les [prérequis antérieurs](../v025-passif-cible/resultats/reproduire.md). Ne jamais substituer une entrée manquante.

Réserver 30 Gio au-delà du pic prévu de 20 Gio. Uniquement avec autorisation laboratoire valide et les magasins inactifs vérifiés en lecture seule. Contrôler chaque accès à la copie sous verrou, les bases avant/après, les exceptions admises, le retrait sous verrou même en échec et les originaux. Suspendre sur écart. Vérifier preuves et dépendances avant retrait ciblé des seuls temporaires libérés.

Use a clean measured checkout with auxiliary objects and complete sibling stores. REPORT points here at the reporting revision. Supply physical absolute paths, fresh ID and pinned tools and private inputs as above. Only under valid lab approval. Keep 30 GiB free beyond estimated usage. Require inactive originals, locked copies, per-boot comparisons and locked retirement even on failure. Stop on discrepancies. Preserve evidence before targeted cleanup.

```zsh
set -eu
set -o pipefail
umask 077
: "${Z:?}" "${OLD:?}" "${TOP:?}" "${ID:?}" "${REPORT:?}" "${LAB:?}" "${LIM:?}" "${OEM:?}" "${RAPPORTS:?}"
[[ "$ID" = [a-zA-Z0-9]* && "$ID" != */* ]] || exit 1
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 PYTHONDONTWRITEBYTECODE=1
test "$(git rev-parse HEAD)" = 8f2437efc8c5ea0e993eca38c942ec3bb2662f4f
test -z "$(git status --porcelain)"
(cd "$REPORT" && shasum -a 256 -c SHA256SUMS)
t=$TOP
b=$t/OS-build/NovaOS/$ID
a=$b/evidence
m=novaOS/docs/validation/v025-passif-cible
n=$m/resultats
v=novaOS/docs/validation/v025-transfert-uefi
g=novaOS/boot/passif-cible
test ! -e "$b" && test ! -L "$b" || exit 1
mkdir "$b"
mkdir "$a" "$b/tmp" "$b/OS-build"
b=$(cd "$b" && pwd -P);a=$(cd "$a" && pwd -P);P=$(cd .. && pwd -P);S=$b/system;export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp" CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 GIT_TERMINAL_PROMPT=0;unset CARGO_TARGET_DIR;export RUSTC="$(rustup which --toolchain stable rustc)" RUSTDOC="$(rustup which --toolchain stable rustdoc)";export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin";py=$(command -v python3);F=novaOS/tests/ethernet_pci
assemble(){ "$py" -B components/novacoreutils.py assemble "$P/NovaCoreUtils" "$S" --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"; }
run(){ (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }
test "$(df -k "$b"|awk 'END{print $4}')" -ge 52428800

assemble >"$a/assemble"
cp "$S/components/.novacoreutils.json" "$a/tech.json"
run "$py" -B "$F/construire_isolation.py" >"$a/tech-build" 2>&1
(
run "$py" -B "$F/hotes.py" "$b/OS-build/host"
for arch in aarch64 x86_64;do
 lib="$b/OS-build/host/$arch"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" --crate-type rlib --crate-name sonde "$g/sonde.rs" -o "$lib/libsonde.rlib"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes -L "$lib" --extern "sonde=$lib/libsonde.rlib" --extern "ethernet_v1=$lib/libethernet_v1.rlib" --extern "ethernet_pci=$lib/libethernet_pci.rlib" --test "$n/relecture.rs" -o "$lib/p25"
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 /usr/bin/arch "-$isa" "$lib/p25" --test-threads=1
done
) >"$a/host" 2>&1
(
for arch in aarch64 x86_64;do
 lib="$b/OS-build/host/$arch"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes -L "$lib" --extern "ethernet_v1=$lib/libethernet_v1.rlib" --extern "ethernet_pci=$lib/libethernet_pci.rlib" --test "$v/remise.rs" -o "$lib/remise"
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 /usr/bin/arch "-$isa" "$lib/remise" --test-threads=1
done
) >"$a/extra" 2>&1
for arch in aarch64 x86_64;do
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 /usr/bin/arch "-$isa" "$b/OS-build/host/$arch/validation" --test-threads=1 --nocapture fin_bail::partage::cooperation:: fin_bail::partage::accord::deux_prets_acquittes_avant_marche >"$a/focus-$arch" 2>&1
done
for arch in aarch64 x86_64;do
 lib="$b/OS-build/host/$arch"
 run "$RUSTC" --edition=2024 --target "$arch-apple-darwin" -Coverflow-checks=yes --test novaOS/boot/diagnostic-5u/lib.rs -o "$lib/unite"
 isa=$arch;test "$arch" != aarch64 || isa=arm64
 /usr/bin/arch "-$isa" "$lib/unite" --test-threads=1 >"$a/unite-$arch" 2>&1
done
"$py" -B "$v/archives.py" "$Z" >"$a/archives.json"
shasum -a 256 "$RUSTC" "$(command -v cargo)" "$py" "$LAB" /opt/homebrew/opt/llvm/bin/llvm-objcopy "$(command -v qemu-system-x86_64)" "$LIM" "$(command -v qemu-system-aarch64)" "$(command -v xorriso)" >"$a/outils"
O=$PWD
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$b/OS-build/host" >"$a/dmar" 2>&1 || exit 11
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$b/OS-build/host" >"$a/trajets.json" 2>"$a/trajets.err" || exit 12
cmp "$a/trajets.json" "${m%/*}/v025-trajets/trajets.json" || exit 13
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1 || exit 14
mkdir "$b/gates"
"$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/gates" >"$a/chaine" 2>&1 || exit 15
"$py" -B components/test_novacoreutils.py "$P/NovaCoreUtils" "$b/gates" --novafs "$P/NovaFS" --novasdk "$P/NovaSDK" --novakernel "$P/NovaKernel" --novadrivers "$P/NovaDrivers" --novashell "$P/NovaShell" --novanet "$P/NovaNet" --novaauth "$P/NovaAuth" --novakeystore "$P/NovaKeyStore" >"$a/communs" 2>&1 || exit 16

D=novaOS/tests/vtd_natif
Q="$b/OS-build/vtd-remise-materielle"
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
mkdir "$Q" "$a/q35" "$a/arm"
run sh "$D/chargeur.sh" "$LIM" "$Q/limine" >"$a/limine" 2>&1 || exit 20
run "$LAB" -B "$D/isolation_q35.py" campagne >"$a/q35/run" 2>&1 || exit 21
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$Q/inactif/admission.fd"
cp "$Q"/retrait.json "$Q"/isolation/{controle.json,entrees.json,serie.log,qemu.log} "$a/q35/"
"$LAB" -B "$S/$D/tester_isolation.py" "$a/q35/serie.log" >"$a/q35/negatifs" 2>&1 || exit 22
run "$LAB" -B "$D/isolation_arm.py" campagne "$LIM" >"$a/arm/run" 2>&1 || exit 23
test ! -e "$t/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$b/OS-build/iso-arm/admission.fd"
cp "$b/OS-build/iso-arm"/{controle.json,serie.log,qemu.log} "$a/arm/"
"$LAB" -B "$S/$D/tester_isolation.py" "$a/arm/serie.log" EL0 >"$a/arm/negatifs" 2>&1 || exit 24
df -k .;du -sk "$b"
cat "$a"/{q35,arm}/negatifs
"$py" -B "$REPORT/verifier.py" "$OLD" "$a"
```

À la pointe de rapport, reconstruire uniquement l’assemblage hors ligne dans un emplacement neuf. Vérifier son reçu, la somme et l’identité des modes et octets par rapport à la révision mesurée hors ajouts de revue et paire reçu/somme. Rebuild only the assembly at the reporting tip, validate the receipt and compare all common entries outside the two receipt files.
