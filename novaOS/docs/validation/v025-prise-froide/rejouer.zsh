#!/bin/zsh
# SPDX-License-Identifier: MIT
# Racine NovaOS de remise, sorties privées neuves. From the delivery checkout.
set -eu
set -o pipefail
umask 077
export LOT="domaine-froid-relecture-$(date -u +%Y%m%d-%H%M%S)-$$"
export ARCHIVE="$(cd ../../.. && pwd -P)/OS-build/NovaOS/$LOT/logs"
racine=$(cd ../../.. && pwd -P)
export LAB="$racine/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$racine/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh

D=novaOS/docs/validation/v025-prise-froide
[[ ! -e "$b" && ! -L "$b" ]]
espace
mkdir "$b"
mkdir "$a" "$b/tmp" "$b/OS-build"
assemble 5b1f80562545b1bcc440544b4d78f51d98bd175b "$S"
(cd "$S";"$py" -B components/novacoreutils.py check)
serie_hote() {
 local nom=$1
 shift
 espace
 run "$@" >"$a/$nom.log" 2>&1 || { tail -18 "$a/$nom.log"; return 1; }
 print "OK $nom"
}
serie_hote froid "$py" -B "$V/remise_fermee.py" "$b/OS-build/froid" --prise-froide
serie_hote continuite "$py" -B "$V/remise_fermee.py" "$b/OS-build/continuite"
serie_hote reservation "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
serie_hote cooperation "$py" -B "$F/hotes.py" "$b/OS-build/host"
mkdir -p "$CARGO_TARGET_DIR" "$b/OS-build/parcours"
for cpu in aarch64 x86_64;do
 isa=$cpu;[[ $cpu != aarch64 ]] || isa=arm64
 bin="$b/OS-build/parcours/$cpu"
 espace
 run "$RUSTC" --edition=2024 -D warnings --target "$cpu-apple-darwin" -Coverflow-checks=yes --test novaOS/boot/preparation-a8/parcours_natif_tests.rs -o "$bin"
 lipo -verify_arch "$isa" "$bin"
 shasum -a 256 "$bin"
 serie_hote "parcours-$cpu" /usr/bin/arch "-$isa" "$bin" --test-threads=1
done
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

serie_hote arm cargo check --release --locked --offline --target aarch64-unknown-none-softfloat --manifest-path novaOS/Cargo.toml -p novaos
serie_hote passif "$py" -B -c '
from pathlib import Path
import os,sys
sys.path[:0]=["novaOS/tests/vtd_natif","novaOS/tests/ethernet_pci"]
import qualifier_froid, construire
qualifier_froid.passive(Path(sys.argv[1]),os.environ.copy(),construire.compile)
' "$b/OS-build/passif"
"$py" -B "$D/sections.py" "$b/OS-build/passif" >"$a/sections"
serie_hote pile "$py" -B novaOS/boot/collecte-pci/verifier_pile.py "$b/OS-build/passif/photo-decodeurs"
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
tail -3 "$a/abi";espace
"$py" -B "$D/relire.py" "$a"
print "$b"
