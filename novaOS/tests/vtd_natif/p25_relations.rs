// SPDX-License-Identifier: MIT
//! Sonde hôte de la forme à enfant unique. Une pièce par processus.
//! La source vérifiée par le lecteur sert uniquement d'espace de noms.
//! Ni l'intégrité de la pièce ni un résultat vrai ne donnent un droit.
#![forbid(unsafe_code)]
use novaos_vtd_multi::remise_plateforme::partage::cooperation::{
    Ouverture::{Enfant, Gestion},
    verifier_relations,
};
use std::io::{self, Read};

type Resultat<T> = Result<T, &'static str>;

// Un en-tête, trois ouvertures et deux déclarations du contrat commun.
// Au plus neuf u64 décimaux et une étiquette SHA-256 par ligne. Le reste
// de l'inventaire est conservé sans réduction dans le lecteur hôte.
const MAX: usize = 6 * (64 + 9 * 21 + 1);

fn champs<const N: usize>(ligne: Option<&str>, source: &str) -> Resultat<[u64; N]> {
    let mut mots = ligne.ok_or("incomplet")?.split(' ');
    if mots.next() != Some(source) {
        return Err("melange de releves");
    }
    let mut valeurs = [0; N];
    for valeur in &mut valeurs {
        *valeur = mots.next().and_then(|s| s.parse().ok()).ok_or("champ")?;
    }
    if mots.next().is_some() {
        return Err("suffixe");
    }
    Ok(valeurs)
}

fn examiner(rapport: &str) -> Resultat<bool> {
    let mut lignes = rapport.strip_suffix('\n').ok_or("fin")?.split('\n');
    let debut = lignes.next().ok_or("entete")?;
    let (source, _) = debut.split_once(' ').ok_or("source")?;
    if source.len() != 64 || !source.bytes().all(|c| c.is_ascii_hexdigit()) {
        return Err("empreinte");
    }
    let [racine, nic, enfant, bus, ib, pilote, ip, n, k] = champs(Some(debut), source)?;
    if n > 3 || k > 2 {
        return Err("projection non representable");
    }
    let mut ouverts = Vec::new();
    let mut liaisons = Vec::new();
    ouverts.try_reserve_exact(3).map_err(|_| "memoire")?;
    liaisons.try_reserve_exact(2).map_err(|_| "memoire")?;
    for _ in 0..n {
        let [hote, agent, cible, attribut, nombre] = champs(lignes.next(), source)?;
        let compte = u32::try_from(nombre).map_err(|_| "compte")?;
        let lien = match attribut {
            8 => Enfant {
                controleur: hote,
                agent,
                enfant: cible,
            },
            16 if cible == hote => Gestion {
                controleur: hote,
                agent,
            },
            _ => return Err("ouverture non projetable"),
        };
        ouverts.push((lien, compte));
    }
    for _ in 0..k {
        let [binding, declare, image, rappels] = champs(lignes.next(), source)?;
        if binding != declare || rappels != 1 {
            return Err("declaration");
        }
        liaisons.push((binding, image));
    }
    if lignes.next().is_some() {
        return Err("ligne excedentaire");
    }
    Ok(verifier_relations(
        racine,
        nic,
        enfant,
        (bus, ib),
        (pilote, ip),
        &ouverts,
        &liaisons,
    ))
}

fn main() -> Resultat<()> {
    let mut texte = String::new();
    texte.try_reserve_exact(MAX + 1).map_err(|_| "memoire")?;
    let n = io::stdin()
        .lock()
        .take((MAX + 1) as u64)
        .read_to_string(&mut texte)
        .map_err(|_| "lecture")?;
    if n > MAX {
        return Err("taille");
    }
    println!("{}", examiner(&texte)?);
    Ok(())
}
