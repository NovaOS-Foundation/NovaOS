#!/bin/zsh
# SPDX-License-Identifier: MIT
# Racine NovaOS de remise, sorties privées neuves. From the delivery checkout.
set -eu
set -o pipefail
umask 077
export LOT="roles-p25-relecture-$(date -u +%Y%m%d-%H%M%S)-$$"
export ARCHIVE="$(cd ../../.. && pwd -P)/OS-build/NovaOS/$LOT/logs"
racine=$(cd ../../.. && pwd -P)
export LAB="$racine/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$racine/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh

E=novaOS/tests/efi_cooperation
D=novaOS/docs/validation/v025-roles-p25
ref=novaOS/docs/validation/v025-dependances-p25
D12=novaOS/docs/validation
pages="$t/OS-archives/v025-p252b-resultats/pages.txt"

[[ ! -e "$b" && ! -L "$b" ]]
espace
mkdir "$b"
mkdir "$a" "$b/tmp" "$b/OS-build"
assemble cf283000e99aafcc4d1908423c8f1c0b93c9a921 "$S"
(cd "$S";"$py" -B components/novacoreutils.py check)
serie_hote() {
 local nom=$1
 shift
 espace
 run "$@" >"$a/$nom.log" 2>&1 || { tail -18 "$a/$nom.log"; return 1; }
 print "OK $nom"
}
zsh -n "$D/hotes.zsh"
serie_hote roles-final zsh "$O/$D/hotes.zsh" "$pages" "$b/OS-build/roles-final"
cmp "$D/resultats.json" "$b/OS-build/roles-final/arm64/resultats.json"
serie_hote p25 zsh "$ref/hotes.zsh" "$pages" "$b/OS-build/usage"
serie_hote cooperation "$py" -B "$F/hotes.py" "$b/OS-build/host"
serie_hote continuite "$py" -B "$V/remise_fermee.py" "$b/OS-build/continuite"
serie_hote reservation "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
espace
cmp "$ref/resultats.json" "$b/OS-build/usage/arm64/resultats.json"
mkdir -p "$CARGO_TARGET_DIR"
efi=(cargo check --release --offline --locked --target x86_64-unknown-uefi --manifest-path "$E/Cargo.toml")
serie_hote agent-nic "${efi[@]}" --bin agent
serie_hote agent-bus "${efi[@]}" --bin agent --features bus
serie_hote releve env CAS=0 BUS="$S/$E/src/agent.rs" NIC="$S/$E/src/agent.rs" "${efi[@]}" --bin releve --features vtd
noyau=(cargo check --release --locked --offline --target x86_64-unknown-none --manifest-path novaOS/Cargo.toml -p novaos)
serie_hote defaut "${noyau[@]}"
rep=$t/OS-archives/v025-agents-1213
(cd "$rep"
 echo 'dc9b5f72c07c3b5564f20addc9778b8ad388296327e03ae12258b885510392d7  MANIFESTE' |shasum -a 256 -c -
 grep '  elf-2/acteur.elf$' MANIFESTE | shasum -a 256 -c -
 shasum -a 256 MANIFESTE elf-2/acteur.elf)
export NOVA_THREAD_PROBE_ELF="$rep/elf-2/acteur.elf"

serie_hote ferme "${noyau[@]}" --features ethernet-oem-ferme-ram
serie_hote amont "${noyau[@]}" --features ethernet-oem-amont-ram
serie_hote exclusions "$py" -B "$V/test_exclusions_remise.py"
serie_hote exclusions-amont "$py" -B "$V/test_exclusions_remise.py" --amont
serie_hote separation "$py" -B "$V/test_separation_oem.py" "$S"
espace
rapports="$t/OS-archives/v025-courtier-passif/physique/rapports"
for isa in arm64 x86_64;do
 lance=(/usr/bin/arch "-$isa" /usr/bin/python3 -B)
 serie_hote "plateformes-$isa" "${lance[@]}" "$V/plateformes_remise.py" --rapports "$rapports"
 serie_hote "plateformes-test-$isa" "${lance[@]}" "$V/plateformes_remise_test.py" --rapports "$rapports" -v
done
cmp "$a/plateformes-arm64.log" "$a/plateformes-x86_64.log"
serie_hote dmar "$py" -B "$F/relire_dmar_prive.py" "$t/OS-archives/inventaires-vtd-20261201" "$b/OS-build/host"
serie_hote trajets "$py" -B "$F/trajets.py" "$rapports" "$b/OS-build/host"
espace
(cd "$S"; PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1 || { tail -5 "$a/abi"; exit 1; }
tail -3 "$a/abi"
espace
out=$b/OS-build/consommateurs
mkdir "$out"
export RECU_EDU="$out/edu.bin"
"$py" -B - "$t/OS-archives/v025-enfant-1213/double/0/trace" "$RECU_EDU" <<'PY'
import hashlib, json, struct, sys
from pathlib import Path
lines = Path(sys.argv[1]).read_text("ascii").splitlines()
[dossier] = [json.loads(x[8:]) for x in lines if x.startswith("DOSSIER ")]
[somme] = [bytes.fromhex(x[4:]) for x in lines if x.startswith("SHA ")]
raw = struct.pack("<32Q", *dossier)
if hashlib.sha256(raw).digest() != somme:
    raise ValueError("dossier EDU")
with Path(sys.argv[2]).open("xb") as f:
    f.write(raw + somme)
PY
for fichier in "$V/amont_bsp.rs" novaOS/tests/efi_cooperation/liaison.rs;do
    cmp "$fichier" "$S/$fichier"
done

export CARGO_PROFILE_TEST_STRIP=none CARGO_PROFILE_DEV_STRIP=none
for cpu in aarch64 x86_64;do
  isa=$cpu; [[ "$cpu" != aarch64 ]] || isa=arm64
  cible=$cpu-apple-darwin
  run cargo build --offline --locked --manifest-path "$E/Cargo.toml" --target-dir "$out/cibles" --target "$cible" -p sha2
  deps=$out/cibles/$cible/debug/deps
  sha=("$deps"/libsha2-*.rlib)
  [[ $#sha == 1 ]]
  vtd=$b/OS-build/usage/reference/$isa/libnovaos_vtd_multi.rlib
  run "$RUSTC" --extern "novaos_vtd_multi=$vtd" --edition=2021 --test --target "$cible" -L "dependency=$deps" --extern "sha2=$sha[1]" "$D12/v025-amont-efi/usage.rs" -o "$out/pile-$cpu"
  run "$RUSTC" --edition=2024 -D warnings --target "$cible" -Coverflow-checks=yes --test novaOS/boot/preparation-a8/parcours_natif_tests.rs -o "$out/parcours-$cpu"
  run "$RUSTC" --edition=2024 -D warnings --target "$cible" -Coverflow-checks=yes --test -L "dependency=$deps" --extern "sha2=$sha[1]" "$V/gestion_enfant.rs" -o "$out/gestion-$cpu"
  for nom in pile parcours gestion;do
   bin=$out/$nom-$cpu
   lipo -verify_arch "$isa" "$bin"
   shasum -a 256 "$bin"
   NOVA_PREUVE_REMISE=1 /usr/bin/arch "-$isa" "$bin" --test-threads=1 --nocapture > "$a/$nom-$cpu.log" 2>&1
   grep 'test result' "$a/$nom-$cpu.log"
  done
  espace
done
# Préserver les données détaillées dans la sortie privée.
# Keep detailed measurements within the private output.
print "$b"
