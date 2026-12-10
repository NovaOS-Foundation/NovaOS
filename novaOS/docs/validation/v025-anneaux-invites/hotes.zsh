# SPDX-License-Identifier: MIT
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
: ${OEM:?} ${RAPPORTS:?}
espace >>"$a/espace"
host=$b/OS-build/host
{ date; uname -sm; sw_vers; "$RUSTC" -Vv; "$py" -V; shasum -a 256 "$RUSTC" "$py"; } >"$a/outils"
espace >>"$a/espace"
run "$py" -B "$F/hotes.py" "$host" >"$a/host.log" 2>&1
for cpu in aarch64 x86_64;do
 isa=$cpu;test "$cpu" != aarch64 || isa=arm64
 exe="$host/$cpu/validation"
 /usr/bin/arch "-$isa" "$exe" --test-threads=1 --nocapture --exact fin_bail::partage::programmation_sous_bail >"$a/anneaux-$cpu" 2>&1
 shasum -a 256 "$exe"|awk '{print $1}' >"$a/exe-$cpu"
 /usr/bin/arch "-$isa" "$exe" --test-threads=1 --nocapture --exact fin_bail::partage::restitution_courte >"$a/court-$cpu" 2>&1
 { cat "$a/exe-$cpu"; /usr/bin/arch "-$isa" "$exe" --test-threads=1 --nocapture --exact fin_bail::partage::bilan_par_famille_et_reemploi fin_bail::partage::deux_profils_six_hauteurs_et_quarantaines; } >"$a/files-$cpu" 2>&1
done
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$host" >"$a/dmar" 2>&1
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$host" >"$a/trajets.json" 2>"$a/trajets.err"
cmp "$S/novaOS/docs/validation/v025-trajets/trajets.json" "$a/trajets.json"
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1
(cd "$S" && "$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$b/tmp") >"$a/chaine" 2>&1
run "$py" -B "$O/$Y/construire_invite.py" "$b/autonome.elf" >"$a/autonome" 2>&1
espace >>"$a/espace"
