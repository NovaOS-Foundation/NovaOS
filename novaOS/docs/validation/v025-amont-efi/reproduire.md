# Remise réseau EFI · Recette FR/EN · 13 décembre 2026

[FR](README.md) · [EN](README.en.md) · [Lecteur / Reader](verifier.py) · [Tests](test_verifier.py) · [Mesures / Measurements](resultats.json)

## Révisions / Revisions

| Dépôt / Repository | Entrée / Baseline | Produit exécuté / Exercised build |
|---|---|---|
| NovaOS | `cb9d51b49be3fa07e684867d027b7af08553815d` | `37985aa68d0add70d5b0ce263f86b4f5664ed91e` |
| NovaKernel | `9622ecf3dacbfde7d407eaedeae0f97c745b769e` | `9bbee6fc05cde665cb81b31f49d293b807cad5b6` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` | inchangé / unchanged |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` | inchangé / unchanged |

| Apport / Contribution | Révision locale / Local revision |
|---|---|
| projection_invitee · émission EFI / EFI producer | `aa79bc578d2a7d9286adad718404c4aca1856eb0` |
| depot_invite · import NovaKernel | `6102c8fb6668c1bd32233c0a162c1f9489293506` |
| preuves_invitees · scénarios et lecteurs / scenarios and readers | `47019729eb925b7b56d50eace68c2f04216f6551` |
| NovaOS · assemblage initial sans VM / first candidate, no VM | `674435e9ccbdfbcb7b3fe58b02146c4a91b011f8` |
| NovaOS · lecteur consolidé et sonde / consolidated reader and probe | `0168eda2dc7a5da028b1f3d5f9e285f285a4c699` |

**FR.** Branche `codex/ethernet-pcie-v025`. Reprise contrôlée des changements des trois branches, sans fusion. Seul le verrou NovaKernel a changé parmi les neuf. Le dernier commit de documentation s’obtient par `git log -1 --format=%H -- novaOS/docs/validation/v025-amont-efi/README.md`. Aucun changement depuis la mesure hors de ce dossier. Le noyau, l’acteur et le PE amont des deux candidats comparés sont identiques octet pour octet. La seconde révision a corrigé deux lanceurs et ajouté leur test. Les VM ont utilisé cette seule révision. Les contrôles hôtes initiaux restent attribués à la première.

**EN.** The three contributions were applied after review without branch merges. NovaKernel was the only updated lock out of nine. Use the command above to identify the documentation commit. The first and second upstream kernels, actor and PE were byte-identical. The second revision corrected two launchers and added their test. All VM results belong to the second revision. Initial host tests belong to the first. Only the validation directory changed after measurement.

| SHA-256 | Pièce / Artifact |
|---|---|
| `421a1be7ef5851ae9ce7d416b7e99a3dcd3b5868ade49761fbf3ac5b2afd511a` | PE amont / upstream PE |
| `e402971043cce201b5a46889bd260a892be05a5b0000bbf0f5fad26b1600f3e4` | noyau amont / unstripped upstream kernel |
| `b9710019d287898cec1b6ed938d5e46a0c82025627e45b9e873ec49de4134939` | NOVAOS.ELF amont / loaded upstream kernel |
| `ac40facbdcd6a07defbdfec837ffbf6f64e6e0a2ebec8e98d0766c8c5da814c3` | acteur Ring 3 unique incorporé / sole embedded Ring 3 actor |
| `5697dda40108265c4e91c3c85c8f75a7b818e4dcef3a9bfe16b3b85df635fbdd` | NOVAOS.ELF fermé antérieur reconstruit / rebuilt BSP-only control |
| `177a6d17ba937d9c74fa6cabf699c1938941aed4b5eb8b6c73e6b4a8b81075e7` | noyau des trois témoins EDU / EDU kernel |
| `72f3b043d199e99228aeab8d6092452838eec6cd8c8cc5ab6a243154707a02cf` | resultats.json |

## Relecture hors ligne / Offline verification

**FR.** Dans le dépôt de remise sous zsh. Conserver les dossiers privés frères `v025-remise-fermee-1212` (deux produits identiques et dossiers de plateformes), `v025-remise-invite-1212` (acteur), `v025-observateur-suite-1212` (modèle Limine) et `v025-courtier-passif/physique/rapports` (anciens relevés). Le lecteur rapproche les reçus, produits, paramètres, traces, mesures du magasin et soldes de réservation sans exécuter de programme des archives. Ce bloc a été vérifié après retrait des temporaires.

**EN.** Run in the delivery checkout using zsh. Keep the four private sibling directories named above for the two referenced binaries, platform data, previous actor, Limine template and archived reports. The reader checks receipts, products, launch inputs, traces, firmware controls and retained reservations without running archived binaries. This block was verified after cleanup.

~~~zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1
d=novaOS/docs/validation/v025-amont-efi
t=$(cd ../../.. && pwd -P)
a=$t/OS-archives/v025-amont-efi-1213
(cd "$a"
 echo '5bdee3c6bc9c2337f8239d8e6f0979606885b10196a88ae01b372a432be84fdd  MANIFESTE' | shasum -a 256 -c -
 test "$(wc -l <MANIFESTE)" -eq 577
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/locks-2"
for cpu in arm64 x86_64;do
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$d/test_verifier.py" "$a"
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$d/verifier.py" "$a" | cmp - "$d/resultats.json"
done
shasum -a 256 "$d/resultats.json"
~~~

## Recette de construction / Rebuild procedure

**FR.** Pour un nouveau banc autorisé uniquement, dans une projection de travail Foundation propre sur le candidat exécuté, séparée de la branche de remise. Les outils préinstallés sont contrôlés par `env.zsh`. Prévoir les neuf fournisseurs, les relevés privés et la source Limine déjà archivés. Choisir un nom de lot neuf. La recette regroupe sur le candidat 2 les contrôles initialement répartis entre candidats. Les fichiers hôtes indexés par candidat portent donc le suffixe 2. Le lecteur consolidé ci-dessus vise exclusivement l’archive datée de référence. Une reproduction obtient de nouveaux repères et empreintes d’images. Ne pas réutiliser les scripts de retrait propres à la campagne initiale.

**EN.** Only for a newly authorized run in a separate clean Foundation checkout at the exercised revision. Use the preinstalled tools checked by `env.zsh`, nine providers, existing private inputs and archived Limine source. Select a fresh lot name. This rebuild groups the original two candidates’ checks on candidate 2, so candidate-indexed host logs now use suffix 2. The consolidated reader above pins the original dated archive. Reproduction generates new challenges and image digests. Never replay the original run’s cleanup scripts.

~~~zsh
set -eu
set -o pipefail
umask 077
t=$(cd ../../.. && pwd -P)
ref=$t/OS-archives/v025-amont-efi-1213
mesure=37985aa68d0add70d5b0ce263f86b4f5664ed91e
[[ "$(git rev-parse HEAD)" = "$mesure" && -z "$(git status --porcelain)" ]]
[[ "$(git -C ../NovaKernel rev-parse HEAD)" = 9bbee6fc05cde665cb81b31f49d293b807cad5b6 ]]
[[ "$(git -C ../NovaDrivers rev-parse HEAD)" = 7929b2b5ab7454f6ccdde8e34993b20811839247 ]]
[[ "$(git -C ../NovaNet rev-parse HEAD)" = bf3f5920e43b8e17a1a4924e844ef6739a362742 ]]
(cd "$ref"
 echo '5bdee3c6bc9c2337f8239d8e6f0979606885b10196a88ae01b372a432be84fdd  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$ref/locks-2"
export LOT=amont-efi-reproduction-01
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
         historique.zsh selection-efi.py separer-amont.zsh preparer-ferme.zsh;do
 cp "$ref/$f" "$a/"
 cmp "$ref/$f" "$a/$f"
done
mkdir -p "$a/agents/import"
for f in recette.sh import_final.py Cargo.lock;do
 cp "$ref/agents/import/$f" "$a/agents/import/"
 cmp "$ref/agents/import/$f" "$a/agents/import/$f"
done
zsh "$a/construire.zsh" "$mesure" 2 oem-amont
zsh "$a/relais.zsh" 2
zsh "$a/exclusions.zsh" 2
zsh "$a/hotes.zsh" 2
zsh "$a/filiations.zsh" 2
zsh "$a/cold.zsh"
for cpu in arm64 x86_64;do
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$S/$V/test_relais_amont.py" -v
done
controle
espace
~~~

**FR.** Même shell après comparaison des produits, des verrous, du reçu de construction et des exclusions. La sélection est explicite et ordonnée, le nominal de chaque famille précède le repère étranger. Chaque série utilise le verrou commun et une seule copie inactive, avec contrôle des originaux et des données et métadonnées PK, KEK, db, dbx avant et après chaque démarrage. Seules les variations ordinaires admises et les deux initialisations OVMF prévues sont autorisées. Arrêter au premier écart et garder la trace. Les scripts de vérification comparent aussi le contenu du support et les entrées figées.

**EN.** Continue in the same shell after reviewing products, locks, build receipt and exclusions. Each family’s nominal case precedes its foreign challenge. Each series uses the shared lock and one temporary inactive copy. Check originals and PK, KEK, db, dbx data and metadata before and after each boot. Only approved ordinary changes and the two permitted OVMF initializations are allowed. Stop on any mismatch and keep the first trace. Verification also checks image contents and frozen inputs.

~~~zsh
serie_amont_efi() {
 local id=$1 nom=$2
 shift 2
 controle
 espace
 print -l -- "$@" >"$a/cas-$nom"
 cmp "$a/cas-$nom" "$ref/cas-$nom"
 zsh "$a/campagne.zsh" "$id" "$nom" "$@"
 zsh "$a/verifier-serie.zsh" "$id" "$nom" "$@" >"$a/verification-$nom"
 llvm-objcopy --strip-all "$a/elf-$id/novaos" "$b/noyau-$nom.elf"
 cmp "$b/noyau-$nom.elf" "$a/$nom/NOVAOS.ELF"
 zsh "$a/mutations.zsh" "$nom"
 controle
}
serie_amont_efi 2 amont amont-{ok,sans,incomplete,autre,generation,carte,usage,domaine,titulaire,retrait-avant,retrait-retour,signal}-{tgp,alx}
zsh "$a/historique.zsh" construire
zsh "$a/separer-amont.zsh"
serie_amont_efi 2 amont-4096 amont-{ok,signal}-{tgp,alx}
zsh "$a/historique.zsh" executer
zsh "$a/preparer-ferme.zsh"
serie_amont_efi 3 ferme ferme-{ok,prefixe,sans,enfant,epoque,titre,garde,emission,incomplete,sortie-avant,retrait-avant,sortie-retour,retrait-retour}-{tgp,alx}
controle
espace
~~~

**FR.** Pour la [sonde complémentaire](usage.zsh), utiliser les sources de remise, le même environnement du lot et un dossier de sortie neuf. La sonde vérifie que les deux modules inclus sont identiques à ceux de l’assemblage. Sur le rejeu ci-dessus substituer uniquement `tests-amont-2` à `tests-amont-1` dans une copie privée du script sous OS-build. Le cas EDU 0 doit déjà avoir été validé. Vérifier les journaux de chaque série, conserver les produits et les contre-exemples utiles, vérifier les dépendances avant de retirer les supports et les temporaires de ce seul rejeu.

**EN.** For the [additional probe](usage.zsh), use the delivery sources, the same lot environment and a fresh output directory. Both included modules must match the assembly. For the rebuild above replace only `tests-amont-1` with `tests-amont-2` in a private script copy under OS-build. EDU case 0 must have passed first. Review each series, retain products and useful counterexamples, and check dependencies before removing only this replay’s temporary images and outputs.

## Contrôles et incidents / Checks and incidents

- **FR.** Par ISA hôte, 10 tests EFI, 4 tests et 58 cas de la projection d’import, 3 tests du lecteur de pages historique et 5 tests de la sonde de consommation dont deux tests de format déjà comptés. 76 cas de continuité pour les deux familles, refus de compilation E0382 et E0451, 62 tests de réservation, 51 d’unité, 33 de parcours et 69 à froid. Les deux tests à entrées privées sont ignorés dans la passe générique. Les relevés DMAR et trajets ont leurs relectures séparées. Neuf tests de dossiers par ISA. Six tests du lecteur amont, quatre de l’ancien, deux de la console, sept du contrôle consolidé par ISA. Hors de ces totaux, 13 exclusions de construction pour chacun des deux profils, six pour le PE, trois tests de filiation et 9 + 5 contrôles du registre ABI. Les 48 sélecteurs sont préservés.
- **EN.** Per host ISA, 10 EFI tests, 4 tests and 58 import projection cases, 3 historical page reader tests and 5 consumption probe tests including two overlapping format tests. 76 continuity cases across both families, E0382 and E0451 compilation rejections, 62 reservation, 51 unit, 33 path and 69 cold tests. Two private-input cases were skipped in the generic run. DMAR and route checks have separate offline runs. Nine platform, six upstream reader, four previous reader, two console and seven consolidated reader tests per ISA. Separately, 13 build exclusions per profile, six PE exclusions, three ancestry tests and 9 + 5 ABI registry checks. All 48 selectors remain intact.

| Écart / Finding | Correction et preuve / Fix and evidence |
|---|---|
| Le premier brouillon d’import acceptait une plage dépassant la géométrie physique sans débordement arithmétique. / The draft importer accepted an out-of-range end without integer overflow. | Vérifier aussi la borne `PHYS_MASK + PAGE`. / Check the physical limit too. `agents/import/avant.log`, `apres.log`, régression dans / regression in `firmware.rs`. Avant commit / pre-commit. |
| Le brouillon de mutations indexait une chaîne comme un dictionnaire. / A draft mutation indexed a string as a dictionary. | Corriger les types dans la sonde puis rejouer les mutations. / Fix the probe inputs and replay. `agents/lecteur/initial-lecteur.log`, `test_amont_efi.py`. |
| Homebrew E0463 sur x86_64, avertissement libLLVM et chemin privé de sha2 dans un premier PE. / Missing x86_64 core, libLLVM warning and local path in an early PE. | Chaîne rustup stable installée, sondes sans suppression des symboles, chemins remappés et `verifier_pe`. / Existing rustup stable, unstripped probes, remapped paths and PE checks. `agents/emission/validation-v2`, `validation-v4`, `agents/import/candidat1.log`. Aucun de ces PE lancé / none booted. |
| Le lanceur du candidat `674435e9` ne captait que la série. L’application écrit sur 0xe9. / The first candidate missed the EFI debug port. | Échec avant VM dans `initial-console`, flux commun uniquement sur demande du profil amont, test permanent [test_relais_amont.py](../../../tests/vtd_natif/test_relais_amont.py) dans `37985aa6`. / Preflight failure, explicit upstream-only multiplexing and permanent test. |
| Comparaison initiale des reçus trop stricte après changement de révision. / First receipt comparison overlooked embedded history. | Vérifier le commit et les 22 arbres incorporés par révision, puis comparer les autres données. / Check each commit and 22 embedded trees before comparing the remaining fields. `initial-recus.txt`, `revoir-recus.py`, `recus-1-2`. |
| L’ancien ELF fermé reconstruit diffère de `f2f0db17`. / The rebuilt closed control differs from its earlier build. | `ecarts-elf.json` relève 837 132 octets différents dans le segment de code, dont 48 supplémentaires, 2 870 080 en données constantes et 80 en données modifiables. Les 26 cas ont été rejoués sur ce produit. / The code segment differs at 837,132 bytes including 48 added bytes, read-only data at 2,870,080 bytes and writable data at 80. All 26 controls ran on this product. Aucune équivalence globale supposée / no blanket equivalence claim. |

**FR.** Les avertissements de dépréciation de l’outil de lecture EFI ont été conservés. Le formatage de la sonde et la ligne vide finale du lecteur ont été corrigés avant le commit des résultats et les contrôles rejoués. Aucun rejet de démarrage imprévu. Le point 4 Gio vérifie un placement réel au-dessus de 32 bits pour les cadres alloués, la plage NVS demeurant basse. Les autres tailles de la matrice (16, 32, 64, 128 Gio) et ArmVirt ne sont pas exercées dans ce profil x86_64 privé. Aucun chemin d’activation ou de trafic n’a été ajouté. Ni les entrées physiques, ni le menu complet, ni les séries actives NET4, OEM ou hybrides ne sont requalifiés. Les résultats antérieurs conservent leurs révisions et leur portée.

**EN.** EFI reader deprecation warnings were retained. Probe formatting and a trailing blank line in the reader were fixed before committing results and the checks were rerun. No unexpected boot rejection. At 4 GiB an allocated frame is above 32 bits while the NVS range remains low. The remaining matrix points (16, 32, 64, 128 GiB) and ArmVirt were omitted for this private x86_64 profile. There is no new activation or traffic path. Physical entries, full menu and active NET4, OEM and hybrid series were not requalified. Existing evidence retains its original revisions and scope.

## Clôture / Close-out

- **FR.** Quatre séries Q35 en exclusivité, quatre copies inactives successives retirées sous verrou, originaux inchangés, verrou libre. Les 57 images ont été rapprochées des empreintes de démarrage. Contrôle de dépendances sur 934 liens, 337 QCOW et 300 300 fichiers de configuration et recettes de proximité jusqu’à 1 Mio. Les 41 sorties dérivées, dont ces images, ont été retirées après contrôle, puis les trois assemblages temporaires. Assemblages vérifiés contre 9 168, 9 175 et 9 176 fichiers respectivement à la référence, au candidat initial et au candidat exécuté. Aucun retrait d’un chantier précédent.
- **EN.** Four exclusive sequential Q35 series, four temporary inactive copies removed under lock, originals unchanged and lock released. All 57 images matched boot digests. The dependency check covered 934 links, 337 QCOW files and 300,300 nearby configuration files and recipes up to 1 MiB. After verification, 41 derived outputs including the images were removed, followed by the three temporary assemblies. Baseline, first and exercised assemblies matched 9,168, 9,175 and 9,176 files respectively. No removal from an earlier project.
- **FR/EN.** Prévision / estimate 18 Gio/GiB, observation du lot / observed lot 4,47 Gio/GiB. Minimum libre relevé / sampled free minimum 232,65 Gio/GiB. Après retrait / after cleanup 237,00 Gio/GiB. `OS-build` 10 470 932 Kio/KiB avant et après / before and after. Archives 141 882 496 → 141 959 656 Kio/KiB, delta global / global delta +77 160 Kio/KiB. Dossier privé / private folder 77 164 Kio/KiB. Deux références réutilisées sur 21 produits, 45 pièces de sondes pour 33 contenus / two of 21 products referenced by digest, 45 probe files covering 33 contents. Total 135,38 Gio/GiB au-delà de la cible 100 pour préserver les preuves et dépendances / above the 100 GiB target to retain evidence and dependencies. Revue des doublons à la prochaine revue d’archives / review duplicates at the next retention review.
- **FR/EN.** NovaOS, NovaKernel, NovaDrivers, NovaNet dans cet ordre / in order. Branches locales / local branches 25, 13, 8, 5. Worktrees 17, 6, 7, 4. Références de suivi locales / local remote-tracking refs 1, 1, 1, 0. GitHub non consulté / not contacted. Un chantier coordonné avec trois contributions parallèles terminées / one coordinated workstream with three completed parallel contributions. Trois espaces existants réutilisés, aucun nouveau. Branches et espaces des agents maintenus en attente de preuve de publication et d’ascendance, travaux suspendus et assemblages protégés inchangés / three existing worktrees reused, none created. Agent branches and worktrees retained pending publication and ancestry evidence. Suspended work and protected assemblies untouched.
