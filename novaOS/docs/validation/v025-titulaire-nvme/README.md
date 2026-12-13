# Titulaire du domaine NVMe et retrait du bail sous Q35

13 décembre 2026 · [English](README.en.md) · [Recette et empreintes](recette.md) · [Relecture](relire.py) · [Emprunt sur hôte](../v025-emprunt-nvme/README.md)

**Dynabook TECRA A50-J, I219-V13. La prise sans trame reste refusée.** Le contrôle retrouve en invité le pilote Ring 3, le propriétaire du bail et son époque, y compris à la fermeture. Il manque toujours la garde de plateforme et une référence complète du voisin NVMe. Le MSI E2400 reste refusé. Aucun essai physique.

## Quatre démarrages, un même noyau

Q35 x86_64 TCG, deux vCPU, 256 Mio, sans carte réseau. Le CD lance NovaOS. Le fichier NVMe est synthétique, 1 Mio, secteurs de 512 octets, lecture seule. La dernière cellule ne présente aucun contrôleur NVMe. Les PID et les époques ne valent que dans leur démarrage.

| Scénario | Pilote / bloc / client, époque VT-d | READ / complétions QEMU / lectures client | Fin observée |
|---|---|---|---|
| `lecture` | 3 / 4 / 5, époque 1 puis 6 / 7 / 8, époque 2 | 6 / 6 / 6 | Deux retraits confirmés. Cinq pages restituées à chaque fois. Huit pages de service restent épinglées |
| `retrait` | 3 / 4 / 5, époque 1 | 1 / 1 / 0 | Fermeture de `BROKER_SEND` du pilote après soumission. Aucune fin récoltée. Cinq pages conservées en plus des huit de service |
| `client` | 3 / 4 / 5, époque 1 | 0 / 0 / 0 | Le client quitte après sa demande. Aucune lecture soumise au contrôleur. Retrait confirmé, huit pages de service |
| `absent` | Aucun bail | 0 / 0 / 0 | Admission refusée avant la remise du firmware |

À chaque incarnation ordinaire, le client vérifie les octets du premier secteur, du dernier et de la page médiane, soit 5 120 octets. Les traces de commande, les identifiants 7 à 9, les complétions et les empreintes des octets côté client concordent. Les sept lectures donnent 10 752 octets côté contrôleur, dont 10 240 vérifiés par les clients. Aucun WRITE ni FLUSH. Les empreintes des supports synthétiques sont stables.

Lors de la révocation, QEMU a enregistré la mise en file d’une complétion. Son ordre exact par rapport à la révocation IPC reste inconnu entre les deux flux. Le noyau constate une soumission et zéro récolte. Le pilote voit son POLL refusé. QMP confirme BME fermé, le contexte du SID 48 avec DID 1 et les cinq feuilles conservées. La réadmission est refusée. Dans les deux scénarios de retrait certain, QMP voit le contexte vide en fin de démarrage. La série noyau distingue les deux retraits successifs du premier scénario. Le cas `client` exerce une sortie du client, sans injection d’une révocation isolée de son seul titre.

## Origine et durée de la vue

Dans NovaKernel `9abc938`, chemins relatifs à `novaOS/kernel/src`.

| Contrôle | Source réellement consultée | Limite |
|---|---|---|
| `sched/process/nvme.rs::run` et `hardware/nvme_domain.rs::Admission::origine` | Identité PCI de l’admission avant déplacement du BAR. Segment 0, SID 48, 1b36:0010, 010802h, BAR0 64 bits à `0xc000000000`, 16 384 octets. DRHD `0xfed90000`, largeur 48 | La confrontation ultérieure relit cette admission. La topologie QMP corrobore la fonction, la classe sur deux octets et le BAR. Elle ne confirme ni l’interface de programmation ni une route |
| `sched/process/nvme.rs::exercise`, entre `domain.prepare(pid)` et `Controller::prepare` | Identité complète de l’enfant comparée à celle du groupe, époque IPC des trois acteurs et capacités vivantes sous Core. Le numéro du pilote sert d’époque IPC | Le bail VT-d reçoit son époque de l’Engine. Le même numéro ne lie pas des démarrages différents |
| `nvme/broker.rs::Suivi::ouvrir` et `Emprunt::concorde` | Propriétaire, époque, SID, unité, DID publié, identité, fenêtre CPU de 8 192 octets, adresses CPU et IOVA, profil média | Le domaine et la valeur retournée par `prepare` détiennent deux copies du même résultat. Les deux pages mappées ne couvrent que la moitié du BAR. Aucun titre par page, aucune route NVMe établie |
| `Suivi::actif`, `fin_suivi`, `Domain::fin_emprunt` et `vtd_lab::Engine::fin_emprunt` | Nouvel emprunt après ouverture PCI puis au retour de la supervision. Consommation après retrait ou quarantaine. Contrôle du dernier bail et du DID, état moteur, absence d’invalidation en cours et indisponibilité de la vue | La fermeture IPC laisse subsister le propriétaire des ressources. La disparition de la vue seule ne prouve aucun drainage. Les contrôles portent sur des bornes logicielles |

Les quatre baux ont traversé les quatre bornes, avec trois retraits et une quarantaine. Sur désaccord le chemin d’erreur existant conserve le domaine. Les contre-épreuves de discordance et l’interdiction de consommer deux fois le suivi sont exécutées sur hôte. Aucun accès matériel supplémentaire, changement d’ABI ou modification des pilotes de stockage. Le suivi dans `exercise` est limité aux modes historiques en lecture seule du profil `nvme-lab`.

## Contrôle Ethernet et suite Dynabook

La jonction Ethernet de `hardware/physical_dma.rs::relais_froid` reste une projection hôte. `Superviseur::observer` et `Attribution::reference` rejettent les 19 cas par ISA avant préparation, dont deux avec un bail exploitable pour le stockage. Le contrôle de référence n’est pas appelé par la VM NVMe. Les témoins complets historiques sont exercés séparément. La prise I219 ne découle d’aucun résultat Q35.

**Prochain développement local proposé.** Extraire le contrôle de couverture des titres BAR de `remise_plateforme::partage::voisin::Detention::confronter` et le rendre réutilisable dès l’emprunt, avant que l’absence de route arrête `Attribution::reference`. Rapprocher sous emprunt les plages d’un gestionnaire indépendant du stockage et le BAR conservé depuis l’admission. Conserver intégralement le veto final. Le test décisif doit distinguer deux pages CPU et une affectation intégrale, refuser la dernière page étrangère, un trou ou un changement d’époque jusqu’au retour. En l’absence de titres, le contrôle doit signaler ce manque sans prendre le mapping pour une délégation. Ce travail demande un mandat distinct.

La plateforme ou son moniteur doit fournir la garde antérieure à la première exposition, sa continuité et la délégation exclusive de l’enfant I219, avec fin des usages Boot et exclusion des agents persistants. Le superviseur de stockage doit corroborer le même démarrage, le périmètre et les alias de l’unité partagée, l’affectation complète, la route et le maintien du NVMe jusqu’au retour. La disponibilité de ces fournisseurs sur le Dynabook reste inconnue. Les limitations PCI et les ponts de la voie native restent inchangés. Pour le MSI, aucune levée du veto GM107 ni preuve nouvelle concernant les alias, INTx ou le voisin AHCI.
