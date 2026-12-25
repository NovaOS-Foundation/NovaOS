set -eu
set -o pipefail
umask 077
: ${OEM:?} ${RAPPORTS:?}
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
D5=novaOS/boot/diagnostic-5u
rev=57f75a24f32bdac6fcd31c23e8873f21e70071fd
[[ ! -e "$S" ]]
espace >>"$a/espace"
assemble "$rev" "$S" >"$a/assemble"
for f in remise_plateforme.rs tests_groupes.rs;do
  git -C "$P/NovaKernel" show "18b002f5c47e360c0d339bd86f56fa379e785a79:$D5/$f" | cmp - "$S/$D5/$f"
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
host=$b/OS-build/host
run "$py" -B "$F/hotes.py" "$host" >"$a/host.log" 2>&1
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$host" >"$a/dmar" 2>&1
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$host" >"$a/trajets.json" 2>"$a/trajets.err"
cmp "$S/novaOS/docs/validation/v025-trajets/trajets.json" "$a/trajets.json"
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1
(cd "$S" && "$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/tmp") >"$a/chaine" 2>&1
espace >>"$a/espace"
date
