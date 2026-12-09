# P25-1 · Rejeu hors ligne / Offline replay

[FR](README.md) · [EN](README.en.md) · [Résultats / Results](qualification.json) · [Opérateur / Operator](operateur.md)

## Entrées / Inputs

* Base NovaOS `e7d90056a01498eb9e8dc2a12077b844c1cd8817`. Sources de l’image, compilation, tests hôtes et premier précontrôle à `e7fd1dfc68e6682445c74ae1fd11f57efc95c441`. Les révisions suivantes du banc ne changent aucun octet d’entrée de l’EFI.
* Série à `f42867f9a680d11ce51aaf6c2f86b3254e21a76b`. Le premier précontrôle à e7fd1dfc refusait le répertoire partagé Homebrew lié, avant toute copie ou VM. La correction résout exclusivement le code OVMF, vérifie son SHA épinglé, transmet ce chemin à QEMU et maintient le refus des liens d’image. Régression sur arborescence fictive avec altération. Aucun changement de la politique des magasins.
* Profil VGA et registre à `4b9f1c283713ed206f64e6f97da5c45f630ba96f`. La capture graphique complète la série pour vérifier la lisibilité de la photo. Les deux profils ont utilisé les mêmes images. Le dossier de rapport suivant est documentaire.
* Neuf verrous identiques à la base, dont NovaKernel `611a839e372d97808c9aa6c6f798a5481b02779b` et NovaDrivers `47431f0f910694e1ab6a755df5bb16928d593032`. Aucun lien de l’EFI avec ces pilotes ou ce noyau. Aucun remplacement par une pointe mobile. Les seules sources applicatives sont dans [passif-cible](../../../boot/passif-cible).
* Mac ARM64, Rust/Cargo 1.99.1, rustc 58cf8f9c35b355199727627d07ae34a4e2846d67, r-efi 6.0.0 verrouillé, Python 3.15.2, Python du banc 3.12.16 avec virt-firmware, QEMU 11.1.4. EFI PE32+ x64 sans signature, import ou débogage, horodatage nul. Conserver les notices MIT NovaOS et r-efi dans l’ESP et les notices de la bibliothèque Rust de cette chaîne avec la livraison privée.

Build and host tests ran at e7fd1dfc. The first preflight incorrectly rejected the Homebrew directory link before any copy or boot. Regression at f42867f9 permits resolution only for the pinned OVMF code, checks its digest and still rejects linked images. Serial tests ran there. VGA capture and registry checks ran at 4b9f1c28. Later documentation leaves EFI inputs unchanged. Keep bundled MIT notices and accompanying Rust library notices. No kernel or NIC driver is linked into this x64 application.

## Construction / Build

Employer un dossier nommé `rejeu-p25-1` uniquement s’il est libre. Depuis la pointe revue de l’intégrateur Foundation. Utiliser un dossier neuf de même profondeur sous OS-build/NovaOS. Les neuf magasins locaux, les références historiques du registre, la chaîne déjà installée, Rosetta et le cache Cargo exact sont nécessaires. Aucun téléchargement. Garder au moins 30 Gio libres en plus du pic prévu. Pour ce rejeu réserver 12 Gio de marge de travail. Ne pas lancer deux campagnes simultanées.

From the reviewed checkout use a fresh directory at the same depth. Local pinned stores, auxiliary registry history, exact cached tools and Rosetta required. Keep at least 30 GiB free beyond working space. No concurrent campaign.

```sh
set -eu
umask 077
cd -P .
o=$PWD
p=$(dirname "$o")
t=$(dirname "$(dirname "$p")")
b="$t/OS-build/NovaOS/rejeu-p25-1"
s="$b/system"
z="$b/OS-build"
i=novaOS/boot/passif-cible
df -k "$t/OS-build"
mkdir -m 700 "$b"
mkdir "$b/tmp" "$z"
export TMPDIR="$b/tmp" NOVAOS_TMPDIR="$b/tmp"
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
export CARGO_NET_OFFLINE=true RUSTUP_AUTO_INSTALL=0 PYTHONDONTWRITEBYTECODE=1
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
python3 -B components/novacoreutils.py assemble "$p/NovaCoreUtils" "$s" \
  --novafs-repo "$p/NovaFS" --novasdk-repo "$p/NovaSDK" \
  --novakernel-repo "$p/NovaKernel" --novadrivers-repo "$p/NovaDrivers" \
  --novashell-repo "$p/NovaShell" --novanet-repo "$p/NovaNet" \
  --novaauth-repo "$p/NovaAuth" --novakeystore-repo "$p/NovaKeyStore"
cd "$s"
run() { python3 -B components/novacoreutils.py run -- "$@"; }
run /bin/sh "$i/construire.sh" "$z" "$HOME"/.cargo/registry/cache/*/r-efi-6.0.0.crate
passif=31555fe0eb83fc5b63f68a53a43f0694f91987ac4716628323a3ac81b1ce7048
temoin=c7d72ac15310ff0ad330842fe12c1e0b844c832007f266d7e3385ea3515c26dc
python3 -B "$i/image.py" verifier "$z/passif.img" "$passif"
python3 -B "$i/image.py" verifier "$z/temoin.img" "$temoin"
py=$(command -v python3)
PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$o"
```

Sous accès privé, définir `RAPPORTS` sur les rapports binaires historiques puis rapprocher les mots de chaque architecture. Les lignes absentes restent fictives. Deux erreurs préparatoires sont consignées séparément. Une première invocation Cargo sans cible hôte explicite a sélectionné une cible bare metal incompatible (E0463). Une extension du modèle nécessitait de couvrir la variante Racine dans le test (E0004). La recette finale fixe les cibles et exerce cette variante.

With authorized local access, point RAPPORTS at historical captures. Unobserved words stay synthetic. Exploratory build errors E0463 (implicit bare metal target) and E0004 (unhandled test variant) were resolved before the measured revision.

```sh
for arch in aarch64 x86_64
do
  python3 -B "$i/archives.py" "$RAPPORTS" "$z/$arch.log"
done
python3 -B novaOS/docs/validation/v025-obstacles/diagnostic.py lgmr 0x84410001
python3 -B novaOS/docs/validation/v025-obstacles/diagnostic.py msix 0xf08 0x2000
```

Ces deux dernières commandes sont des contre-calculs sur nombres fictifs. / The last two commands independently decode synthetic values.

## Q35 uniquement / Q35 only

Définir LAB sur le Python privé du banc existant. Les conditions permanentes des magasins inactifs doivent toujours être en vigueur. Aucun magasin actif. Conserver la disposition relative des dossiers pour le verrou commun. Par profil, une seule copie privée du magasin inactif 5M, sous verrou depuis sa création jusqu’au retrait. PK/KEK/db/dbx et métadonnées contrôlées avant/après chaque passage, journal visible, seules variables permises et deux initialisations bornées. Arrêter et préserver la preuve si écart, sans relancer ni retirer une copie incertaine. Le code OVMF reste en lecture seule. Pas de NIC, de disque hôte, d’interface réseau ou de support physique. L’USB est un fichier en lecture seule. Le refus LPC est attendu exclusivement sur Q35. Aucun résultat de PC n’en découle.

Set LAB to the existing private bench Python. The standing inactive-store authorization must still apply. One temporary copy per profile under the common lock, protected variables and metadata checked around each boot, visible variable history checked, original digests checked and copy removed under lock. Stop on discrepancy. No physical devices. Q35 refusal is an expected lab result.

```sh
run "$LAB" -B "$i/tests_banc.py"
run "$LAB" -B "$i/laboratoire.py" "$z/serie" "$z/passif.img" "$passif" "$z/temoin.img" "$temoin"
run "$LAB" -B "$i/laboratoire.py" --video "$z/video" "$z/passif.img" "$passif" "$z/temoin.img" "$temoin"
```

Relire par profil `controle.json`, les deux `serie.log`, `qmp.log` et, en VGA, les deux `console.ppm`. Une capture réussie exige aussi une inspection humaine de la lisibilité. Les empreintes des journaux datés ne sont pas des constantes de rejeu. Rapprocher les valeurs, refus, parentés et profils de [qualification.json](qualification.json). Vérifier l’archive privée avant retrait des seuls intermédiaires propres à cette campagne, après contrôle des dépendances, lecteurs, processus et verrou. Mesurer l’espace final. Ne garder que l’image commune comprimée pour décision, puis réexaminer sa conservation.

Review both serial logs, shutdown events, variable reports and both VGA screenshots visually. Compare the recorded outcomes. Timestamped log hashes may vary. After evidence verification and dependency checks remove only disposable campaign outputs. Record free space. Retain the compressed common image pending decision and review retention afterwards.
