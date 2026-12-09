# Reproduire et relire · Build and replay

[FR](README.md) · [EN](README.en.md) · [Préparation Q35 / Q35 prerequisites](../v025-ethernet-q35/reproduire.md) · [Retrait / Retirement](../v025-retrait-q35/reproduire.md)

## Entrées · Inputs

Utiliser des magasins locaux indépendants, les neuf fournisseurs fixés et les objets historiques auxiliaires du registre. BASE, TECH et OBS désignent des copies propres de NovaOS aux trois révisions ci-dessous. REPORT contient cette procédure. TOP est le parent physique de OS-build et OS-worktrees, REPOS celui des fournisseurs. Chemins absolus. Ne jamais écraser une campagne. Prévoir 18 Gio en sus des 30 Gio libres, contrôler à chaque phase. Aucun téléchargement. Garder les preuves privées hors Git.

Use independent local stores with the nine pinned suppliers and auxiliary registry objects. BASE, TECH and OBS are clean NovaOS copies at the revisions below. REPORT contains this procedure. TOP is the physical parent of OS-build and OS-worktrees, REPOS the supplier parent. Use absolute paths and fresh directories. Allow 18 GiB above the 30 GiB free floor and check each phase. No downloads. Keep private evidence outside Git.

Darwin ARM64 27.2.1, Rosetta x86_64, Rust/Cargo 1.99.1, LLVM objcopy 23.1.7, Python 3.15.2. LAB = Python 3.12.16 + virt-firmware 24.11. QEMU 11.1.4. LIM = Limine 10.8.5, SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`. Verrou Kernel / Kernel lock `f189e923b4bf9d23a481bce3112b2c867783be4320c07d7907dd473e7fc0886e`. Drivers `174893ddd5d3a3da840cde689c390239ab335adb98a2f138eb54fd3b0d8f192f`.

## Construction hors ligne · Offline build

Même session zsh. Conserver les sorties et les codes de retour. La recette de construction fixe ses propres options. La comparaison ELF porte sur les deux constructions locales. Les empreintes et compteurs observés peuvent dépendre des chemins, des outils et de l’ordonnancement.

Use one zsh session. Retain outputs and exit codes. The build recipe sets its own flags. ELF comparison uses both local builds. Observed hashes and counters may depend on paths, tools and scheduling.

```sh
set -eu
umask 077
: "${TOP:?}" "${REPOS:?}" "${BASE:?}" "${TECH:?}" "${OBS:?}" "${REPORT:?}" "${LAB:?}" "${LIM:?}"
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 PYTHONDONTWRITEBYTECODE=1
unset CARGO_TARGET_DIR
test "$(git -C "$BASE" rev-parse HEAD)" = ec9a0af9a8bf6279f7e7bdbb0a8d7c7e6c629140
test "$(git -C "$TECH" rev-parse HEAD)" = 84dbfe8e01d2b97d0dc24b96ab8adfc062c3fd75
test "$(git -C "$OBS" rev-parse HEAD)" = 242874fb8594bab51118a8a7699bd7c9a9d37acb
git -C "$OBS" diff --name-status HEAD^ HEAD
B="$TOP/OS-build/NovaOS/acq-20261209"
df -k "$TOP/OS-build"
mkdir "$B"
mkdir "$B/tmp" "$B/before"
export TMPDIR="$B/tmp" NOVAOS_TMPDIR="$B/tmp"
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
py=$(command -v python3)
S="$B/system"
D=novaOS/tests/vtd_natif
C=components/novacoreutils.py
Q="$B/OS-build/vtd-remise-materielle"
P=$REPOS
assemble() {
  "$py" -B "$1/$C" assemble "$P/NovaCoreUtils" "$S" \
    --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" \
    --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" \
    --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" \
    --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"
}
run() { (cd "$S" && "$py" -B "$C" run -- "$@"); }
assemble "$BASE"
run "$py" -B "$D/qualifier_froid.py"
mv "$S" "$B/products" "$B/cargo" "$B/OS-build" "$B/before/"
assemble "$TECH"
cp "$S/components/.novacoreutils.json" "$B/tech.json"
run "$py" -B "$D/qualifier_froid.py"
"$py" -B "$REPORT/../v025-fin-bail/comparer.py" "$B/before" "$B"
for a in aarch64 x86_64
do
  "$B/products/host/$a/validation" fin_bail --nocapture --test-threads=1
  run "$RUSTC" --edition=2024 --test --target "$a-apple-darwin" \
    novaOS/kernel/src/hardware/physical_dma/suivi_irq.rs -o "$B/products/host/$a/irq"
  "$B/products/host/$a/irq"
done
(cd "$S" && PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$TECH")
"$py" -B "$TECH/components/test_novakernel_successor.py" "$P/NovaKernel" "$B"
"$py" -B "$TECH/components/test_successor_chain.py" "$P/NovaKernel" "$P/NovaDrivers" "$B"
"$py" -B "$TECH/components/test_novacoreutils.py" "$P/NovaCoreUtils" "$B" \
  --novafs "$P/NovaFS" --novasdk "$P/NovaSDK" --novakernel "$P/NovaKernel" \
  --novadrivers "$P/NovaDrivers" --novashell "$P/NovaShell" --novanet "$P/NovaNet" \
  --novaauth "$P/NovaAuth" --novakeystore "$P/NovaKeyStore"
```

## Q35 uniquement · Q35 only

Appliquer le protocole permanent, y compris sur échec. Original inactif en lecture seule. La recette prend le verrou partagé pour la création, chaque accès et le retrait de sa copie unique. Vérifier les journaux de chaîne, PK, KEK, db, dbx et seules variations admises avant/après chaque démarrage. Contrôler retrait, libération, intégrité des originaux et absence de lecteur avant de réaffecter un répertoire privé. Arrêter en cas d’écart. Aucune autre VM, aucun support réel.

Apply the standing protocol even on failure. Inactive original read only. The recipe holds the shared lock for creation, each access and removal of its sole copy. Check chain logs, PK, KEK, db, dbx and permitted changes before and after each boot. Verify removal, lock release, originals and absence of readers before reusing a private directory. Stop on any mismatch. No other VM or physical media.

```sh
df -k "$B"
export CARGO_TARGET_DIR="$Q/cargo" NOVA_PROFIL_RETRAIT_Q35=retrait-oem
mkdir -p "$Q"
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
suivante() {
  test ! -e "$Q/inactif/admission.fd"
  test ! -e "$TOP/OS-worktrees/.qualification-utilitaires-exclusive.lock"
  test ! -e "$B/$1"
  test ! -e "$B/aux-$1"
  mv "$Q" "$B/$1"
  mv "$B/auxiliaires" "$B/aux-$1"
  mkdir "$Q"
  cp -R "$B/$1/cargo" "$Q/cargo"
  mv "$B/$1/limine" "$Q/limine"
  cmp "$B/products/q35" "$Q/cargo/$sub/novaos"
  df -k "$B"
}
run "$LAB" -B "$D/retrait_q35.py" acquits
"$LAB" -B "$S/$D/relire_acquits.py" "$Q"
"$LAB" -B "$S/$D/test_retrait_q35.py" --preuves "$Q"
suivante premier
unset NOVA_PROFIL_RETRAIT_Q35
run "$LAB" -B "$D/foundation_q35.py" campagne
"$LAB" -B "$S/$D/relire_foundation.py" "$Q" > "$B/relecture12.json"
cmp "$B/relecture12.json" "$Q/resultats.json"
suivante commun
mv "$S" "$B/system-tech"
assemble "$OBS"
cp "$S/components/.novacoreutils.json" "$B/observation.json"
(cd "$S/components" && "$py" -B - "$B/before/system/components/.novacoreutils.json" <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd().resolve()))
import novacoreutils as nc
ici = Path.cwd()
actuel = json.loads((ici / ".novacoreutils.json").read_bytes())
ancien = json.loads(Path(sys.argv[1]).read_bytes())
nc.validate(ici, actuel, False)
for piece in (ancien, dict(actuel, novaKernel=ancien["novaKernel"])):
    try:
        nc.validate(ici, piece, False)
    except ValueError as exc:
        if str(exc) != "Missing or wrong NovaKernel provenance":
            raise
        print(exc)
    else:
        raise AssertionError("ancien reçu admis")
PY
)
"$py" -B "$REPORT/provenance.py" "$OBS" "$B/tech.json" "$B/observation.json"
export NOVA_PROFIL_RETRAIT_Q35=retrait-oem
run "$LAB" -B "$D/retrait_q35.py" acquits
"$LAB" -B "$S/$D/test_retrait_q35.py" --preuves "$Q"
"$LAB" -B "$S/$D/test_acquits.py" "$Q"
"$LAB" -B "$REPORT/test_mesures.py"
"$LAB" -B "$REPORT/mesures.py" "$OBS" "$S" "$B/tech.json" "$B/observation.json" "$Q" "$B/commun"
(cd "$REPORT" && shasum -a 256 -c SHA256SUMS)
df -k "$B"
```

## Conservation · Retention

L’option acquits ajoute trois événements sur la seule copie privée vérifiée du banc. OBS conserve aussi la page QMP déjà lue. TECH reste nécessaire pour la première lecture limitée. Les deux reçus diffèrent aux références intégratrices et aux preuves Git correspondantes. Le contrôle relit chaque objet concerné avant comparaison des fournisseurs. La comparaison des assemblages TECH et OBS trouve seulement ces reçus et leurs sommes, plus les trois lecteurs ou collecteurs. Les 189 chemins système distincts de `novaos.d` concordent récursivement. Les 45 sorties de construction référencées sont conservées par empreinte. La pointe de rapport ajoute seulement ce dossier. Son propre reçu doit être vérifié à sa révision. Ne jamais substituer ce reçu à celui d’une exécution.

The acquits option adds three events only to the verified private harness copy. OBS also retains the page already read by QMP. TECH remains necessary for the limited first reading. The receipts differ in integrator references and corresponding Git evidence. The check rereads every affected object before comparing suppliers. TECH and OBS assemblies differ only in receipts and checksums plus three reader or collector files. All 189 distinct system paths in `novaos.d` match recursively. The 45 referenced build outputs are recorded by digest. The reporting tip adds only this directory. Check its receipt at its own revision. Never substitute it for an execution receipt.

Conserver en privé les reçus, outils, journaux de retrait, provenance, contrôles et captures nécessaires aux lecteurs, avec empreintes et reprise Git. Vérifier leur relecture avant nettoyage des seuls temporaires libérés, y compris les images reproductibles. Les sommes locales ne sont pas signées.

Privately retain receipts, tools, retirement logs, provenance, controls and captures needed by readers, with digests and Git recovery. Verify replay before removing only unused temporary files including reproducible images. Local checksums are unsigned.
