// SPDX-License-Identifier: MIT
// Un seul propriétaire dans cette projection hôte. Aucun ordonnanceur,
// accès à la MAC, dépôt, publication ou appel de prise/restitution.
use super::*;
use crate::hardware::physical_dma::remise_froide as f;
use crate::sched::process::ipc::froid::Session;
use remise_mac_tests::Variante;

#[derive(Clone, Copy, PartialEq, Debug)]
pub(super) enum Incident {
    Aucun,
    SansSend,
    Sortie,
    SortieAvantDecision,
    RevocationRetour,
    NoeudRetour,
    Concurrent,
    SansGel,
    SansProtection(u8),
    DernierePage,
    EpoqueRetour,
    RuptureDecision,
    RuptureRetour,
    EtatUnite,
    UniteEtrangere,
}

type Verdict<T> = core::result::Result<T, &'static str>;

pub(super) fn lire(s: &Session, token: Token) -> Verdict<f::TitreTardif> {
    let (titulaire, canal, noeud, endpoint) = s.constater().ok_or("Child ou SEND indisponible")?;
    Ok(f::TitreTardif {
        titulaire,
        incarnation: token.incarnation,
        canal,
        noeud,
        endpoint,
    })
}

pub(super) fn verifier<'a>(
    piece: &mut Option<f::Piece<'_>>,
    lier: impl FnOnce() -> Option<f::Liaison<'a>>,
    token: Token,
    did: u16,
    alx: bool,
    incident: Incident,
) -> Verdict<()> {
    use Incident::*;
    // La pièce quitte le guichet même si le titulaire est déjà perdu.
    let prise = f::prendre(piece)?;
    let mut session = Session::creer();
    match incident {
        SansSend => session.revoquer(),
        Sortie => session.sortir(),
        _ => (),
    }
    let titre = lire(&session, token)?;
    let lien = lier().ok_or("liaison tardive absente")?;
    let periode = lien.periode;
    let revoir = |s: &Session| {
        if lire(s, token)? != titre {
            return Err("SEND remplace");
        }
        if !periode.continuer() {
            return Err("continuite froide rompue");
        }
        Ok(())
    };
    revoir(&session)?;
    // Échantillon de la DRHD en RAM. Ne pas recopier le profil mémorisé
    // du registre qui sera interrogé plus tard pour la décision.
    let mut registres = {
        let slot = UNITES.lock();
        let mut unites = slot.iter().filter(|u| u.base == token.group.unit);
        let u = unites.next().ok_or("unite absente")?;
        if unites.next().is_some() || !u.disponible.get() || u.boot != token.demarrage {
            return Err("unite ambigue ou indisponible");
        }
        let r = u.registres;
        [0, 8, 16, 24, 32, 48, 0x90, 0xb8].map(|off| r.r64(off))
    };
    if incident == EtatUnite {
        registres[3] ^= 1u64 << 63;
    }
    let variante = match incident {
        Concurrent => Variante::Concurrent,
        SansGel => Variante::SansGel,
        SansProtection(i) => Variante::Manque(i),
        DernierePage => Variante::DernierePage,
        EpoqueRetour => Variante::EpoqueRetour,
        _ => Variante::Conforme,
    };
    remise_mac_tests::sans_acces(
        alx,
        registres,
        variante,
        |etat| {
            let suivi = prise
                .confronter(etat)?
                .rapprocher(Some(&lien), token, did, titre)?;
            Ok((suivi, lien))
        },
        |(suivi, lien), mac| {
            match incident {
                SortieAvantDecision => session.sortir(),
                RuptureDecision => periode.rompre(),
                _ => (),
            }
            revoir(&session)?;
            // La session reste locale et non partagée pendant UNITES.
            suivi.controler(mac, Some(lien), token, did, titre)?;
            match incident {
                RevocationRetour => session.revoquer(),
                NoeudRetour => session.remplacer(),
                RuptureRetour => periode.rompre(),
                _ => (),
            }
            revoir(&session)
        },
    )?;
    // Le gel a lui aussi été revérifié après le rappel. Aucun objet
    // utilisable par un cycle ultérieur ne sort de ce contrôle.
    revoir(&session)
}

#[test]
fn origine_sans_child_puis_decision_et_retour() {
    use Incident::*;
    for alx in [false, true] {
        for (incident, attendu) in [
            (Aucun, Ok(())),
            (SansSend, Err("Child ou SEND indisponible")),
            (Sortie, Err("Child ou SEND indisponible")),
            (SortieAvantDecision, Err("Child ou SEND indisponible")),
            (RevocationRetour, Err("Child ou SEND indisponible")),
            (NoeudRetour, Err("SEND remplace")),
            (Concurrent, Err("titre concurrent")),
            (DernierePage, Err("titre concurrent")),
            (SansGel, Err("absence de gel")),
            (EpoqueRetour, Err("delegation ou carte EFI changee")),
            (RuptureDecision, Err("continuite froide rompue")),
            (RuptureRetour, Err("continuite froide rompue")),
            (UniteEtrangere, Err("unite absente")),
            (EtatUnite, Err("etat DRHD discordant")),
        ]
        .into_iter()
        .chain((0..5).map(|i| (SansProtection(i), Err("protection absente"))))
        {
            let amont = [0u64, 0xfed90000, 0, 1, 0].map(u64::to_le_bytes).concat();
            let periode = f::Periode::laboratoire();
            let origine = prise_froide::origine(alx, &amont);
            let mut guichet = Some(periode.emettre(origine).unwrap());
            let mut token = fixture(alx);
            if incident == UniteEtrangere {
                token.group.unit += 4096;
            }
            let avant = bilan();
            let carte = amont.clone();
            let mut appele = false;
            let resultat = verifier(
                &mut guichet,
                || {
                    appele = true;
                    Some(prise_froide::liaison(alx, &carte, &periode, token))
                },
                token,
                1,
                alx,
                incident,
            );
            assert_eq!(resultat, attendu, "{incident:?} alx={alx}");
            assert_eq!(appele, !matches!(incident, SansSend | Sortie));
            assert!(guichet.is_none());
            assert!(periode.emettre(origine).is_err());
            assert_eq!(
                verifier(&mut guichet, || unreachable!(), token, 1, alx, Aucun),
                Err("origine froide absente ou consommee")
            );
            assert_eq!(avant, bilan());
            temoin();
            println!("FROID alx={alx} incident={incident:?} verdict={resultat:?}");
        }
    }
}
