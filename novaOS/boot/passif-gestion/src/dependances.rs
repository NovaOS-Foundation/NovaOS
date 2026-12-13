// SPDX-License-Identifier: MIT
//! Interpréter le relevé stable avant la réduction photographique. Tout
//! identifiant reste local à la consultation. Aucune des relectures de la
//! même source ne constitue une référence de couverture indépendante.
use super::{Base, Vue, BLOCK, DB, DISK, FS, H, LI, PCI, ROOT};
use alloc::vec::Vec;
use novaos_vtd_multi::remise_plateforme::partage::cooperation::{
    analyser_usages, AnalyseUsages, InventaireUsages, OrigineUsages, Protocole, Usage,
};

/// Sortie interne sans pointeur, tableau, identifiant ni décision d'admission.
/// Les compteurs de lignes sont distincts du nombre d'ouvertures (total).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Diagnostic {
    pub analyse: Option<AnalyseUsages>,
    pub lignes: usize,
    pub total: u64,
    pub controles_nuls: usize,
    pub agents_nuls: usize,
    pub collecteur: usize,
    pub liaisons: usize,
    pub images: usize,
    pub stockage: usize,
    pub racines: usize,
    pub gestions: usize,
    pub enfants: usize,
    pub cible_inconnue: bool,
    pub liaison_inconnue: bool,
    pub liaison_discordante: bool,
    pub image_inconnue: bool,
    pub rappels_inconnus: bool,
    pub boot_inconnu: bool,
    pub stockage_inconnu: bool,
    pub handle_inconnu: bool,
    pub protocole_inconnu: bool,
    pub reference_absente: bool,
    pub limite: bool,
}

impl Diagnostic {
    pub fn indisponible() -> Self {
        Self {
            analyse: None,
            lignes: 0,
            total: 0,
            controles_nuls: 0,
            agents_nuls: 0,
            collecteur: 0,
            liaisons: 0,
            images: 0,
            stockage: 0,
            racines: 0,
            gestions: 0,
            enfants: 0,
            cible_inconnue: true,
            liaison_inconnue: true,
            liaison_discordante: false,
            image_inconnue: true,
            rappels_inconnus: true,
            boot_inconnu: true,
            stockage_inconnu: true,
            handle_inconnu: true,
            protocole_inconnu: true,
            reference_absente: true,
            limite: true,
        }
    }
}

fn reserver<T>(n: usize) -> Option<Vec<T>> {
    n.checked_mul(core::mem::size_of::<T>())?;
    let mut v = Vec::new();
    v.try_reserve_exact(n).ok()?;
    Some(v)
}

fn numero<T: Ord>(table: &[T], cle: T) -> Option<u64> {
    u64::try_from(table.binary_search(&cle).ok()?)
        .ok()?
        .checked_add(1)
}

/// La collecte a refusé les entrées strictement identiques dès la formation
/// de Base. Ne pas fusionner deux comptes distincts ni développer un N.
pub fn observer(b: &Base, nic: H, v: &Vue, collecteur: H) -> Diagnostic {
    let connu = |h| h != 0 && b.handles.contains(&h);
    let mut d = Diagnostic {
        lignes: b.lignes.len(),
        liaisons: v.bindings.len(),
        images: v.images.len(),
        cible_inconnue: !connu(nic) || !b.proto.contains(&(nic, PCI)),
        boot_inconnu: !connu(v.boot),
        liaison_inconnue: false,
        image_inconnue: false,
        rappels_inconnus: false,
        handle_inconnu: b.handles.contains(&0),
        protocole_inconnu: false,
        stockage_inconnu: false,
        ..Diagnostic::indisponible()
    };

    let (mut racine, mut pilote, mut enfant) = (None, None, None);
    for l in &b.lignes {
        let Some(n) = d.total.checked_add(u64::from(l.n)) else {
            return d;
        };
        d.total = n;
        d.controles_nuls += usize::from(l.ctrl == 0);
        d.agents_nuls += usize::from(l.agent == 0);
        d.collecteur += usize::from(collecteur != 0 && l.agent == collecteur);
        d.handle_inconnu |= !connu(l.h) || !connu(l.agent) || l.ctrl != 0 && !connu(l.ctrl);
        d.protocole_inconnu |= !b.proto.contains(&(l.h, l.g));
        if !v.bindings.contains_key(&l.agent) {
            // Une image directe peut être visible sans Driver Binding.
            // Ne tirer aucun couple de leur simple égalité de numéro.
            d.liaison_inconnue = true;
            d.image_inconnue |= !connu(l.agent) || !v.images.contains_key(&l.agent);
        }
        if l.g == ROOT && l.attr == 8 && l.ctrl == nic {
            d.racines += 1;
            racine = Some(l);
        }
        if l.g == PCI && l.h == nic {
            if l.attr & 16 != 0 {
                d.gestions += 1;
                pilote = Some(l);
            }
            if l.attr == 8 {
                d.enfants += 1;
                enfant = Some(l);
            }
        }
    }
    // Base.proto est ordonné par handle puis GUID. Compter une fois un
    // périphérique proposant plusieurs services de stockage.
    let mut dernier = None;
    for &(h, g) in &b.proto {
        d.handle_inconnu |= !connu(h);
        d.liaison_inconnue |= g == DB && !v.bindings.contains_key(&h);
        if matches!(g, BLOCK | DISK | FS) && dernier != Some(h) {
            dernier = Some(h);
            d.stockage += 1;
            d.stockage_inconnu |= !connu(h);
        }
    }
    d.stockage_inconnu |= d.stockage == 0;
    for (&h, lien) in &v.bindings {
        d.handle_inconnu |= !connu(h) || !connu(lien.declare) || !connu(lien.image);
        d.protocole_inconnu |= !b.proto.contains(&(h, DB)) || !b.proto.contains(&(lien.image, LI));
        d.liaison_discordante |= lien.declare != h;
        // La Vue ne consulte Loaded Image que dans le périmètre impliqué.
        // Une image hors périmètre non consultée reste inconnue.
        d.image_inconnue |= !connu(lien.image) || !v.images.contains_key(&lien.image);
        d.rappels_inconnus |= !v.images.get(&lien.image).is_some_and(|im| {
            im.base != 0
                && im
                    .base
                    .checked_add(im.taille)
                    .is_some_and(|fin| lien.appels.iter().all(|x| (im.base..fin).contains(x)))
        });
    }

    d.limite = false;
    // Le contrôleur commun attend un seul triplet de rôles. Ne pas choisir
    // arbitrairement une ligne ou fabriquer une identité si elles manquent.
    if (d.racines, d.gestions, d.enfants) != (1, 1, 1) {
        d.cible_inconnue = true;
        return d;
    }
    let (Some(r), Some(p), Some(e)) = (racine, pilote, enfant) else {
        return d;
    };
    let (Some(bus), Some(g)) = (v.bindings.get(&r.agent), v.bindings.get(&p.agent)) else {
        d.liaison_inconnue = true;
        return d;
    };
    if [r.h, nic, e.ctrl, r.agent, bus.image, p.agent, g.image].contains(&0) {
        d.cible_inconnue = true;
        return d;
    }
    d.analyse = analyser(
        b,
        v,
        [r.h, nic, e.ctrl, r.agent, bus.image, p.agent, g.image],
        d.stockage,
    );
    d.limite = d.analyse.is_none_or(|a| a.limite);
    d
}

fn analyser(b: &Base, v: &Vue, roles: [H; 7], disques: usize) -> Option<AnalyseUsages> {
    // Recenser aussi les handles hors annuaire pour préserver leurs égalités
    // et différences sans les traiter comme des handles reconnus.
    let n = b
        .lignes
        .len()
        .checked_mul(3)?
        .checked_add(v.bindings.len().checked_mul(2)?)?
        .checked_add(disques)?
        .checked_add(1)?;
    let mut ids = reserver(n)?;
    let mut protocoles = reserver(b.lignes.len())?;
    let mut stockage = reserver(disques)?;
    for l in &b.lignes {
        ids.extend_from_slice(&[l.h, l.agent, l.ctrl]);
        protocoles.push(l.g);
    }
    for (&h, lien) in &v.bindings {
        ids.extend_from_slice(&[h, lien.image]);
    }
    for &(h, g) in &b.proto {
        if matches!(g, BLOCK | DISK | FS) && stockage.last() != Some(&h) {
            stockage.push(h);
            ids.push(h);
        }
    }
    ids.push(v.boot);
    ids.sort_unstable();
    ids.dedup();
    protocoles.sort_unstable();
    protocoles.dedup();
    let id = |h| if h == 0 { Some(0) } else { numero(&ids, h) };
    let mut usages = reserver(b.lignes.len())?;
    for l in &b.lignes {
        usages.push(Usage {
            hote: id(l.h)?,
            agent: id(l.agent)?,
            controleur: if l.ctrl == 0 { None } else { Some(id(l.ctrl)?) },
            protocole: match l.g {
                ROOT => Protocole::Racine,
                PCI => Protocole::Pci,
                g => Protocole::Autre(numero(&protocoles, g)?),
            },
            attribut: l.attr,
            compte: l.n,
        });
    }
    let mut liaisons = reserver(v.bindings.len())?;
    for (&h, lien) in &v.bindings {
        // Relation effectivement lue sur h. Ne pas remplacer h par declare.
        liaisons.push((id(h)?, id(lien.image)?));
    }
    let mut voisins = reserver(disques)?;
    for h in stockage {
        voisins.push(id(h)?);
    }
    let boot = [id(v.boot)?];
    let [r, n, e, bus, ib, p, ip] = roles;
    Some(analyser_usages(
        id(r)?,
        id(n)?,
        id(e)?,
        (id(bus)?, id(ib)?),
        (id(p)?, id(ip)?),
        InventaireUsages {
            origine: OrigineUsages::default(),
            complet: false,
            usages: &usages,
            liaisons: &liaisons,
            stockage: &voisins,
            demarrage: if v.boot == 0 { &[] } else { &boot },
            sans_cible: false,
        },
        true,
        None,
    ))
}
