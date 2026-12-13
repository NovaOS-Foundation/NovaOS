// SPDX-License-Identifier: MIT
// Projection hôte privée. La transition est représentée, sans appel de
// l'installateur. Les deux états empruntent le même fil exclusif du banc.
use super::super::liaison_froide::lire;
use super::{
    EFI, Epoque, Periode, Token, UNITE, UNITES, domaine_oem_vide, intact, liaison, origine, p,
    pci_test, peupler, relever, remise, remise_froide, remise_mac_tests, temoin,
};
use crate::sched::process::ipc::froid::Session;
use p::{Chronique, Evenement, Mesure, voisin::Ressources};
use remise_froide::{
    partage_froid::{Releve, Source},
    relais_froid::{Avant, Entree, Nvme, Recouvrement, Tranche},
};
use vtd_reelle::{Adresse, Fonction, Inventaire, Perimetre, Plage, ProfilUnite};

type Verdict<T> = core::result::Result<T, &'static str>;

#[derive(Default)]
struct Etapes {
    preparations: usize,
    confrontations: usize,
    decisions: usize,
    retours: usize,
}

fn adresse(rid: u16) -> Adresse {
    Adresse { segment: 0, rid }
}

fn table() -> [u8; 64] {
    let mut d = [0; 64];
    d[..4].copy_from_slice(b"DMAR");
    d[4] = 64;
    d[8] = 1;
    d[36] = 47;
    d[37] = 1;
    d[50] = 16;
    d[52] = 1;
    d[56..].copy_from_slice(&0xfed9_1000u64.to_le_bytes());
    d[9] = 0u8.wrapping_sub(d.iter().copied().fold(0u8, u8::wrapping_add));
    d
}

// Contrat du cédant fictif, fixé avant la constitution du registre. Il
// n'est déduit ni du relevé de l'observateur ni du résultat de peupler.
fn attendu() -> Perimetre {
    let fonctions = [(24, 0x010802), (8, 0x020000), (16, 0x020000)].map(|(rid, classe)| Fonction {
        adresse: adresse(rid),
        titulaire: Some(adresse(rid)),
        classe,
        pont: None,
    });
    Inventaire::decouvrir_groupes(&[&table()], &fonctions)
        .unwrap()
        .perimetre_froid(adresse(8))
        .unwrap()
}

fn usager(sid: u16, domaine: u16) -> remise::Consommateur {
    remise::Consommateur {
        sid,
        alias: sid,
        domaine,
        contrat: [sid as u8; 32],
    }
}

fn voisin(octets: u64) -> Ressources {
    Ressources {
        adresse: adresse(24),
        unite: UNITE,
        did: 3,
        bar: Plage {
            debut: 0x9000_0000,
            octets,
        },
        index: 5,
        vecteur: 0x51,
        destination: 3,
        generation: 1,
    }
}

fn source(lien: remise::Liaison, usagers: &[remise::Consommateur], octets: u64) -> Source<'_> {
    Source {
        epoque: Epoque {
            boot: EFI,
            generation: 1,
            cle_efi: 40,
            producteur: [3; 32],
        },
        vue: remise::Vue {
            lien,
            consommateurs: usagers,
            irq: &[],
            reservations: &[],
        },
        garde: [5; 32],
        stockage: [6; 32],
        voisin: voisin(octets),
    }
}

fn mesure(debut: u64, fin: u64, piece: u8) -> Mesure {
    Mesure {
        debut,
        fin,
        generation: 1,
        incidents: 0,
        piece: [piece; 32],
    }
}

fn intervalle(debut: u64, fin: u64, serie: u8) -> [Mesure; 4] {
    [0, 1, 2, 3].map(|i| mesure(debut, fin, serie + i))
}

fn stockage(fin: u64, piece: u8, octets: u64) -> Nvme {
    Nvme {
        proprietaire: 0x423e,
        longueur_mappee: 0x2000,
        epoque: Epoque {
            boot: EFI,
            generation: 1,
            cle_efi: 40,
            producteur: [3; 32],
        },
        voisin: voisin(octets),
        stockage: [6; 32],
        mesure: mesure(0, fin, piece),
    }
}

// Seconde acquisition, depuis les identités et alias réellement détenus
// dans le registre RAM. Les titres ne sont jamais déduits des seuls RID.
fn observer_registre(nombre: usize) -> Verdict<(Vec<Fonction>, [u64; 8], (u32, u32))> {
    let mut fonctions = Vec::new();
    fonctions
        .try_reserve_exact(nombre)
        .map_err(|_| "memoire du releve insuffisante")?;
    let slot = UNITES.lock();
    let [u] = slot.as_slice() else {
        return Err("unite absente ou ambigue");
    };
    let mut pci = None;
    for d in &u.domaines {
        for id in &d.identites {
            if fonctions.len() == nombre || !d.alias.contains(&id.rid) {
                return Err("membre du registre inattendu");
            }
            let classe = id.vue.r32(8);
            fonctions.push(Fonction {
                adresse: Adresse {
                    segment: u.segment,
                    rid: id.rid,
                },
                titulaire: Some(Adresse {
                    segment: u.segment,
                    rid: d.sid,
                }),
                classe: classe >> 8,
                pont: None,
            });
            if id.rid == 8 && pci.replace((id.vue.r32(0), classe)).is_some() {
                return Err("cible ambigue");
            }
        }
    }
    let mots = [0, 8, 16, 24, 32, 48, 0x90, 0xb8].map(|off| u.registres.r64(off));
    Ok((fonctions, mots, pci.ok_or("cible absente")?))
}

// Le registre et ses pages sont ceux de la projection de natif.rs. Les
// registres sont figés, sans producteur concurrent. Cette vérification
// n'est pas une preuve de l'histoire du NVMe entre les deux passages.
fn registre(
    token: Token,
    attendu: &Perimetre,
    source: &Source<'_>,
    profil: (ProfilUnite, u8, bool),
    proprietaire: u64,
) -> Verdict<()> {
    let mut slot = UNITES.lock();
    let refus = "registre protege discordant";
    let l = source.vue.lien;
    if slot.iter().filter(|u| u.base == l.unite).count() != 1 {
        return Err(refus);
    }
    let (u, _) = domaine_oem_vide(&mut slot, token).map_err(|_| "veto du domaine froid")?;
    let v = source.voisin;
    let r = u.registres;
    if u.segment != l.segment
        || u.base != l.unite
        || u.perimetre != *attendu
        || (u.profil, u.largeur, u.x2apic) != profil
        || u.service[0].pa != l.rtaddr
        || r.r64(0x20) != l.rtaddr
        || r.r32(0x1c) != l.gsts
        || !hors_bar(u, v.bar)
        || u.verifier().is_err()
        || !source.vue.consommateurs.iter().all(|c| {
            let mut ds = u.domaines.iter().filter(|d| d.sid == c.alias);
            ds.next().is_some_and(|d| {
                d.did == c.domaine && d.alias.contains(&c.sid) && ds.next().is_none()
            })
        })
        || !u.domaines.iter().all(|d| {
            d.alias.iter().all(|&sid| {
                source
                    .vue
                    .consommateurs
                    .iter()
                    .any(|c| c.sid == sid && c.alias == d.sid)
            })
        })
    {
        return Err(refus);
    }
    let nvme = u
        .domaines
        .iter()
        .find(|d| d.sid == v.adresse.rid)
        .ok_or(refus)?;
    let [id] = nvme.identites.as_slice() else {
        return Err(refus);
    };
    if id.rid != v.adresse.rid
        || id.classe_revision >> 8 != 0x010802
        || (p::RegistresBar {
            adresse: v.adresse,
            mots: &core::array::from_fn::<_, 6, _>(|i| id.vue.r32(16 + 4 * i)),
        })
        .bases()
        .map_err(|_| refus)?[0]
            != Some(v.bar.debut)
        || nvme.titulaire != proprietaire
        || nvme.vecteur != v.vecteur
        || nvme.emprunt
        || nvme.did != v.did
        || nvme.incarnation != v.generation
        || nvme.irq != Some((usize::from(v.index), v.vecteur))
        || nvme.route != Some((v.vecteur, v.destination))
        || !nvme.did_present
        || !nvme.moteurs
        || nvme.quarantaine
    {
        return Err(refus);
    }
    Ok(())
}

fn exercer_relais(cas: Cas) -> (Verdict<()>, Etapes) {
    exercer_nvme(cas, EcartNvme::Conforme)
}

fn exercer_nvme(cas: Cas, ecart: EcartNvme) -> (Verdict<()>, Etapes) {
    let superviseur = Stockage::detenu(ecart);
    let source = (ecart != EcartNvme::SansReference).then_some(&superviseur as &dyn Superviseur);
    exercer_source(cas, ecart, source, Some(&superviseur))
}

// Un seul fournisseur choisi avant le contrôle. Seul le témoin complet
// peut représenter l'étape suivante. Aucune reprise si la vue est absente.
fn exercer_source(
    cas: Cas,
    ecart: EcartNvme,
    source_stockage: Option<&dyn Superviseur>,
    suite: Option<&Stockage>,
) -> (Verdict<()>, Etapes) {
    exercer_chemin(
        cas, ecart, source_stockage, suite,
        #[cfg(vues_voisines)]
        remise_froide::relais_froid::vues::Chemin::Historique,
    )
}

#[cfg(vues_voisines)]
mod vues_voisines {
    include!("vues_voisines.rs");
}

#[cfg(vues_voisines)]
fn exercer_avec_vues(
    cas: Cas,
    ecart: EcartNvme,
    source_stockage: Option<&dyn Superviseur>,
    suite: Option<&Stockage>,
    vues: &dyn remise_froide::relais_froid::vues::Observateur,
) -> (Verdict<()>, Etapes) {
    exercer_chemin(
        cas, ecart, source_stockage, suite,
        remise_froide::relais_froid::vues::Chemin::Voisinage(vues),
    )
}

fn exercer_chemin(
    cas: Cas,
    ecart: EcartNvme,
    source_stockage: Option<&dyn Superviseur>,
    suite: Option<&Stockage>,
    #[cfg(vues_voisines)] chemin: remise_froide::relais_froid::vues::Chemin<'_>,
) -> (Verdict<()>, Etapes) {
    use self::Cas::*;
    let octets = if ecart == EcartNvme::BarEtendu {
        0x8000
    } else {
        0x4000
    };
    let mut etapes = Etapes::default();
    let carte = [0u64, 0xfed90000, 0, 1, 0].map(u64::to_le_bytes).concat();
    let periode = Periode::laboratoire();
    let origine = origine(false, &carte);
    let mut piece = Some(periode.emettre(origine).unwrap());
    let prise = remise_froide::prendre(&mut piece).unwrap();
    let mut avant = None;
    let verdict = (|| {
        let attendu = attendu();
        let ancienne = matches!(cas, Dormante | SansProprietaire).then_some(0x40000);
        let initial = remise::Liaison {
            boot: EFI,
            carte_finale: [2; 32],
            generation: 1,
            titulaire: if cas == SansProprietaire {
                [0; 32]
            } else {
                [3; 32]
            },
            segment: 0,
            unite: UNITE,
            cible: 8,
            rtaddr: ancienne.unwrap_or(0),
            gsts: if ancienne.is_some() { 1 << 30 } else { 0 },
            perimetre: [4; 32],
        };
        let membres = [usager(8, 0), usager(24, 3), usager(16, 2)];
        let debut = source(
            initial,
            if cas == Perimetre {
                &membres[..2]
            } else {
                &membres
            },
            octets,
        );
        let mut journal = Chronique::nouvelle(
            remise::Liaison {
                carte_finale: [0; 32],
                ..initial
            },
            [5; 32],
        );
        for (i, phase) in [
            Evenement::Initial { cle: 40 },
            Evenement::Sortie { cle: 40 },
            Evenement::Relais,
            Evenement::Controle,
        ]
        .into_iter()
        .enumerate()
        {
            journal
                .ajouter(
                    phase,
                    [2; 32],
                    intervalle(i as u64, i as u64 + 1, 1 + 4 * i as u8),
                )
                .unwrap();
        }

        let table_pci = table();
        let fonctions = [16, 8, 24].map(|rid| Fonction {
            adresse: adresse(rid),
            titulaire: (!(cas == SansTitulaire && rid == 16)).then_some(adresse(rid)),
            classe: if rid == 24 { 0x010802 } else { 0x020000 },
            pont: None,
        });
        let observation = Releve {
            dmar: &table_pci,
            fonctions: &fonctions,
            cible: adresse(8),
            nvme: adresse(24),
            pci: Some(pci_test(false)),
            epoque: Some(origine.epoque),
        };
        let entree = Entree {
            unite: UNITE,
            profil: ProfilUnite {
                version: 16,
                cap: (47 << 16) | (3 << 54) | (1 << 10),
                ecap: 11,
            },
            largeur: 48,
            x2apic: false,
            ancienne,
            commandes: &[
                (adresse(8), 0x402, 0x402),
                (adresse(16), 0, 0),
                (adresse(24), 0, 0),
            ],
        };
        let passage = Avant::verifier(
            prise,
            &observation,
            (cas != SansSource).then_some(&debut),
            Some(&attendu),
            &entree,
            |off| match off {
                0 => 16,
                0x1c if ancienne.is_some() => 1 << 30,
                _ => 0,
            },
            |off| match off {
                8 => (47 << 16) | (3 << 54) | (1 << 10),
                16 => 11,
                0x20 => ancienne.unwrap_or(0),
                _ => 0,
            },
            &mut journal,
            4,
            (cas != SansContinuite).then(|| stockage(4, 41, octets)),
            source_stockage,
            #[cfg(vues_voisines)]
            chemin,
        )?;
        etapes.preparations += 1;

        // L'état protégé est désormais représenté dans le registre du
        // laboratoire. L'installateur, les barrières et le matériel restent
        // hors du parcours. Les pages du réseau ne sont jamais engagées.
        let superviseur = suite.expect("aucune transition pour un simple emprunt");
        let token = superviseur.proteger();
        let mut session = Session::creer();
        if cas == Dette {
            UNITES.lock()[0].domaines[0].emprunt = true;
        }
        avant = Some(relever());
        let (mut relues, registres, pci) = observer_registre(fonctions.len())?;
        if cas == ClasseModifiee {
            relues
                .iter_mut()
                .find(|f| f.adresse == adresse(16))
                .unwrap()
                .classe = 0x0c0330;
        }
        let apres_transition = Releve {
            fonctions: &relues,
            pci: Some(pci),
            epoque: Some(Epoque {
                boot: EFI,
                generation: 1,
                cle_efi: 40,
                producteur: [3; 32],
            }),
            ..observation
        };
        // La page PCI du NVMe existe avant la racine, désormais à 8 Kio.
        // On le rapproche de la page détenue et du RTADDR relu, sans en
        // faire une preuve que la transition s'est déroulée sans lacune.
        let protege = remise::Liaison {
            boot: EFI,
            carte_finale: [2; 32],
            generation: 1,
            titulaire: [3; 32],
            segment: 0,
            unite: UNITE,
            cible: 8,
            rtaddr: 0x2000,
            gsts: 0xc700_0000,
            perimetre: [9; 32],
        };
        let apres = [
            usager(16, 2),
            usager(8, if cas == SubstitutionRegistre { 4 } else { 1 }),
            usager(24, 3),
        ];
        let courant = source(protege, &apres, octets);
        // Données distinctes de l'observateur de transition représenté.
        // Il ne reçoit ni les Sources ni la sortie du contrôle du registre.
        let nouveau_temoigne = remise::Liaison {
            boot: EFI,
            carte_finale: [2; 32],
            generation: 1,
            titulaire: [3; 32],
            segment: 0,
            unite: 0xfed9_1000,
            cible: 8,
            rtaddr: 0x2000,
            gsts: 0xc700_0000,
            perimetre: [9; 32],
        };
        let ancien_temoigne = remise::Liaison {
            rtaddr: if cas == Dormante { 0x40000 } else { 0 },
            gsts: if cas == Dormante { 1 << 30 } else { 0 },
            perimetre: if cas == MauvaisCouple {
                [8; 32]
            } else {
                [4; 32]
            },
            ..nouveau_temoigne
        };
        let recouvrement = (cas != SansRecouvrement).then(|| Recouvrement {
            avant: ancien_temoigne,
            apres: nouveau_temoigne,
            stockage: [6; 32],
            garde: [5; 32],
            voisin: voisin(octets),
            mesure: mesure(
                if cas == TrouDebut { 5 } else { 4 },
                if cas == TrouFin { 7 } else { 8 },
                if cas == Reemploi { 41 } else { 42 },
            ),
            protection: if cas == Lacune { 7 } else { 5 },
            cessation: 7,
        });
        if cas == Rupture {
            periode.rompre();
            // Les deux vues restent valides à l'identique.
        }
        let titre = lire(&session, token)?;
        let revoir = |s: &Session| {
            if lire(s, token)? != titre {
                return Err("SEND remplace");
            }
            periode
                .continuer()
                .then_some(())
                .ok_or("continuite froide rompue")
        };
        let seconde_carte = carte.clone();
        let lien = liaison(false, &seconde_carte, &periode, token);
        let tranche = |debut, fin, serie, piece| Tranche {
            lien: nouveau_temoigne,
            mesures: intervalle(debut, fin, serie),
            nvme: Some(stockage(fin, piece, octets)),
        };
        // Conserver le suivi pour la dernière borne, après la revérification
        // du gel par le gestionnaire. Aucun objet ne sort de la session.
        let mut retour = None;
        remise_mac_tests::sans_acces(
            false,
            registres,
            remise_mac_tests::Variante::Conforme,
            |etat| {
                let suivi = passage.proteger(
                    etat,
                    &apres_transition,
                    &courant,
                    recouvrement,
                    tranche(4, 8, 17, 43),
                )?;
                etapes.confrontations += 1;
                registre(
                    token,
                    &attendu,
                    &courant,
                    suivi.profil(),
                    suivi.proprietaire(),
                )?;
                let suivi = suivi.rapprocher(&lien, token, 1, titre)?;
                Ok((suivi, lien))
            },
            |(mut suivi, lien), mac| {
                if cas == Sortie {
                    session.sortir();
                }
                revoir(&session)?;
                registre(
                    token,
                    &attendu,
                    &courant,
                    suivi.profil(),
                    suivi.proprietaire(),
                )?;
                superviseur.borne.set(BorneStockage::Decision);
                suivi.decider(tranche(8, 9, 21, 44), mac, lien, token, 1, titre)?;
                etapes.decisions += 1;
                if cas == SendRetour {
                    session.revoquer();
                }
                retour = Some(suivi);
                Ok(())
            },
        )?;
        let suivi = retour.ok_or("suivi absent au retour")?;
        revoir(&session)?;
        superviseur.borne.set(BorneStockage::Retour);
        // Désaccords sur la référence présentée au registre, sans écriture
        // dans le domaine, la table de routage ou les pièces de la période.
        let mut relu = Source { ..courant };
        let mut proprietaire = suivi.proprietaire();
        match ecart {
            EcartNvme::RegistreTitulaireRetour => proprietaire += 1,
            EcartNvme::RegistreRouteRetour => relu.voisin.destination += 1,
            _ => {}
        }
        registre(token, &attendu, &relu, suivi.profil(), proprietaire)?;
        let mut fin = tranche(9, 10, 25, 45);
        if cas == LienRetour {
            fin.lien.rtaddr += 4096;
        }
        if cas == ReemploiRetour {
            // Le journal avait déjà consommé cette pièce à la décision.
            fin.nvme.as_mut().unwrap().mesure.piece = [21; 32];
        }
        if cas == NvmeRetour {
            fin.nvme.as_mut().unwrap().mesure.incidents = 1;
        }
        suivi.retour(fin)?;
        revoir(&session)?;
        etapes.retours += 1;
        Ok(())
    })();
    assert!(piece.is_none());
    assert!(remise_froide::prendre(&mut piece).is_err());
    assert!(periode.emettre(origine).is_err());
    if let Some(etat) = avant {
        intact(&etat);
        temoin();
    } else {
        assert_eq!(etapes.preparations, 0);
    }
    if etapes.preparations == 0 {
        assert!(UNITES.lock().is_empty());
        let Some(superviseur) = suite else {
            return (verdict, etapes);
        };
        let local = superviseur.local.borrow();
        let d = local.as_ref().expect("le détenteur conserve le NVMe");
        assert_eq!((d.titulaire, d.incarnation, d.did), (0x423e, 1, 3));
        assert!(d.pages.is_empty() && d.arbre.is_empty() && !d.moteurs);
        assert!(d.irq.is_none() && d.route.is_none() && !d.did_present);
        assert!(d.identites[0].correspond(true));
    }
    (verdict, etapes)
}

include!("contre_relais.rs");
include!("nvme_froid.rs");
include!("contre_nvme_froid.rs");
#[cfg(emprunt_nvme)]
include!("emprunt_nvme.rs");
#[cfg(emprunt_nvme)]
include!("contre_emprunt_nvme.rs");
