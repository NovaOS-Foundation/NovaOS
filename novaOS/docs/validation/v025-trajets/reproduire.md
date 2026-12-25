# Reproduire et relire · Build and replay

[FR](README.md) · [EN](README.en.md) · [Prérequis Q35 / Q35 prerequisites](../v025-ethernet-q35/reproduire.md)

## Entrées · Inputs

Conserver au moins 30 Gio disponibles pendant la campagne. Prévision initiale de 20 Gio temporaires, à réévaluer localement. / Keep at least 30 GiB free throughout. Reassess the initial 20 GiB temporary estimate locally.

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
bc1a2abefbf006430f8aac798aaaf66e64e1c4888e8778ccbcd817267a736522  qemu-system-aarch64
329c1bcdfa88d7933fe49b71d476419ded0424155aeb507b6fa328959e458fbd  xorriso
```

Les sources de comparaison sont facultatives pour construire. Pour les contrôler, lancer shasum -a 256 -c sur le chemin absolu de ../v025-isolation/sources.sha256 depuis le parent de linux et freebsd aux deux révisions de sources.md. / Comparison sources are optional for building. Verify the absolute path to ../v025-isolation/sources.sha256 from the parent of linux and freebsd at the two linked revisions.

## Hôtes, assemblage et cibles · Hosts, assembly and targets

```zsh
set -eu
umask 077
: "${TOP:?}" "${P:?}" "${BASE:?}" "${TECH:?}" "${R05:?}" "${OEM:?}" "${REPORT:?}" "${LAB:?}" "${LIM:?}" "${ID:?}"
[[ "$ID" = [a-zA-Z0-9]* && "$ID" != */* ]]
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 PYTHONDONTWRITEBYTECODE=1
unset CARGO_TARGET_DIR
test "$(git -C "$BASE" rev-parse HEAD)" = bb41d03f22790bd113c34818d0ddc0f7f8edc82f
test "$(git -C "$TECH" rev-parse HEAD)" = b6b03b4ab95e1e24880906137e027621703e6510
(cd "$REPORT" && shasum -a 256 -c SHA256SUMS)
B="$TOP/OS-build/NovaOS/$ID"
S="$B/system"
D=novaOS/tests/vtd_natif
Q="$B/OS-build/vtd-remise-materielle"
E="$B/evidence"
df -k "$TOP/OS-build"
# Estimation de ce passage / Estimate for this run. Maintain 30 GiB free throughout.
test "$(df -k "$TOP/OS-build" | awk 'END{print $4}')" -ge 52428800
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

## Rejeu intégré · Combined replay

RAPPORTS contient les quatre enregistrements binaires 5736, 5737, 5739, 5740. Contrôler leur origine et celle des entrées R05 et OEM dans les archives privées. Le test exige les deux paires identiques et leurs empreintes fixées. Cette recette regroupe à la dernière révision technique les opérations réparties entre les révisions du rapport. Les identifiants de reçu et les images dépendent du passage. Comparer les résultats et instruire toute différence de binaire ou de profil. Conserver les diagnostics de chaque étape. Les campagnes historiques restent à leurs révisions.

RAPPORTS contains the four private binary records above. Check provenance for all inputs. This replay runs the steps together at the last technical revision. Receipt IDs and image hashes may vary. Compare verdicts and review every binary or profile difference. Retain each step’s diagnostics. Keep historical runs at their recorded revisions.

Utiliser uniquement les deux magasins inactifs prescrits. Les recettes gèrent la copie unique par campagne sous verrou partagé, les contrôles PK, KEK, db, dbx et seules variations admises avant et après chaque démarrage, le retrait et la comparaison des originaux. Arrêter au premier écart. Vérifier aussi la libération en cas d’échec. Ne pas intervenir sur un verrou existant.

Only the prescribed inactive stores are allowed. Recipes manage one copy per campaign under the shared lock, protected database checks and permitted changes around every boot, removal and original integrity. Stop at any mismatch. Check release even on failure. Leave existing locks alone.

```zsh
: "${RAPPORTS:?}"
run "$py" -B "$F/test_decodeurs_observes.py"
run "$py" -B "$F/decodeurs_observes.py" "$RAPPORTS" "$B/products/host" > "$E/decodeurs.json"
cmp "$E/decodeurs.json" "$REPORT/../v025-isolation/decodeurs.json"
run "$py" -B "$F/trajets.py" "$RAPPORTS" "$B/products/host" > "$E/trajets.json"
cmp "$E/trajets.json" "$REPORT/trajets.json"
run "$py" -B "$F/construire_isolation.py"
df -k "$B"
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=isolation
mkdir -p "$Q" "$E/guest-banc" "$E/guest-arm" "$B/iso-done"
test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
run sh "$D/chargeur.sh" "$LIM" "$Q/limine"
run "$LAB" -B "$D/isolation_q35.py" campagne
cp "$Q"/retrait.json "$Q"/isolation/{controle.json,entrees.json,serie.log,qemu.log} "$E/guest-banc/"
"$LAB" -B "$S/$D/tester_isolation.py" "$E/guest-banc/serie.log"
test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
test ! -e "$Q/inactif/admission.fd"
mv "$Q" "$B/auxiliaires" "$B/iso-done/"
run "$LAB" -B "$D/isolation_arm.py" campagne "$LIM"
cp "$B/OS-build/iso-arm/"{controle.json,serie.log,qemu.log} "$E/guest-arm/"
"$LAB" -B "$S/$D/tester_isolation.py" "$E/guest-arm/serie.log" EL0
test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
mkdir -p "$Q"
(cd "$S/$D" && "$LAB" -B - "$B" <<'PY'
from pathlib import Path
import sys
from tester_implantation_isolation import lire
b=Path(sys.argv[1])
a,c=[lire(x,"isolation","partage-vtd") for x in (b/"before",b)]
if a!=c:raise ValueError("Changement 82574L")
print("Implantations identiques et huit refus")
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
"$py" -B "$REPORT/verifier.py" "$B" "$E" "$RAPPORTS" "$OEM" > "$E/mesures.json"
df -k "$B"
```

Le dernier lecteur filtre les résultats après les contrôles complets. Il exige les deux constructions pour comparer les segments chargés. Pour la relecture seule, les lecteurs de séries et de retrait utilisent les traces privées conservées avec le profil indiqué. Comparer mesures.json au relevé fourni, notamment les générations, retenues et refus, sans exiger une nouvelle image identique par construction. Une implantation inconnue reste bloquante. Vérifier les empreintes des preuves minimales et leur reprise, les lecteurs, processus, dépendances des images et le verrou avant de retirer uniquement les temporaires de ce passage. Mesurer l’espace final.

The last reader filters results after full checks. Both builds are required for loaded segment comparison. Serial and withdrawal readers can replay the retained private traces under the stated profile. Compare measurements including generations, retention and refusals. A fresh image can differ. An unknown layout still blocks acceptance. Verify minimal evidence hashes and recovery, readers, processes, image dependencies and lock release before removing only this run’s temporary products. Record final free space.

## Portée de la comparaison · Comparison scope

Le reçu change avec la pointe. À la révision du rapport, refaire l’assemblage dans un emplacement neuf, contrôler son reçu et le registre, vérifier que le diff depuis la révision technique est limité à ce dossier, puis comparer les octets et modes assemblés hors dossier et couple reçu/somme. Relier les champs historiques du reçu aux objets Git de chaque révision avant de comparer les champs invariants. Ne jamais substituer le nouveau reçu à celui d’une exécution antérieure.

Receipts bind the exact revision. Assemble the report revision separately, check its receipt and registry, require a report-only diff and compare assembled bytes and modes outside this directory and the receipt/checksum pair. Bind historical receipt fields to their respective Git objects before comparing invariant fields. Keep each run's own receipt.
