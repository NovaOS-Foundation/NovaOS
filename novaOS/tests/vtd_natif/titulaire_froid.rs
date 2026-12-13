// SPDX-License-Identifier: MIT
// Profil Q35 froid uniquement. L'origine et le transport appartiennent à deux
// sources distinctes. Les événements antérieurs au BSP restent représentés.
use crate::hardware::physical_dma::{natif, remise_froide as f};
use crate::projection_fermee as pi;

// Projection du fournisseur de test. L'édition v3 doit la corroborer. La carte
// et la clé sont celles du gestionnaire PI simulé, jamais celles de Limine.
fn designation<'a>(alx: bool, boot: [u8; 32], carte: &'a [u8]) -> f::Origine<'a> {
    use novaos_vtd_multi::remise_plateforme::partage::cooperation as c;
    use pi::mmio::mac_passif::delegation::{Enfant, Epoque};
    let (ident, classe) = if alx {
        (0xe0a1_1969, 0x0200_0010)
    } else {
        (0x15fc_8086, 0x0200_0020)
    };
    f::Origine {
        epoque: Epoque {
            boot,
            generation: 1,
            producteur: [3; 32],
            cle_efi: 40,
        },
        carte,
        pas: 40,
        unite: 0xfed9_1000,
        enfant: Enfant {
            racine: (0x6a00_0000, 0x1a42_0000),
            bar: (0x8000_0000, 0x20000),
            adresse: (0, 0, 8),
            ident,
            classe,
        },
        agents: c::Cible {
            racine: 1,
            nic: 2,
            enfant: 3,
            bus: c::Agent {
                binding: 4,
                image: 4,
                mesure: [40; 32],
            },
            pilote: c::Agent {
                binding: 5,
                image: 6,
                mesure: [60; 32],
            },
        },
    }
}

fn avant() {
    let (poses, mots) = pi::acces();
    hal::log(format_args!("ENFANT avant poses={poses} mots={mots}"));
}

#[inline(never)]
pub(crate) fn executer(scenario: &[u8], mut passage: crate::amont::Passage) {
    assert_eq!(crate::smp::count(), 1);
    let cas = core::str::from_utf8(scenario).expect("profil froid");
    let (mode, famille) = cas
        .strip_prefix("froid-")
        .and_then(|s| s.rsplit_once('-'))
        .unwrap();
    let alx = match famille {
        "tgp" => false,
        "alx" => true,
        _ => panic!("famille"),
    };
    let nom = if alx { "ALX" } else { "TGP" };
    hal::log(format_args!(
        "FERME debut cas={cas} famille={nom} origine=modele-ram transport=efi-v3"
    ));

    // Aucun domaine ou processus futur dans le canal. Aucune synthèse en
    // secours si le BSP n'a pas pu importer la pièce complète du lancement.
    let fournisseur = f::Fournisseur::laboratoire(alx, 0xfed9_1000).expect("canal de test");
    let periode = fournisseur
        .recevoir(&mut passage)
        .expect("transport du lancement");
    let reprise = passage.retirer_froid().is_ok();
    assert!(!reprise);
    let carte = [0u64, 0xfed90000, 0, 1, 0].map(u64::to_le_bytes);
    let origine = designation(alx, periode.longue(), carte.as_flattened());
    let mut source = if mode == "sans" {
        None
    } else {
        Some(periode.emettre(origine).expect("piece amont"))
    };
    hal::log(format_args!(
        "FROID origine generation={} piece={} transport=true reprise={reprise}",
        periode.generation(),
        source.is_some()
    ));

    let (enfant, canal) = titulaire();
    let p = enfant.0;
    let pid = p.number;
    let token = natif::invite::domaine_froid(pid, alx).expect("domaine sans lot");
    let entree = natif::relever_froid(token).expect("registre a froid");
    let stable = || natif::relever_froid(token).as_ref() == Some(&entree);
    let present = titre_froid(&enfant, canal, entree.incarnation()).expect("Child et SEND");
    let titre = present.titre();
    hal::log(format_args!(
        "FROID domaine pid={pid} canal={canal} unite={:x} sid={} did={} incarnation={} epoque={} titre=SEND",
        entree.unite(),
        entree.sid(),
        entree.did(),
        entree.incarnation(),
        entree.epoque()
    ));

    let decision = Cell::new(false);
    let controle = Cell::new(false);
    let retour = Cell::new(false);
    if mode == "rupture" {
        periode.rompre();
    }
    // Retrait de la pièce avant tout rapprochement avec le gestionnaire.
    // L'emprunt du titre PI reste vivant jusqu'après le second examen Core.
    let issue = f::prendre(&mut source).and_then(|prise| {
        let usages = periode.usages()?;
        pi::avec_unite(
            alx,
            entree.registres(),
            periode.longue(),
            mode == "epoque",
            &periode,
            &|| periode.continuer(),
            usages,
            |etat| {
                let suivi = prise.confronter(etat)?;
                // La carte conservée vient d'être confrontée à celle du
                // gestionnaire. Les autres champs tardifs viennent de l'état
                // et du domaine détenus, jamais du scénario.
                let actuel = f::Origine {
                    epoque: etat.epoque,
                    enfant: etat.enfant,
                    pas: etat.pas,
                    unite: entree.unite(),
                    ..origine
                };
                let lien = periode.lier(actuel, token, entree.did(), titre)?;
                let suivi = suivi.rapprocher(Some(&lien), token, entree.did(), titre)?;
                Ok((suivi, lien))
            },
            |(suivi, lien), mac| {
                let ok = controler_froid(
                    &enfant,
                    present,
                    |courant| {
                        let Some(t) = courant else { return false };
                        let valide = stable()
                            && suivi
                                .controler(mac, Some(lien), token, entree.did(), t)
                                .is_ok()
                            && stable();
                        controle.set(valide);
                        avant();
                        if mode == "sortie-avant" {
                            fermer(&enfant, canal, "sortie", "avant");
                        }
                        valide && mac.verifier().is_ok()
                    },
                    || periode.verifier_garde().is_ok(),
                    || {
                        assert!(!decision.replace(true));
                        hal::log(format_args!("FROID decision pid={pid}"));
                        match mode {
                            "retrait-retour" => fermer(&enfant, canal, "retrait", "retour"),
                            "rupture-retour" => periode.rompre(),
                            _ => (),
                        }
                    },
                );
                retour.set(ok && stable());
                Ok(())
            },
        )
    });
    let motif = if controle.get() {
        "ok"
    } else {
        avant();
        match issue {
            Err("origine froide absente ou consommee") => "absence",
            Err("continuite froide rompue") => "rupture",
            Err("designation PI discordante") => "epoque",
            Err(e) => e,
            Ok(()) => "controle-refuse",
        }
    };
    let titre_valide = with(|s| s.ipc.titre_prive(p, canal).is_some());
    let continu = periode.continuer();
    let confirme = issue.is_ok() && retour.get() && stable() && titre_valide;
    if retour.get() && !confirme {
        periode.rompre();
    }
    let fin = periode.retour();
    let eligible = confirme && fin.is_ok();
    let reprise = f::prendre(&mut source).is_ok() || periode.emettre(origine).is_ok();
    assert!(!reprise);
    let [a, b, c, d, e, g] = periode.bornes();
    hal::log(format_args!(
        "FROID controle pid={pid} motif={motif} liaison={} decision={}",
        b == 1,
        decision.get()
    ));
    hal::log(format_args!(
        "FROID suivi emission={a} liaison={b} rapprochements={c} domaine={d} bornes={e} retour={g}"
    ));
    hal::log(format_args!(
        "FROID retour pid={pid} titre={titre_valide} garde={continu} eligible={eligible} reprise={reprise}"
    ));
    if enfant.try_result().is_none() {
        word(p, 4, Some(1));
    }
    assert_eq!(enfant.join(), Outcome::Exit(0));
    // L'ancien titulaire est collecté. La tentative du suivant ne reçoit
    // ni la capacité du premier, ni sa pièce, ni l'identité de son domaine.
    let (autre, k) = titulaire();
    let nouveau = autre.0;
    assert!(nouveau != p && k != canal);
    let ancien = titre_froid(&autre, canal, entree.incarnation()).is_some();
    let temoin = titre_froid(&autre, k, entree.incarnation()).expect("nouveau SEND");
    let reprise = controler_froid(
        &autre,
        temoin,
        |_| f::prendre(&mut source).is_ok(),
        || periode.verifier_garde().is_ok(),
        || panic!("seconde decision"),
    );
    assert!(!ancien && !reprise);
    hal::log(format_args!(
        "FERME tiers pid={} canal={k} ancien={pid} ancien_titre={ancien} reprise={reprise}",
        nouveau.number
    ));
    word(nouveau, 4, Some(1));
    assert_eq!(autre.join(), Outcome::Exit(0));
    let final_ = natif::relever_froid(token).expect("absence de reprise du domaine");
    let (pages, tables, index, contexte, route, seq, depots) = final_.bilan();
    let voisin = final_ == entree;
    let retenu = stable();
    let (poses, mots) = pi::acces();
    hal::log(format_args!("ENFANT fin poses={poses} mots={mots}"));
    hal::log(format_args!(
        "FROID bilan pid={pid} pages={pages} tables={tables} index={index:?} contexte={contexte} route={route} seq={seq} voisin={voisin} depots={depots} poses={poses} mots={mots} retenu={retenu}"
    ));
    assert!(voisin && retenu && (poses, mots) == (0, 0));
    hal::log(format_args!("FERME fin cas={cas}"));
}
