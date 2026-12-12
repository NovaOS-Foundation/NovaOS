# Reproduction · Reproduction procedure

## Relire la réception conservée / Check the archived run

Employer le Python 3 local et les preuves privées du mandat. Ces deux commandes ne démarrent aucune VM. Les douze identifiants QMP sont propres aux douze démarrages archivés. Une nouvelle exécution reçoit de nouveaux identifiants et un nouveau manifeste.

```zsh
set -eu
set -o pipefail
R=novaOS/docs/validation/v025-voisin-autonome
a=../../../OS-archives/v025-voisin-autonome-1212
(cd "$R" && shasum -a 256 -c SHA256SUMS)
(cd "$a" && shasum -a 256 -c MANIFESTE >/dev/null)
python3 -B "$R/verifier.py" "$a" | cmp - "$R/resultats.json"
python3 -B "$R/contre_epreuves.py" "$a" | cmp - "$a/contre-finale"
```

The verifier correlates the exact embedded actor, ELF and EFI hashes, statement of handoff, node attachment, request and reply, 512 DMA bytes, submission/completion structures, remapping trace and the terminal kernel decision. The negative reader tests alter copies in memory. The original measurements remain available for independent checks.

## Rejouer le profil hybride / Run the private hybrid profile

Depuis le dépôt canonique NovaOS, fournir les outils locaux et le magasin Q35 inactif prévus par la recette des anneaux invités. Choisir un identifiant de travail et une archive vides dans les emplacements du projet. Les variables `LAB` et `LIM` désignent le Python qualifié du banc et l’archive locale Limine 10.8.5. Le script d’environnement vérifie les outils. Les compilations sur un autre chemin ont leurs propres empreintes.

```zsh
export LOT=voisin-autonome-reproduction
export ARCHIVE="$PWD/../../../OS-archives/$LOT"
ARCHIVE=$(cd "${ARCHIVE:h}" && pwd -P)/"${ARCHIVE:t}"
export ARCHIVE
: ${LAB:?Python du laboratoire} ${LIM:?archive locale Limine 10.8.5}
export LAB LIM
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$b" && ! -e "$a" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build" "$a/elf-1" "$a/elf-2"
controle
assemble 9ec569f8de2ca60ee2ccec60bbbf471fa2a57c46 "$S"
cp "$S/components/.novacoreutils.json" "$a/provenance-2.json"
(cd "$S"; "$py" -B components/novacoreutils.py check; shasum -a 256 components/*.lock.json)
acteur="$t/OS-archives/v025-quatre-blocs-1212/elf-2/acteur.elf"
cp "$acteur" "$a/elf-1/acteur.elf"
mkdir "$Q"
run sh "$V/chargeur.sh" "$LIM" "$Q/limine"
E=novaOS/tests/efi_cooperation
for mode in nvme ahci; do
    espace; controle
    run "$LAB" -B "$E/voisin_autonome.py" "$mode" construire "$acteur"
    cp "$b/OS-build/hybride_$mode.json" "$a/elf-2/$mode.json"
    cp "$b/OS-build/construction-hybride_$mode/kernel" "$a/elf-2/$mode.elf"
    (cd "$S"; shasum -a 256 "$E"/*.py components/.novacoreutils.json \
      "$b/OS-build/hybride_$mode-3.efi" "$a/elf-2/$mode.elf" "$acteur") >"$a/fige-$mode"
    controle
    (cd "$S"; shasum -a 256 -c "$a/fige-$mode")
    run "$LAB" -B "$E/voisin_autonome.py" "$mode" nacmpf
    controle
    (cd "$S"; shasum -a 256 -c "$a/fige-$mode")
    d="$b/OS-build/hybride_$mode-nacmpf"
    [[ ! -e "$d/inactif/admission.fd" ]]
    mkdir "$a/final-$mode"
    cp "$d/controle.json" "$a/final-$mode/"
    for n in 0 1 2 3 4 5; do
        mkdir "$a/final-$mode/$n"
        cp "$d/$n"/{trace,serie.log,qemu.log,unite.log,mesure-*.json} "$a/final-$mode/$n/"
    done
    for n in 0 2; do
        dd if="$d/$n/temoin.raw" of="$a/final-$mode/$n/lba14-source.bin" bs=512 skip=14 count=1
    done
done
"$py" -B "$O/novaOS/docs/validation/v025-voisin-autonome/verifier.py" "$a"
"$py" -B "$O/novaOS/docs/validation/v025-voisin-autonome/contre_epreuves.py" "$a"
```

`n a c m p f` selects nominal, omitted third submission, final byte corrupted in LBA 14, withheld QMP measurement, replay of the preceding measurement and measurement of the reserved volume. The original PCIe 2 nominal uses `suite.py nvme n` or `suite.py ahci n` after building its own `suite` images. Its two data reads remain at LBAs 13 and 14. These separate images do not contain the hybrid network actor.

Après chaque démarrage, vérifier les bases PK/KEK/db/dbx et la chaîne des magasins dans `controle.json`. En cas d’interruption, conserver l’erreur, vérifier le retrait de la copie et le verrou avant toute reprise. Archiver les ELF qualifiés, leurs métadonnées et les observations nécessaires. Vérifier leurs empreintes et les dépendances des images avant de retirer les temporaires de ce seul chantier. Les scripts et journaux de clôture de la mesure initiale sont conservés dans son archive privée.
