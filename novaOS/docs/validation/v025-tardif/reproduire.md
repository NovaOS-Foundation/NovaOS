# Recette · Reproduction · v0.25.0

## Provenance · Lineage

| Dépôt / Repository | Base | Mesure / Measured |
|---|---|---|
| NovaOS | `f99ac7b68fb53ed07073b79f41d5c1390bf6cada` | `23c82150309614760671b023f932e6b7d4e52f2e` |
| NovaKernel | `8260ac4b55288cfa0de4c58c8ec0702fb7eb1cba` | `538b59e2d5f925ea639db92b02c34201b05f60a9` |
| NovaDrivers | `21f8e9b4b9308dd9784a4d3df9f22a5fac7ddcc2` | `737aa6dd804f31622ef28ba944988be757d8fe10` |
| NovaNet | `49ce100194e023f55b8c1f25c69ec48801125ae6` | `49ce100194e023f55b8c1f25c69ec48801125ae6` |

Branche commune `codex/ethernet-pcie-v025`. Trois agents démarrés simultanément. `msi_attribution` a livré `b1e206901336e0cdbb91f24ef1f7f636bbe079cb`, issu directement de la base NovaOS. Ses cinq fichiers ont été repris à l’identique sans fusion. Les tours de `mort_tx` et `apres_scellement` ont été interrompus par le contrôle automatique, sans commit ni relance. Le coordinateur a intégré les témoins de sortie normale et les tests hôtes sur ressources retenues. Les verrous Kernel et Drivers ont changé. Les sept autres sont identiques. `a4a33f2855d652f7a79a5abc0ebd2df1d8805088` change seulement `lire_sortie_tx.py` et `test_sortie_tx.py`. La remise suivante ajoute ce dossier. Le candidat précédent mesuré est `67310f6c4afcb75981feb540aa8a76a78e99c386`.

All three agents started together. The MSI commit was a direct child of the NovaOS base. Five files were verified byte for byte without merging branches. Automatic review stopped the other two agent turns before commit. Neither was resumed. The coordinator integrated the voluntary exit cases and retained-resource host tests. Only Kernel and Drivers pins changed. The reader correction above has no executable delta. The following delivery commit adds only this directory.

| Référence historique / Historical input | Usage |
|---|---|
| `81505647937228e7f6a5188109adc097836699e5` | `v025-retrait-q35/20261209/observations-81505647`, MSI 3/4 |
| `e5e285321c0dfda0f10842ae3a4b7f581d075b00` | `v025-irq82574-1211/q35-b`, attente / pending, appel tardif / late call |
| `f81e2080ec302504aa7c81ccf00f80c838494735` | `v025-quatre-blocs-1212/elf-2/acteur.elf`, acteur hybride / hybrid actor |
| `67310f6c4afcb75981feb540aa8a76a78e99c386` | `v025-auto-oem-1212`, comparaison des ELF et témoins précédents / prior products and witnesses |

## Relecture hors ligne · Offline verification

À la racine NovaOS remise, `PREUVES` désigne l’archive privée `OS-archives/v025-tardif-1212`, `LAB` l’interpréteur Python 3.12.16 qualifié. Les chemins privés, les exécutables et les traces brutes restent dans l’archive. Le lecteur compare les révisions, les neuf verrous, les cas, les empreintes des chargeables et acteurs, les compteurs, les chronologies et les contrôles du banc.

From the delivered NovaOS root, point `PREUVES` to the original private archive and `LAB` to the qualified interpreter. These checks use the frozen artifacts and launch no VM. The archive includes private paths, binaries, raw logs, both readers and the initial failure.

```zsh
set -eu
set -o pipefail
D=novaOS/docs/validation/v025-tardif
V=novaOS/tests/vtd_natif
: ${PREUVES:?} ${LAB:?}
(cd "$D"; shasum -a 256 -c SHA256SUMS)
(cd "$PREUVES"; shasum -a 256 -c MANIFESTE >/dev/null)
"$LAB" -B "$PREUVES/lire-82574.py" "$PREUVES" | cmp - "$PREUVES/temoin82574/resultats.json"
"$LAB" -B "$D/verifier.py" "$PREUVES" | cmp - "$D/resultats.json"
"$LAB" -B "$V/test_sortie_tx.py" "$PREUVES/q35-suite-1" | cmp - "$PREUVES/q35-suite-1/mutations"
(
  export NOVA_PROFIL_RETRAIT_Q35=irq82574-renegociation NOVA_MESURE_MSI=1
  "$LAB" -B "$V/attribuer_msi.py" "$PREUVES/temoin82574/preuves" | cmp - "$PREUVES/temoin82574/msi.json"
)
```

| Pièce / Evidence | Objet / Coverage |
|---|---|
| `msi/`, `historiques/` | Références, catalogue QEMU, mutations et contre-exemples / baselines, QEMU catalog, mutations and counterexamples |
| `temoin82574/preuves/`, `temoin82574/msi.json` | Préfixes des traces par borne, captures du pair, comptes et baux / checkpoint prefixes, packet captures, counts and leases |
| `q35-1/`, `contre-initial` | Deux témoins valides et échec initial du lecteur conservé / two valid controls and the first reader failure |
| `q35-suite-1/`, `q35-suite-2/` | 16 cas fixes et 4 automatiques / 16 fixed and 4 automatic cases |
| `hybride/nvme/`, `hybride/ahci/` | Traces, secteurs témoins, ordres autonomes et QMP / traces, reference sectors, autonomous commands and QMP |
| `reservation-1/journal` | 12 chronologies par ISA sur le candidat / 12 sequences per host ISA |
| `avant-integration/`, `scellement/dev1` | Mise au point antérieure, exclue du décompte / earlier development, excluded from acceptance |
| `comparaisons.json`, `incorpores.json`, `lignes.json` | Comparaisons ELF brutes, plages incorporées et références de source / raw ELF, embedded intervals and source references |
| `controle-final`, `dependances-reprise`, `controle-reprise`, `nettoyage-final` | Premier échec, vérification à la reprise et retrait ciblé / original failure, fresh check and controlled removal |

## Nouvelle campagne ciblée · Fresh targeted campaign

La relecture ci-dessus est la recette de contrôle du résultat livré. Pour reproduire les 29 scénarios acceptés, conserver l’archive intacte et choisir un nouveau `LOT` simple et une nouvelle `ARCHIVE` absolue. La révision de lecture `a4a33f28` doit être propre dans l’intégrateur. L’assemblage utilise son parent `23c82150` et les fournisseurs ci-dessus. L’original a d’abord construit le fixe à `23c82150` avec `construire.zsh`. La variante ci-dessous vérifie les deux seuls fichiers de lecture différents et assemble les mêmes entrées mesurées. Elle omet volontairement l’échec initial déjà archivé. Un nouveau chemin peut modifier les octets. Vérifier les nouvelles empreintes et lire les nouveaux résultats indépendamment.

The offline recipe verifies the delivered run. For a fresh 29-case replay use a clean reader checkout at `a4a33f28` and its measured parent, new output directories and verified prior archives. The original fixed build used `construire.zsh` before the correction. The commands below check the two reader-only changes and assemble the same original inputs without reintroducing the reader failure. Build paths may affect bytes. Measure the fresh products independently. The frozen archive verifier expects the original failure as well.

Q35 TCG, un vCPU, 384 Mio, firmware inactif uniquement. `LAB` et `LIM` sont les entrées épinglées par [outils.sha256](../v025-pcie-autonome/outils.sha256), dont Limine 10.8.5. Le script [env.zsh](../v025-anneaux-invites/env.zsh) impose 50 Gio disponibles à ses points de contrôle. Estimation initiale du pic additionnel inférieure à 23 Gio, réserve permanente 30 Gio. Vérifier le pic réel avant reprise. Un seul opérateur, sous verrou partagé pour les copies et chaque utilisation. Conserver les originaux en lecture seule. Arrêter en cas de divergence.

Q35 TCG, one vCPU, 384 MiB. Use only the pinned tools, offline dependencies and inactive firmware. The environment checks 50 GiB free space. Re-evaluate the initial additional peak estimate below 23 GiB and keep at least 30 GiB free. A single operator uses the shared lock and read-only originals. Stop on any mismatch.

```zsh
set -eu
set -o pipefail
umask 077
: ${LOT:?} ${PREUVES:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT PREUVES ARCHIVE LAB LIM
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
mesure=23c82150309614760671b023f932e6b7d4e52f2e
[[ $(git rev-parse HEAD) = a4a33f2855d652f7a79a5abc0ebd2df1d8805088 ]]
[[ $(git rev-parse HEAD^) = "$mesure" && -z $(git status --porcelain) ]]
[[ ! -e "$a" && ! -L "$a" && ! -e "$b" && ! -L "$b" ]]
espace
(cd "$PREUVES"; shasum -a 256 -c MANIFESTE >/dev/null)
mkdir "$a" "$b"
mkdir "$a/msi" "$b/tmp" "$b/OS-build"
cp "$PREUVES"/msi/{historique,reference}.json "$a/msi/"
cp "$PREUVES"/{avant-irq,campagne-lue,communs,conserver-hotes,construire-auto,filiations,historiques,hotes,hybride-fixe,isolement,isoler,prive,rejeu-82574,reserver,suite-oem}.zsh \
   "$PREUVES"/{comparer,comparer-incorpores,lignes,lire-82574}.py "$a/"
controle
zsh "$a/construire-auto.zsh" "$mesure" 1 oem
zsh "$a/reserver.zsh" 1
zsh "$a/hotes.zsh" 1
zsh "$a/filiations.zsh" 1
zsh "$a/isolement.zsh" 1 >"$a/exclusions-1" 2>&1
zsh "$a/campagne-lue.zsh" 1 q35-1 trames-tgp trames-alx
cmp "$a/q35-1/avant" "$a/q35-1/apres"
llvm-objcopy --strip-all "$a/elf-1/novaos" "$a/elf-1/NOVAOS.ELF"
for n in trames-tgp trames-alx; do
  cmp "$Q/$n/stage/NOVAOS.ELF" "$a/elf-1/NOVAOS.ELF"
  cp "$Q/$n/stage/BOOTX64.EFI" "$a/q35-1/$n/"
done
controle
```

Avant chaque changement, vérifier que les copies ont été retirées, les processus arrêtés et les dépendances identifiées. Le premier changement conserve les deux ELF fixes en place. Les déplacements ci-dessous portent seulement sur les sorties du nouveau lot sans lecteur. Toute alerte de `lsof` doit être examinée avant déplacement.

Before switching profiles confirm store removal, process exit and dependency ownership. Keep the two fixed files in place for the second batch. Only move idle outputs of the fresh run. Resolve any `lsof` warning first.

```zsh
[[ ! -e "$Q/inactif/admission.fd" && ! -e "$b/termine-initial" ]]
for chemin in "$Q" "$b/auxiliaires"; do
  [[ -d "$chemin" && ! -L "$chemin" ]]
  rc=0
  lsof -nP +D "$chemin" >"$a/lecteurs-${chemin:t}" 2>"$a/controle-${chemin:t}" || rc=$?
  [[ $rc = 1 && ! -s "$a/lecteurs-${chemin:t}" && ! -s "$a/controle-${chemin:t}" ]]
done
mkdir "$b/termine-initial"
mv "$Q" "$b/auxiliaires" "$b/termine-initial/"
zsh "$a/suite-oem.zsh" 1 fixe
zsh "$a/conserver-hotes.zsh"
zsh "$a/isoler.zsh" 1
zsh "$a/construire-auto.zsh" "$mesure" 2 oem-auto
zsh "$a/suite-oem.zsh" 2 auto
zsh "$a/isoler.zsh" 2
zsh "$a/hybride-fixe.zsh" 1
zsh "$a/isoler.zsh" hybride
zsh "$a/communs.zsh" 1
zsh "$a/prive.zsh"
zsh "$a/avant-irq.zsh"
zsh "$a/rejeu-82574.zsh"
zsh "$a/historiques.zsh"
"$py" -B "$a/lignes.py" "$t/OS-archives/v025-auto-oem-1212" "$a" >"$a/lignes.json"
controle
```

Le pilote hybride est celui épinglé par `v025-quatre-blocs-1212`. La vérification d’implantation utilise aussi `v025-vitesses-1212`. Les suites hôtes utilisent les inventaires et rapports passifs privés déjà archivés, sans collecte. `reservation.py` incorpore le module natif, son dépôt privé et la façade de test avec substitution des vingt conditions de cible du dépôt. Le titulaire, les files et les autorités de ce test sont représentés. Seules les séries invitées exercent le vrai processus. L’instrumentation 82574L est choisie par `NOVA_MESURE_MSI=1` et `NOVA_PROFIL_RETRAIT_Q35=irq82574-renegociation`.

The hybrid actor is pinned to the earlier four-block archive. Layout verification also requires the speed-test archive. Private host inputs are previously recorded inventories and passive reports. The host harness includes the native module with a test facade and adapts twenty target guards of the private deposit. It represents the owner, queues and authority. The guest runs exercise real processes. The two environment variables above select the instrumented 82574L observations.

## Produits · Products

| Chargeable / Staged product | SHA-256 |
|---|---|
| OEM fixe / fixed | `550416be72bfec3bc12fa592fea53d8969e59fdea1db1cea2e211687903ae5b7` |
| OEM automatique / automatic | `f578a50be8f550c014d760193cb9b0a7292e7ca65475891e4d9f32226291234e` |
| Q35 82574L | `046e2d88c890136a212564be0e6b02bec5e4cf059b7985e68224baded745e10d` |
| Pilote 82574L / driver | `8f8333da59ddc493f79b73bfff907b7790a2d02cdec305b20074a4ffe85ab692` |
| Acteur hybride / hybrid actor | `61d9b51555fac122e7e10fb2aa28a8b1b19d7fad855b652d09da347f19929497` |

Sur 16 comparaisons à `67310f6c`, seul le pilote 82574L est identique. Pour les deux paires OEM, comparer le fixe au fixe et l’automatique à l’automatique malgré l’inversion des numéros de dossier. Les entrées des deux noyaux et les segments du pilote ont changé. Les deux profils ont été exécutés. `modele.elf` diffère en code et données et reste en analyse. Les cinq noyaux communs et passifs, bruts et dépouillés, ont mêmes entrée, géométrie, permissions et segment exécutable. Le segment en lecture seule diffère, avec 11 exécutables incorporés différents sur Arm, x86 et Q35, 12 dans chaque diagnostic. Hors de ces plages, 59 octets sur Arm, 67 sur x86 et chaque diagnostic, 102 sur Q35 correspondent à 57, 65 et 99 références de lignes déplacées du noyau à texte et colonne identiques. Les autres écarts incorporés restent sans conclusion générale sur l’exécution. Q35 est exercé sur les cinq cas indiqués, les quatre autres produits restent en analyse. Aucun octet normalisé.

Of 16 comparisons against `67310f6c` only the 82574L actor is identical. Pair fixed and automatic OEM roles across reversed directory numbering. Both kernel entry points and actor segments changed. Both profiles ran. The model executable differs in code and data and was analyzed only. For the five common or passive kernels before and after stripping, entry, layout, permissions and executable segment match. Read-only data differs, including 11 changed embedded executables on Arm, x86 and Q35 and 12 per diagnostic. Outside these ranges the 59, 67 and 102 changed bytes map to 57, 65 and 99 moved kernel line references with equal source text and columns. No execution equivalence follows for the embedded changes. Of these five kernels only Q35 ran, in the five listed scenarios. No byte normalization.

## Conservation · Retention

Pour chaque démarrage, vérifier PK, KEK, db et dbx avant et après, les seules initialisations admises `certdb=04000000` et `VendorKeysNv=01`, la continuité de la copie et l’intégrité des originaux. Vérifier le retrait des copies et la libération du verrou. Contrôler les lecteurs de VM, en-têtes et dépendances QCOW dans les deux sens, données externes, liens et chantiers suspendus. Archiver les preuves minimales avec leurs empreintes et les relire avant de retirer la cible vérifiée. Aucune image de campagne conservée. Ne jamais réutiliser le script de suppression de l’ancienne cible sur une nouvelle.

Check PK, KEK, db and dbx before and after each boot, the two permitted initializations, copy continuity and original hashes. Verify temporary store removal and lock release. Inspect VM consumers, QCOW references in both directions, external data, links and suspended jobs. Keep verified minimal evidence and reread it before retiring an owned build. No campaign disk image was archived. Never apply the old removal script to a new target.
