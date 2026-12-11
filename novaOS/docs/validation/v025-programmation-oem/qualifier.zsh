set -eu
set -o pipefail
umask 077
: ${OEM:?} ${RAPPORTS:?}
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D5=novaOS/boot/diagnostic-5u
rev=a47a420a4d7cd8193698f2c46e7ee809c5c16466
[[ ! -e "$S" ]]
espace >>"$a/espace"
assemble "$rev" "$S" >"$a/assemble"
for f in remise_plateforme.rs tests_groupes.rs;do
  git -C "$P/NovaKernel" show "a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3:$D5/$f" | cmp - "$S/$D5/$f"
done
cp "$S/components/.novacoreutils.json" "$a/recu.json"
for f in natif.rs port_oem.rs suivi_irq.rs;do
  d=novaOS/kernel/src/hardware/physical_dma
  git -C "$P/NovaKernel" show "a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3:$d/$f" | cmp - "$S/$d/$f"
done
for f in novaOS/kernel/src/sched/process.rs novaOS/kernel/src/sched/process/ipc/{mod,thread_probe,traffic}.rs;do
  git -C "$P/NovaKernel" show "a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3:$f" | cmp - "$S/$f"
done
{ "$RUSTC" -Vv; "$py" -V; uname -sm; sw_vers; shasum -a 256 "$RUSTC" "$py"; } >"$a/outils"
for cpu in aarch64 x86_64;do
 mode=$cpu;test "$cpu" != aarch64 || mode=arm64
 run "$RUSTC" --edition 2024 --test -D warnings --target "$cpu-apple-darwin" "$D5/lib.rs" -o "$b/vtd-$cpu"
 lipo -verify_arch "$mode" "$b/vtd-$cpu"
 /usr/bin/arch "-$mode" "$b/vtd-$cpu" --test-threads=1 >"$a/vtd-$cpu.log"
 tail -2 "$a/vtd-$cpu.log"
done
for target in x86_64-unknown-uefi x86_64-unknown-none aarch64-unknown-none-softfloat;do
 run env RUSTFLAGS="-D warnings" cargo build --locked --offline --release --manifest-path "$D5/Cargo.toml" --target-dir "$b/cargo" --target "$target" >"$a/$target.log" 2>&1
 shasum -a 256 "$b/cargo/$target/release/libnovaos_vtd_multi.rlib" | cut -d' ' -f1
done
espace >>"$a/espace"
run "$py" -B "$V/reservation.py" "$b/OS-build/reservations" >"$a/reservations" 2>&1
grep -E 'E0502|^test result:' "$a/reservations"
host=$b/OS-build/host
run "$py" -B "$F/hotes.py" "$host" >"$a/host.log" 2>&1
for cpu in aarch64 x86_64;do
  mode=$cpu;test "$cpu" != aarch64 || mode=arm64
  /usr/bin/arch "-$mode" "$host/$cpu/validation" --nocapture --test-threads=1 --exact fin_bail::partage::prise_sous_remise >"$a/prise-$cpu" 2>&1
  grep '^test result:' "$a/prise-$cpu"
done
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$host" >"$a/dmar" 2>&1
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$host" >"$a/trajets.json" 2>"$a/trajets.err"
cmp "$S/novaOS/docs/validation/v025-trajets/trajets.json" "$a/trajets.json"
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1
espace >>"$a/espace"
date
