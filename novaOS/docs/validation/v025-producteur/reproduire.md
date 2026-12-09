# Reproduire et relire · Build and replay

[FR](README.md) · [EN](README.en.md) · [Prérequis Q35 / Q35 prerequisites](../v025-ethernet-q35/reproduire.md)

## Entrées · Inputs

Conserver au moins 30 Gio disponibles pendant la campagne. Prévision initiale de 18 Gio temporaires, à réévaluer localement. / Keep at least 30 GiB free throughout. Reassess the initial 18 GiB temporary estimate locally.

Session zsh sur Darwin ARM64 avec Rosetta. Utiliser des chemins physiques absolus et des magasins Git locaux complets. TOP contient OS-build et OS-worktrees. P contient les neuf fournisseurs. BASE et TECH sont deux extractions Git propres de NovaOS aux révisions indiquées, avec les objets auxiliaires historiques disponibles pour le registre. REPORT est ce dossier à la pointe documentaire. ID est un nom neuf. R05 et OEM désignent les dossiers privés des deux relevés passifs et des deux ZIP Windows vérifiés. Vérifier leurs empreintes privées de conservation avant relecture. Ne publier ni les fichiers ni la sortie dmar. Le test séparé reste non exécuté si ces entrées manquent. Ne jamais substituer les tables synthétiques.

Use zsh on Darwin ARM64 with Rosetta and absolute physical paths. TOP contains OS-build and OS-worktrees. P holds all nine local supplier stores. BASE and TECH are clean NovaOS checkouts at the revisions below, including historical auxiliary objects for the registry. REPORT points here at the documentation tip. Choose a fresh ID. R05 and OEM contain the two private passive records and the two Windows ZIP files. Verify retained private hashes first. Keep inputs and dmar output private. Without these records the separate test remains unrun. Never substitute synthetic tables.

Rust/Cargo 1.99.1, rustc LLVM 23.1.1, llvm-objcopy 23.1.7, Python 3.15.2, QEMU 11.1.4. LAB = Python 3.12.16 avec / with virt-firmware. LIM = Limine 10.8.5. SHA-256 des exécutables résolus et de l’archive / selected tools and input SHA-256.

```text
1ba7bb8e273bd64125f4048d2ecce530e0a6470e565ab1b3aecf0b82b532f7b1  rustc
6d576d8058f8ca643e8fce55b64ee3c614ba64c9da2e536bae843e6a2e1f3951  cargo
6cc907e4a022fefc843bcd93954eaf5a2cbfc77a095640bfadeeed96154190c5  python3
ab825fde913c394f6fb8dc57da39108ad98e1827a5404119993de3d3bc6d8fb7  LAB
e251fc33d52f610336cf150376f2df6ba9f67ebdd4929975066f73926bb7442d  llvm-objcopy
b333f1df65c746ee63425d1fee34ec5d27bd5ef8478bfe5d354e0f67a4ba221b  qemu-system-x86_64
84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d  LIM
```

## Hôtes, assemblage et cibles · Hosts, assembly and targets

```sh
set -eu
umask 077
: "${TOP:?}" "${P:?}" "${BASE:?}" "${TECH:?}" "${R05:?}" "${OEM:?}" "${REPORT:?}" "${LAB:?}" "${LIM:?}" "${ID:?}"
[[ "$ID" = [a-zA-Z0-9]* && "$ID" != */* ]]
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 PYTHONDONTWRITEBYTECODE=1
unset CARGO_TARGET_DIR
test "$(git -C "$BASE" rev-parse HEAD)" = 7db7a7c2688fdf5c00c5fa008fbdfa283a81c075
test "$(git -C "$TECH" rev-parse HEAD)" = e478a82b200f2bd9b75758847b57b21d50a9a6a9
(cd "$REPORT" && shasum -a 256 -c SHA256SUMS)
B="$TOP/OS-build/NovaOS/$ID"
S="$B/system"
D=novaOS/tests/vtd_natif
Q="$B/OS-build/vtd-remise-materielle"
E="$B/evidence"
df -k "$TOP/OS-build"
# Estimation de ce passage / Estimate for this run. Maintain 30 GiB free throughout.
test "$(df -k "$TOP/OS-build" | awk 'END{print $4}')" -ge 50331648
mkdir "$B"
mkdir "$E" "$B/before" "$B/tmp" "$B/gates"
export TMPDIR="$B/tmp" NOVAOS_TMPDIR="$B/tmp"
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
py=$(command -v python3)
assemble() {
  (cd "$1" && "$py" -B components/novacoreutils.py assemble "$P/NovaCoreUtils" "$S" \
    --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" \
    --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" \
    --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" \
    --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore")
}
run() { (cd "$S" && "$py" -B components/novacoreutils.py run -- "$@"); }
assemble "$BASE"
run "$py" -B "$D/qualifier_froid.py"
mv "$S" "$B/products" "$B/cargo" "$B/OS-build" "$B/before/"
df -k "$B"
assemble "$TECH"
run "$py" -B "$D/qualifier_froid.py"
for a in aarch64 x86_64
do
  run "$RUSTC" --edition=2024 --test --target "$a-apple-darwin" novaOS/boot/diagnostic-5u/lib.rs -o "$B/unites-$a"
  "$B/unites-$a"
  run "$RUSTC" --edition=2024 --test --target "$a-apple-darwin" novaOS/kernel/src/hardware/physical_dma/suivi_irq.rs -o "$B/gates/irq-$a"
  "$B/gates/irq-$a"
  u="$B/products/host/$a"
  run "$RUSTC" --edition=2024 --target "$a-apple-darwin" -Coverflow-checks=yes -O -L "$u" --extern "vtd=$u/libvtd.rlib" --extern "ethernet_v1=$u/libethernet_v1.rlib" --extern "ethernet_pci=$u/libethernet_pci.rlib" --test novaOS/tests/ethernet_pci/validation.rs -o "$B/sans-$a"
  "$B/sans-$a" --test-threads=1
  "$B/products/host/$a/validation" fin_bail --nocapture --test-threads=1 > "$E/controle-cycles-$a" 2>&1
done
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$TECH")
cd "$TECH"
F=novaOS/tests/ethernet_pci
run "$py" -B "$F/population_partage.py" "$R05" > "$E/population"
cmp "$E/population" "$S/$F/population_partage.txt"
run "$py" -B "$F/relire_dmar_prive.py" "$OEM" "$B/products/host" > "$E/dmar"
"$py" -B components/test_novakernel_successor.py "$P/NovaKernel" "$B/gates"
"$py" -B components/test_successor_chain.py "$P/NovaKernel" "$P/NovaDrivers" "$B/gates"
"$py" -B components/test_novacoreutils.py "$P/NovaCoreUtils" "$B/gates" \
  --novafs "$P/NovaFS" --novasdk "$P/NovaSDK" --novakernel "$P/NovaKernel" \
  --novadrivers "$P/NovaDrivers" --novashell "$P/NovaShell" --novanet "$P/NovaNet" \
  --novaauth "$P/NovaAuth" --novakeystore "$P/NovaKeyStore"
for a in x86_64-unknown-none aarch64-unknown-none-softfloat x86_64-unknown-uefi aarch64-unknown-uefi
do
  run cargo build --manifest-path novaOS/boot/diagnostic-5u/Cargo.toml --release --locked --offline --target "$a" --target-dir "$B/gates/cargo"
done
mkdir -p "$B/libs"
for a in x86_64-unknown-none aarch64-unknown-none-softfloat;do
 u="$B/libs/$a";mkdir "$u"
 opts=(--edition=2024 --target "$a" --crate-type=rlib -Coverflow-checks=yes -Cpanic=abort -O)
 run "$RUSTC" "${opts[@]}" --crate-name ethernet_v1 novaOS/tests/ethernet_v1/lib.rs -o "$u/libethernet_v1.rlib"
 run "$RUSTC" "${opts[@]}" --crate-name ethernet_pci --extern "ethernet_v1=$u/libethernet_v1.rlib" novaOS/user/ethernet-pci/lib.rs -o "$u/libethernet_pci.rlib"
 shasum -a 256 "$u"/*.rlib >> "$E/bare"
done
```

## Q35 et comparaison · Q35 and comparison

Le noyau Q35 chargé change, le pilote 82574 reste identique. Appliquer le protocole permanent, y compris en cas d’échec. Original 5M inactif en lecture seule. La recette gère une copie unique sous verrou partagé pour toute utilisation, contrôles et retrait compris. Vérifier avant et après chaque démarrage les bases PK, KEK, db, dbx et seules variations admises, puis la chaîne, le retrait, l’intégrité de l’original et la libération. Arrêter au premier écart. Ne pas intervenir sur un verrou existant.

The loaded Q35 kernel changes. The 82574 driver remains identical. Apply the standing protocol even on failure. Inactive 5M original read only. The recipe manages one copy under the shared lock for every access, checks and removal included. Check PK, KEK, db, dbx and permitted changes before and after each boot, then chain, removal, original integrity and lock release. Stop on any mismatch. Leave existing locks alone.

```sh
df -k "$B"
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=partage-vtd
mkdir -p "$Q"
(cd "$S/$D" && "$LAB" -B - "$B" <<'PY'
from observer_retrait import verifier_implantation
from pathlib import Path
import sys
a = Path(sys.argv[1])
for b in (a / 'before', a):
    p, = b.glob("cargo/x86_64-unknown-none/release/build/novaos-*/out/82574-natif.elf")
    raw = p.read_bytes()
    kernel = (b / 'products/q35').read_bytes()
    verifier_implantation("partage-vtd", raw, kernel)
    for label, blob, elf in [("historique", raw, kernel), ("partage-vtd", raw, kernel + raw),
                             ("partage-vtd", raw[:-1], raw[:-1])]:
        try:
            verifier_implantation(label, blob, elf)
        except ValueError:
            continue
        raise AssertionError(label)
PY
)
for t in test_retrait_q35 test_foundation tester_verrou_foundation
do
  run "$LAB" -B "$D/$t.py"
done
run sh "$D/chargeur.sh" "$LIM" "$Q/limine"
sub=x86_64-unknown-none/release
mkdir -p "$Q/cargo/$sub"
cp "$B/products/q35" "$Q/cargo/$sub/novaos"
for driver in "$B/cargo/$sub"/build/novaos-*/out/82574-natif.elf
do
  dest="$Q/cargo/$sub/${driver#"$B/cargo/$sub/"}"
  mkdir -p "$(dirname "$dest")"
  cp "$driver" "$dest"
done
test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$Q/inactif/admission.fd"
run "$LAB" -B "$D/retrait_q35.py" acquits
test ! -e "$Q/inactif/admission.fd"
test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
"$LAB" -B "$S/$D/relire_acquits.py" "$Q" > "$E/relecture-qi"
"$LAB" -B "$S/$D/relire_retrait.py" "$Q" > "$E/relecture-retrait"
"$LAB" -B "$S/$D/test_retrait_q35.py" --preuves "$Q"
mkdir "$E/observations"
cp "$Q"/{provenance,retrait,resultats}.json "$E/observations/"
for m in multi-msi multi-msix multi-faute multi-piloteperdu irqinattendue
do
  mkdir "$E/observations/$m"
  cp "$Q/$m"/{controle.json,entrees.json,ethernet.pcap,qemu.log,serie.log} "$E/observations/$m/"
done
"$py" -B "$REPORT/verifier.py" "$B" "$E" > "$E/comparaison.json"
"$py" -B "$REPORT/test_preuves.py" "$E"
diff -u "$REPORT/comparaison.json" "$E/comparaison.json"
```

Les lecteurs complets et leurs refus précèdent le filtrage. `load_sha256` couvre machine, entrée, en-têtes PT_LOAD et SHA-256 des octets de chaque segment en JSON compact. Les empreintes brutes, chemins de compilation et comptes IRQ peuvent varier. Examiner chaque écart. Une implantation inconnue exige une nouvelle revue. Ne jamais adapter automatiquement les attentes. Conserver les preuves privées vérifiées et leurs prérequis, contrôler les dépendances avant de retirer uniquement les temporaires de ce passage. La comparaison ELF exige les produits des deux constructions. Les lecteurs Q35 peuvent relire les traces conservées sans VM.

Run both full readers and negative checks before filtering. `load_sha256` covers machine, entry, PT_LOAD headers and each segment byte digest in compact JSON. Raw hashes, build paths and IRQ counts may vary. Review every difference. Unknown layouts require fresh review. Never update expectations automatically. Retain verified private evidence and prerequisites. Check dependencies before removing only this run’s temporary files. ELF comparison requires both builds. Q35 readers can replay retained traces without a VM.


## Reprise · Replay

Le vérificateur de synthèse exige les deux produits, les deux journaux hôtes ciblés, la projection R05, la relecture OEM privée et les deux verdicts invités détaillés. Exécuter d’abord les lecteurs sur les traces originales. Le remplacement de `$Q` par leur dossier conservé dans les trois commandes de relecture fonctionne sans démarrage. Une différence de compte observé ou d’empreinte demande examen. Conserver les anciens résultats. Avant retrait des seuls produits temporaires, vérifier les dépendances, les preuves minimales, le verrou et les empreintes des originaux. Pour la pointe documentaire, assembler de nouveau et comparer avec TECH en isolant le reçu lié à la révision et ce dossier.

The summary checker requires both sets of binaries, targeted host logs, the R05 projection, private OEM replay and both detailed guest verdicts. Run the full readers first. Substitute the retained observation directory for `$Q` in the three replay commands to work without booting. Review differing measurements or hashes and retain earlier results. Check dependencies, minimal evidence, lock release and original hashes before removing only temporary products. For the documentation tip, assemble again and compare with TECH, accounting separately for the revision-bound receipt and this directory.
