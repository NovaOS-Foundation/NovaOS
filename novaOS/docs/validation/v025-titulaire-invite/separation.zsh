set -eu;set -o pipefail;umask 077
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
controle;espace;date
dst="$a/separation";mkdir "$dst"
export CARGO_TARGET_DIR="$b/cargo-controle"
i=0
for cas in live-admission-a8 photo-decodeurs vtd-natif-q35 ethernet-net4-ram arm; do
  i=$((i+1));target=x86_64-unknown-none;features=ethernet-oem-ram,$cas;motif="OEM RAM incompatible avec"
  if [[ "$cas" == arm ]];then target=aarch64-unknown-none-softfloat;features=ethernet-oem-ram;motif="OEM RAM réservé à Q35";fi
  if run /bin/sh -c 'cd novaOS && cargo check --offline --locked --release -p novaos --target "$1" --features "$2"' sh "$target" "$features" >"$dst/$cas.log" 2>&1;then echo "ACCEPTE $cas";exit 1;fi
  grep -F "$motif" "$dst/$cas.log" || { tail -12 "$dst/$cas.log";exit 1; }
done
mkdir "$dst/ordinaires"
for target in x86_64-unknown-none aarch64-unknown-none-softfloat;do
  controle
  run /bin/sh -c 'cd novaOS && cargo build --offline --locked --release -p novaos --target "$1"' sh "$target" >"$dst/$target.log" 2>&1 || { tail -15 "$dst/$target.log";exit 1; }
  cp "$CARGO_TARGET_DIR/$target/release/novaos" "$dst/ordinaires/$target"
done
for elf in "$a/elf-2/novaos" "$dst"/ordinaires/*;do
  llvm-nm -C "$elf" >"$b/noms"
  "$py" -B - "$elf" "$b/noms" <<'PY'
from pathlib import Path
import sys
exe,noms=map(Path,sys.argv[1:])
bin=exe.read_bytes()
marques=[b"OEM debut", b"OEM bilan", b"ethernet-oem-ram-", b"OEM copie"]
ind=[mot in bin for mot in marques]
decomp=[l for l in noms.read_text().splitlines() if "::reservation::invite::" in l or "::ethernet::oem::" in l]
print(exe.name,ind,len(decomp),flush=True)
assert all(ind) and decomp if exe.name=="novaos" else not any(ind) and not decomp
PY
done
(cd "$dst/ordinaires";shasum -a 256 * >../ordinaires.sha256)
du -sk "$a" "$b";controle;date
