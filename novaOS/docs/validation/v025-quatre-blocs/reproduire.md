# Recette · Reproduction

## Réception hors ligne · Offline verification

Depuis le dépôt canonique NovaOS, désigner avec `ARCHIVE` l’archive privée `OS-archives/v025-quatre-blocs-1212`. Le lecteur contrôle chaque chargeur enrôlé, le noyau chargé, son acteur incorporé, les paramètres Q35, les marqueurs de processus, les soldes, les scénarios exacts et les reçus de fermeture. Les cas altérés sont construits en mémoire. Reading these records runs no VM and does not access firmware.

```zsh
set -eu
set -o pipefail
: ${ARCHIVE:?}
R=novaOS/docs/validation/v025-quatre-blocs
(cd "$R" && shasum -a 256 -c SHA256SUMS)
(cd "$ARCHIVE" && shasum -a 256 -c MANIFESTE)
for n in 1 2; do
  python3 -B "$R/verifier.py" "$ARCHIVE" "$n" | cmp - "$ARCHIVE/reception-$n.json"
done
python3 -B - "$R/resultats.json" "$ARCHIVE" <<'PY'
from pathlib import Path
import hashlib, json, sys
p, a = map(Path, sys.argv[1:])
r = json.loads(p.read_bytes())
for n, candidat in enumerate(r["q35"], 1):
    trace = (a / f"reception-{n}.json").read_bytes()
    assert hashlib.sha256(trace).hexdigest() == candidat["sha256_reception"]
    assert candidat["produits"] == json.loads(trace)["produits"]
for nom, signe in r["hotes"].items():
    assert hashlib.sha256((a / "hotes" / nom).read_bytes()).hexdigest() == signe
PY
```

## Assemblage et essais · Build and test

Employer le Mac de laboratoire, les dépôts Foundation locaux aux révisions indiquées, les outils identifiés par `outils.sha256`, une nouvelle archive privée et une cible vide sous `OS-build/NovaOS`. `LAB` désigne le Python qualifié du banc et `LIM` son archive Limine identifiée. La source locale de `env.zsh` vérifie les outils avant emploi. Les relectures des produits anciens se font depuis les archives d’origine. Un ELF reconstruit reçoit sa propre empreinte. Les commandes suivantes tournent dans le même shell zsh.

```zsh
set -eu
set -o pipefail
umask 077
: ${LOT:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT ARCHIVE LAB LIM
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
R=novaOS/docs/validation/v025-quatre-blocs
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
controle
construire() {
  local numero=$1 revision=$2 verrou digest
  print -r -- "$revision" >"$a/mesure-$numero"
  for verrou in components/*.lock.json; do
    digest=$(git show "$revision:$verrou" | shasum -a 256 | cut -d' ' -f1)
    print -r -- "$digest  $verrou"
  done >"$a/locks-$numero"
  [[ $(wc -l <"$a/locks-$numero") -eq 9 ]]
  zsh novaOS/docs/validation/v025-titulaire-invite/construire.zsh "$numero"
}
construire 1 07bdf59a451d6040dd0fde08abc1c1c35bf0a533
S="$b/composition-1"
run "$py" -B "$F/hotes.py" "$b/OS-build/hotes-finaux"
run "$py" -B "$V/reservation.py" "$b/OS-build/reservation-finale"
for cpu in aarch64 x86_64; do
  mode=arm64
  [[ "$cpu" == x86_64 ]] && mode=x86_64
  run "$RUSTC" --edition 2024 --test -D warnings --target "$cpu-apple-darwin" \
      novaOS/boot/diagnostic-5u/lib.rs -o "$b/vtd-$cpu"
  /usr/bin/arch "-$mode" "$b/vtd-$cpu" --test-threads=1
done
(cd "$S"; PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$O")
cas=()
for profil in trames avis mort-avis ferme-avis wait-avis relecture; do
  cas+=("$profil-tgp" "$profil-alx")
done
zsh novaOS/docs/validation/v025-avis-oem-invite/campagne.zsh 1 q35-final "${cas[@]}"
S="$b/system"
conserver() {
  local numero=$1 dossier=$2 premier=$3 stage essai
  cp "$Q/$premier/stage/NOVAOS.ELF" "$a/elf-$numero/NOVAOS.ELF"
  for stage in "$Q"/*/stage; do
    essai=${stage:h:t}
    cmp "$a/elf-$numero/NOVAOS.ELF" "$stage/NOVAOS.ELF"
    cp "$stage/BOOTX64.EFI" "$a/$dossier/$essai/BOOTX64.EFI"
  done
  "$py" -B "$R/verifier.py" "$a" "$numero" >"$a/reception-$numero.json"
}
conserver 1 q35-final trames-tgp
controle
[[ ! -e "$Q/inactif/admission.fd" ]]
mkdir "$b/campagne-1-terminee"
mv "$Q" "$b/auxiliaires" "$S" "$b/campagne-1-terminee/"
construire 2 f81e2080ec302504aa7c81ccf00f80c838494735
cmp "$a/elf-1/acteur.elf" "$a/elf-2/acteur.elf"
zsh "$R/intercale.zsh" 2 q35-intercale
conserver 2 q35-intercale intercale-meme-alx
controle
```

La vérification de séparation utilise le script historique `v025-titulaire-invite/separation.zsh` avec son unique référence d’entrée `elf-2/novaos` ajustée à `elf-1/novaos` pour la première série. La copie exacte et son empreinte sont dans l’archive. Les fichiers `comparaison-base-1.json` et `comparaison-1-2.json` sont produits par `v025-reception-elf/analyser.py::comparer` sur les trois ELF originaux de chaque paire. Le lecteur hors ligne ne requiert aucun fichier d’OS-build.

Chaque lancement emploie la copie inactive autorisée sous verrou partagé. Le reçu contrôle PK/KEK/db/dbx à chaque démarrage, vérifie les originaux et la suppression de la copie. Conserver les produits mesurés et les journaux avant retrait des intermédiaires. Le contrôle des dépendances couvre lecteurs, chemins suspendus, UTM, liens et images QCOW. La mesure d’espace utilise `df -k`, avec 1 Gio = 1 048 576 Kio.

Each reconstruction starts in fresh private directories. Run the host suites on candidate 1, the twelve paired scenarios on its exact ELF, then the two ordered ALX arrivals on candidate 2. Compare each new product against its recorded digest before reusing prior evidence. The archived reports identify the ordinary kernels checked by compilation and analysis. Preserve the evidence and verify firmware, users of the working directory and backing-file dependencies before removing temporary images.
