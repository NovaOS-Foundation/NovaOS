# Désignation de l’enfant réseau / Network child designation · Recette FR/EN · 13 décembre 2026

[FR](README.md) · [EN](README.en.md) · [Lecteur / Reader](verifier.py) · [Tests](test_verifier.py) · [Mesures / Measurements](resultats.json)

## Révisions / Revisions

| Dépôt / Repository | Entrée / Baseline | Produit exécuté / Exercised build |
|---|---|---|
| NovaOS | `948fa1a2df90a04903474d701863a5b211a805ad` | `0a43a4484d90e89b44beb8c29439725e77bd79ca` |
| NovaKernel | `75d5d12952c92c6310bb616e0deab56ecb2922e0` | `5bfa0331eb14a83cca7db71db37523427254724f` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` | inchangé / unchanged |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` | inchangé / unchanged |

| Apport / Contribution | Révision locale / Local revision |
|---|---|
| projection_invitee · émission EFI / EFI producer | `7dbd3d2c8fa311f00a93c2ceeae4dd55cc9df3d8` |
| depot_invite · contrôle PI/GCD / PI/GCD checks | `8dd9f88fc9856a648dc75dcf95e845d737ada63f` |
| preuves_invitees · scénarios et lecteurs / scenarios and readers | `1b97f1a6aaa1af1103db0a637657811adbb3a186` |
| NovaOS · lecteur consolidé et résultats / consolidated reader and results | `d24e0f7b9a91609c9cac5be3589ba71aaa028ebb` |

**FR.** Branche `codex/ethernet-pcie-v025`. Reprise contrôlée des trois apports sans fusion de branches. Seul le verrou NovaKernel a changé parmi les neuf. Les ajouts après mesure sont limités à ce dossier. Obtenir la révision de remise avec `git log -1 --format=%H -- novaOS/docs/validation/v025-enfant-efi/README.md`. Les indices 2 et 3 désignent les produits amont et BSP seul issus de la même révision.

**EN.** The three contributions were checked and applied locally without a branch merge. Only the NovaKernel lock changed. The command above identifies the final documentation commit. Changes since measurement are confined to this directory. Build indices 2 and 3 denote the upstream and BSP-only products from one revision.

| Pièce / Artifact | SHA-256 |
|---|---|
| PE réseau / network PE | `fcf0016416d1a6c90a5a799c8a6b952fc4d5bc55252608b29d8375938d214653` |
| Noyau amont / unstripped upstream kernel | `517d2383ce9127dac19d06605267e6be96489b8e079a0954d54b9a780ad16caa` |
| NOVAOS.ELF amont / loaded upstream kernel | `1e406515cc6fea6eca15c37190c2a150284e348cc3aedc268786367ce13caaac` |
| Acteur Ring 3 / embedded actor | `ac40facbdcd6a07defbdfec837ffbf6f64e6e0a2ebec8e98d0766c8c5da814c3` |
| NOVAOS.ELF BSP seul / loaded BSP-only control | `a0f175b16f0fc9304aca275707cdeff728af99127faf351159dc01c54336c355` |
| EDU / loaded EDU kernel | `f493d14fb979a797f1f8ed97829cd82dd2bb02e24d0782651f94d68ac607150c` |
| resultats.json | `25f7eafc34d65c9a3ee768d4699cf690a13778700bf262d393b882fb7d8021c6` |

## Relecture hors ligne / Offline verification

**FR.** Exécuter depuis la racine de NovaOS à la révision de remise sous zsh. Conserver les archives privées voisines `v025-continuite-nvs-1213`, `v025-amont-efi-1213`, `v025-remise-fermee-1212`, `v025-remise-invite-1212`, `v025-observateur-suite-1212` et `v025-courtier-passif/physique/rapports` pour retrouver les références de comparaison, les produits identiques, l’acteur, le modèle Limine et les relevés. Relecture réalisée après nettoyage, 864 entrées vérifiées, 13 contre-épreuves par ISA et restitution exacte du JSON sans lancer d’exécutable archivé.

**EN.** Run under zsh at the root of the delivery checkout. Keep the private sibling directories named above for the previous network editions, identical products, actor, Limine template and archived platform reports. After cleanup both host architectures verified the manifest, ran 13 negative tests each and reproduced the JSON byte for byte without executing any archived binaries.

~~~zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1
d=novaOS/docs/validation/v025-enfant-efi
t=$(cd ../../.. && pwd -P)
a=$t/OS-archives/v025-enfant-1213
(cd "$a"
 echo '7289e6a74b00d4f9fb3a5d9256113e382de56c19b430f6d6532f6354efb63a8d  MANIFESTE' | shasum -a 256 -c -
 test "$(wc -l <MANIFESTE)" -eq 864
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/locks-2"
for cpu in arm64 x86_64;do
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$d/test_verifier.py" "$a"
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$d/verifier.py" "$a" | cmp - "$d/resultats.json"
done
shasum -a 256 "$d/resultats.json"
~~~

## Format privé / Private format

**FR.** Voir [liaison.rs](../../../tests/efi_cooperation/liaison.rs). Deux pages NVS de 4 096 octets à partir de `0x06100000`. Les éditions `NETAM003` et `NETOB003` conservent les usages distincts pièce et témoin. En octets et en intervalles semi-ouverts, [0,240) porte les champs de transport et la couverture NVS, [240,424) la désignation, [424,456) le contrôle SHA-256. Les entiers sont en petit-boutiste. Les deux plages du BAR synthétique de 128 Kio à `0x80000000` couvrent respectivement 31 pages et la dernière page. Elles décrivent le détenteur EFI 4097, distinct du PID futur. Aucune page NVS ne sert de BAR. Ce découpage fixe est une limite de l’édition de test. Une géométrie différente exigerait un format révisé. Le lecteur refuse les éditions précédentes.

**EN.** The two 4,096-byte NVS pages carry distinct record and witness roles. Half-open byte ranges encode transport and NVS coverage, the child designation and SHA-256 respectively. Integers are little-endian. The synthetic BAR covers 31 pages plus a final page, with EFI owner 4097 distinct from the future PID. The transport pages are separate. This geometry is specific to the test format and any extension requires a revised edition. Earlier formats are rejected.

## Reconstruction contrôlée / Controlled rebuild

**FR.** Pour une reproduction autorisée, utiliser une copie propre séparée de la révision mesurée, les neuf fournisseurs locaux, les outils Darwin déjà présents, les dépendances hors ligne, l’archive Limine, les relevés privés `inventaires-vtd-20261201` et un identifiant de lot neuf. Garder la même session zsh pour les deux blocs suivants. Le seuil de 50 Gio couvre les 30 Gio réservés et la marge de compilation. L’environnement vérifie les empreintes des outils. Un emplacement de compilation différent peut modifier les produits. Arrêter la reproduction à l’identique dès le premier écart et en examiner la portée. Les repères et les empreintes des images de démarrage varient. Le lecteur de consolidation ci-dessus contrôle la série datée.

**EN.** Use a separate clean checkout at the measured revision, nine local providers, existing Darwin tools, offline dependencies, retained Limine source and private platform records. Pick a fresh lot name. Use one zsh session for both blocks below. The 50 GiB start threshold covers the 30 GiB reserve and build headroom. The environment checks tool hashes. Build paths may affect products. Stop and investigate any binary mismatch. Fresh launch challenges change boot image digests. The consolidation reader above is pinned to the original archive.

~~~zsh
set -eu
set -o pipefail
umask 077
t=$(cd ../../.. && pwd -P)
ref=$t/OS-archives/v025-enfant-1213
mesure=0a43a4484d90e89b44beb8c29439725e77bd79ca
[[ "$(git rev-parse HEAD)" = "$mesure" && -z "$(git status --porcelain)" ]]
[[ "$(git -C ../NovaKernel rev-parse HEAD)" = 5bfa0331eb14a83cca7db71db37523427254724f ]]
[[ "$(git -C ../NovaDrivers rev-parse HEAD)" = 7929b2b5ab7454f6ccdde8e34993b20811839247 ]]
[[ "$(git -C ../NovaNet rev-parse HEAD)" = bf3f5920e43b8e17a1a4924e844ef6739a362742 ]]
(cd "$ref"
 echo '7289e6a74b00d4f9fb3a5d9256113e382de56c19b430f6d6532f6354efb63a8d  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$ref/locks-2"
export LOT=enfant-efi-reproduction-01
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
         historique.zsh selection-efi.py separer-amont.zsh preparer-ferme.zsh usage.zsh reemploi.rs reemploi.zsh;do
 cp "$ref/$f" "$a/"
 cmp "$ref/$f" "$a/$f"
done
mkdir -p "$a/agents/import"
for f in recette_b.sh verifier_b.py banc_b.rs Cargo.lock;do
 cp "$ref/agents/import/$f" "$a/agents/import/"
 cmp "$ref/agents/import/$f" "$a/agents/import/$f"
done
zsh "$a/construire.zsh" "$mesure" 2 oem-amont
for f in relais-2.efi elf-2/acteur.elf elf-2/novaos;do cmp "$a/$f" "$ref/$f";done
zsh "$a/relais.zsh" 2
mkdir -p "$a/agents/gestion"
cp "$ref/agents/gestion/recette.zsh" "$a/agents/gestion/"
cmp "$ref/agents/gestion/recette.zsh" "$a/agents/gestion/recette.zsh"
(cd "$S";OUT="$b/gestion-integree" zsh "$a/agents/gestion/recette.zsh") >"$a/gestion-integree" 2>&1
[[ $(grep -c 'test result: ok. 43 passed' "$a/gestion-integree") = 2 ]]
zsh "$a/reemploi.zsh"
sh "$a/agents/import/recette_b.sh" "$P/NovaKernel" "$O" "$b/interception-2" >"$a/interception-2" 2>&1
cmp "$a/agents/import/Cargo.lock" "$b/interception-2/Cargo.lock"
zsh "$a/exclusions.zsh" 2
zsh "$a/hotes.zsh" 2
zsh "$a/filiations.zsh" 2
mv "$a/chaine-2.log" "$a/chaine-1.log"
zsh "$a/cold.zsh"
controle
espace
~~~

## Campagnes Q35 / Q35 campaigns

**FR.** TCG, un vCPU, sans carte réseau externe. Les lanceurs vérifient les sélections et les produits, prennent le verrou partagé et gèrent une seule copie inactive par campagne. Vérifier les originaux et PK, KEK, db, dbx avant et après chaque démarrage, même en cas d’échec. Au premier écart, suspendre, conserver les traces et ne pas enchaîner. Contrôler le retrait de la copie et la libération du verrou. Respecter les [règles communes](../../../../AGENTS.md). Conserver uniquement les pièces nécessaires après vérification des empreintes et des dépendances des images.

**EN.** TCG, one vCPU, no external NIC. Launchers check selections and products, use the shared lock and one temporary inactive store per campaign. Check originals and PK, KEK, db, dbx around each boot including failures. Stop and preserve evidence on any mismatch. Verify removal of the temporary store and release of the lock. Follow the project rules for image dependency checks, evidence retention and cleanup.

~~~zsh
serie_amont_efi() {
 local id=$1 nom=$2
 shift 2
 controle
 espace
 [[ ! -e "$a/$nom" && ! -L "$a/$nom" && ! -e "$a/cas-$nom" && ! -L "$a/cas-$nom" ]]
 print -l -- "$@" >"$a/cas-$nom"
 (cd "$S/$V"; "$py" -B - "$nom" "$a/cas-$nom" <<'PY'
from pathlib import Path
import sys
from lire_enfant_efi import CAS
from lire_remise_invitee import CAS as fermes
nom=sys.argv[1]
attendus=fermes if nom=="ferme" else CAS
if nom=="amont-4096":
    attendus=[n for n in CAS if n[6:].rsplit("-",1)[0] in ("ok","attribut-temoin","concurrent","detenteur","route","rupture")]
assert Path(sys.argv[2]).read_text().splitlines()==list(attendus)
PY
 )
 zsh "$a/campagne.zsh" "$id" "$nom" "$@"
 zsh "$a/verifier-serie.zsh" "$id" "$nom" "$@" >"$a/verification-$nom"
 llvm-objcopy --strip-all "$a/elf-$id/novaos" "$b/noyau-$nom.elf"
 cmp "$b/noyau-$nom.elf" "$a/$nom/NOVAOS.ELF"
 zsh "$a/mutations.zsh" "$nom"
 controle
}
serie_amont_efi 2 amont amont-{ok,sans,incomplete,autre,generation,carte,usage,domaine,titulaire,retrait-avant,retrait-retour,signal,sans-carte,attribut-temoin,type-temoin,trou-temoin,absent-enfant,producteur,parent,fonction,concurrent,detenteur,attribut,trou,recouvrement,demarrage,generation-enfant,epoque,sortie,boot,agents,memoire,route,rupture,identite,classe,bar,segment,usage-enfant}-{tgp,alx}
zsh "$a/historique.zsh" construire
zsh "$a/separer-amont.zsh"
serie_amont_efi 2 amont-4096 amont-{ok,attribut-temoin,concurrent,detenteur,route,rupture}-{tgp,alx}
cmp "$a/retrait-efi/kernel" "$ref/retrait-efi/kernel"
zsh "$a/historique.zsh" executer
zsh "$a/usage.zsh" >"$a/usage" 2>&1
zsh "$a/preparer-ferme.zsh"
for f in acteur.elf novaos;do cmp "$a/elf-3/$f" "$ref/elf-3/$f";done
serie_amont_efi 3 ferme ferme-{ok,prefixe,sans,enfant,epoque,titre,garde,emission,incomplete,sortie-avant,retrait-avant,sortie-retour,retrait-retour}-{tgp,alx}
controle
espace
~~~

## Résultats et limites / Results and limits

Les séries hôtes se recouvrent. Les lignes ci-dessous ne s’additionnent pas. Les mutations s’appliquent aux traces après exécution. / Host suites overlap. Do not sum rows. Mutations operate on completed traces.

| Contrôle / Check | Darwin ARM64 et x86_64 sous Rosetta, par ISA / per ISA |
|---|---|
| Producteur EFI / EFI producer | 22 tests dont 7 du format / including 7 format tests |
| Import BSP et usages / BSP import and purposes | 17 tests et 110 cas d’import, 10 contrôles de format et d’usage / 17 tests and 110 import cases, 10 format and purpose checks |
| Gestionnaire / Manager | 43 tests, dont 33 du parcours natif / including 33 native path tests |
| Continuité fermée / Closed continuity | 38 cas par famille, 76 au total / 38 cases per family, 76 total |
| Réservation, unité, parcours, entrée froide / Reservation, unit, native path, cold entry | 62, 51, 33, 69. Deux épreuves privées hors suite, rejouées sur les dossiers DMAR et trajets / two private checks run separately against archived DMAR and route inputs |
| Réemploi / Reuse | Emploi unique compilé, réemploi du titre et du Gel refusé par E0382. Seconde remise refusée à l’exécution / Single use compiled, double moves rejected with E0382. Second handover rejected at runtime |
| Lecteurs / Readers | 8 enfant, 7 NVS, 6 amont, 4 remise, 4 lanceur, 13 consolidation / child, NVS, upstream, handover, launcher and consolidation |
| Altérations rejetées / Rejected mutations | 32 946 à 384 Mio, 5 258 à 4 Gio, 4 640 BSP seul. Total 42 844 / 384 MiB, 4 GiB, BSP-only control |
| Éditions / Editions | 42 traces v2 × 78 choix v3, 3 276 associations refusées / 3,276 cross-edition combinations rejected |

**FR.** Trois contrôles de filiation, neuf verrous, 48 sélecteurs ABI et 257 fonctions contrôlés. Exclusions de construction du PE et des deux profils fermés, respectivement 6, 13 et 13. Les 70 refus sur dossiers PC, dont 40 TGP et 30 ALX, et le veto GM107 restent inchangés. Les 629 entrées de la référence NVS précédente ont été vérifiées et ses 71 démarrages relus hors ligne à leur révision. Aucun nouveau démarrage v2.

**EN.** Three lineage checks, nine locks, 48 ABI selectors and 257 functions checked. The PE and two closed profiles excluded 6, 13 and 13 incompatible builds respectively. The 40 TGP and 30 ALX archived rejections and the GM107 veto stand. The previous 629-entry archive verified and its 71 boots were reread offline at their original revision. No fresh v2 boots.

**FR.** Les deux noyaux fermés ont changé de point d’entrée et de segments. Les deux ont été exécutés. Le témoin BSP seul à 384 Mio donne deux éligibilités et 24 refus. EDU donne `FERME_RAM` en 0 et `QUARANTAINE` en 7 et 13. Les données en lecture seule ont changé dans EDU et les cinq produits froids malgré un segment exécutable principal identique. Le JSON détaille les segments et les ELF embarqués modifiés. Les comparaisons portent sur 21 201 octets différents pour EDU, 531 292 chacun pour A8 et photo, 418 807 chacun pour x86 et Q35 et 264 157 pour Arm. Seul EDU parmi ces six a redémarré. Aucune équivalence binaire globale n’est déduite.

**EN.** Both closed kernels have changed entry points and segments. Both ran. The 384 MiB BSP-only control yielded two eligible runs and 24 refusals. EDU returned `FERME_RAM` for 0 and `QUARANTAINE` for 7 and 13. EDU and five cold products retain their main executable segment but differ in read-only data, including embedded ELFs. The byte counts above correspond to EDU, A8 and decoder snapshot, x86 and Q35, and Arm respectively. Only EDU among these six was booted. No global binary equivalence is assumed.

**FR.** Les pages NVS, la largeur d’adresse et l’allocateur sont inchangés. La nouvelle géométrie fixe de la désignation tient dans les mêmes pages. 4 Gio exerce les cadres au-delà de 32 bits. Les points 16, 32, 64 et 128 Gio ne sont pas rejoués. Aucun chemin d’activation ou de stockage n’a été étendu. Les profils actifs OEM, NET4, 82574L, hybrides, ArmVirt, UTM, le menu complet et les entrées Live ne sont pas qualifiés ici.

**EN.** NVS pages, address width and allocator are unchanged. The new record fits in the same pages and 4 GiB exercises frames above 32 bits. The 16, 32, 64 and 128 GiB points were omitted. No active or storage path was extended. This run does not qualify active OEM, NET4, 82574L, hybrid profiles, ArmVirt, UTM, full menu coverage or Live entry points.

## Incidents et clôture / Incidents and cleanup

**FR.** La première compilation du banc hôte de gestion a échoué avec E0433, faute de réexporter `annexe_optique` dans le banc. Le journal `agents/gestion/build-aarch64-v1.log` est conservé. Le correctif précède le commit de l’agent. Les 43 tests recompilés réussissent sur les deux ISA. Le contrôle automatique a refusé le formatage direct de `mac_passif.rs` pour préserver les changements en cours. Aucun nouvel essai d’écriture par le formateur. La vérification sur copie a montré uniquement une différence de présentation de l’attribut conditionnel. Le correctif d’instrumentation est conservé dans `instrumentation.patch`. Le premier contrôle de processus de l’agent était restreint. L’intégrateur a contrôlé processus et fichiers ouverts avec les autorisations du banc. Aucun échec Q35.

**EN.** The first host manager harness build failed with E0433 because the harness omitted the `annexe_optique` re-export. The first log was retained. The agent corrected it before committing and both host ISAs passed all 43 tests. Automatic review declined direct formatting of `mac_passif.rs` to preserve pending work. There was no repeat formatting write. A copy-only comparison showed a cosmetic line wrap of the conditional attribute. The instrumentation patch was retained. The agent’s initial process check was restricted. The integrator checked processes and open files with bench authorization. No Q35 run failed.

**FR.** Quatre séries séquentielles, quatre copies inactives retirées, 119 contrôles de démarrage avant et après, originaux inchangés et verrou libéré. Après vérification du manifeste intermédiaire et des dépendances des 119 images, retrait des sorties propres au lot. Aucun disque de campagne archivé. Le lot occupe 81 848 Kio. Sur 21 produits inventoriés, deux références identiques ont été réutilisées. Les archives totalisent 135,53 Gio. Elles dépassent l’objectif de 100 Gio afin de conserver les preuves et références historiques. Revoir les doublons à la prochaine revue d’archives avant tout retrait. Le volume OS-build revient à 10 470 932 Kio. Pic observé du lot 4,45 Gio, minimum de 231,77 Gio disponibles, 236,13 Gio après nettoyage.

**EN.** Four sequential campaigns, four temporary inactive stores removed, 119 before-and-after boot checks, unchanged originals and a released lock. After the intermediate manifest and image dependency checks, this lot’s temporary outputs were removed. No campaign disk was archived. The lot occupies 81,848 KiB with two identical product references reused among 21 catalogued products. Historical evidence accounts for the archive budget overrun. Review duplicates before any future removal. OS-build returned to 10,470,932 KiB. Observed peak for the lot was 4.45 GiB, minimum free space 231.77 GiB and final free space 236.13 GiB.

| Inventaire local / Local inventory | Branches locales / Local branches | Références distantes locales / Cached remote branches | Arbres / Worktrees |
|---|---:|---:|---:|
| NovaOS | 30 | 1 | 17 |
| NovaKernel | 14 | 1 | 6 |
| NovaDrivers | 8 | 1 | 7 |
| NovaNet | 5 | 0 | 4 |

**FR.** Un chantier actif, trois arbres NovaOS existants réutilisés pour le travail simultané des agents. Les branches et arbres historiques ou suspendus sont conservés en attente de vérification de leur publication et des dépendances. Aucun contact avec GitHub, effectifs distants actuels inconnus.

**EN.** One active workstream reused three existing NovaOS worktrees for parallel work. Historical and suspended branches and worktrees remain pending publication and dependency checks. No GitHub contact. Current remote counts are unknown.
