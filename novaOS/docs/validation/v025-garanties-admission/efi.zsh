set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace >> "$a/espace-pe"
target=x86_64-unknown-uefi
out=$b/controle-efi
manifest=novaOS/tests/efi_cooperation/Cargo.toml
compiler() {
  run env CARGO_INCREMENTAL=0 RUSTFLAGS="-C link-arg=/timestamp:0 -C link-arg=/debug:none" cargo rustc --target-dir "$out" --manifest-path "$manifest" --release --offline --locked --target "$target" --bin "$@"
}
compiler agent --features bus -- -C link-arg=/subsystem:efi_boot_service_driver
export BUS=$out/BUS.efi NIC=$out/NIC.efi
cp "$out/$target/release/agent.efi" "$BUS"
compiler agent -- -C link-arg=/subsystem:efi_boot_service_driver
cp "$out/$target/release/agent.efi" "$NIC"
if cmp -s "$BUS" "$NIC";then exit 2;fi
export CAS=3
compiler releve --features vtd
(cd "$out"; shasum -a 256 BUS.efi NIC.efi "$target/release/releve.efi")
espace >> "$a/espace-pe"
