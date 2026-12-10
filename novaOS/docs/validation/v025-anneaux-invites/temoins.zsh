# SPDX-License-Identifier: MIT
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace >>"$a/espace"
mkdir "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine" >"$a/limine" 2>&1
for mode in nvme ahci;do
 run "$py" -B novaOS/tests/efi_cooperation/suite.py "$mode" construire >"$a/build-$mode" 2>&1
 cp "$b/OS-build/suite_$mode.json" "$a/"
done
export CARGO_TARGET_DIR=$Q/cargo NOVA_PROFIL_RETRAIT_Q35=bail5
run sh -ec 'cd novaOS; cargo build --offline --locked --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35' >"$a/build-82574" 2>&1
elf=$Q/cargo/x86_64-unknown-none/release/novaos
llvm-objcopy --strip-all "$elf" "$Q/kernel.strip"
shasum -a 256 "$elf" "$Q/kernel.strip" "$Q"/cargo/x86_64-unknown-none/release/build/novaos-*/out/82574-natif.elf >"$a/82574"
