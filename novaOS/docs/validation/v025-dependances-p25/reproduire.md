# Réception hors ligne · Offline acceptance

[Français](README.md) · [English](README.en.md) · [Série P25 / P25 series](hotes.zsh) · [Commandes consolidées / Consolidated commands](rejouer.zsh)

| Rôle / Role | Révision / Revision |
|---|---|
| NovaOS, parent des deux agents / parent of both agents | `233643b322774720af1135d87ab09196e4cf34c4` |
| Adaptation · depot_invite | `9ab7b87696986d03f7477d7a1012cd89198f401b` |
| Régressions · preuves_invitees | `69871ce6bb1289469f3f714f54cf0d0a32d57d00` |
| NovaKernel, parent | `c0b237afa22a8c311295fe951294ccedcb6e8677` |
| Noyau · projection_invitee | `22224dea4f69a5f15e4f2c0bd0da9d2f80a6388e` |
| NovaKernel intégré, arbre identique / integrated, identical tree | `34201aa734345ee0aa5359a5185803918fda5872` |
| NovaOS intégré et exécuté / integrated and tested | `e61efb0e79902f397704e038972371230881951c` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

**FR.** Depuis la remise NovaOS Foundation sur l’hôte de référence avec les neuf fournisseurs locaux, la chaîne stable déjà installée, les dépendances hors ligne et les pièces privées admises. `rejouer.zsh` crée une sortie neuve sous OS-build et assemble le candidat exact. Les commandes ont été exercées par groupes. Le fichier consolidé est vérifié syntaxiquement. Les contrôles de types du producteur UEFI utilisent le texte source de l’agent uniquement pour typer les deux `include_bytes!`. Aucun agent EFI lié ou exécuté. Les profils fermés utilisent l’acteur ELF archivé vérifié, sans l’exécuter. Ne jamais amorcer les sorties de cette recette. Vérifier dépendances et conservation avant retrait de la seule sortie neuve.

**EN.** Run from the Foundation NovaOS delivery checkout on the reference host with nine local suppliers, installed stable tools, cached dependencies and approved private inputs. `rejouer.zsh` creates fresh output in OS-build and assembles the exact candidate. Commands ran in groups. The consolidated script was syntax checked. The UEFI producer type check uses agent source bytes solely to type the two `include_bytes!` expressions. No EFI agent linked or ran. Closed profiles use a checked archived actor ELF without executing it. Never boot outputs from this recipe. Verify dependencies and preserve evidence before removing the fresh output alone.

~~~zsh
d=novaOS/docs/validation/v025-dependances-p25
zsh -n "$d/hotes.zsh"
zsh -n "$d/rejouer.zsh"
a="$(cd ../../.. && pwd -P)/OS-archives/v025-dependances-p25-1312"
(cd "$a"
 echo '0f95e66b2145bbd0cf3f1b1889f55e94ea91d8c40e33a21165c25c8ebbd2cbc4  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
zsh "$d/rejouer.zsh"
~~~

## Résultats par ISA · Results per ISA

Darwin ARM64 et x86_64 sous Rosetta donnent les mêmes verdicts. Darwin ARM64 and x86_64 under Rosetta agree.

| Suite | Résultat par ISA / Result per ISA |
|---|---|
| `diagnostic-5u` | 57/57 ordinaire / default, 58/58 `observation-efi` |
| [Coopération](../../../tests/ethernet_pci/cooperation.rs) et Ethernet PCI | 70/70 + 2 privés relancés par DMAR et trajets / private cases rerun via DMAR and route readers |
| [Réservation](../../../tests/vtd_natif/reservation.py) et [continuité](../../../tests/vtd_natif/remise_fermee.py) | 62/62 + 1 test ciblé / targeted, 76 cas / cases, E0382 et E0451 |
| A8 projection hôte, enfant, [liaison](../v025-amont-efi/usage.rs) | 33/33, 48/48, 44/44. Passage 400, Lien 424, seuil / limit 512 octets par type / bytes per type |
| P25 actuel / current | [13/13](../../../tests/vtd_natif/test_p25_dependances.py) + [11/11](../../../tests/vtd_natif/test_p25_veto.py), même synthèse avec `-O` / same summary with `-O` |
| P25 historique / historical | 8 + 7 + 12 + 11. Découverte générique distincte / separate discovery, 5 groupes sans arguments privés rejoués explicitement / 5 groups lacking private arguments rerun explicitly |
| [Plateformes](../../../tests/vtd_natif/plateformes_remise_test.py) | 9/9. Rapports binaires relus, 40 + 30 refus, veto GM107 / binary reports rechecked, 40 + 30 refusals, GM107 veto |

**FR.** Les 70 injections du test de veto sont incluses dans un test Rust, indépendantes des 70 refus PC. Par famille, 17 avant l’arrêt avec zéro appel, 18 au retour avec un seul appel simulé. Trio et images historiques inchangés, ni carte ni scellement ni sortie, réservation retenue et rejeu interdit. Les traces de continuité confirment voisin intact et zéro dépôt ou rendu. Vérifications de compilation x86_64 ordinaire, fermée et amont, deux agents de test et producteur EFI, 13 + 13 exclusions attendues dont AArch64, séparation OEM et registre de 48 sélecteurs. Aucun démarrage ni mesure de la pile complète. La matrice mémoire invitée de 384 Mio à 128 Gio est hors de ce mandat. Les [résultats 82574L](../v025-agents-efi/README.md) restent à leur révision.

**EN.** The 70 fault injections belong to one Rust test and are separate from the 70 PC refusals. Each family has 17 pre-stop cases with zero calls and 18 return cases with a single modeled call. Historical trio and images stay valid throughout. No map request, sealing or exit follows a veto. Reservation retained, replay blocked. Continuity logs show an intact neighbor and no deposit or release. Type checks cover ordinary, closed and upstream x86_64 kernels, both test agents and EFI producer, 13 + 13 expected exclusions including AArch64, OEM separation and the 48-selector registry. No boot or full stack measurement. Guest memory points from 384 MiB to 128 GiB are outside this offline assignment. [82574L results](../v025-agents-efi/README.en.md) remain tied to their original revision.

## Incidents et conservation · Incidents and preservation

**FR.** Avant commit, la séparation des frères de pont laissait passer une gestion racine concurrente ou répétée. La régression `gestion_de_racine_observee_sans_ambiguite` couvre son refus. Une inversion du verdict de référence pouvait empêcher le diagnostic P25. Le contrôle final rejette maintenant le verdict altéré après les trois appels identiques. Aucun premier commit fautif établi pour ces deux versions de travail. Les premières erreurs de préparation sont conservées (tableau zsh `options` réservé, sources absentes hors assemblage, chemin de journal incomplet). Deux premiers `cargo check` sans `NOVA_THREAD_PROBE_ELF` ont échoué, puis réussi sur le même code avec l’ELF vérifié. L’avertissement historique `rust-objcopy` sur `libLLVM.dylib` est sans revendication de lien ou de dépouillement d’image. Le contrôle de disponibilité a rendu 81 pendant l’usage du verrou par la MOE. Les vérifications hors ligne n’ont pas utilisé ce verrou.

**EN.** Before commit, separating root siblings let duplicate or competing root management pass. `gestion_de_racine_observee_sans_ambiguite` covers the fix. Inverting the reference verdict could prevent the P25 diagnostic. The final cross-check now rejects the altered verdict after three unchanged calls. Neither development draft is attributed to an earlier faulty commit. Initial setup errors are preserved (reserved zsh `options` array, missing files outside the assembly, incomplete log path). Two initial `cargo check` invocations omitted `NOVA_THREAD_PROBE_ELF` and passed on unchanged code with the verified ELF. The historical `rust-objcopy` warning mentions `libLLVM.dylib`. No image linking or stripping is claimed. Availability returned 81 while MOE held the lock. Offline checks never used it.

| SHA-256 | Pièce / Evidence |
|---|---|
| `55d0ec7e693a98371ded5180d0670c4c5ebeb8fda62e05329c401f52c132ab56` | `remise_plateforme.rs` |
| `10a2b7229fc3b2a12bfed0234781e68b5e3766113f229fb5896b6ff89997c770` | `components/novakernel.lock.json` |
| `2e8b15d858f4e92b1f5b24c81cc2c5430e0b7c913fb7af18fe8ddb921c686634` | [Synthèse / Summary](resultats.json) |
| `8cd8b6fb085f6a0697faf01a8586b380de358d60de31ea3ef2b24a4f04a6dca8` | Rapport privé reproductible par ISA / reproducible private report per ISA |
| `ac40facbdcd6a07defbdfec837ffbf6f64e6e0a2ebec8e98d0766c8c5da814c3` | `v025-agents-1213/elf-2/acteur.elf` |

**FR.** 91 pièces vérifiées, 1 680 Kio dans le lot privé. 9 258 puis 9 264 fichiers assemblés vérifiés par objet. Après contrôle des dépendances des 34 espaces, retrait des 2 096 360 Kio reproductibles du seul lot. Minimum relevé 227,92 Gio libres. Les branches et espaces restent disponibles pour les filiations locales en attente de publication. Aucune opération distante.

**EN.** 91 items verified, 1,680 KiB in the private archive. Both assemblies were checked against 9,258 and 9,264 Git objects respectively. After dependency checks across 34 checkouts, 2,096,360 KiB of reproducible local output were removed. Lowest observed free space was 227.92 GiB. Branches and checkouts remain available to preserve local ancestry pending publication. No remote operations.
