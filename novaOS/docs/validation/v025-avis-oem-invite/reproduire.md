# Reproduire les observations / Reproducing the observations

## Vérification hors ligne / Offline verification

Exécuter depuis la pointe documentaire NovaOS avec l’archive privée `OS-archives/v025-avis-oem-1211`. Le lecteur exige les empreintes des trois ELF, l’acteur incorporé, les paramètres Q35, les reçus du magasin, les journaux avant et après démarrage et le bilan de chaque scénario. L’empreinte cumulative FNV-1a des charges est un témoin de contenu. Les empreintes de conservation sont en SHA-256.

```zsh
set -eu
set -o pipefail
: ${ARCHIVE:?} ${LAB:?}
D=novaOS/docs/validation/v025-avis-oem-invite
"$LAB" -B "$D/verifier.py" "$ARCHIVE" qa2 4 | cmp - "$D/resultats.json"
(cd "$ARCHIVE" && shasum -a 256 -c FIN.sha256 && shasum -a 256 -c MANIFESTE)
```

The measured candidate is `541c327e5a266657b5876a679c9452d8ca53045f`. The two independent NET4 ELF sets, boot receipts and serial logs are under `produits` and `net4`. Use the readers at the measured revision (also present at the documentation tip). Select a new output directory outside the archive. Keep the interrupted ArmVirt output under `reprise/arm`.

```zsh
: ${OUT:?} ${ARCHIVE:?}
[[ ! -e "$OUT" && ! -L "$OUT" ]]
mkdir "$OUT"
V=novaOS/tests/vtd_natif
D=novaOS/docs/validation/v025-lot-actif
for machine in q35 arm; do
  isa=Ring3
  [[ "$machine" == arm ]] && isa=EL0
  dest="$OUT/$machine"
  mkdir "$dest"
  trace="$ARCHIVE/net4/$machine/serie.log"
  "$LAB" -B "$V/tester_net4.py" "$trace" "$isa" >"$dest/contre-valides"
  "$LAB" -B "$V/tester_isolation.py" "$trace" "$isa" >"$dest/negatifs-valides"
  "$LAB" -B "$V/lire_pages.py" "$trace" "$isa" net4 >"$dest/pages-valides"
  "$LAB" -B "$V/lire_notifications.py" "$trace" "$isa" net4 >"$dest/notifications"
  "$LAB" -B "$D/bilan.py" "$trace" "$isa" >"$dest/bilan.json"
done
"$LAB" -B "$D/recus.py" "$ARCHIVE" "$OUT" | cmp - "$ARCHIVE/resultats-net4.json"
```

## Reconstruire et démarrer le profil / Building and booting the profile

Utiliser l’intégrateur à la **révision mesurée**, les neuf dépôts Foundation locaux aux révisions verrouillées, le Python du banc et l’archive Limine de la [recette précédente](../v025-titulaire-invite/reproduire.md). L’assembleur vérifie que ses sources et ses verrous correspondent à la révision demandée. Utiliser un emplacement neuf pour chaque reproduction. Les chemins et la chaîne d’outils font partie des entrées de construction.

```zsh
set -eu
set -o pipefail
umask 077
: ${LOT:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT ARCHIVE LAB LIM GIT_ALLOW_PROTOCOL=file
D=novaOS/docs/validation/v025-avis-oem-invite
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$a" && ! -L "$a" && ! -e "$b" && ! -L "$b" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
controle
git rev-parse HEAD >"$a/mesure-4"
[[ "$(cat "$a/mesure-4")" == 541c327e5a266657b5876a679c9452d8ca53045f ]]
shasum -a 256 components/*.lock.json >"$a/locks-4"
/bin/zsh novaOS/docs/validation/v025-titulaire-invite/construire.zsh 4
/bin/zsh "$D/campagne.zsh" 4 qa2 avis-tgp avis-alx mort-avis-tgp mort-avis-alx \
    ferme-avis-tgp ferme-avis-alx wait-avis-tgp wait-avis-alx 257-tgp 257-alx 513-tgp 513-alx
cp "$Q/avis-tgp/stage/NOVAOS.ELF" "$a/elf-4/"
for elf in "$Q"/*/stage/NOVAOS.ELF; do cmp "$elf" "$a/elf-4/NOVAOS.ELF"; done
controle
```

Le lecteur hors ligne dans la pointe de remise peut ensuite vérifier la nouvelle archive. Les SHA des ELF reconstruits et des journaux sont à consigner séparément. Pour `qa1`, l’ELF brut et l’acteur sont archivés avec les journaux. La série `qa1` est une exécution préalable du candidat `1e36c13f347fb7dfeb612c4ad203011e706b85db`. La série `qa3` rejoue les six scénarios du mandat précédent avec les mêmes trois produits OEM que `qa2`.

The launcher serializes VMs using the existing shared lock and one qualified inactive firmware copy per campaign. Recheck PK, KEK, db and dbx for each boot, preserve the receipts, remove the temporary copy and verify the originals. Check consumers and backing chains before removing disposable images. The archived `hotes.zsh`, `separation.zsh`, `compatibilite.zsh`, NET4 recipes and `temoin-ordinaire-reprise.zsh` record the exact host, guest and matched-path comparison inputs.
