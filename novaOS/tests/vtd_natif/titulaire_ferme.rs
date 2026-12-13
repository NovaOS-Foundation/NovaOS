// SPDX-License-Identifier: MIT
// Un seul BSP du banc privé. Les bornes d'injection ne sont atteintes
// qu'après libération de Core et UNITES. Aucune opération active sur ce lot.
use super::*;
#[cfg(not(feature = "ethernet-oem-froid-ram"))]
use crate::hardware::physical_dma::natif::invite::ferme as registre;
#[cfg(feature = "ethernet-oem-froid-ram")]
include!("titulaire_froid.rs");
use core::cell::Cell;

fn titulaire() -> (Child, u64) {
    let (enfant, cle) = {
        let _irq = Guard::new();
        let enfant = create_image(spawn::thread_witness(), &[], None, None).unwrap();
        let pid = enfant.0;
        let cle = with(|s| {
            let k = s.ipc.create(pid).unwrap();
            reduire(&mut s.ipc, pid, k, SEND);
            assert!(s.ipc.titre_prive(pid, k).is_some());
            k
        });
        (enfant, cle)
    };
    let pid = enfant.0;
    word(pid, 1, Some(cle));
    word(pid, 2, Some(pid.number));
    word(pid, 0, Some(1));
    until(|| word(pid, 3, None) == 3);
    assert!(with(|s| s.ipc.titre_prive(pid, cle).is_some()));
    hal::log(format_args!(
        "FERME acteur pid={} canal={cle} cpl=3 receive=refuse",
        pid.number
    ));
    (enfant, cle)
}

fn fermer(enfant: &Child, cle: u64, evenement: &str, borne: &str) {
    let pid = enfant.0;
    if evenement == "sortie" {
        word(pid, 4, Some(1));
        until(|| enfant.try_result() == Some(Outcome::Exit(0)));
    } else {
        assert_eq!(evenement, "retrait");
        with(|s| {
            // Le titre privé est la racine SEND elle-même. La seule
            // révocation des descendants laisserait cette racine en vie.
            let n = s.ipc.lookup(pid, cle, SEND).unwrap();
            assert!(s.ipc.titre_prive(pid, cle).is_some());
            s.ipc.close(n);
            s.flush_ipc();
        });
        assert!(enfant.try_result().is_none());
    }
    let titre = with(|s| s.ipc.titre_prive(pid, cle).is_some());
    assert!(!titre);
    hal::log(format_args!(
        "FERME fermeture phase={borne} motif={evenement} pid={} titre={titre}",
        pid.number
    ));
}

#[cfg(not(feature = "ethernet-oem-froid-ram"))]
fn refuse(enfant: &Child, cle: u64) -> bool {
    !controler_remise_oem(
        enfant,
        cle,
        |_| panic!("reprise d'un reçu terminal"),
        || panic!("double décision"),
    )
}

#[cfg(not(feature = "ethernet-oem-froid-ram"))]
pub(crate) fn executer(
    scenario: &[u8],
    #[cfg(feature = "ethernet-oem-amont-ram")]
    mut passage: crate::amont::Passage,
) {
    assert_eq!(crate::smp::count(), 1);
    let cas = core::str::from_utf8(scenario).expect("nom du profil");
    #[cfg(feature = "ethernet-oem-amont-ram")]
    let (prefixe, producteur) = ("amont-", "efi-labo");
    #[cfg(not(feature = "ethernet-oem-amont-ram"))]
    let (prefixe, producteur) = ("ferme-", "noyau-ram");
    let (mode, famille) = cas
        .strip_prefix(prefixe)
        .and_then(|s| s.rsplit_once('-'))
        .expect("profil fermé");
    let alx = match famille {
        "tgp" => false,
        "alx" => true,
        _ => panic!("famille inconnue"),
    };
    #[cfg(feature = "ethernet-oem-amont-ram")]
    let (source, evenement, phase) = match mode {
        "retrait-avant" => (0, "retrait", "avant"),
        "retrait-retour" => (0, "retrait", "retour"),
        // La sélection exacte et le défi ont été vérifiés avant le retrait de Limine.
        _ => (0, "", ""),
    };
    #[cfg(not(feature = "ethernet-oem-amont-ram"))]
    let (source, evenement, phase) = match mode {
        "ok" => (0, "", ""),
        "prefixe" => (1, "", ""),
        "sans" => (2, "", ""),
        "enfant" => (3, "", ""),
        "epoque" => (4, "", ""),
        "titre" => (5, "", ""),
        "garde" => (6, "", ""),
        "emission" => (7, "", ""),
        "incomplete" => (8, "", ""),
        "sortie-avant" => (0, "sortie", "avant"),
        "sortie-retour" => (0, "sortie", "retour"),
        "retrait-avant" => (0, "retrait", "avant"),
        "retrait-retour" => (0, "retrait", "retour"),
        _ => panic!("scénario de remise inconnu"),
    };
    hal::log(format_args!(
        "FERME debut cas={cas} famille={} origine={producteur}",
        if alx { "ALX" } else { "TGP" }
    ));
    let (enfant, canal) = titulaire();
    let p = enfant.0;
    let pid = p.number;
    let (recu, garde) = registre::preparer(pid, canal, alx).expect("réservation fermée");
    let n = recu.pages_du_lot();
    assert_eq!(n, 258 + usize::from(alx));
    assert!(confier_oem(&enfant, canal, recu).is_ok());
    hal::log(format_args!(
        "FERME depot pid={pid} canal={canal} titre=SEND incarnation=1 epoque=1"
    ));

    let decision = Cell::new(false);
    let paire = Cell::new(false);
    let constater = |accord: bool| {
        let [efi, reprise, bornes] = garde.mesures();
        hal::log(format_args!(
            "FERME controle pid={pid} canal={canal} paire={} piece={} efi={efi} reprise={reprise} bornes={bornes} decision={accord}",
            paire.get(),
            garde.piece_emise()
        ));
    };
    let retour = controler_remise_oem(
        &enfant,
        canal,
        |recu| {
            // La prise exclusive au dépôt empêche toute seconde sortie du reçu.
            assert!(refuse(&enfant, canal));
            #[cfg(not(feature = "ethernet-oem-amont-ram"))]
            let issue = {
                let origine = crate::boot_id::retirer_origine_ram();
                paire.set(origine.is_ok());
                origine.and_then(|longue| garde.verifier(recu, source, longue))
            };
            #[cfg(feature = "ethernet-oem-amont-ram")]
            let issue = {
                paire.set(passage.paire());
                let lien = garde.rattacher(recu, &mut passage, pid, canal);
                let motif = lien.as_ref().err().copied().unwrap_or("ok");
                let accord = if lien.is_ok() { "oui" } else { "non" };
                hal::log(format_args!(
                    "AMONT attache pid={pid} canal={canal} incarnation=1 epoque=1 decision={accord} motif={motif}"
                ));
                let rejete = garde.rattacher(recu, &mut passage, pid, canal).is_err();
                assert!(rejete);
                hal::log(format_args!("AMONT reprise pid={pid} refuse={rejete}"));
                match lien {
                    Ok(lien) => garde.verifier(recu, source, lien.longue(), &lien)
                        .and_then(|_| lien.consomme().then_some(()).ok_or("amont non consomme")),
                    Err("amont") => Err("amont indisponible"),
                    Err(_) => Err("rattachement discordant"),
                }
            };
            if phase == "avant" {
                fermer(&enfant, canal, evenement, phase);
            }
            #[cfg(feature = "ethernet-oem-amont-ram")]
            {
                let (poses, mots) = crate::projection_fermee::acces();
                hal::log(format_args!("ENFANT avant poses={poses} mots={mots}"));
            }
            hal::log(format_args!(
                "FERME preuve pid={pid} source={source} issue={issue:?}"
            ));
            let reprise = crate::boot_id::retirer_origine_ram().is_ok();
            assert!(!reprise);
            hal::log(format_args!("FERME genese pid={pid} reprise={reprise}"));
            issue.is_ok() && garde.continue_jusque_ici()
        },
        || {
            assert!(!decision.replace(true));
            constater(true);
            if phase == "retour" {
                fermer(&enfant, canal, evenement, phase);
            }
        },
    );
    if !decision.get() {
        constater(false);
    }
    let titre = with(|s| s.ipc.titre_prive(p, canal).is_some());
    let conserve = retenu_oem() == Some((p, n));
    let eligible = retour && garde.continue_jusque_ici();
    #[cfg(feature = "ethernet-oem-amont-ram")]
    {
        let (poses, mots) = crate::projection_fermee::acces();
        hal::log(format_args!("ENFANT fin poses={poses} mots={mots}"));
    }
    hal::log(format_args!(
        "FERME retour pid={pid} titre={titre} eligible={eligible} conserve={conserve}"
    ));
    assert!(conserve && (!retour || eligible));
    assert!(solder_oem(&enfant).is_none());
    let rejete = refuse(&enfant, canal);
    assert!(rejete);
    hal::log(format_args!("FERME rejeu pid={pid} refuse={rejete}"));
    if enfant.try_result().is_none() {
        word(p, 4, Some(1));
    }
    assert_eq!(enfant.join(), Outcome::Exit(0));
    assert!(retenu_oem() == Some((p, n)));

    let (autre, k) = titulaire();
    let autre_pid = autre.0;
    assert!(autre_pid != p && k != canal);
    let ancien = with(|s| s.ipc.titre_prive(autre_pid, canal).is_some());
    let reprise = !refuse(&autre, canal) || !refuse(&autre, k);
    assert!(!ancien && !reprise && solder_oem(&autre).is_none());
    hal::log(format_args!(
        "FERME tiers pid={} canal={k} ancien={pid} ancien_titre={ancien} reprise={reprise}",
        autre_pid.number
    ));
    word(autre_pid, 4, Some(1));
    assert_eq!(autre.join(), Outcome::Exit(0));
    assert!(retenu_oem() == Some((p, n)));
    garde.bilan();
    hal::log(format_args!("FERME fin cas={cas}"));
}
