#!/bin/zsh
# SPDX-License-Identifier: MIT
# Lancer par components/novacoreutils.py run dans la projection contrôlée.
# Run under the controlled assembly, using local sources only.
set -eu
set -o pipefail
umask 077
[[ $# == 2 && -f components/.novacoreutils.json && -f "$1" && "$1" == /* && "$2" == /* ]]
pages=$1
parent=$(cd -P -- "${2:h}" && pwd -P)
sortie=$parent/${2:t}
[[ "$parent/" == */OS-build/* && ! -e "$sortie" && ! -L "$sortie" ]]
espace_roles() {
    df -k "$parent"
    [[ $(df -k "$parent" | awk 'END { print $4 }') -ge 33554432 ]]
}
espace_roles
mkdir "$sortie"
mkdir "$sortie/tmp"
export TMPDIR="$sortie/tmp" RUSTUP_TOOLCHAIN=stable RUSTUP_AUTO_INSTALL=0 CARGO_NET_OFFLINE=true
export CARGO_PROFILE_TEST_STRIP=none CARGO_PROFILE_DEV_STRIP=none
compilateur=$(rustup which --toolchain stable rustc)
"$compilateur" -vV
v=novaOS/tests/vtd_natif
t=novaOS/boot/passif-cible
F="$PWD/$t/transport.rs"
base=(--offline --locked --manifest-path "$t/Cargo.toml" --target-dir "$sortie/cibles")
# Contre-épreuves de durée et d'opacité / Lifetime and opacity checks
cat > "$sortie/entree.rs" <<RS
#[path = "$F"]
#[allow(dead_code)]
mod transport;
RS
for faute in fuite melange emprunt debug conversion; do
    cat "$sortie/entree.rs" > "$sortie/$faute.rs"
    echo "use transport::*;" >> "$sortie/$faute.rs"
done
cat >> "$sortie/fuite.rs" <<'RS'
fn fuite() -> Option<Id<'static>> { relever(|r| r.id_fictif(7)) }
RS
cat >> "$sortie/melange.rs" <<'RS'
fn confondre() -> bool { relever(|r| relever(|s| r.id_fictif(7) == s.id_fictif(7))) }
RS
cat >> "$sortie/emprunt.rs" <<'RS'
struct Archive<'r>(Option<Liste<'r,'r>>);
impl<'r> Observateur<'r> for Archive<'r> {
    fn lire(&mut self, l:Liste<'_, 'r>) { self.0 = Some(l); }
}
RS
cat >> "$sortie/debug.rs" <<'RS'
fn publier() { relever(|r| println!("{:?}", r.id_fictif(7))); }
RS
cat >> "$sortie/conversion.rs" <<'RS'
fn extraire() -> usize { relever(|r| r.id_fictif(7).unwrap().0.get()) }
RS
for isa in arm64 x86_64; do
    espace_roles
    cpu=$isa
    [[ "$isa" != arm64 ]] || cpu=aarch64
    target=$cpu-apple-darwin
    d="$sortie/$isa"
    mkdir "$d"
    cargo test "${base[@]}" --lib --target "$target" -- --test-threads=1
    cargo build "${base[@]}" --lib --target "$target"
    dep="$sortie/cibles/$target/debug/deps"
    lib=("$dep"/libnovapassif-*.rlib)
    efi=("$dep"/libr_efi-*.rlib)
    [[ $#lib == 1 && $#efi == 1 ]]
    opts=(--edition=2024 -Coverflow-checks=yes --target "$target" -L "dependency=$dep"
          --extern "novapassif=$lib[1]" --extern "r_efi=$efi[1]")
    "$compilateur" -D warnings "${opts[@]}" "$v/p25_roles.rs" -o "$d/sonde"
    "$compilateur" -D warnings "${opts[@]}" --test "$v/p25_roles.rs" -o "$d/tests"
    for bin in sonde tests; do lipo -verify_arch "$isa" "$d/$bin"; done
    /usr/bin/arch "-$isa" "$d/tests" --test-threads=1 --nocapture
    for faute in fuite melange emprunt debug conversion; do
        if "$compilateur" --emit=metadata --crate-type=lib "$sortie/$faute.rs" $opts -o "$d/$faute.rmeta" >"$d/$faute.log" 2>&1; then
            echo "Compilation inattendue $faute"
            exit 1
        fi
        case "$faute" in
            fuite|melange|emprunt) grep -E 'lifetime may not live long enough|escapes|does not live long enough' "$d/$faute.log" ;;
            debug) grep -F 'E0277' "$d/$faute.log" ;;
            conversion) grep -F 'E0616' "$d/$faute.log" ;;
        esac
    done
    lance=(/usr/bin/arch "-$isa" /usr/bin/python3 -B)
    params=(--pages "$pages" --sonde "$d/sonde")
    "${lance[@]}" "$v/p25_roles.py" "${params[@]}" > "$d/resultats.json"
    "${lance[@]}" "$v/p25_roles.py" "${params[@]}" --prive > "$d/prive.json"
    "${lance[@]}" -O "$v/p25_roles.py" "${params[@]}" | cmp - "$d/resultats.json"
    "${lance[@]}" "$v/test_p25_roles.py" "${params[@]}"
    (cd "$d" && shasum -a 256 sonde tests prive.json resultats.json)
done
for rapport in prive.json resultats.json; do
    cmp "$sortie/arm64/$rapport" "$sortie/x86_64/$rapport"
done
espace_roles
# Vérification de types uniquement / Type checking only
cargo check "${base[@]}" --release --bins --target x86_64-unknown-uefi
print 'Rôles PCI ARM64 et Rosetta concordants'
