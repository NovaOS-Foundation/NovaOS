# Recette contrôlée / Controlled reproduction

Les commandes s’exécutent depuis la racine NovaOS sous zsh. L’archive privée `OS-archives/v025-prise-1212` contient les lanceurs, les preuves et les cas initiaux. Les images temporaires et les copies des magasins EFI n’y figurent pas. Ne jamais utiliser un périphérique ou un magasin actif.

Run from the NovaOS root under zsh. The private evidence archive contains the frozen scripts, logs and initial counterexamples. Temporary disk and firmware images are excluded. Never select physical media or an active variable store.

## Relecture / Offline checks

```zsh
set -eu
set -o pipefail
: ${ARCHIVE:?} ${LAB:?}
D=novaOS/docs/validation/v025-prise-fermee
(cd "$D" && shasum -a 256 -c SHA256SUMS)
(cd "$ARCHIVE" && shasum -a 256 -c MANIFESTE >/dev/null)
"$LAB" -B "$ARCHIVE/lecture-v2.py" "$ARCHIVE" | cmp - "$ARCHIVE/temoin82574/resultats.json"
python3 -B "$D/verifier.py" "$ARCHIVE" | cmp - "$D/resultats.json"
```

Le premier lecteur applique les vérifications du bail 82574L aux séries, au pair et aux reçus de fermeture. Le second contrôle la composition, les preuves hôtes, les produits invités, les mesures du voisin et la sélection des démarrages. Les manifestes imbriqués des contributions ont été contrôlés avant la reprise. La vérification hors ligne ne requiert aucune VM.

The first reader replays the 82574L evidence checks on the saved guest, peer and closure records. The second checks assembly provenance, host results, guest executables, storage observations and scenario selection. The nested manifests were checked before integration. No VM is required to read these records.

## Reproduction du candidat / Rebuilding the candidate

Utiliser l’assemblage issu du commit mesuré, une nouvelle cible vide dans OS-build/NovaOS et une archive privée distincte. `PREUVES` désigne l’archive originale déjà vérifiée. `LAB` désigne le Python du banc EFI existant et `LIM` l’archive Limine 10.8.5. `env.zsh` vérifie les outils épinglés. Les scripts privés `collecter.py` et `reprendre.py` documentent l’intégration des worktrees originaux et ne sont pas des prérequis de reconstruction. Aucun changement de verrou pour rejouer le candidat.

Use the measured commit with its original locks, a fresh OS-build/NovaOS target and a separate private archive. Set `PREUVES` to the verified original archive. The environment checks pinned tools including `LAB` and `LIM`. Do not reapply the agent patches. Each reconstruction has its own digests. The checks that read the private reports require their original verified local archives.

```zsh
set -eu
set -o pipefail
umask 077
: ${LOT:?} ${PREUVES:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT ARCHIVE LAB LIM PREUVES
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
mesure=da162a09dc188d649bde8a30d5bc366b88578793
[[ $(git rev-parse HEAD) = "$mesure" && -z $(git status --porcelain) ]]
[[ ! -e "$a" && ! -L "$a" && ! -e "$b" && ! -L "$b" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
cp "$PREUVES"/{candidat.zsh,construire.zsh,hybride.zsh,prevol.zsh,rejeu.zsh,lecture.py,scripts.sha256} "$a/"
(cd "$a" && shasum -a 256 -c scripts.sha256)
zsh "$a/candidat.zsh" "$mesure"
cp "$PREUVES"/{prevol-v2.zsh,rejeu-v2.zsh,lecture-v2.py,verifier-implantations.zsh,prive.zsh,scripts-v2.sha256} "$a/"
(cd "$a" && shasum -a 256 -c scripts-v2.sha256)
cp "$PREUVES"/{agents.json,82574-precedent.elf} "$a/"
mkdir "$a/admission"
cp -R "$PREUVES/admission/temoin" "$a/admission/"
dep="$b/candidatBuild/cargo/x86_64-unknown-none/release"
x=("$dep"/build/novaos-*/out/82574-natif.elf)
[[ ${#x} -eq 1 ]]
cp "$x[1]" "$a/82574-candidat.elf"
run "$LAB" -B "$V/test_selection_avis_oem.py" >"$a/selection-oem" 2>&1
zsh "$a/prevol-v2.zsh" >"$a/vol-v2" 2>&1
controle
espace
zsh "$a/prive.zsh"
```

Pour les commandes suivantes, ouvrir un shell à la racine d’une copie locale de NovaOS à la révision du lecteur corrigé, avec les mêmes répertoires frères de fournisseurs, de construction et d’archives. Garder les mêmes variables exportées. L’assemblage de collecte reste à la révision `fdbb502f359e5e53e7add5e965b858e5c97d2c9d`. Le dernier correctif de relecture s’exécute hors assemblage. Lors de la première exécution, `lecture-v2.py` a sauvegardé les preuves avant de refuser la phase 6. Seule la relecture hors ligne a été répétée. La séquence ci-dessous emploie directement le lecteur corrigé.

Run the remaining commands in a shell at a local checkout of the corrected reader with the same sibling providers, build and archive trees. Keep the environment variables. The capture assembly remains at the pinned observer revision. Only offline decoding uses the corrected source. During the original run the reader saved the traces before rejecting phase 6. The same traces were decoded offline. The following replay uses the corrected reader from the start.

La commande de réception de chaque profil s’arrête en cas d’écart. Conserver les premières traces. Ne jamais modifier un lanceur en cours d’exécution. Sous verrou partagé, une seule VM à la fois et une seule copie inactive par campagne. Contrôler PK, KEK, db et dbx avant et après chaque démarrage, y compris si le noyau ne démarre pas. Sur Q35, seules les initialisations certdb et VendorKeysNv déjà autorisées s’ajoutent aux variables ordinaires. Vérifier originaux, retrait et libération avant le profil suivant.

Stop on any mismatch and keep the first traces. Never edit a live launcher. Serialize all VMs under the shared lock. Each campaign uses one inactive copy and checks PK, KEK, db and dbx around every boot including failures. Only the two authorized Q35 initializations are allowed in addition to the ordinary variables. Check originals, copy removal and lock release between profiles.

```zsh
set -eu
set -o pipefail
: ${PREUVES:?}
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
mesure=da162a09dc188d649bde8a30d5bc366b88578793
observateur=fdbb502f359e5e53e7add5e965b858e5c97d2c9d
[[ $(git rev-parse HEAD) = c45dfd6ee976a8c7eade507332e44c632949823b && -z $(git status --porcelain) ]]
cmp "$a/recu.json" "$S/components/.novacoreutils.json"
git diff --name-only "$mesure" "$observateur" >"$a/modifications-lecteur"
cmp "$a/modifications-lecteur" "$PREUVES/modifications-lecteur"
"$LAB" -B "$V/test_retrait_q35.py" -v >"$a/tests-lecture-IRQ" 2>&1
zsh -e "$a/verifier-implantations.zsh"
assemble "$observateur" "$b/outillage" >"$a/assemble-lecteur" 2>&1
cp "$b/outillage/components/.novacoreutils.json" "$a/recu-lecteur.json"
(cd "$b/outillage"; "$py" -B components/novacoreutils.py check; shasum -a 256 -c "$a/locks-1")
"$py" -B - "$S" "$b/outillage" "$a" <<'PY' > "$a/comparaison-lecteur-v2"
import sys,json,hashlib
from pathlib import Path
src,dst,a=map(Path,sys.argv[1:])
def inventaire(r):
 return {p.relative_to(r).as_posix():(p.stat().st_mode,hashlib.sha256(p.read_bytes()).digest()) for p in r.rglob('*') if p.is_file()}
x,y=inventaire(src),inventaire(dst)
assert x.keys()==y.keys()
diff=sorted(k for k in x if x[k]!=y[k])
print(len(x),diff,flush=True)
assert diff==sorted(['components/.novacoreutils.json','components/.novacoreutils.sha256',*(a/'modifications-lecteur').read_text().splitlines()])
assert all(x[k][0]==y[k][0] for k in x)
m,n=(json.loads((a/s).read_text()) for s in ('recu.json','recu-lecteur.json'))
assert m.pop('novaOS')=='da162a09dc188d649bde8a30d5bc366b88578793' and n.pop('novaOS')=='fdbb502f359e5e53e7add5e965b858e5c97d2c9d'
import subprocess as sp
for racine,receipt,rev in ((src,m,'da162a09dc188d649bde8a30d5bc366b88578793'),(dst,n,'fdbb502f359e5e53e7add5e965b858e5c97d2c9d')):
  p=racine/'components/.novacoreutils.json'
  assert p.with_suffix('.sha256').read_text()==hashlib.sha256(p.read_bytes()).hexdigest()+'\n'
  assert len(receipt)==9
  for k,o in receipt.items():
    if 'novaOS' in o: assert o.pop('novaOS')==rev
    if 'history' in o: assert bytes.fromhex(o.pop('history')['commit'])==sp.check_output(['git','cat-file','commit',rev])
assert m==n
print("9 verrous, deux reçus, deux sommes, historiques rattachés aux commits et seules différences attendues")
PY
cat "$a/comparaison-lecteur-v2"
controle
[[ ! -e "$Q" && ! -e "$b/production" && ! -e "$b/auxiliaires" ]]
mv "$S" "$b/production"
mv "$b/outillage" "$S"
zsh "$a/rejeu-v2.zsh"
controle
[[ ! -e "$Q/inactif/admission.fd" ]]
cmp "$a/produits/q35.stripped" "$Q/multi-msi/stage/NOVAOS.ELF"
for n in multi-msi multi-msix multi-reprise multi-neuf retard; do
 cp "$Q/$n/stage/BOOTX64.EFI" "$a/temoin82574/$n.efi"
 cmp "$a/produits/q35.stripped" "$Q/$n/stage/NOVAOS.ELF"
done
"$LAB" -B "$a/lecture-v2.py" "$a" | cmp - "$a/temoin82574/resultats.json"
du -sk "$a" "$b" > "$a/occupation-82574"
mkdir "$b/termine-82574"
mv "$Q" "$b/termine-82574/"
if [[ -e "$b/auxiliaires" ]];then mv "$b/auxiliaires" "$b/termine-82574/";fi
controle
mv "$S" "$b/outillage"
mv "$b/production" "$S"
cmp "$a/recu.json" "$S/components/.novacoreutils.json"
cas=()
for profil in trames perte-active perte-due perte-wait wait-avis ferme-avis; do
  cas+=("$profil-tgp" "$profil-alx")
done
zsh novaOS/docs/validation/v025-avis-oem-invite/campagne.zsh 1 q35-1 "${cas[@]}"
controle
[[ ! -e "$Q/inactif/admission.fd" ]]
cp "$Q/trames-tgp/stage/NOVAOS.ELF" "$a/elf-1/NOVAOS.ELF"
for stage in "$Q"/*/stage; do
  nom=${stage:h:t}
  cmp "$a/elf-1/NOVAOS.ELF" "$stage/NOVAOS.ELF"
  cp "$stage/BOOTX64.EFI" "$a/q35-1/$nom/BOOTX64.EFI"
done
cmp "$a/q35-1/avant" "$a/q35-1/apres"
zsh "$a/hybride.zsh"
controle
```

Les chemins privés d’origine du témoin historique et de l’acteur hybride sont requis par les lanceurs archivés. Les sorties figées du banc sont identifiées par leur manifeste. Relire le nouveau dossier depuis le lecteur de ce rapport, conserver les résultats séparément et vérifier les dépendances avant de retirer uniquement les temporaires de ce lot.

Original private paths to the previous witness and hybrid actor are required by the frozen scripts. Read the new evidence set using this report’s checker. Verify manifests and dependencies before removing only the temporary files of this run.

Le second lecteur compare aussi les 28 lignes BAR du témoin `admission/temoin` sur chaque ISA. Pour une nouvelle archive, fournir ce témoin vérifié et la filiation `agents.json` de la reprise, puis conserver le nouveau résultat séparément. Le changement de chemin peut changer des octets compilés. Ne jamais normaliser un ELF ni remplacer une preuve antérieure.

The second reader also checks each host against the 28 BAR records in `admission/temoin`. Supply the verified historical records and `agents.json` for a new evidence set. Keep the new receipt separate. Build paths may affect bytes. Never normalize a binary or replace an earlier record.

## Périmètres / Boundaries

L’édition de collecte est sélectionnée avant analyse par `NOVA_PROFIL_RETRAIT_Q35=irq82574-prise`. L’acteur et les 237 octets contrôlés ont chacun leur SHA-256. Les branches anciennes n’acceptent pas ce nouveau couple. Pour l’origine du canari de stockage, voir [banc.py](../../../tests/vtd_natif/banc.py) dans l’assemblage de collecte. Les modes choisis prennent `virtio-blk-pci,addr=06.0,drive=interne,disable-modern=on,romfile=` et `sata=off`. Pour les hybrides, contrôler séparément `passages[0].commande` et les trois enregistrements QMP dans chaque dossier.

Select the capture edition before decoding with `NOVA_PROFIL_RETRAIT_Q35=irq82574-prise`. The driver and the 237-byte range have separate pins. Previous editions reject this pair. The selected modes use the VirtIO-blk default in [banc.py](../../../tests/vtd_natif/banc.py). Check `passages[0].commande` and the three QMP records separately for each hybrid controller.

Les sources et journaux privés des agents se trouvent dans `admission`, `transport` et `retrait`. Les échecs initiaux de prévol et de relecture sont dans `vol` et `lancement-82574`. Les fichiers `dependances-fin.py` et `nettoyage-controle.py` sont propres au nom et au propriétaire de cette campagne. Ne pas les appliquer à un autre lot.

The three contribution directories contain their original records. The failed preflight and offline read are preserved in `vol` and `lancement-82574`. The cleanup scripts are specific to this run and its owner. Do not reuse them for another target.
