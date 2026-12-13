# Recette et provenance / Procedure and provenance

[Rapport français](README.md) · [English report](README.en.md) · [Résultats / Results](resultats.json)

Q35 x86_64 • 13 décembre 2026 • `codex/ethernet-pcie-v025` • `ethernet-oem-amont-ram` • `OUV001`

| Dépôt ou étape / Repository or stage | Révision / Commit |
|---|---|
| NovaOS départ / baseline | `707df31506e84aea6b122888982ebd830e18cd6e` |
| projection_invitee • PE | `e8c86aa186593a010cf9d510b29a223dc798c663` |
| depot_invite • BSP | `d0e6a2b030f103645d11478af8e2ad40f6f12822` |
| preuves_invitees • lecteurs / readers | `ec510d8779274cc84ae6abb586d35f254150b78d` |
| NovaOS mesuré / executed | `0d9a643e7c7743699f574f3dc748d893cfc775f2` |
| Consolidation / consolidated results | `e1132e5549f0cfd9ab7ead9de2bf3d3519231f62` |
| Contrôle d’archive / archive completeness | `136eef83eeaf0e4fc999f9a3f14519acc6955417` |
| NovaKernel | `5bfa0331eb14a83cca7db71db37523427254724f` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

FR. Trois branches issues du même départ. Les modifications ont été reprises par différences contrôlées sans fusion. Les entrées communes ont été intégrées par le coordinateur. Les deux révisions après mesure portent uniquement sur les preuves. Pour l’édition de remise, consulter la dernière révision de ce dossier. Les neuf verrous et leur vérification sont dans `locks-2` et `check-2`. La recette historique du [témoin DXE](../v025-dxe-virtio/reproduire.md) reste attachée à son propre produit et à ses 18 journaux.

EN. Three branches started from the same commit. The coordinator applied checked changes without merging branches and integrated the shared files. The two commits after measurement affect only evidence. The latest commit on this directory identifies the documentation release. See `locks-2` and `check-2` for the nine pinned dependencies. The [DXE reference procedure](../v025-dxe-virtio/reproduire.md) retains its own product and 18 logs.

| Produit / Artifact | SHA-256 |
|---|---|
| BOOTX64.EFI • 42 496 octets / bytes | `c5dab3f5b622b61d8a64f8b597ca78242e71acb15c167c12253cbe00aa67a2cd` |
| ELF complet / full kernel | `6b8e6b92ac21efb8ebc2087cea3f5ff63516dbc564f55484f48a68c22f7525f5` |
| NOVAOS.ELF chargé / loaded | `cc178ba65f43d70b492f094b2a3f45ec277c4487856cd12885f832b40f91acf1` |
| acteur.elf • Ring 3 | `ac40facbdcd6a07defbdfec837ffbf6f64e6e0a2ebec8e98d0766c8c5da814c3` |
| resultats.json | `3b78892838c664e3c70cc1029a432d3e1950f00611a3c4cf5dd14a2e24cd6cb4` |
| MANIFESTE • 428 fichiers / files | `380a8c7d422db5578c65f79f4b216d9cd6f1d979430934cf14ed80fb4fe30d73` |

FR. Conserver les références privées au lieu de dupliquer les images. Pour chaque série, `empreintes`, `retrait.json`, les entrées, la configuration, les journaux du même démarrage et, en v4/v5, la réponse QMP suffisent à la relecture. Les sorties de `mutations.zsh` sont séparées par série et ISA. Les contrôles d’inventaire et de conservation laissent les empreintes des quatorze images retirées dans `inventaire-final`. Les scripts privés des agents et les premières observations sont dans `agents/`, `lecteurs-hotes.log`, `incident-sondes` et `sondes-initial.json`. Les empreintes des contenus uniques servent de noms dans `sondes.zip`.

EN. Retain private references instead of duplicating disk images. Each series has a hash list, `retrait.json`, inputs, configuration and same-boot traces, with QMP replies for v4/v5. Mutation outputs are separate per series and ISA. The hashes of the fourteen removed images remain in `inventaire-final`. For the agents’ procedures and first observations see `agents/`, `lecteurs-hotes.log`, `incident-sondes` and `sondes-initial.json`. Content hashes name the unique entries in `sondes.zip`.

## Relecture hors ligne / Offline verification

FR. Depuis la révision de remise, employer les archives privées locales du projet et les références indiquées dans `produits.json`. Le lecteur n’exécute aucun fichier provenant des archives. Il recalcule les décisions, y compris les refus, les contrôles du magasin et les mutations. Les entrées et les repères de démarrage restent privés.

EN. From the delivery revision use the local private archives and the references in `produits.json`. The reader executes no archived code. It checks the decisions, including refusals, variable store checks and mutations. Keep boot inputs and markers private.

~~~zsh
set -eu
set -o pipefail
D=novaOS/docs/validation/v025-ouverts-efi
git log -1 --format=%H -- "$D"
a=$(cd ../../../OS-archives/v025-ouverts-1213 && pwd -P)
(cd "$a"
 echo '380a8c7d422db5578c65f79f4b216d9cd6f1d979430934cf14ed80fb4fe30d73  MANIFESTE' | shasum -a 256 -c -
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
ref=$t/OS-archives/v025-ouverts-1213
mesure=0d9a643e7c7743699f574f3dc748d893cfc775f2
[[ "$(git rev-parse HEAD)" = "$mesure" && -z "$(git status --porcelain)" ]]
[[ "$(git -C ../NovaKernel rev-parse HEAD)" = 5bfa0331eb14a83cca7db71db37523427254724f ]]
[[ "$(git -C ../NovaDrivers rev-parse HEAD)" = 7929b2b5ab7454f6ccdde8e34993b20811839247 ]]
[[ "$(git -C ../NovaNet rev-parse HEAD)" = bf3f5920e43b8e17a1a4924e844ef6739a362742 ]]
(cd "$ref"
 echo '380a8c7d422db5578c65f79f4b216d9cd6f1d979430934cf14ed80fb4fe30d73  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$ref/locks-2"
export LOT=ouverts-efi-reproduction-01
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
espace
sh "$ref/import/recette_b.sh" "$S" "$S" "$b/sonde" >"$a/sonde" 2>&1
cmp "$ref/import/Cargo.lock" "$b/sonde/Cargo.lock"
espace
OUT="$b/import-integre" SRC="$S" zsh "$ref/agents/import/rejouer-bsp.zsh" >"$a/import-integre" 2>&1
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
for serie in ouverts ouverts-4096 dxe amont; do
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
