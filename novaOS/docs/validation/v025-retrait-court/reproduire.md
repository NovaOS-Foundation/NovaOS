# Rejouer le retrait court / Reproduce short retirement

[Français](README.md) · [English](README.en.md) · [Identité / Identity](identite.json) · [Recette / Recipe](qualifier.zsh)

| Entrée / Input | Révision / Revision |
|---|---|
| NovaOS témoin / baseline | `4b307a6948dae42571501a4c2dffb51823e51c05` |
| NovaOS mesuré / executed | `090d901398551bf3b6d3c37ad272154c11c22d5b`, arbre / tree `3fc460523079f8e9377b76a5d6a644df8cad364b` |
| NovaDrivers témoin / baseline | `66ba20d51eabd7b7817a426c7fa557863551609b` |
| NovaDrivers mesuré / executed | `1f06b218a384a04feb01ea3ddfb92acab393b17d` |
| NovaKernel | `22104022e1666f8262b17a5d2ddda0817c0caaf4` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Le commit de ce dossier ajoute les lecteurs, la recette et les preuves après la mesure. Lancer depuis cet état de NovaOS avec les neuf magasins voisins, les objets historiques de l'intégrateur et les deux inventaires privés existants. Chemins physiques. macOS 27.2.1 ARM64 avec Rosetta, Python 3.15.3 et Rust stable 1.99.1 déjà présents, cibles Darwin ARM64/x86_64 et bare metal des deux ISA. Aucun téléchargement, firmware ou matériel. Prévoir au moins 40 Gio disponibles au départ pour conserver la réserve de 30 Gio. Choisir deux emplacements neufs, surveiller l'espace, conserver les preuves en privé. Ne jamais substituer une collecte aux entrées absentes.

The commit containing this directory adds readers, recipe and evidence after measurement. Run from that NovaOS state with the nine sibling repositories, historical integrator objects and both existing private inventories. Use physical paths. The above macOS, Rosetta, Python and Rust tools and both Darwin and bare targets must already be present. No download, firmware or hardware. Start with at least 40 GiB free to preserve the 30 GiB reserve. Use fresh destinations, monitor space and keep evidence private. Missing inputs leave the corresponding tests unverified.

```zsh
set -eu
set -o pipefail
cd -P .
T=$(cd ../../.. && pwd -P)
J=novaOS/docs/validation/v025-retrait-court
(cd "$J" && shasum -a 256 -c SHA256SUMS)
export LOT=court-rejeu-01
export ARCHIVE="$T/OS-archives/$LOT"
export OEM="$T/OS-archives/inventaires-vtd-20261201"
export RAPPORTS="$T/OS-archives/v025-courtier-passif/physique/rapports"
zsh "$J/qualifier.zsh"
```

Vérifier le succès de chaque étape. Le témoin utilise une copie Git locale indépendante. Le premier essai depuis le verrou successeur a été refusé comme prévu. Le premier comparateur exigeait à tort des reçus identiques hors Drivers et intégrateur. NovaNet référence les deux, NovaAuth et NovaKeyStore portent aussi des preuves de la racine Git. Une première vérification du hachage Git a écrit le séparateur NUL comme texte. Après correction, chaque assemblage est contrôlé avec ses propres preuves, la racine est vérifiée et chaque écart de fichier est limité nominativement. La recette regroupe les étapes exécutées avec reprise à ces contrôles. Les deux erreurs Git de lecture dans les tests de chaîne correspondent aux objets volontairement absents des copies de test. Vérifier le succès final des deux tests.

Check every exit status. Baseline assembly uses an independent local Git copy. Attempting it under the successor lock was rejected as intended. The initial comparison incorrectly required identical receipts outside Drivers and the integrator. NovaNet binds both and NovaAuth and NovaKeyStore also carry Git root evidence. The first Git hash check encoded the NUL separator as text. After correction each assembly is checked with its own proofs, the root is verified and all file differences are individually constrained. The recipe consolidates steps executed with restarts at these checks. Two Git read errors in the chain tests concern deliberately missing fixture objects. Require both tests to finish successfully.

## Relecture / Readback

Dans le même shell avant nettoyage. Pour une relecture ultérieure, recréer l’assemblage mesuré et viser l’archive conservée. / Use the same shell before cleanup. For a later readback, recreate the measured assembly and point to the retained archive.

```zsh
S="$T/OS-build/NovaOS/$LOT/system"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$S/novaOS/tests/ethernet_v1"
cmp "$J/identite.json" "$ARCHIVE/identite.json"
python3 -B "$J/relire.py" "$ARCHIVE" | cmp - "$ARCHIVE/resultats.json"
python3 -B "$S/novaOS/tests/ethernet_pci/nv25/relire_lot.py" "$ARCHIVE/nv25.zip"
python3 -B - "$J/resultats.json" "$ARCHIVE/resultats.json" <<'PY'
import json, sys
a, b = [json.load(open(p)) for p in sys.argv[1:]]
for k in ("revision", "drivers", "historiques_par_hote", "decisions", "observations"):
    if a[k] != b[k]:
        raise SystemExit(k)
for cpu in ("aarch64", "x86_64"):
    h = b["hotes"][cpu]
    if (h["refus_lecture"], h["historique"]["refus_lecture"]) != (21, 13):
        raise SystemExit(cpu)
PY
```

Les durées, chemins de compilation et défis aléatoires peuvent modifier les empreintes des journaux, exécutables ou échanges entre campagnes. Les comparer dans leur campagne. Le lecteur historique doit retrouver les 103 décisions du lot 7, empreinte de leur liste JSON triée dans le lecteur courant. Les résumés publics omettent les données privées. Après vérification des empreintes, des lecteurs et des dépendances, retirer uniquement le répertoire de construction propre au rejeu.

Timings, build paths and random challenges can change log, executable or exchange hashes between runs. Check those within each run. The historical reader must recover the 103 lot 7 decisions, pinned by their sorted JSON list digest in the current reader. Public summaries omit private data. After verifying hashes, consumers and dependencies, remove only the dedicated replay build directory.
