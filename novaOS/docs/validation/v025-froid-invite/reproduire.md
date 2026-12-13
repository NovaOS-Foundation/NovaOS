# Recette et preuves · Procedure and evidence

13 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Lecteur hors ligne / offline reader](relire.py)

| Origine / source | Commit |
|---|---|
| NovaOS entrée / input | `3fb87262a080aa9f2ab18aaca7143f8cc7538d16` |
| NovaKernel entrée / input | `0a9ff719525d7c0184f755dd11eda5e21517cf39` |
| Fournisseur / provider, NovaKernel | `a7d8854521ced217ce5ca9d241566a6eb3595e89` |
| Titulaire / owner, NovaKernel | `0c9fba47202202e9b13e5e24c43656bcc94f7813` |
| Preuves / checks, NovaOS | `b93c332c1520e419052d92a18d89cca2a22019a2` |
| NovaKernel intégré / integrated | `4dec9206961e1ce57b4f006e70539a66006f75be` |
| NovaOS mesuré / tested | `4bca060d1bb9021ada0004534c8f9f6fceae9e5f` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR.** Intégration par reprise contrôlée, sans fusion. Fichiers des deux agents noyau identiques, activation du profil limitée par Cargo, build.rs et la projection MAC. Le lecteur intégré exige la distinction explicite entre transport v3 et origine RAM. Voir `adaptation-lecteur.diff`. Un seul verrou revu sur neuf. La remise documentaire ajoute ce dossier après mesure.

**EN.** Controlled integration without merging. Both kernel agents’ files match. Cargo, build.rs and the MAC projection restrict the profile. The integrated reader requires separate v3 transport and RAM origin labels. See `adaptation-lecteur.diff`. One of nine locks changed. The delivery adds only this directory after measurement.

## SHA-256

| Pièce / item | SHA-256 |
|---|---|
| `OS-archives/v025-froid-invite-1312/MANIFESTE` · 221 | `aa2f165f1c146be27a345dfbd5ae7fcf159700acff2b63035df1e48877c8b26f` |
| `components/novakernel.lock.json` | `af32bd56444b686e26c9f4398f514d9df2b52507e91cddf390110b203bde0e39` |
| `recu.json` · 9 303 fichiers / files | `6fbc69c99c2f1ace94758c8248ac0515e213a5a5615dc2caaa3a9ddd387abfa2` |
| Froid / cold · novaos | `5ca75788622444b54ba026c9f67f83e213fcaab6baecf5fb33d480fb479c27ca` |
| Froid / cold · NOVAOS.ELF | `b1804d0adf07b55b124070ebc5b6906852d5b06b5d986d07fb38a2ea8c0e8904` |
| Amont / reserved · novaos | `4a66b271697f05070bd51b25c4045ab374790f0ba64bb7365648c67ffdfe2430` |
| Amont / reserved · NOVAOS.ELF | `abbcc74855774c385df36a3ad9e9f504173fdee6e64021526a9e1da0fb3663ea` |
| `v025-agents-1213/elf-2/acteur.elf` | `ac40facbdcd6a07defbdfec837ffbf6f64e6e0a2ebec8e98d0766c8c5da814c3` |
| `v025-agents-1213/relais-2.efi` | `75d299600d991153fff2e7a414984755b30fb25c7e9667be33689f489ee77a06` |
| `campagne.zsh` | `6eab84ceb9d884a1142edcd5b0ce394c0d063c0f0f98220f812ea955371098c4` |
| `relire.py` | `3a42bcc68e9e63b08018837c573144414fc8a7ec67acdff7ca18f89a5af7dc53` |

## Relecture sans VM · Offline replay

**FR.** Depuis la remise NovaOS Foundation. Utiliser les dépôts fournisseurs locaux et un assemblage de la révision mesurée. Si nécessaire, préparer d’abord cet assemblage avec les quatre premières commandes de construction ci-dessous et la fonction `assemble`. La variable `S` désigne cet assemblage vérifié sous OS-build. Conserver les deux références privées voisines. Aucune valeur brute de boot_id n’est demandée.

**EN.** Start in the Foundation NovaOS delivery checkout. Use the local supplier repositories and the tested revision. If needed, prepare that assembly first using the environment and `assemble` step below. Set `S` to its checked assembly under OS-build and keep both adjacent private references. No raw boot ID is needed.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_ALLOW_PROTOCOL=file CARGO_NET_OFFLINE=true
archive="$(cd ../../.. && pwd -P)/OS-archives/v025-froid-invite-1312"
dossier=novaOS/docs/validation/v025-froid-invite
(cd "$archive"
 echo 'aa2f165f1c146be27a345dfbd5ae7fcf159700acff2b63035df1e48877c8b26f  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$archive/lecture.sha256"
(cd "${S:?}" && /opt/homebrew/bin/python3 -B components/novacoreutils.py check)
for isa in arm64 x86_64; do
  /usr/bin/arch "-$isa" /usr/bin/python3 -B "$dossier/relire.py" "$archive" "$S" | cmp - "$archive/bilan-$isa"
done
```

**FR.** Pour reconstituer l’assemblage, `LOT` désigne un nom libre, `ARCHIVE` une sortie privée neuve, `LAB` le Python du banc déjà installé et `LIM` l’archive locale Limine 10.8.5. Exporter les quatre variables avant de charger le script. Le [script commun](../v025-anneaux-invites/env.zsh) contrôle les empreintes des outils. N’utiliser ni l’archive de preuve ni un assemblage protégé comme sortie.

**EN.** To rebuild the assembly, set `LOT` to an unused name, `ARCHIVE` to a new private destination, `LAB` to the existing lab Python and `LIM` to the local Limine 10.8.5 archive. Export all four variables before sourcing the script. The common script checks tool hashes. Keep evidence and protected assemblies read-only.

```zsh
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" ]]
mkdir -p "$b/tmp" "$b/OS-build"
assemble 4bca060d1bb9021ada0004534c8f9f6fceae9e5f "$S"
(cd "$S" && "$py" -B components/novacoreutils.py check)
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/froid" --prise-froide
run "$py" -B "$V/remise_fermee.py" "$b/OS-build/continuite"
run "$py" -B "$V/reservation.py" "$b/OS-build/reservation"
run "$py" -B "$F/hotes.py" "$b/OS-build/host"
for isa in arm64 x86_64; do
  for nom in froid_q35 froid_invite remise_invitee enfant_efi continuite_nvs amont_efi relais_amont dxe_q35 ouvertures_q35 agents_q35; do
    run /usr/bin/arch "-$isa" /usr/bin/python3 -B "$V/test_$nom.py"
  done
done
```

| Exécuté par ISA / Run per ISA | Darwin ARM64 | Darwin x86_64 Rosetta |
|---|---:|---:|
| Jonction froide / cold integration | 12 | 12 |
| Refus de compilation / compile rejections | 7 | 7 |
| Continuité réservée / reserved continuity | 1 | 1 |
| Réservation / reservation | 62 | 62 |
| Coopération / cooperation | 70 | 70 |
| DMAR et décodeurs privés / private DMAR and decoders | 2 | 2 |
| Parcours natif projeté / projected admission | 33 | 33 |
| Lecteur plateforme / platform reader | 9 | 9 |
| Tests Python de sélection et lecture / selection and reader tests | 46 | 46 |
| Mutations de traces froides / cold trace mutations | 3 946 + 570 | 3 946 + 570 |

**FR.** Les deux cas privés ignorés par défaut ont été exécutés à part par `relire_dmar_prive.py` et `trajets.py`. Voir `dmar.log`, `trajets.log`, `plateformes-*.log`, `parcours-*.log` et `produits`. Le registre ABI donne 48 sélecteurs, 9 + 5 tests. Les trois contrôles de composition ont chacun rejeté 13 combinaisons. Vérification de types x86_64 par défaut, fermé et amont, AArch64 par défaut. Compilation des consommateurs photo et Live A8 sans exécution, relevé de pile photo de 76 264 octets hors registres sauvegardés. Les essais isolés des agents restent dans `origine`, `titulaire`, `preuves`. Leurs doubles IPC et leurs 3 932 mutations de séries fictives par ISA restent distincts des mesures invitées.

**EN.** The two private cases skipped by default ran separately through `relire_dmar_prive.py` and `trajets.py`. See the logs listed above. The ABI registry found 48 selectors, with 9 + 5 tests. Each of three configuration checks rejected 13 combinations. Type checks covered default, closed and upstream x86_64 and default AArch64. Photo and Live A8 consumers were built only. The photo stack check reported 76,264 bytes excluding saved registers. Separate agent records include IPC doubles and 3,932 synthetic trace mutations per ISA. These are distinct from guest measurements.

## Campagnes · Campaigns

**FR.** Pour une répétition autorisée, partir d’un checkout propre de la révision mesurée. Le lanceur privé archivé exige cette pointe exacte. Employer les chemins neufs ci-dessus. Copier dans la nouvelle sortie le reçu de l’assemblage et le manifeste des neuf verrous vérifiés. Écrire la révision dans `candidat`. Les fichiers `elf-froid` et `elf-amont` contiennent chacun le noyau novaos, sa version `NOVAOS.ELF` produite par `llvm-objcopy --strip-all` et les empreintes `acteur.elf novaos` calculées dans le répertoire du produit. Le lanceur compare ces fichiers et les références acteur/PE avant démarrage. Contrôler les produits reconstruits avant de leur attribuer les résultats.

**EN.** For an authorized rerun use a clean checkout at the tested commit, as required by the archived launcher. Use fresh paths. Put the checked assembly receipt and nine-lock manifest in the new output directory and write the tested revision to `candidat`. Each of `elf-froid` and `elf-amont` holds novaos, its `llvm-objcopy --strip-all` output `NOVAOS.ELF` and `empreintes` from hashing `acteur.elf novaos` in the product directory. The launcher checks those files and the actor/PE references before boot. Attribute results only after checking rebuilt products.

```zsh
export LOT ARCHIVE LAB LIM
[[ "$ARCHIVE" != "$archive" && ! -e "$ARCHIVE" && ! -L "$ARCHIVE" ]]
mkdir "$ARCHIVE"
controle
cp "$S/components/.novacoreutils.json" "$a/recu.json"
shasum -a 256 components/*.lock.json >"$a/verrous-final"
git rev-parse HEAD >"$a/candidat"
[[ $(<"$a/candidat") == 4bca060d1bb9021ada0004534c8f9f6fceae9e5f ]]
function figer_produit_froid_invite() {
  local produit=$b/iso-x86_64-unknown-none cible=$a/elf-$1
  mkdir "$cible"
  cp "$produit/novaos" "$cible/novaos"
  (cd "$produit" && shasum -a 256 acteur.elf novaos >"$cible/empreintes")
  llvm-objcopy --strip-all "$produit/novaos" "$cible/NOVAOS.ELF"
}
function isoler_serie_froide() {
  controle
  [[ ! -e "$Q/inactif/admission.fd" && ! -L "$Q/inactif/admission.fd" ]]
  cmp "$a/$1/retrait.json" "$Q/retrait.json"
  for dir in "$Q" "$b/auxiliaires"; do
    [[ -d "$dir" && ! -L "$dir" ]]
    if /usr/sbin/lsof -nP +D "$dir" >"$b/occupations" 2>&1 || [[ -s "$b/occupations" ]]; then return 71; fi
  done
  mkdir "$b/$1"
  mv "$Q" "$b/auxiliaires" "$b/$1/"
  controle
}
run "$py" -B "$F/construire_isolation.py" --oem-froid
run "$py" -B "$V/amont_q35.py" construire
figer_produit_froid_invite froid
zsh "$archive/campagne.zsh" froid-384 froid-{ok,sans,rupture,epoque,sortie-avant,retrait-retour,rupture-retour}-{tgp,alx}
isoler_serie_froide froid-384
zsh "$archive/campagne.zsh" froid-4096 froid-ok-{tgp,alx}
isoler_serie_froide froid-4096
[[ ! -e "$b/produit-froid" && ! -L "$b/produit-froid" ]]
mv "$b/iso-x86_64-unknown-none" "$b/produit-froid"
run "$py" -B "$F/construire_isolation.py" --oem-amont
figer_produit_froid_invite amont
zsh "$archive/campagne.zsh" historique-384 amont-ok-{tgp,alx}
controle
```

**FR.** Le bloc ci-dessus reprend les commandes de campagne sur le checkout propre du candidat. Recharger l’environnement avec une autre sortie neuve et un assemblage à cette pointe, conserver `archive` en minuscules pour le lecteur privé d’origine. Appliquer le contrôle des dépendances et la conservation des traces avant retrait, y compris en échec.

**EN.** The above sequence uses a clean candidate checkout. Source the environment again with a fresh destination and an assembly at that commit. Keep lower-case `archive` pointing at the original private reader. Check dependencies and retain traces before removing intermediates, including on failure.

**FR.** Q35 TCG x86_64, un vCPU, `-nic none`, VirtIO-blk de démarrage. Séries séquentielles, verrou commun et une seule copie inactive par campagne. Pour chaque lancement, `entrees.json`, `serie.log`, `qemu.log` et `controle.json`. Le `retrait.json` de chaque série conserve la chaîne des contrôles PK/KEK/db/dbx, les empreintes originales, le retrait et la libération. Les 18 générations sont distinctes. Les deux pages partagent une couverture de 8 192 octets à 101 711 872, même à 4 Gio. Le franchissement 32 bits par ces pages n’est donc pas démontré. Les 16, 32, 64 et 128 Gio ne sont pas rejoués, sans changement de placement, d’allocateur ou de géométrie des tables. Le profil exclut ArmVirt. Les tests de trafic, le MSI historique et le drainage restent hors périmètre.

**EN.** Q35 x86_64 TCG, one vCPU, `-nic none`, VirtIO-blk boot. Sequential runs under the common lock with one inactive copy per campaign. Each boot has the four files listed above. Each series has a `retrait.json` recording PK/KEK/db/dbx checks, original hashes, copy removal and lock release. All 18 generations differ. Both pages share one 8,192-byte covering extent at 101,711,872 even at 4 GiB. No NVS crossing above 32 bits was demonstrated. No placement, allocator or table geometry change justified replaying 16, 32, 64 or 128 GiB. The profile excludes ArmVirt. Traffic, historical MSI and drainage remain outside scope.

## Incidents et clôture · Incidents and closeout

**FR.** Avant gel, la liste du script de construction bloquait le profil privé et la première copie partielle omettait NovaFS. Correction de la sélection avec exclusions permanentes et reprise sur assemblage complet. Le générateur des tests isolés a corrigé une insertion de module et un constructeur incomplet, puis remplacé la mutation interdite du voisin par une copie altérée. Les erreurs de glob sha2 et de nom réservé zsh concernent les scripts temporaires. `rust-objcopy` a signalé libLLVM.dylib manquante pendant la réduction de symboles. Les deux ELF chargés ont été produits par `llvm-objcopy` puis vérifiés. Le lecteur historique exige zéro argument en mode unitaire, `-v` déclenchait sa commande d’archives. Les deux échecs initiaux sont conservés, puis 4/4 sur chaque ISA. Le premier constat final par `ps` a été refusé dans le bac à sable. Le contrôle autorisé a ensuite confirmé zéro processus QEMU et verrou absent. Aucun changement de candidat ni échec invité.

**EN.** Before freeze the build allowlist rejected the new private profile and the first partial copy lacked NovaFS. The profile selection was fixed with permanent exclusion tests and the build repeated with the full assembly. The isolated test generator fixed insertion order and a missing constructor field, then used a separate altered copy for the protected neighbor. The sha2 glob and reserved zsh name affected temporary scripts. `rust-objcopy` reported a missing libLLVM.dylib while stripping symbols. Both loaded ELFs were produced with `llvm-objcopy` and verified. The historical reader enters archive mode with `-v`. Both invocation errors are retained and argument-free unit runs passed 4/4 on each ISA. The sandbox denied the first final process query. The authorized check confirmed zero QEMU processes and no lock. No guest failures or candidate changes.

**FR.** Environ 38 minutes actives sur 180. Un seul chantier, trois agents simultanés (environ 17, 10 et 9 minutes incluses). NovaOS, NovaKernel, NovaDrivers et NovaNet comptent respectivement 50/21/8/5 branches locales, 17/6/7/4 worktrees, 1/1/1/0 références distantes locales. Nombre GitHub actuel inconnu hors ligne. Trois espaces propres réutilisés, filiations et travaux suspendus conservés en attente de revue de publication et dépendances. Les neuf verrous et les 9 298 puis 9 303 fichiers d’assemblage concordent. Vérification des dépendances sur 34 espaces avant retrait des seuls intermédiaires privés, dont 18 images GPT. Départ environ 200,05 Gio libres, minimum relevé 179,04, avant/après retrait 179,75/182,69, contrôle final 182,75. La variation de 2,95 Gio inclut l’activité du volume. Nouvelle archive 27,44 Mio, total 135,83 Gio au-delà de l’objectif de 100. Revoir les références communes avant une nouvelle conservation de binaires. Aucune archive historique retirée.

**EN.** About 38 active minutes out of 180. One workstream with three parallel agents (about 17, 10 and 9 minutes within the same window). The four repositories in the order above have 50/21/8/5 local branches, 17/6/7/4 worktrees and 1/1/1/0 locally cached remote refs. Current GitHub counts are unknown offline. Three clean spaces were reused. History and suspended work await publication and dependency review. All nine locks and both assemblies (9,298 and 9,303 files) matched. Checks covered 34 worktrees before removing only this run’s intermediates, including 18 GPT images. Approximately 200.05 GiB initially free, 179.04 minimum sampled, 179.75/182.69 before/after removal and 182.75 at closeout. The 2.95 GiB change includes other volume activity. New evidence occupies 27.44 MiB, archives total 135.83 GiB against a 100 GiB target. Review shared references before retaining more binaries. No historical archives removed.
