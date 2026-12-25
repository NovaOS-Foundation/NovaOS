# P25-1 · Fiche opérateur / Operator card

**Préparation uniquement. Aucun accord d’écriture ou de démarrage.** A8 fermé. [Décisions](README.md) · [English](README.en.md) · [Effets et limites / effects](lectures.md) · [Rejeu / replay](reproduire.md)

One common unsigned x64 EFI image. No media write or boot is approved. Separate decisions cover erasing a named stick, one Dynabook boot and, after review, one MSI boot. No NIC activation. No installation. No firmware or persistent configuration changes.

**[Récupération par PC à valider avant tout démarrage / Per-PC recovery requires MOE review](recuperation.md).**

## 1. Avant tout geste / Before any action

* Faire revoir les lectures et le retour. Exiger une décision nominative avec machine, version de firmware, support, empreinte et périmètre. Reconfirmer le modèle et la version depuis les pièces disponibles. Si une pièce existe déjà pour la même configuration, éviter le démarrage correspondant.
* D en premier, Tecra A50-J, BIOS rapporté 2.90. M ensuite seulement sur nouvelle décision, GE62 6QC, E16J5IMS.11D. Reporter M si la cartographie de la page ALX ne change encore aucune décision de conception.
* Le média n’est pas signé. Si le démarrage actuel le refuse, arrêter. Ne modifier ni Secure Boot, ni clés, ordre de démarrage, options réseau, CSM ou paramètres du disque. Aucun enrôlement, contournement ou PXE. Si un pilote réseau firmware est connu actif ou si sa non-activation requise reste incertaine, ne pas lancer.
* Vérifier une voie de retour approuvée, alimentation stable, sauvegarde et récupération habituelle disponibles. Ne communiquer aucune clé. Le firmware peut initialiser des contrôleurs, monter des supports, gérer ses variables et amorcer le disque suivant sur échec. La sonde ne peut garantir l’absence de ces effets. Si leur exclusion est requise et incertaine, **renoncer au démarrage**. Prévoir aussi le cas où l’arrêt demandé échoue, où le watchdog expire ou où l’affichage manque. Sans conduite de récupération validée, ne pas commencer.
* Photographier uniquement l’écran utile. Aucun journal n’est écrit par l’application. Préparer l’appareil photo avant démarrage. Garder les images privées.

Approve only a useful measurement with reviewed read effects, boot policy, safe return and a known recovery procedure. Use existing records for identity. Dynabook first, MSI only after a separate review if the page layout would inform design. Stop if unsigned boot is blocked or required network inactivity cannot be ensured. Never change trust settings. Firmware actions before launch, on failure or during shutdown can affect controllers, boot variables or the next boot. If the required absence of side effects cannot be established, do not boot. Have power, backups, recovery and a camera ready. Keep secrets and photos private.

## 2. Vérification du fichier sur le Mac / Check the file on the Mac

Après arbitrage, dans une nouvelle session zsh depuis l’intégrateur Foundation à la pointe de revue, indiquer le dossier privé contenant `P25-1.img.gz` et un dossier neuf de préparation sous OS-build. Remplacer les deux chemins exemples. Conserver la réserve de 30 Gio en plus du fichier décompressé. Exécuter dans le même shell et interrompre à toute erreur. Ne jamais utiliser le témoin fictif. L’empreinte porte sur l’image brute intégrale, fin GPT comprise.

After approval use a fresh zsh session at the reviewed Foundation checkout. Replace both example directories. Keep 30 GiB free in addition to the expanded file. Stop on any error. Use only the common image. The raw digest includes the backup GPT.

```sh
set -eu
set -o pipefail
umask 077
archive=/CHEMIN/PRIVE/P25-1.img.gz
travail=/CHEMIN/OS-build/preparation-P25-1
i=novaOS/boot/passif-cible
d=novaOS/docs/validation/v025-passif-cible
sha=31555fe0eb83fc5b63f68a53a43f0694f91987ac4716628323a3ac81b1ce7048
gz=991cb0bfbbb49faa93e6f52b60e474d502cb17400d6baa6af982579cd5f4142a
(cd "$d" && shasum -a 256 -c SHA256SUMS)
test "$(shasum -a 256 "$archive" | awk '{print $1}')" = "$gz"
df -k "$(dirname "$travail")"
test "$(df -k "$(dirname "$travail")" | awk 'END {print $4}')" -ge 35651584
mkdir -m 700 "$travail"
image="$travail/P25-1.img"
gzip -dc "$archive" > "$image"
python3 -B "$i/image.py" verifier "$image" "$sha"
```

Attendre 4 005 560 320 octets et les deux empreintes du [relevé](qualification.json). Une autre compression nécessite sa propre vérification. Ni redimensionnement, ni copie de fichier sur une partition préexistante.

Expect exactly 4,005,560,320 bytes and both file digests from the record. No resizing or file copy onto an existing volume.

## 3. Identifier avant tout accord / Identify before consent

Identification seule permise. Comparer les inventaires avant et après insertion de la seule clé dédiée. Ne rien initialiser si macOS le propose. Laisser les autres disques tranquilles. Dans le même terminal, saisir le nom entier apparu. Conserver en privé la ligne JSON exacte et présenter à Thierry **avant toute demande d’effacement** le modèle, le repère physique, le port, le chemin système, le disque entier actuel, sa capacité, le secteur et le caractère externe, physique, USB, amovible et inscriptible. Faire confirmer la correspondance avec l’objet en main. Si la clé est déjà branchée, utiliser uniquement un relevé avant insertion fiable. Sans identification unique, arrêter.

Identification only. Compare inventories across insertion of just the dedicated stick. Decline initialisation. Leave other disks alone. Enter the newly observed whole disk name. Keep the exact JSON line privately. Before requesting erasure show Thierry the model, physical marker, port, path, current whole disk, capacity, sector size and external physical removable writable USB status. Confirm the item by sight. Require reliable prior evidence and a unique match even if already connected.

```sh
diskutil list external physical
```

Insérer uniquement la clé dédiée puis comparer. / Insert only the dedicated stick and compare.

```sh
diskutil list external physical
printf 'Nom entier observé / observed whole disk name > '
IFS= read -r disque </dev/tty
i=novaOS/boot/passif-cible
python3 -B "$i/cle.py" "$disque" && diskutil info "/dev/$disque"
```

Le nom peut changer. Le port ne distingue pas deux clés identiques. Au moindre doute, changement, débranchement ou reconnexion, interrompre et reprendre identification et accord. Ne jamais utiliser un numéro mémorisé. Le lecteur Mac accepte les indicateurs booléens entiers `WholeDisk` ou `Whole` et exige leur concordance. L’ancienne vérification exigeait `Whole` même lorsque seul `WholeDisk` était fourni. La correction concerne uniquement la préparation sur Mac.

Names may change and a port cannot distinguish identical sticks. Start identification and consent over after any doubt, change or reconnection. Never reuse a remembered number. The Mac check now accepts either whole-disk boolean and requires agreement when both exist. The old check rejected a valid WholeDisk-only report. The EFI image is unchanged.

Le premier lecteur de `9ec99c4d6c39d2a7ab3a5357287c667ef34499bc` refusait cet inventaire. Rejouer les deux tests d’identité depuis la racine sur données fictives. / The original reader rejected this inventory. Replay both identity tests from the root with synthetic inputs only.

```sh
(cd novaOS/boot/passif-cible && python3 -B -m unittest -v tests_image.Essais.test_support tests_image.Essais.test_disque_entier_macos)
```

### Écriture ultérieure et relecture obligatoire / Future write and mandatory readback

**Ne pas exécuter maintenant.** Effacement intégral soumis à un second accord explicite de Thierry désignant la clé, la perte de tout son contenu et l’image P25-1. Vérifier la sauvegarde nécessaire. Aucune autre cible. Rester devant la machine sans branchement concurrent. Après vérification du fichier (§2) et identification (§3), recopier la ligne JSON approuvée depuis le relevé privé. La saisie au terminal ne vaut jamais accord.

**Do not run now.** Require Thierry’s separate explicit approval naming the stick, total data loss and P25-1. Check any required backup. Remain present with no device changes. Complete sections 2 and 3 first. Copy the approved JSON line from the private record. Terminal input cannot grant consent.

```sh
(
  set -eu
  set -o pipefail
  test "$sha" = 31555fe0eb83fc5b63f68a53a43f0694f91987ac4716628323a3ac81b1ce7048 || exit 1
  python3 -B "$i/image.py" verifier "$image" "$sha" || exit 1
  printf 'Ligne JSON déjà approuvée / previously approved JSON > '
  IFS= read -r initial </dev/tty || exit 1
  verifier_cle() {
    local actuel
    actuel=$(python3 -B "$i/cle.py" "$disque") || return 1
    test "$actuel" = "$initial" && test -c "$brut"
  }
  dev="/dev/$disque"
  brut="/dev/r$disque"
  verifier_cle || exit 1
  diskutil info "$dev" || exit 1
  printf 'Après accord seulement, retaper le disque entier à effacer / retype approved disk to erase > '
  IFS= read -r choix </dev/tty || exit 1
  test "$choix" = "$disque" || exit 1
  sudo -v || exit 1
  verifier_cle || exit 1
  diskutil unmountDisk "$dev" || exit 1
  verifier_cle || exit 1
  sudo /bin/dd if="$image" of="$brut" bs=4m || exit 1
  sync || exit 1
  diskutil unmountDisk "$dev" || exit 1
  verifier_cle || exit 1
  mesure=$(sudo /bin/dd if="$brut" bs=1m | python3 -B -c '
import hashlib, sys
h = hashlib.sha256()
n = 0
for bloc in iter(lambda: sys.stdin.buffer.read(1048576), b""):
    h.update(bloc)
    n += len(bloc)
print(n, h.hexdigest())
') || exit 1
  printf 'Attendu / expected 4005560320 %s\nLu / read %s\n' "$sha" "$mesure"
  test "$mesure" = "4005560320 $sha" || exit 1
  verifier_cle || exit 1
  diskutil eject "$dev" || exit 1
  printf 'Relecture intégrale conforme, éjection réussie / full readback matched and ejected\n'
)
```

**Obligatoire pour P25-1, sans dispense.** Après synchronisation et démontage, relire le disque brut entier jusqu’à la fin, GPT secondaire comprise. Consigner heure, identité, nombre exact d’octets, SHA-256 attendu et lu, résultat et éjection. Une partition, le seul fichier EFI ou l’empreinte du gzip ne suffisent pas. Toute omission, erreur, lecture partielle, différence même après montage automatique, modification ultérieure ou éjection incertaine interdit l’essai. Arrêter, conserver le premier diagnostic, attendre la fin des E/S et éjecter normalement seulement si le support est toujours certain. Aucune réparation ni réécriture automatique. Le résultat décrit les octets relus à cet instant. Il ne garantit ni la persistance future ni l’autorisation de démarrer.

**Mandatory for P25-1 without waiver.** After sync and unmount read the entire raw device to EOF including backup GPT. Record time, identity, exact bytes, expected and actual SHA-256, result and ejection. Partition, EFI file or gzip checks alone are insufficient. Any omission, error, short read, mismatch even after automount, subsequent change or uncertain eject forbids boot. Preserve the first failure. Once idle, eject normally only if still identified. No automatic repair or rewrite. Readback establishes the bytes seen at that time only. Boot requires separate MOE recovery validation and specific trial approval.

## 4. Une seule observation par accord / One observation per approval

1. PC arrêté selon la procédure habituelle. Débrancher Ethernet et toute station non nécessaire, utiliser le port prévu et la clé validée. Noter heure, profil, version, SHA et contrôle de relecture. Choisir la clé **UEFI** dans le menu temporaire déjà utilisé sur ce PC. Aucune modification du réglage par défaut. Si l’entrée est ambiguë ou absente, annuler. Ne lancer ni shell, ni réseau, ni installateur.
2. Aucun choix dans l’application. Attendre `NOVAOS P25-1 PASSIF` puis `A8 FERME / AUCUNE ADMISSION`. Photographier l’ensemble dès `FIN P25-1 / PHOTO`. Noter manuellement toute ligne illisible. D doit donner `D TGP` et `LGMR[98]`. M doit donner `M ALX`, le mot du pont et `DC`, `E0`. Dans les deux cas garder le verdict exact, `NIC[04]`, ouvertures et rattachement. Ne jamais fusionner deux démarrages.
3. `STOP`, `INCONNU`, `VETO`, mauvais profil, écran de laboratoire, absence de fin, changement imprévu, demande de clé, accès inattendu ou blocage imposent arrêt de la campagne. Conserver le premier motif, même partiel. Aucune deuxième tentative. Un veto correctement lu constitue une observation utile.
4. L’application demande l’extinction environ 90 secondes après le relevé, y compris sur refus. Un échec de temporisation peut raccourcir ce délai. Ne retirer la clé qu’après extinction sûre. Si pas de bannière sous une minute après sélection, pas de fin une minute après bannière ou pas d’extinction deux minutes après relevé, déclarer l’échec. Ces bornes opérateur ne garantissent pas le comportement du firmware. En cas de redémarrage, blocage ou absence d’arrêt, suivre uniquement la récupération validée avant essai. Aucun reset de périphérique, réglage ou répétition improvisés.
5. Clé retirée, retour habituel uniquement dans le périmètre approuvé. Le système habituel peut écrire sur son disque. Si ces écritures sont exclues, rester éteint. Contrôle du retour Windows facultatif, à consigner comme effectué, omis ou inconnu. Rendre compte avant tout autre essai. Un bon résultat n’autorise ni le PC suivant ni Ethernet.

Start powered off with Ethernet unplugged. Use the approved port and stick and the previously established one-time UEFI menu. Record time, profile, firmware, digest and readback status. Cancel if the choice is unclear. There is no application menu. Photograph all output through the final marker, including the correct profile, raw words and opening counts. Keep each boot separate. Stop on any refusal, veto, unknown, unexpected prompt, wrong profile, missing marker or abnormal effect. Do not retry. The application requests shutdown about 90 seconds after sampling, possibly sooner on a timer error. Declare failure after one minute without the banner or completion, or two minutes without shutdown after the result. Follow only the previously approved recovery plan. Remove the stick after safe power-off. Stay off if normal startup writes are excluded. Report optional Windows return checks and any omissions. Review before another action.

## 5. Relevé à retourner ici / Return record

```text
Date, heure locale et identifiant de cet unique démarrage / local time and single boot ID
Machine D ou M, BIOS, mode UEFI, retour préparé / machine, BIOS, boot mode, recovery ready
Identité privée, accord d’effacement, validation MOE du retour et accord de démarrage / identity and separate approvals
Relecture obligatoire, heure, octets, SHA brut attendu et lu, résultat, éjection / required time, bytes, both hashes, result, eject
Heure de sélection, bannière, fin affichée, extinction / selection, banner, completion, shutdown times
Toutes les lignes lisibles et photo privée / exact readable lines and private photo
Premier écart ou refus même partiel / first discrepancy or refusal
Retrait sûr, état final, retour effectué ou omis / safe removal, final state and optional return
```

Ne pas transmettre de numéro de série, adresse MAC ou secret. Toute ouverture DRIVER inattendue impose une revue avant toute suite, même si les fenêtres sont disjointes. Les deux lectures spéciales sont égales si le bloc de résultat est complet sans erreur. `NIC[04]` affiche commande en bas et statut en haut. Bits 1 et 2 de commande indiquent respectivement décodage mémoire et maîtrise de bus aux instants observés. Ne modifier aucun bit. `STOP PROFIL BDF+OCTET` encode le BDF du segment zéro décalé de huit bits et l’offset dans l’octet bas. Les autres codes sont à conserver tels quels. Pour M, le demi-mot haut de 3c contient le contrôle du pont. Pour les deux lectures de position, conserver aussi les trois bits bas (BIR). Voir les [décisions](README.md).

Omit serial numbers, MAC addresses and secrets. Review any unexpected DRIVER opening before proceeding. A complete error-free result means both special samples agreed. NIC[04] includes command below status. Command bits 1 and 2 report memory decode and bus mastering at sample times. Never alter them. In STOP PROFIL BDF+OCTET the low byte gives the offset and the higher bits identify the segment-zero BDF. Record all other codes exactly. For M retain bridge control in the high half of 3c and all three BIR bits in each descriptor. See [decisions](README.en.md).
