# Remise fermée · Recette FR/EN · 12 décembre 2026

[FR](README.md) · [EN](README.en.md) · [Lecteur / Reader](verifier.py) · [Tests](test_verifier.py) · [Empreintes / Digests](resultats.json)

## Provenance

| Composant / Component | Entrée / Baseline | Candidat mesuré / Measured candidate |
|---|---|---|
| NovaOS | `0748e44aca11a730a52e9c3847433b1c4b5242a9` | `1e9ebc0f335bff4ccb0d67939d0e04ac7f4c432d` |
| NovaKernel | `be51c64025ca9e56079e624824bd52813a0d8a81` | `81ab163514c0cc9d7f76d396b14c67d90a837c41` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` | Identique / Same |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` | Identique / Same |

**FR.** Branche `codex/ethernet-pcie-v025`. Seul le verrou NovaKernel change. La remise documentaire, fille directe du candidat, ajoute ce dossier et ses lecteurs. Utiliser `git log -1 --format=%H -- novaOS/docs/validation/v025-remise-fermee/README.md` à la remise. Le candidat antérieur de capture mixte était `24d2d218aac8a0e9d3471670b4702a1b6c1eba36`. Les travaux suivants sont les apports avant intégration locale, sans fusion.

**EN.** The same branch pins only a new NovaKernel revision. The documentation commit directly follows the measured candidate and adds this directory including its readers. The command above identifies that commit at delivery. The earlier mixed capture candidate is listed separately. Work below was reviewed and integrated locally without a branch merge.

| Agent | Révision source / Source revision |
|---|---|
| remise_uefi | NovaKernel `5fba07b57b85ee9ebc1563c64783a64ee6e49b74` · NovaOS `929685cddb03fa9a5f9c1a1ac75922e34d019c56` |
| domaine_ferme | NovaKernel `68f79676e8122d6efd074822d3aa9bcdd31b96f0` |
| pieces_plateformes | NovaOS `936f392809416522cdc24d8c17d90d428c48d3f7` |

## Relecture hors ligne / Offline verification

**FR.** Depuis la racine NovaOS de remise, sous zsh sur le Mac du laboratoire. La recette lit les 204 fichiers du lot et les dépendances privées ci-dessous. Elle n’exécute aucun binaire archivé. Le lecteur compare le reçu, les neuf verrous, les 21 produits de l’archive ZIP, les exécutables EFI et OEM, leurs traces, les 152 projections et les deux dossiers. Le JSON doit être identique octet par octet. Toute pièce manquante invalide la relecture.

**EN.** Start in the delivered NovaOS checkout using zsh on the lab Mac. Verify all 204 files and the private inputs below. No archived binary runs. The reader checks the build receipt, nine locks, 21 zipped products, EFI and OEM executables, traces, 152 projections and two platform records. Require byte-for-byte JSON equality and stop on missing inputs.

~~~zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1
d=novaOS/docs/validation/v025-remise-fermee
t=$(cd ../../.. && pwd -P)
a=$t/OS-archives/v025-remise-fermee-1212
py=/opt/homebrew/bin/python3
(cd "$a";echo '53e8e77706eaf9533c13c5b2f824581ee37213c7e899224ba1551cac7ba97a91  MANIFESTE' | shasum -a 256 -c -; shasum -a 256 -c MANIFESTE >/dev/null)
"$py" -B "$d/verifier.py" "$a" | cmp - "$d/resultats.json"
"$py" -B "$d/test_verifier.py" "$a" -v
for isa in arm64 x86_64;do
 /usr/bin/arch "-$isa" /usr/bin/python3 -B novaOS/tests/vtd_natif/plateformes_remise_test.py --rapports "$a/../v025-courtier-passif/physique/rapports"
done
echo 'eeb14873ce16c6301ccd348eb14f56f53bcafbf90c1bd2f2c1b33451cc0fbe1f  '"$d/resultats.json" | shasum -a 256 -c -
~~~

- `v025-mixte-1212` · `elf-1` et / and `observe-2` · SHA-256 MANIFESTE `540d2832887545dcbc3927ead3026298c5ef26dd55e326da3aa56eda10e3b406`.
- `v025-observateur-suite-1212/limine-modele.efi` · SHA-256 `f70857989e7c5154dc9e299073b33da4c998f1752475c47f460a66e0fdbb1d5a`.
- `v025-courtier-passif/physique/rapports` · quatre relevés privés distincts / four distinct private reports. `inventaires-vtd-20261201` pour la reconstruction / for rebuilding.

## Reconstruction distincte / Separate rebuild

**FR.** Uniquement lors d’une nouvelle campagne autorisée. Partir d’un arbre propre du candidat mesuré avec ses voisins Foundation locaux et les outils déjà qualifiés. Utiliser un identifiant inédit de lot. Les lanceurs figés du lot privé supposent ce plan de répertoires. La source d’environnement vérifie les empreintes des outils. Vérifier la disponibilité du banc et du stockage avant chaque étape. Prévision de 18 Gio au-dessus des 30 Gio réservés, précontrôle du lanceur à 50 Gio. Examiner et figer les lanceurs copiés, les reçus et les produits avant démarrage. Aucun téléchargement.

**EN.** Only for a newly authorized run. Start from the clean measured candidate with local Foundation siblings and qualified tools. Use a fresh lot name. The frozen private scripts assume this directory layout. The environment script verifies tool digests. Check bench and storage before each stage. Estimate 18 GiB above the 30 GiB reserve. The launcher preflight requires 50 GiB. Review and freeze copied launchers, receipts and products before booting. No downloads.

~~~zsh
set -eu
set -o pipefail
umask 077
t=$(cd ../../.. && pwd -P)
ref=$t/OS-archives/v025-remise-fermee-1212
mesure=1e9ebc0f335bff4ccb0d67939d0e04ac7f4c432d
test "$(git rev-parse HEAD)" = "$mesure"
test "$(git -C ../NovaKernel rev-parse HEAD)" = "81ab163514c0cc9d7f76d396b14c67d90a837c41"
test "$(git -C ../NovaDrivers rev-parse HEAD)" = "7929b2b5ab7454f6ccdde8e34993b20811839247"
test "$(git -C ../NovaNet rev-parse HEAD)" = "bf3f5920e43b8e17a1a4924e844ef6739a362742"
for r in . ../NovaKernel ../NovaDrivers ../NovaNet
do
  test -z "$(git -C "$r" status --porcelain)"
done
(cd "$ref"
 echo '53e8e77706eaf9533c13c5b2f824581ee37213c7e899224ba1551cac7ba97a91  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$ref/locks-1"
export LOT=remise-fermee-reproduction-01
export ARCHIVE=$t/OS-archives/$LOT
export LAB=$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
export LIM=$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build" "$a/pieces"
controle
for f in construire.zsh hotes.zsh filiations.zsh efi-build.zsh efi-run-c.zsh campagne.zsh verifier-serie.zsh verifier-serie.py pieces/plateformes.json
do
  cp "$ref/$f" "$a/$f"
  cmp "$ref/$f" "$a/$f"
done
zsh "$a/construire.zsh" "$mesure" 1 oem-mixte
zsh "$a/hotes.zsh"
zsh "$a/filiations.zsh" 1
(cd "$S"
 PATH=/usr/bin:$PATH "$py" -B components/check_sdk_registry.py "$O") >"$a/abi" 2>&1
run "$py" -B "$V/qualifier_froid.py" >"$a/froid" 2>&1
run "$py" -B "$F/relire_dmar_prive.py" "$t/OS-archives/inventaires-vtd-20261201" "$b/products/host" >"$a/dmar" 2>&1
run "$py" -B "$F/trajets.py" "$t/OS-archives/v025-courtier-passif/physique/rapports" "$b/products/host" >"$a/trajets.json" 2>"$a/trajets.err"
"$py" -B "$V/test_separation_oem.py" "$S" >"$a/separation"
zsh "$a/efi-build.zsh"
zsh -n "$a/efi-run-c.zsh"
controle
espace
~~~

**FR.** Même shell après vérification. Q35, un processeur, 384 Mio, VirtIO-blk, sans interface réseau externe. Les deux lanceurs sérialisent leurs démarrages sous le verrou partagé. Une copie OVMF inactive par campagne. Vérifier les originaux et PK/KEK/db/dbx avant et après chaque démarrage, les seules initialisations admises (`certdb=04000000`, `VendorKeysNv=01`), la suppression des copies et la libération du verrou. Arrêt sur écart, y compris si un démarrage échoue.

**EN.** Continue in the same shell after review. Q35, one CPU, 384 MiB, VirtIO-blk, no external NIC. Both launchers use the shared lock and boot serially. Use one inactive OVMF copy per campaign. Check originals and PK/KEK/db/dbx before and after each boot, permitted initializations only (listed above), copy removal and lock release. Stop on discrepancies, including failed boots.

~~~zsh
zsh "$a/efi-run-c.zsh"
cas=(mix-{tt,rr,due,sans}-{tgp,alx})
print -l -- "${cas[@]}" >"$a/cas-oem"
cmp "$a/cas-oem" "$ref/cas-oem"
zsh "$a/campagne.zsh" 1 oem "${cas[@]}"
zsh "$a/verifier-serie.zsh" 1 oem "${cas[@]}"
llvm-objcopy --strip-all "$a/elf-1/novaos" "$b/noyau-1.elf"
cmp "$b/noyau-1.elf" "$a/oem/NOVAOS.ELF"
"$py" -B "$S/$V/test_mixte_oem.py" "$a/oem" "${cas[@]}" --temoins "$t/OS-archives/v025-mixte-1212/observe-2" >"$a/mutations.json"
"$py" -B "$ref/produits.py" "$b" "$a"
controle
espace
~~~

**FR.** Depuis la remise documentaire, exécuter le lecteur sur cette nouvelle archive et comparer les verdicts et les produits séparément. Un autre répertoire peut modifier les exécutables. Conserver les premières traces et le manifeste de cette nouvelle exécution. Avant retrait, vérifier les lecteurs, chemins, dépendances QCOW2 dans les deux sens, fichiers externes et consommateurs des travaux suspendus. Ne jamais rejouer les scripts de nettoyage de l’archive de référence.

**EN.** From the delivered documentation checkout, run the reader on the new archive. Compare outcomes separately from products. A different path can change executables. Retain the first traces and new manifest. Check drives, paths, both directions of QCOW2 dependencies, external data and suspended consumers before removal. Never replay cleanup scripts from the reference archive.

## Interprétation et incidents / Interpretation and incidents

**FR.** Les scripts EFI initiaux se sont arrêtés avant toute VM. Le premier comparait les 26 lignes de `wc` comme chaîne avec espaces. La correction B contenait une citation zsh invalide. La version C vérifie numériquement le total et les lignes conformes, accepte 26 et refuse 25. [Régression du lecteur](test_verifier.py). Les sondes hôtes ont révélé des erreurs du banc (visibilité, emprunts et une période locale non transférable entre fils). La période est restée locale au fil. Les désaccords de pas et de génération sont refusés plus tôt que prévu. Les premières sorties restent dans l’archive. Aucun assouplissement des vérifications du domaine.

L’acteur est identique à celui de la capture mixte antérieure et incorporé une fois. Le noyau OEM change. Entrée +16 octets, segments chargeables dans l’ordre avec 0, 825 976, 3 906 257 et 51 octets différents par position (`ecarts-elf.json`). Ces écarts incluent les effets possibles du déplacement du code et des données. Aucune équivalence générale déduite. Les huit démarrages emploient le même dérivé chargé, SHA-256 `0e6546d5a0c9fbea0e51c341c6d213ad973e763e10b1713a51704de2e7617380`. L’avertissement `rust-objcopy` (SIGABRT, `@rpath/libLLVM.dylib` introuvable) est distinct des constructions abouties et des passes explicites `llvm-objcopy` vérifiées. Aucune modification de configuration.

Le contrôle privé précède la publication et ne change ni dimensionnement ni chemins réseau génériques. La campagne cible le passage EFI et l’usage partagé du domaine fermé sur x86. Noyaux ordinaires x86 et Arm, VT-d Q35, `modele.elf`, photo des décodeurs et Live A8 compilés seulement, avec contrôle statique de pile pour la photo. Pas de nouvelle réception de l’ensemble du menu, de NET4, d’ArmVirt, des hybrides, du 82574L, d’UTM ni des points 4/16/32/64/128 Gio. Leurs résultats antérieurs gardent leurs propres révisions.

**EN.** The first EFI scripts stopped before boot. Padded `wc` output failed a text comparison and revision B had invalid shell quoting. Revision C checks the numeric count and matching lines, accepting 26 and rejecting 25. The reader has a permanent regression. Host probes exposed test harness issues with visibility, borrowing and a non-transferable observation period, now thread-local. Stride and generation mismatches were rejected earlier than the fixture expected. Initial traces are retained. Domain checks remain in force.

The actor is unchanged from the previous combined capture and appears exactly once. The OEM kernel entry moved by 16 bytes. The four loadable segments differ at 0, 825,976, 3,906,257 and 51 byte positions respectively. Layout shifts can contribute. No general equivalence is inferred. All eight runs use the same loaded derivative identified above. The `rust-objcopy` warning is separate from successful builds and verified explicit `llvm-objcopy` runs. Configuration was unchanged.

The private check precedes publication and leaves sizing and generic network paths unchanged. This run targets EFI and the shared closed domain check on x86. Generic x86 and Arm kernels, VT-d Q35, `modele.elf`, decoder snapshot and Live A8 were built only, with static stack validation for the snapshot. Full menu, NET4, ArmVirt, hybrid, 82574L, UTM and 4/16/32/64/128 GiB runs were omitted. Historical outcomes retain their own revisions.
