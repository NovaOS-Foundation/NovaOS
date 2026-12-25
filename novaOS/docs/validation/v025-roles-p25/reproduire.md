# Réception hors ligne · Offline acceptance

[Français](README.md) · [English](README.en.md) · [Série / Series](hotes.zsh) · [Commandes / Commands](rejouer.zsh) · [Synthèse / Summary](resultats.json)

| Rôle / Role | Git |
|---|---|
| NovaOS départ / baseline | `10ac0584a2f7e3e018caccc7fd6e30deff39df55` |
| Transport, projection_invitee | `b0be7967f5658efa6e28d986742cd0ebad39afcd` |
| Lecteur / reader, preuves_invitees | `9ba2c522f9d32d1957fcdae93b4830c71483d9a4` |
| NovaKernel départ / baseline | `34201aa734345ee0aa5359a5185803918fda5872` |
| Contrôle / check, depot_invite | `094888303d6d2ab651c9ca78d863e8d4b04a6c68` |
| NovaKernel intégré, arbre identique / integrated, identical tree | `04d070bd21d62717557bb223c70010a00effa83b` |
| NovaOS mesuré / tested | `8535927acbccb8ac6fe0fb373f316536721968bc` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR.** Depuis la remise NovaOS Foundation, environnement Darwin ARM64 avec Rosetta, neuf fournisseurs locaux, chaîne stable et dépendances déjà disponibles, archives privées du banc. Le script crée une sortie distincte sous OS-build, assemble la révision mesurée et passe par le lanceur contrôlé. Les commandes ont été exercées par groupes. Le script consolidé a été contrôlé par `zsh -n`. Le détail privé contient les étiquettes des relevés. Seul le résumé sans ces listes entre au dépôt.

**EN.** From the NovaOS Foundation delivery with local suppliers, installed stable toolchain and dependencies, Darwin ARM64 with Rosetta and the authorized private records. The script creates a fresh OS-build directory and runs the measured assembly through the controlled launcher. Commands ran in groups. The combined script was syntax checked with `zsh -n`. The detailed report includes local record labels. Only the summary without those lists is checked in.

~~~zsh
d=novaOS/docs/validation/v025-roles-p25
zsh -n "$d/hotes.zsh"
zsh -n "$d/rejouer.zsh"
a="$(cd ../../.. && pwd -P)/OS-archives/v025-roles-p25-1312"
(cd "$a" && echo 'c52063fdc733c72e8a4083e220d31bd009b1b28e08daa1822a25fcc703063675  MANIFESTE' | shasum -a 256 -c - && shasum -a 256 -c MANIFESTE >/dev/null)
zsh "$d/rejouer.zsh"
~~~

## Exécution par ISA · Execution per ISA

| Suite | Darwin ARM64 et / and x86_64 Rosetta |
|---|---|
| [Lectures / Reads](../../../boot/passif-cible/tests/lectures.rs) | 13/13, référence / baseline 11/11 |
| [Sonde / Probe](../../../tests/vtd_natif/p25_roles.rs) | 18/18 dont les sept du transport / including seven transport checks |
| Durées, mélange, fuite, Debug, extraction / lifetimes and opacity | 5 compilations rejetées comme prévu / 5 expected compile rejections |
| [Lecteur / Reader](../../../tests/vtd_natif/p25_roles.py), [contre-épreuves / negative cases](../../../tests/vtd_natif/test_p25_roles.py) | 20/20. Résultats privés et résumés identiques entre ISA, résumé identique sous Python -O / private results and summaries identical across ISAs, same summary under Python -O |
| `diagnostic-5u` | 63/63 ordinaire / default, 64/64 `observation-efi` |
| Différentiel de l’agent / agent differential | 184 320 projections × 12 indicateurs / indicators, aucun écart / no differences |
| P25 | 13 + 11 dépendances / dependency checks, 8 + 7 + 12 + 11 historiques / historical. Sept groupes omis en découverte sans arguments privés, relancés directement / seven groups skipped in discovery without private arguments, run explicitly |
| [Coopération / Cooperation](../../../tests/ethernet_pci/cooperation.rs) | 70/70, plus deux contrôles privés séparés / plus two private checks run separately, DMAR and routes |
| [Réservation / Reservation](../../../tests/vtd_natif/reservation.py), [continuité / continuity](../../../tests/vtd_natif/remise_fermee.py) | 62/62 et / and 1 test ciblé / targeted, 76 cas / cases, E0382 + E0451 |
| A8 projection hôte, gestion enfant, [liaison / handover](../v025-amont-efi/usage.rs) | 33/33, 48/48, 44/44 |
| [Dossiers PC / PC records](../../../tests/vtd_natif/plateformes_remise_test.py) | 9/9. Rapports binaires relus, 40 + 30 refus, veto GM107 / binary reports checked, 40 + 30 refusals, GM107 veto |

**FR.** La sonde hôte exécute `Releve::traiter` sur des entrées en mémoire. Le rappel de restitution mesure une demande de libération, sans appel de `FreePool`. Le test de contexte appelle le vrai `observer` avec le bus fictif des deux familles. Pour le même agrégat PCI 12/1/1, changer l’agent de l’enfant fait passer de `usages` à `incoherent`. La permutation conserve le verdict. Le lecteur vérifie les lignes individuelles et les multiplicités, y compris un total synthétique de 4 294 967 298. Les comptes d’une seule pièce sont sommés avec contrôle du dépassement. La pile n’est pas dimensionnée sur un maximum de lignes. Sur ces cibles `Suivi` mesure 184 octets, `Faits` 56 inclus, `Ouverts` 64. Passage et Lien restent à 400 et 424 octets, inférieurs à la limite de 512 par type. Ces tailles ne mesurent pas la profondeur de pile EFI.

**EN.** The host probe executes `Releve::traiter` on in-memory entries. The release callback measures a request without calling `FreePool`. The context test calls the actual `observer` using the fixture bus for each family. With PCI counts of 12/1/1 the changed child agent shifts the result from `usages` to `incoherent`. Reordering preserves the result. The reader checks individual rows and multiplicities including a synthetic total of 4,294,967,298. Addition is checked per input. Stack state does not scale with a maximum row count. Host sizes in bytes are 184 for `Suivi` including 56 for `Faits`, 64 for `Ouverts`, 400 and 424 for Passage and Lien under their respective 512-byte bounds. These sizes provide no measurement of EFI stack depth.

## Limites et incidents · Limits and incidents

**FR.** Vérifications de types x86_64 uniquement pour `passif`, `temoin`, agents NIC et bus, relevé de coopération et noyau ordinaire, fermé et amont. Pour le relevé, le texte de l’agent suffit à typer les deux inclusions d’octets. Pour les deux profils fermés, l’ELF historique a été vérifié et n’a pas été exécuté. Treize exclusions par profil, contrôle de séparation OEM et registre ABI de 48 sélecteurs. Aucun démarrage ni production d’image. Les tailles mémoire invitées ne sont pas applicables au mandat hors ligne. Les sources affectent une reconstruction des consommateurs, sans intervention sur le produit figé `7fde4fa2` ni sur sa recette.

Deux échecs initiaux sur les deux ISA avec données fictives. Depuis `9ec99c4d6c39d2a7ab3a5357287c667ef34499bc`, la dérivation de Debug pouvait imprimer le couple privé racine/agent et Photo le conservait après comparaison. Le formateur masque les valeurs et le couple est retiré après les contrôles. Aucun affichage de ces valeurs établi dans les relevés. Les traces initiales sont dans `rouge-*` et `photo-*`. Le premier lanceur utilisait une option `-v` inconnue, corrigée dans la recette. Une erreur de citation dans une commande ponctuelle a été corrigée avant les contrôles des consommateurs. L’avertissement antérieur de `rust-objcopy` sur `libLLVM.dylib` subsiste pour le script de construction. Aucune validation de dépouillement ou de liaison EFI.

**EN.** x86_64 type checks only for `passif`, `temoin`, NIC and bus agents, the cooperation collector, and default, closed and upstream kernels. The collector used the agent source as type-only byte inputs. The archived actor ELF was checked without execution. Thirteen exclusions per closed profile, OEM separation and 48 ABI selectors checked. No boot or image build. Guest memory sizes are outside this offline scope. Future rebuilds of consumers use changed sources. The frozen `7fde4fa2` product and its recipe were left intact.

Two initial failures on each ISA with fictional data. Since `9ec99c4d` the derived Debug formatter could print the private root/agent pair and Photo retained it after comparison. The formatter now masks the values and the pair is dropped after validation. No such output was established in the original records. Initial traces are in `rouge-*` and `photo-*`. An unsupported `-v` flag was removed from the first launcher. Shell quoting in a transient command was corrected before the consumer checks. The existing `rust-objcopy` warning about `libLLVM.dylib` remains in the build script. Neither stripping nor EFI linking was qualified.

## SHA-256

| Pièce / Evidence | Empreinte / Digest |
|---|---|
| `MANIFESTE` | `c52063fdc733c72e8a4083e220d31bd009b1b28e08daa1822a25fcc703063675` |
| `recu.json` | `0caf79be936f87e0f42b10c065e9ffc526c899bc116ab146a3680d29e58bd6f8` |
| `novakernel.lock.json` | `4dfea2e41f4803d0bf3354f33aad936426dc8274689ecb658658dbdeb1ae2501` |
| `pcie.rs` | `b96bba9ec0d05c8fdd0cd276ad50dff3594e746708428cc057d68a30ce37cceb` |
| `remise_plateforme.rs` | `192a654d0efdb63c151d8dc7be21de134eb7d9d373339bfd8495f2112580c892` |
| `transport.rs` | `21280d3b2e2514005296898ee6e1178d5c16d65fdb7f7747aea76d521a03c36b` |
| `roles_dependances.rs` | `45bec072950c9cc4b4fd18d304dc097b567d81fee58baf36794b5b4c5f79b0d7` |
| `sonde` ARM64 | `a86d0c4336ae1f262624cce040e4980a049f4dfd16849fe37d00d4126e2612b5` |
| `sonde` x86_64 | `332a52959e8e54b2b45daf507888bfbc6eb9c0f3596864e2c23ffeb43a95b437` |
| `hotes.zsh` | `5d4720d8a7488238c2c428c9e485c394eb4dd5055117b5e10ef4ce74e680405c` |
| `rejouer.zsh` | `48e0610d751fa323ef2c38c93f2fdce29ab0672ebf49606c47d723d361cf9a12` |
| `resultats.json` | `443c4fad0861d493ca509bd4af8f26f9f992b7b9f2fb0530bef86785626195b2` |

**FR.** 115 pièces relues, 1 864 Kio dans le lot privé. Les 9 270 puis 9 274 fichiers des projections ont été vérifiés. Après vérification des dépendances, retrait des 2 232 136 Kio temporaires du seul lot. Espace disponible relevé de 232,47 Gio à l’entrée, 229,13 Gio au minimum et 231,36 Gio à la fermeture du manifeste. Les archives totalisent 135,80 Gio, au-delà de l’objectif de 100 Gio. Conserver les preuves et les assemblages protégés jusqu’à revue des dépendances par la MOE.

**EN.** 115 verified evidence files, 1,864 KiB in the private lot. Checked both projections of 9,270 and 9,274 files. Removed only this run’s 2,232,136 KiB of temporary files after dependency checks. Free space measured 232.47 GiB initially, 229.13 GiB minimum and 231.36 GiB at manifest close. Archives total 135.80 GiB against the 100 GiB target. Retain protected evidence and assemblies pending dependency review.
