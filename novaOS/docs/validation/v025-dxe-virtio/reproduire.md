# Observation DXE de VirtIO-blk · DXE observation of VirtIO-blk

[FR](README.md) · [EN](README.en.md) · [Lecteur / Reader](verifier.py) · [Tests](test_verifier.py) · [Résultats / Results](resultats.json)

## Sources et produits / Sources and binaries

| Dépôt ou contribution / Repository or contribution | Révision / Revision |
|---|---|
| NovaOS de départ / baseline | `49e46b4a463b1ace680976efba5a33f148c4ac5a` |
| projection_invitee · collecteur EFI / EFI observer | `b44e7f639833dc21870c887f5f52eb42846b8777` |
| depot_invite · consommation BSP / BSP checks | `7244efb6d2814ca58abd036e54de9e4ade9df912` |
| preuves_invitees · lecteur / reader | `84edd3b3742322501fd51fcc81292713d827b03a` |
| NovaOS intégré et exécuté / integrated and exercised | `ad2e6777541869c47534cb17b6e22fc3cf66d459` |
| NovaOS · consolidation / offline review | `5aa7081eb42f0ca8f2557303c0a0c10be9dcb2b2` |
| NovaKernel | `5bfa0331eb14a83cca7db71db37523427254724f` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

Branche / branch `codex/ethernet-pcie-v025`. Neuf verrous inchangés. Les trois apports sont contrôlés par contenu sur la même base. La filiation de leurs branches est conservée. / Nine unchanged locks. Contributions checked by content from the same base. Original branches retained.

| Pièce / Artifact | SHA-256 |
|---|---|
| PE EFI | `f0c9f6fffc1b78e70bdf5ea3d33d51cc9cedb5800be3e7e747b41d3cc242f5ba` |
| novaos | `077a8f32011c93da1ce5894613e0f6612b9a9ea67e15bb9d5917e21fde8f70c4` |
| NOVAOS.ELF | `af6de30b2682d054a42120b4296004c5b5f1e48d00a068171b2b5e612a621bae` |
| acteur.elf | `ac40facbdcd6a07defbdfec837ffbf6f64e6e0a2ebec8e98d0766c8c5da814c3` |
| resultats.json | `9c40677f59f51a88edafaef46270c0a4d6d9c5e4f99928ad2ab0f182ab6b0cdf` |
| MANIFESTE | `92cebba94c66fa998c710d22f354d36e609063fb6403adec237e43bf5b896dcc` |

## Format privé / Private format

FR. La demande de 32 octets conserve le repère du lancement, la génération, la famille et le cas. Les six derniers octets valent zéro en v3 ou `DXE001` en v4. L’édition v4 emploie `NETAM004` et `NETOB004`. Dans la seule page pièce, après les 456 octets du dossier réseau, [dxe.rs](../../../tests/efi_cooperation/dxe.rs) place 480 octets indépendants en petit-boutiste. En-tête de 72 octets avec usage `VBLKDX01`, version 1, longueur, génération, repère et contrôle du dossier réseau. Suivent 19 mots de 64 bits, quatre emplacements de sept mots puis un SHA-256 de 32 octets. Les emplacements inutilisés et la suite de page doivent être nuls. Aucun handle ni pointeur exploitable. L’intégrité ne certifie pas l’auteur. Une pièce v4 invalide ne se relit jamais en v3.

EN. The 32-byte request retains the launch marker, generation, family and case. Its six trailing bytes are zero for v3 or `DXE001` for v4. The v4 records use `NETAM004` and `NETOB004`. On the record page alone, a separate 480-byte little-endian witness follows the 456-byte network record. The 72-byte header contains the `VBLKDX01` purpose, version 1, length, generation, marker and network record digest. Then come nineteen 64-bit words, four seven-word slots and a 32-byte SHA-256 digest. Unused slots and remaining page bytes must be zero. There is no usable handle or pointer. Integrity does not authenticate the producer. No downgrade from an invalid v4 record to v3 is allowed.

| Étapes / Stages | Contrôle / Check |
|---|---|
| 1–6 | Entrées, carte de travail, chemin du volume, localisation PCI et racine, préfixes / Inputs, scratch map, volume path, PCI and root handles, prefixes |
| 7–9 | Adresse, identité, classe, en-tête et BAR / Location, ID, class, header and BARs |
| 10–14 | GetBarAttributes, décodage, FreePool, Configuration, couverture parente / BAR query, decoding, buffer release, bridge configuration and parent coverage |
| 15–17 | Table DXE unique, en-tête et CRC, cible de service / Unique DXE table, header and CRC, service entry |
| 18–22 | GetMemorySpaceDescriptor, géométrie, capacité, stabilité aux bornes, retour PCI / GCD query, geometry, capacity, endpoint stability, PCI recheck |
| 100 | Tous les appels requis ont abouti. Attribution examinée séparément / All required calls completed. Attribution assessed separately |

FR. Statut EFI brut sur échec de service, `u64::MAX` pour un défaut de contrôle local et zéro à l’étape 100. Les relations des deux handles sont encodées séparément. 0 signifie absent, 1 enfant, 2 racine, 3 autre. Les bornes d’implémentation du PE sont 4 Kio de chemin, 512 Kio de carte ou de tables, 4 Kio d’en-tête DXE, six descripteurs de pont et quatre intersections GCD. Un dépassement interrompt l’observation. Ces limites de format du banc ne fixent aucune capacité de pilote natif.

EN. Service failures retain EFI status. Internal checks report `u64::MAX`. Stage 100 has status zero. Handle roles are separate. 0 means absent, 1 child, 2 root, 3 other. The PE bounds are 4 KiB of path, 512 KiB for the map or tables, 4 KiB of DXE header, six bridge descriptors and four GCD intersections. Overflow stops the observation. These lab format limits do not constrain a native driver.

Les références locales de l’émetteur figurent dans `agents/emission/references-edk2` et `references-novaos`. Pour EDK II, source de lecture `fbe0805b2091393406952e84724188f8c1941837` avec une modification antérieure de `PciIoAttributes` hors de la méthode interrogée. Les empreintes identifient ces références, sans certifier la source de l’image OVMF exécutée.

Local sources used to check the PE are indexed under `agents/emission/references-edk2` and `references-novaos`. The EDK II source reference above had a pre-existing edit to `PciIoAttributes` outside the queried method. Its hashes do not establish the build origin of the OVMF image used.

## Relecture hors ligne / Offline verification

FR. Depuis la révision de remise, employer les archives privées locales du projet et les références indiquées dans `produits.json`. Le lecteur n’exécute aucun fichier provenant des archives. Il recalcule les décisions, y compris les refus, les contrôles du magasin et les mutations. Les entrées et les repères de démarrage restent privés.

EN. From the delivery revision use the local private archives and the references in `produits.json`. The reader executes no archived code. It checks the decisions, including refusals, variable store checks and mutations. Keep boot inputs and markers private.

~~~zsh
set -eu
set -o pipefail
D=novaOS/docs/validation/v025-dxe-virtio
git log -1 --format=%H -- "$D"
a=$(cd ../../../OS-archives/v025-dxe-1213 && pwd -P)
(cd "$a"
 echo '92cebba94c66fa998c710d22f354d36e609063fb6403adec237e43bf5b896dcc  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
for cpu in arm64 x86_64;do
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$D/test_verifier.py" "$a" -v
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$D/verifier.py" "$a" | cmp - "$D/resultats.json"
done
~~~

## Reconstruction ciblée / Targeted rebuild

FR. Opérer dans une copie propre de la révision mesurée avec les neuf fournisseurs aux références vérifiées. Outils Darwin existants, dépendances locales hors ligne et scripts privés contrôlés. Choisir un identifiant neuf avant chaque reproduction. L’assemblage doit se trouver dans OS-build. Les vérifications de volume demandent une marge de 20 Gio au-delà des 30 Gio réservés. Une différence d’empreinte impose un nouvel examen du produit avant VM.

EN. Use a clean checkout of the measured revision with all nine provider checkouts verified, existing Darwin tools, offline dependencies and verified private scripts. Use a fresh run identifier. Assemble in OS-build. The space check requires 20 GiB above the 30 GiB reserve. Examine a different build before running a VM.

~~~zsh
set -eu
set -o pipefail
umask 077
t=$(cd ../../.. && pwd -P)
ref=$t/OS-archives/v025-dxe-1213
mesure=ad2e6777541869c47534cb17b6e22fc3cf66d459
[[ "$(git rev-parse HEAD)" = "$mesure" && -z "$(git status --porcelain)" ]]
[[ "$(git -C ../NovaKernel rev-parse HEAD)" = 5bfa0331eb14a83cca7db71db37523427254724f ]]
[[ "$(git -C ../NovaDrivers rev-parse HEAD)" = 7929b2b5ab7454f6ccdde8e34993b20811839247 ]]
[[ "$(git -C ../NovaNet rev-parse HEAD)" = bf3f5920e43b8e17a1a4924e844ef6739a362742 ]]
(cd "$ref"
 echo '92cebba94c66fa998c710d22f354d36e609063fb6403adec237e43bf5b896dcc  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$ref/locks-2"
export LOT=dxe-virtio-reproduction-01
export ARCHIVE=$t/OS-archives/$LOT
export LAB=$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
export LIM=$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
controle
for f in construire.zsh hotes.zsh filiations.zsh cold.zsh relais.zsh exclusions.zsh \
         campagne.zsh verifier-serie.zsh verifier-serie.py mutations.zsh \
         separer.zsh usage.zsh gestion.zsh executer.zsh;do
 cp "$ref/$f" "$a/"
 cmp "$ref/$f" "$a/$f"
done
zsh "$a/construire.zsh" "$mesure" 2 oem-amont
for f in relais-2.efi elf-2/acteur.elf elf-2/novaos;do cmp "$a/$f" "$ref/$f";done
zsh "$a/relais.zsh" 2
zsh "$a/usage.zsh" >"$a/usage" 2>&1
sh "$ref/import/recette_b.sh" "$P/NovaKernel" "$O" "$b/sonde-corrigee" >"$a/sonde-corrigee" 2>&1
cmp "$ref/import/Cargo.lock" "$b/sonde-corrigee/Cargo.lock"
espace
OUT="$b/import-integre" SRC="$S" zsh "$ref/agents/import/rejouer.zsh" >"$a/import-integre" 2>&1
espace
(cd "$S";OUT="$b/gestion-integree" zsh "$a/gestion.zsh") >"$a/gestion-integree" 2>&1
zsh "$a/exclusions.zsh" 2
zsh "$a/hotes.zsh" 2
zsh "$a/filiations.zsh" 2
zsh "$a/cold.zsh"
controle
espace
~~~

## Séries séquentielles / Sequential runs

FR. Une VM Q35 TCG à la fois, sans NIC, un seul vCPU, une copie inactive temporaire par série sous verrou partagé. Le lanceur vérifie le firmware, le journal et PK/KEK/db/dbx avant et après chaque démarrage. Seules les initialisations certdb et VendorKeysNv admises sont permises. Vérifier `retrait.json`, la suppression de la copie et la libération du verrou, y compris sur erreur. Ne jamais relancer dans une sortie utilisée. Les générations, images et repères diffèrent à chaque exécution. Le lecteur compare les traces de la série à ses propres entrées.

EN. Use one single-vCPU Q35 TCG VM at a time with no NIC. Use one temporary inactive store under the shared lock per series. The launcher checks firmware, journal and PK/KEK/db/dbx on both sides of each boot. Only the two approved initialisations are allowed. Check `retrait.json`, copy removal and lock release even on failure. Never reuse an output directory. Boot markers, generations and images change at every run. Compare traces with their own run inputs.

~~~zsh
for serie in dxe dxe-4096 amont; do
 controle
 espace
 zsh "$a/executer.zsh" "$serie"
 cmp "$a/$serie/NOVAOS.ELF" "$ref/$serie/NOVAOS.ELF"
 (cd "$a/$serie"; shasum -a 256 -c empreintes >/dev/null)
 controle
done
~~~

FR. Vérifier les dépendances des images et les consommateurs avant nettoyage des seuls dérivés de cette reproduction. Les contrôles de retrait de la campagne initiale sont liés à son inventaire privé. Ne jamais les réutiliser pour une autre sortie.

EN. Check image dependencies and active users before removing reproducible intermediates from this reproduction alone. The original cleanup checks are specific to its private inventory and must never be reused for a different directory.
