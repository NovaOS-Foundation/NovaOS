// SPDX-License-Identifier: MIT
//! Projection photographique Dynabook. Aucun résultat n'autorise une déconnexion.
use super::*;
pub const HAUTEUR: usize = 19;
pub const PAGES: usize = 11;
pub fn cibler(rid: u16) -> R<()> {
    check(rid == 0xfe, "HORS CIBLE DYNABOOK")
}

// Un ancêtre du stockage est pertinent, ses autres enfants ne le sont pas
// automatiquement. Ne pas redescendre depuis les ancêtres ajoutés.
fn voisins(b: &Base, graines: &Set<H>) -> Set<H> {
    let mut tous = descendants(b, graines);
    let mut parents: Map<H, Vec<H>> = Map::new();
    for l in &b.lignes {
        if l.attr == 8 {
            parents.entry(l.ctrl).or_default().push(l.h)
        }
    }
    let mut file: Vec<_> = graines.iter().copied().collect();
    let mut vus = graines.clone();
    while let Some(h) = file.pop() {
        if let Some(ps) = parents.get(&h) {
            for &p in ps {
                if vus.insert(p) {
                    file.push(p);
                }
            }
        }
    }
    tous.extend(vus);
    tous.remove(&0);
    tous
}

fn ajouter(out: &mut Vec<String>, mot: String) -> R<()> {
    check(mot.is_ascii() && mot.len() <= 76, "JETON LONG")?;
    if let Some(s) = out.last_mut() {
        if !s.is_empty() && s.len() + 1 + mot.len() <= 76 {
            s.push(' ');
            s.push_str(&mot);
            return Ok(());
        }
    }
    out.push(mot);
    Ok(())
}

pub fn rapport(b: &Base, c: H, v: &Vue, pc: &str, carte: &str) -> R<Vec<String>> {
    check(b.proto.contains(&(c, PCI)), "NIC ABSENTE")?;
    let ids: Map<_, _> = b
        .handles
        .iter()
        .enumerate()
        .map(|(i, &h)| (h, i + 1))
        .collect();
    let id = |h| {
        if h == 0 {
            "-".into()
        } else {
            ids.get(&h).map_or_else(|| "?".into(), |x| format!("{x}"))
        }
    };
    let z = descendants(b, &Set::from([c]));
    let rac = racines(b, c);
    let bus = gestion_bus(b, &rac);
    let ges = gestion(b, c);
    let stockage: Set<_> = b
        .proto
        .iter()
        .filter_map(|&(h, g)| matches!(g, BLOCK | DISK | FS).then_some(h))
        .collect();
    let disque = voisins(b, &stockage);
    let boot = voisins(b, &Set::from([v.boot]));
    let marque = |h| match (disque.contains(&h), boot.contains(&h)) {
        (true, true) => "SB",
        (true, false) => "S",
        (false, true) => "B",
        _ => "",
    };
    let agents = impliques(b, c, &v.bindings);
    let mut out = vec![
        format!("PROFIL PCI {pc} SS {carte}"),
        format!(
            "NIC {} BOOT {} HANDLES {} LIGNES {} ZONE {}",
            id(c),
            id(v.boot),
            ids.len(),
            b.lignes.len(),
            z.len()
        ),
        format!(
            "RACINES {} GESTIONS {} STOCKAGE {} AGENTS {}",
            rac.len(),
            ges.len(),
            stockage.len(),
            agents.len()
        ),
        "S=VOISIN STOCKAGE B=VOISIN BOOT ?=INCONNU -=NUL".into(),
    ];
    let mut directs = vec![];
    let mut forts = vec![];
    let mut communs = vec![];
    // Suivre également les autres bindings de la même image de gestion.
    let mut pilotes: Set<_> = b
        .lignes
        .iter()
        .filter(|l| z.contains(&l.h) && l.attr >= 8)
        .map(|l| l.agent)
        .collect();
    let images: Set<_> = pilotes
        .iter()
        .filter_map(|h| v.bindings.get(h).map(|d| d.image))
        .collect();
    pilotes.extend(&images);
    pilotes.extend(
        v.bindings
            .iter()
            .filter_map(|(&h, d)| images.contains(&d.image).then_some(h)),
    );
    let mut stats = Map::<(H, bool, u32), (usize, u64, usize, usize)>::new();
    let mut inconnus = 0;
    let mut total = 0;
    let mut clefs = Set::new();
    for l in &b.lignes {
        let local = z.contains(&l.h) || z.contains(&l.ctrl);
        if !local && !agents.contains(&l.agent) {
            continue;
        }
        check(
            b.proto.contains(&(l.h, l.g))
                && ids.contains_key(&l.h)
                && l.n > 0
                && matches!(l.attr, 1 | 2 | 4 | 8 | 16 | 32 | 48)
                && clefs.insert((l.h, l.g, l.agent, l.ctrl, l.attr)),
            "OUVERTURE AMBIGUE",
        )?;
        if !ids.contains_key(&l.agent)
            || l.ctrl != 0 && !ids.contains_key(&l.ctrl)
            || l.attr == 8 && l.ctrl == 0
        {
            inconnus += 1;
        }
        total += 1;
        let t = stats.entry((l.agent, local, l.attr)).or_default();
        t.0 += 1;
        t.1 += u64::from(l.n);
        t.2 += usize::from(disque.contains(&l.h) || disque.contains(&l.ctrl));
        t.3 += usize::from(boot.contains(&l.h) || boot.contains(&l.ctrl));
        if l.h == c || l.ctrl == c || bus.contains(l) {
            directs.push(l)
        } else if local && l.attr != 4 {
            forts.push(l)
        } else if !local
            && pilotes.contains(&l.agent)
            && (!marque(l.h).is_empty() || !marque(l.ctrl).is_empty())
        {
            communs.push(l)
        }
    }
    let mut dict = Map::<G, usize>::new();
    for (titre, liens) in [
        ("NIC ET BUS", directs),
        ("ZONE HORS TEST RESTANT", forts),
        ("EXTERIEUR PILOTES S OU B", communs),
    ] {
        out.push(format!("{titre} {} H>A>C/ATTR/N/PROTO", liens.len()));
        for l in liens {
            let g = if matches!(l.g, DP | PCI | ROOT | BLOCK | DISK | FS | DB | LI) {
                nom(l.g)
            } else {
                let i = dict.len() + 1;
                format!("G{}", dict.entry(l.g).or_insert(i))
            };
            ajouter(
                &mut out,
                format!(
                    "{}{}>A{}>{}{}/{:02X}/{}/{}",
                    id(l.h),
                    marque(l.h),
                    id(l.agent),
                    id(l.ctrl),
                    marque(l.ctrl),
                    l.attr,
                    l.n,
                    g
                ),
            )?;
        }
    }
    for (g, i) in dict {
        ajouter(&mut out, format!("G{i}={}", uuid(g)))?;
    }
    out.push(format!(
        "COMPTES {total} INCONNUS {inconnus} Z=ZONE X=EXTERIEUR"
    ));
    out.push("AGENT/Z OU X ET ATTR/LIGNES/OUVERTURES/LIGNES S/LIGNES B".into());
    for ((h, local, attr), (n, s, d, t)) in stats {
        ajouter(
            &mut out,
            format!(
                "A{}/{}{:02X}/{n}/{s}/{d}/{t}",
                id(h),
                if local { "Z" } else { "X" },
                attr
            ),
        )?;
    }
    out.push("AGENTS B=D=I VERSION R=RAPPELS DANS IMAGE 1/0 OU ?".into());
    let mut images = Set::new();
    for h in agents {
        if let Some(d) = v.bindings.get(&h) {
            let r = v.images.get(&d.image).map_or("?", |i| {
                if i.base != 0
                    && i.base
                        .checked_add(i.taille)
                        .is_some_and(|end| d.appels.iter().all(|x| (i.base..end).contains(x)))
                {
                    "1"
                } else {
                    "0"
                }
            });
            ajouter(
                &mut out,
                format!(
                    "B{}=D{}=I{}.{:08X}.R{r}",
                    id(h),
                    id(d.declare),
                    id(d.image),
                    d.version
                ),
            )?;
            images.insert(d.image);
        } else if !v.images.contains_key(&h) {
            ajouter(&mut out, format!("A{}=?", id(h)))?;
        }
        if v.images.contains_key(&h) {
            images.insert(h);
        }
    }
    out.push("I/PARENT/DEVICE/OCTETS/FICHIER FV DECLARE (CHEMIN RELATIF)".into());
    for h in images {
        let Some(i) = v.images.get(&h) else {
            ajouter(&mut out, format!("I{}=?", id(h)))?;
            continue;
        };
        let chemin = chemin(&i.chemin)?;
        let fichiers: Vec<_> = chemin
            .iter()
            .filter_map(|s| s.strip_prefix("FICHIER FV "))
            .collect();
        let fichier = match fichiers.as_slice() {
            [f] => *f,
            _ => "?",
        };
        ajouter(
            &mut out,
            format!(
                "I{}/{}/{}{}/{}/{fichier}",
                id(h),
                id(i.parent),
                id(i.device),
                marque(i.device),
                i.taille
            ),
        )?;
    }
    out.push("FIN EXTRAIT CIBLE / ORIGINE NON AUTHENTIFIEE / AUCUN DROIT".into());
    check(out.iter().all(|s| s.len() <= 78), "LIGNE LONGUE")?;
    Ok(out)
}

// Après ajout de l'identité et du résultat des relectures. Aucun préfixe
// d'un extrait trop long ne peut être pris pour un résultat exploitable.
pub fn cadrer(xs: &mut Vec<String>) {
    if xs.len() > PAGES * HAUTEUR {
        *xs = vec![format!(
            "STOP EXTRAIT {} LIGNES LIMITE {}",
            xs.len(),
            PAGES * HAUTEUR
        )];
    }
}
