// SPDX-License-Identifier: MIT
//! Raccord d'étude Darwin, sous-module de mmio_passif uniquement dans
//! l'exécutable d'essai. Aucune valeur de sortie n'est un titre.
use super::*;
type Avis = Result<(), &'static str>;

#[derive(Debug, PartialEq, Eq)]
pub(super) struct Ligne {
    pub boot: Avis,
    pub ordinaire: Avis,
    pub ouverture: Avis,
    pub exclusion: Avis,
    pub decodeur: Avis,
    pub chipset: Avis,
    pub producteur: Avis,
    pub enveloppe: Avis,
    pub natif: Avis,
    pub reservation: Avis,
    /// La concordance ne fournit ni méthode ni garde.
    pub concordance: Avis,
}

fn presente(r: Releve<Option<(u64, u64, u64)>>) -> Avis {
    r?.map(|_| ()).ok_or("carte muette")
}

/// Conserver la distinction entre la carte, le contrôle d'une exclusion,
/// et le rapprochement avec un producteur PI. Le premier refus est celui
/// de cette étude sans effet, pas un nouvel ordre imposé au noyau.
pub(super) fn confronter(
    o: &Observation<'_>,
    point: [u64; 3],
    d: Option<Decodeurs>,
    role: &impl Fn(u64) -> Releve<Portee>,
) -> Ligne {
    let [p, raison, _] = point;
    let boot = match raison {
        0 => Ok(()),
        1 => Err("page absente"),
        2 => Err("type hors MMIO"),
        3 => Err("UC absente ou RP"),
        4 => Err("collision Boot"),
        _ => Err("état inconnu"),
    };
    let ordinaire = presente(lecture::description_efi(o.carte, o.pas, p));
    // Ce prédicat plus étroit est un témoin historique. Il ne remplace
    // pas enveloppe_drhd et n'est pas exigé par tous les appelants.
    let ouverture = lecture::aperture_efi(o.carte, o.pas, p, &o.unites.unites)
        .and_then(|v| v.then_some(()).ok_or("carte muette"));
    let exclusion = natives::Attribution::page(p, natives::Nature::Vtd)
        .and_then(|v| v.carte_efi(o.carte, o.pas));
    let source = d.ok_or("décodeur non fourni").and_then(|d| {
        d.source(p, role(p)?)?;
        Ok(d)
    });
    let decodeur = source.map(|_| ());
    // Jamais d'exception chipset sur la seule adresse DMAR. Ce résultat
    // conditionnel n'est pas réinjecté si la voie titrée échoue.
    let branche = source.and_then(|d| {
        o.natif.ok_or("registre absent")?;
        let f = o
            .fonctions
            .iter()
            .find(|f| (f.segment, f.bus, f.devfn) == (0, 0, 0))
            .ok_or("pont hôte absent")?;
        match decodeurs::famille(f.ident, f.classe)? {
            Famille::Skylake | Famille::TigerLake => Ok(d),
            Famille::Q35 => Err("hors périmètre"),
        }
    });
    let chipset = branche
        .and(exclusion)
        .and_then(|()| presente(lecture::description_chipset(o.carte, o.pas, p)));
    let producteur = (|| {
        let r = o.ressources.ok_or("inventaire PI absent")?;
        r.verifier_faits()?;
        if !r.pi_complet {
            return Err("inventaire PI incomplet");
        }
        let i = apertures::plages(r.interdits)
            .position(|(a, n)| p >= a && p - a < n)
            .ok_or("titre PI individuel absent")?;
        r.fait(i)
            .ok_or("origine PI absente")?
            .producteur_chipset((p, PAGE))
    })();
    let zone = branche.and_then(|d| o.enveloppe_drhd(p, d, role));
    let enveloppe = zone.map(|_| ());
    let natif = zone.and_then(|z| {
        // Contrôles de la branche titrée d'encadree. Aucune lecture des
        // décodeurs, ni de la page. Pas de repli sur la branche chipset.
        o.verifier_page(p, false, None, None, Some(z))?;
        let (nom, _) = o.titre(p, false, true).ok_or("contexte natif absent")?;
        presente(o.efi_native(p, nom, z, natives::Nature::Vtd))
    });
    let reservation = natif.and_then(|()| {
        o.natif.ok_or("registre absent")?.exclure(p, PAGE)?;
        o.exclure_rcrb((p, PAGE))?;
        // Même si le noyau n'a pas rencontré d'allocation PI concurrente,
        // le rapprochement ne peut inventer notre justificatif manquant.
        producteur
    });
    let concordance = boot
        .and(exclusion)
        .and(if d.is_none() { ordinaire } else { reservation })
        .and(decodeur)
        .and(producteur);
    Ligne {
        boot,
        ordinaire,
        ouverture,
        exclusion,
        decodeur,
        chipset,
        producteur,
        enveloppe,
        natif,
        reservation,
        concordance,
    }
}
