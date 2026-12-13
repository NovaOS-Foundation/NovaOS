#!/bin/zsh
# SPDX-License-Identifier: MIT
# Racine NovaOS de remise, sorties privées neuves. From the delivery checkout.
set -eu
set -o pipefail
umask 077
export LOT="gestion-p25-relecture-$(date -u +%Y%m%d-%H%M%S)-$$"
export ARCHIVE="$(cd ../../.. && pwd -P)/OS-build/NovaOS/$LOT/logs"
racine=$(cd ../../.. && pwd -P)
export LAB="$racine/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python"
export LIM="$racine/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz"
source novaOS/docs/validation/v025-anneaux-invites/env.zsh

D=novaOS/docs/validation/v025-gestion-p25
D12=novaOS/docs/validation
pages="$t/OS-archives/v025-p252b-resultats/pages.txt"

[[ ! -e "$b" && ! -L "$b" ]]
espace
mkdir "$b"
mkdir "$a" "$b/tmp" "$b/OS-build"
assemble 55d74d24d0673648ee80c387a8f8e270c200853d "$b/base"
(cd "$b/base";"$py" -B components/novacoreutils.py check)
serie_hote() {
 local nom=$1
 shift
 espace
 run "$@" >"$a/$nom.log" 2>&1 || { tail -18 "$a/$nom.log"; return 1; }
 print "OK $nom"
}
zsh -n "$D/hotes.zsh"
(S=$b/base
 serie_hote avant zsh "$O/$D/hotes.zsh" "$b/OS-build/avant" "$O/$V/p25_ecran.rs" avant)
espace
assemble c9217d9b8355f080f1daa2cbede3f65592206bbc "$S"
(cd "$S";"$py" -B components/novacoreutils.py check)
cmp "$O/$V/p25_ecran.rs" "$S/$V/p25_ecran.rs"
serie_hote integre zsh "$O/$D/hotes.zsh" "$b/OS-build/integre" "$S/$V/p25_ecran.rs" integre
for isa in arm64 x86_64;do
  for profil in standard complement;do
    cmp "$b/OS-build/avant/$isa/$profil/texte" "$b/OS-build/integre/$isa/$profil/texte"
    shasum -a 256 "$b/OS-build/integre/$isa/$profil/texte"
  done
done
# Type checking only. OBS is a byte input, no PE built or executed.
g=novaOS/boot/passif-gestion
mkdir -p "$CARGO_TARGET_DIR"
efi=(cargo check --release --offline --locked --target x86_64-unknown-uefi --manifest-path "$g/Cargo.toml" --bins)
serie_hote types-gestion env CAS=D OBS="$S/$g/src/main.rs" "${efi[@]}"
serie_hote types-complement env CAS=D OBS="$S/$g/src/main.rs" "${efi[@]}" --features complement
serie_hote roles zsh "$D12/v025-roles-p25/hotes.zsh" "$pages" "$b/OS-build/roles"
cmp "$D12/v025-roles-p25/resultats.json" "$b/OS-build/roles/arm64/resultats.json"
serie_hote p25 zsh "$D12/v025-dependances-p25/hotes.zsh" "$pages" "$b/OS-build/usage"
cmp "$D12/v025-dependances-p25/resultats.json" "$b/OS-build/usage/arm64/resultats.json"
serie_hote cooperation "$py" -B "$F/hotes.py" "$b/OS-build/host"
serie_hote reservation "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
serie_hote continuite "$py" -B "$V/remise_fermee.py" "$b/OS-build/continuite"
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
# Sorties privées à vérifier avant nettoyage. Private outputs to check before cleanup.
print "$b"
