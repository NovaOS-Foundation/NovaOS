set -eu
set -o pipefail
umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace >> "$a/espace-passif"
for cpu in aarch64 x86_64;do
 mode=$cpu;test "$cpu" != aarch64 || mode=arm64
 run "$RUSTC" --edition=2024 --test --target "$cpu-apple-darwin" novaOS/boot/preparation-a8/parcours_natif_tests.rs -o "$b/passif-$cpu" >"$a/compilation-passif-$cpu" 2>&1
 /usr/bin/arch "-$mode" "$b/passif-$cpu" --test-threads=1 >"$a/passif-$cpu"
 tail -2 "$a/passif-$cpu"
done
