# Reproduire la réception / Reproduce the acceptance review

11 décembre 2026 · [FR](README.md) · [EN](README.en.md)

## Relecture hors ligne / Offline verification

Racine de l'intégrateur NovaOS, NovaKernel voisin avec les deux révisions historiques, Python sans optimisation, LLVM 23.1.7. Définir les trois chemins absolus privés en lecture seule. La relecture ne démarre aucune VM. Les fichiers sensibles et les ELF restent hors Git.

Run at the NovaOS repository root with the adjacent NovaKernel repository holding both revisions, unoptimized Python and LLVM 23.1.7. Set three absolute, read-only private evidence paths. No VM is required. Private logs and binaries stay outside Git.

| Variable | OS-archives | Contenu / Contents |
|---|---|---|
| HIST | v025-reception-elf-1211 | A |
| FIN | v025-finprog-1211 | C initial |
| PREUVES | v025-reception-finprog-1211 | B, C, NET4, contrôles et traces / checks and logs |

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${PREUVES:?} ${HIST:?} ${FIN:?}
(cd novaOS/docs/validation/v025-reception-retrait; shasum -a 256 -c SHA256SUMS)
(cd "$PREUVES"
 echo '79e3b58cdf71371501783e26ed16b3ebd9432a9f21493da30e3767d65fb4d4cc  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c FIN.sha256
 shasum -a 256 -c MANIFESTE)
set -eu
set -o pipefail
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=file PYTHONDONTWRITEBYTECODE=1
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
: ${PREUVES:?} ${HIST:?} ${FIN:?}
v=novaOS/docs/validation
D=$v/v025-reception-retrait
R=$v/v025-reception-elf
J=$v/v025-retrait-programme
py=/opt/homebrew/bin/python3
A=$HIST/candidatBuild
B=$PREUVES/corrigeBuild
C=$PREUVES/candidatBuild
(cd "$PREUVES"; shasum -a 256 -c net4-produits.sha256)
cmp "$R/analyser.py" "$PREUVES/analyser.py"
cmp "$D/modele.py" "$PREUVES/modele.py"
"$py" -B - "$R/attribuer.py" "$PREUVES/attribuer-fin.py" <<'PY' | cmp - "$D/attribuer.patch"
import difflib, pathlib, sys
x,y = (pathlib.Path(p).read_text().splitlines(True) for p in sys.argv[1:])
sys.stdout.writelines(difflib.unified_diff(x,y,"attribuer.py","attribuer.py",n=0))
PY
cmp "$J/segments.json" "$PREUVES/archives.json"
cmp "$D/commun.json" "$PREUVES/produits.json"
"$py" -B "$R/analyser.py" "$A" "$B" "$FIN/produits.json" | cmp - "$D/chemin.json"
"$py" -B "$R/analyser.py" "$B" "$C" "$D/commun.json" | cmp - "$D/compare.json"
"$py" -B "$J/incorpores.py" "$A" "$B" "$D/chemin.json" | cmp - "$D/chemin-inc.json"
"$py" -B "$J/incorpores.py" "$B" "$C" "$D/compare.json" | cmp - "$D/commun-inc.json"
"$py" -B "$D/modele.py" "$A" "$B" "$PREUVES/attribuer-fin.py" | cmp - "$D/modele.json"
"$py" -B "$PREUVES/attribuer-fin.py" "$PREUVES" ../NovaKernel | cmp - "$D/attribution3.json"
"$py" -B "$D/verifier.py" "$PREUVES" "$A" ../NovaKernel
"$py" -B "$PREUVES/mesurer.py" "$PREUVES" | cmp - "$D/mesures.json"
```

[Lecteur antérieur](../v025-reception-elf/attribuer.py) et [diff ciblé](attribuer.patch). Le diff sans contexte appliqué à une copie privée redonne attribuer-fin.py. La comparaison directe du diff avec la version contextuelle privée échouait à la ligne 3. La recette vérifie sa génération sans contexte. Le décodage exige les 7 019 instructions du modèle, la table de 89 cibles contiguës et les déplacements attendus par symbole dans les deux diagnostics. Le lecteur est spécifique à ce couple. Dans chemin.json, les indicateurs historiques comparent aux références A et C, pas à B. Utiliser les empreintes des fichiers et les intervalles détaillés.

The zero-context patch on a private copy reproduces attribuer-fin.py. Comparing two diff formats directly failed at line 3. This recipe regenerates the zero-context version. The reader checks short addresses, all 7,019 model instructions, both 89-target tables and symbol-relative destinations for this specific pair. In chemin.json historical flags refer to A and C rather than B. Use full hashes and ranges.

## Reconstruction et rejeu séparés / Separate rebuild and replay

Utiliser uniquement le laboratoire autorisé, les [entrées locales](../v025-programmation-oem/reproduire.md) et les [outils figés](../v025-pcie-autonome/outils.sha256). Nouvelle archive vide, emplacement historique libre et mêmes chemins absolus. Ne jamais viser une archive antérieure. Prévoir 15 Gio et maintenir 30 Gio libres. Le garde du lanceur impose au moins 50 Gio disponibles au contrôle. À la première divergence, garder le nouveau résultat séparément et suspendre l'attribution.

Use the authorized lab with pinned local inputs only. Use a fresh archive and an unused historical build location. Budget 15 GiB, keep 30 GiB free and pass the launcher's 50 GiB free-space guard. Preserve a new mismatch separately and stop attribution.

```zsh
: ${TOP:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?} ${OEM:?} ${RAPPORTS:?}
export TOP ARCHIVE LAB LIM OEM RAPPORTS LOT=finprog-v025-1211
I=$v/v025-anneaux-invites
Q7=$v/v025-liaison-remise
Q8=$v/v025-reservation-oem
Q13=$v/v025-reception-elf
Q14=$v/v025-retrait-programme
source "$I/env.zsh"
hist=$HIST
fin=$FIN
r1=71ef01bc2332e98efe9422043973636f9819fe10
oc=9795759833984b54972a5c4169b0a060ad2d6d24
[[ "$fin" = "$t/OS-archives/v025-finprog-1211" ]]
[[ ! -e "$a" && ! -L "$a" ]]
for s in '' -net4 -smp -stockage; do [[ ! -e "$b$s" && ! -L "$b$s" ]]; done
git diff --exit-code "$oc" -- components novaOS/tests
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
cp -pR "$FIN/candidatBuild" "$a/candidatBuild"
for n in rejeu.zsh lecture.py invite.zsh smp.zsh selection.py stockage2.zsh temoins.py mesurer.py campagne.zsh; do
 cp "$PREUVES/$n" "$a/$n"
 cmp "$PREUVES/$n" "$a/$n"
done
shasum -a 256 "$a"/{rejeu.zsh,lecture.py,invite.zsh,smp.zsh,selection.py,stockage2.zsh,temoins.py,mesurer.py,campagne.zsh} "$Q7/construire.zsh" "$I/env.zsh" "$Q13/"{analyser,attribuer}.py "$Q8/elf.py" "$Q14/incorpores.py" >"$a/lanceurs"
date;espace;controle
git init -q "$b/integrateur"
git -C "$b/integrateur" -c protocol.file.allow=always fetch -q --no-tags --depth=1 "$O" "$r1"
git -C "$b/integrateur" restore --source="$r1" --staged --worktree -- components
git -C "$b/integrateur" diff --exit-code "$r1" -- components
for phase in avant apres;do
 if [[ $phase == avant ]];then r=$r1;src=$b/temoin;ref=recu-avant.json;pair=$hist;else r=$oc;src=$b/system;ref=recu.json;pair=$fin;fi
 (if [[ $phase == avant ]];then cd "$b/integrateur";fi; assemble "$r" "$src") >"$a/assemblage-$phase"
 cp "$src/components/.novacoreutils.json" "$a/$ref"
 cmp "$a/$ref" "$pair/recu.json"
 (cd "$src";"$py" -B components/novacoreutils.py check) >"$a/check-$phase" 2>&1
 shasum -a 256 "$src"/components/*.lock.json >"$a/verrous-$phase"
 shasum -a 256 -c "$a/lanceurs" >"$a/fige-$phase"
 zsh "$Q7/construire.zsh" "$phase" || { tail -7 "$a/build-$phase" |cut -c1-160; exit 1; }
 du -sk "$b";date;controle
done
"$py" -B "$Q8/elf.py" "$b" >"$a/produits.json"
"$py" -B "$Q13/analyser.py" "$b/corrigeBuild" "$b/candidatBuild" "$fin/produits.json" >"$a/segments.json"
"$py" -B "$Q14/incorpores.py" "$b/corrigeBuild" "$b/candidatBuild" "$a/segments.json" >"$a/commun-inc.json"
for n in products/{arm,arm.stripped,x86,x86.stripped,q35,q35.stripped,modele.elf} OS-build/passif/{live-admission-a8,photo-decodeurs}{,.stripped};do cmp "$b/candidatBuild/$n" "$a/candidatBuild/$n";cmp "$b/candidatBuild/$n" "$fin/candidatBuild/$n";done
shasum -a 256 -c "$a/lanceurs" |tail -2
date;du -sk "$b" "$a";df -k .
cmp "$a/produits.json" "$PREUVES/commun.json"
cp "$PREUVES/commun.json" "$a/commun.json"
zsh "$a/campagne.zsh"
```

Le dernier appel enchaîne rejeu, invite, smp et stockage2. Contrôler les entrées, les soldes et les refus avec [mesures.json](mesures.json). Les dates, séries, délais et nombres d'IRQ peuvent varier. Les trois rôles sont la comparaison de provenance A/B/C, le rattachement des ELF chargés aux démarrages et l'identification des acteurs NET4. Conserver les produits exacts jusqu'à décision de retrait après relecture indépendante de ces preuves. Aucun disque de VM permanent. Vérifier les originaux, la suppression des copies inactives, les journaux de verrou, les lecteurs, les liens, les configurations et chaînes QCOW avant de retirer les seuls intermédiaires propres à cette exécution.

The final call runs the five Ethernet cases, NET4, ordinary kernels and three storage/long-suite profiles in sequence. Compare inputs, balances and refusals against the recorded results. Dates, serial logs, IRQ counts and delays can vary. Preserve exact A/B/C products for provenance and guest attribution and NET4 products for actor identification until independent review and approved disposal. Keep no VM disks. Check firmware originals, temporary store removal, lock receipts, consumers, links, configurations and QCOW dependencies before removing this run's intermediates.
