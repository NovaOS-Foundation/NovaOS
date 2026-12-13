// SPDX-License-Identifier: MIT
//! Relecture sur hôte de listes synthétiques ou transcrites. Aucun service EFI.
#![cfg(not(target_os = "uefi"))]
#[path = "../../boot/passif-cible/roles_dependances.rs"]
mod roles_dependances;
#[allow(dead_code)]
#[path = "../../boot/passif-cible/transport.rs"]
mod transport;

use novapassif::Ouverts;
use roles_dependances::{Suivi, Veto};
use std::io::{self, BufRead, Read, Write};
use transport::{Liste, Observateur, Protocole, Releve};
type R<T> = Result<T, &'static str>;

// Un SHA-256 en hexadécimal, six entiers au plus sur 64 bits, séparateurs et LF.
const TAILLE: u64 = 64 + 6 * (1 + 20) + 1;
fn ligne(entree: &mut impl BufRead, texte: &mut String) -> R<bool> {
    texte.clear();
    let n = entree
        .take(TAILLE)
        .read_line(texte)
        .map_err(|_| "lecture")?;
    if n == 0 {
        return Ok(false);
    }
    if texte.pop() != Some('\n') {
        return Err("ligne incomplète ou longue");
    }
    Ok(true)
}

fn entier<T: std::str::FromStr>(champ: Option<&str>) -> R<T> {
    let v = champ.ok_or("champ absent")?;
    if v.is_empty() || (v.len() > 1 && v.starts_with('0')) || !v.bytes().all(|b| b.is_ascii_digit())
    {
        return Err("entier non canonique");
    }
    v.parse().map_err(|_| "entier hors format")
}

#[derive(Clone, Copy)]
struct Cas {
    hote: usize,
    agent: usize,
    controleur: usize,
    protocole: u8,
    attribut: u32,
    compte: u32,
}

struct Temoin<'a, 'r> {
    releve: Releve<'r>,
    suivi: Suivi<'r>,
    cible: usize,
    attendus: &'a [Cas],
    observations: usize,
    concorde: bool,
}

impl<'r> Observateur<'r> for Temoin<'_, 'r> {
    fn lire(&mut self, liste: Liste<'_, 'r>) {
        // Vérifier par égalité sous emprunt. Aucun accès à la représentation
        // interne de l’identité. Seuls les labels d'entrée seront imprimés.
        let id = |n| self.releve.id_fictif(n);
        self.concorde &= liste.disponible
            && liste.collecteur.is_none()
            && liste.cible == id(self.cible)
            && liste.lignes().len() == self.attendus.len()
            && liste.lignes().zip(self.attendus).all(|(l, u)| {
                liste.hote == id(u.hote)
                    && liste.protocole
                        == if u.protocole == 1 {
                            Protocole::Racine
                        } else {
                            Protocole::Pci
                        }
                    && l.agent == id(u.agent)
                    && l.controleur == id(u.controleur)
                    && l.attribut == u.attribut
                    && l.compte == u.compte
            });
        self.observations += 1;
        self.suivi.lire(liste);
    }
}

fn projeter(releve: Releve<'_>, s: &str, nic: usize, tronque: bool, usages: &[Cas]) -> R<()> {
    let mut temoin = Temoin {
        releve,
        suivi: Suivi::neuf(),
        cible: nic,
        attendus: &[],
        observations: 0,
        concorde: true,
    };
    temoin.suivi.commencer(releve.id_fictif(nic));
    let mut cumul = Ouverts::default();
    let mut liberations = 0usize;
    let mut listes = 0usize;
    for groupe in usages.chunk_by(|x, y| x.protocole == y.protocole && x.hote == y.hote) {
        let premier = groupe[0];
        let mut v = Vec::new();
        v.try_reserve_exact(groupe.len())
            .map_err(|_| "mémoire liste")?;
        for l in groupe {
            v.push(transport::entree_fictive(
                l.agent,
                l.controleur,
                l.attribut,
                l.compte,
            ));
        }
        let proto = if premier.protocole == 1 {
            Protocole::Racine
        } else {
            Protocole::Pci
        };
        temoin.attendus = groupe;
        listes += 1;
        let r = releve.projeter(
            &mut temoin,
            proto,
            premier.hote,
            nic,
            0,
            Some(&v),
            &mut cumul,
            || {
                liberations += 1;
                Ok(())
            },
        );
        if liberations != listes || temoin.observations != listes || !temoin.concorde {
            return Err("rôles ou restitution");
        }
        r.map_err(|e| e.0)?;
    }

    let (f, diagnostic, motif) = temoin.suivi.terminer();
    let d = diagnostic.ok_or("cible")?;
    if f.epuise
        || f.listes != listes as u64
        || f.hors_cible != 0
        || d.lignes_racine.checked_add(d.lignes_pci) != Some(usages.len() as u64)
    {
        return Err("comptabilité");
    }
    let commun = match d.agent_commun {
        None => "null",
        Some(false) => "false",
        Some(true) => "true",
    };
    let veto = match motif {
        Veto::Indisponible => "indisponible",
        Veto::Epuisement => "epuisement",
        Veto::Incoherent => "incoherent",
        Veto::Usages => "usages",
        Veto::CouvertureAbsente => "couverture_absente",
    };
    if !d.incomplet {
        return Err("couverture indue");
    }
    let mut sortie = io::BufWriter::new(io::stdout().lock());
    write!(sortie, r#"{{"source":"{s}","tronque":{tronque},"listes":{listes},"liberations":{liberations},"racine":[{},{}],"pci":[{},{},{}],"couverture":{},"remise":false,"veto":"{veto}","agent_commun":{commun},"consultations":{},"sans_agent":{},"sans_controleur":{},"roles":["#,
        cumul.racine.lignes,cumul.racine.total,cumul.total,cumul.pilote,cumul.enfant,!d.incomplet,
        f.consultations,f.sans_agent,f.sans_controleur).map_err(|_| "sortie")?;
    for (i, u) in usages.iter().enumerate() {
        write!(
            sortie,
            "{}[{},{},{},{},{},{}]",
            if i == 0 { "" } else { "," },
            u.hote,
            u.agent,
            u.controleur,
            u.protocole,
            u.attribut,
            u.compte
        )
        .map_err(|_| "sortie")?;
    }
    writeln!(sortie, "]}}")
        .and_then(|_| sortie.flush())
        .map_err(|_| "sortie")
}

fn main() -> R<()> {
    let mut input = io::stdin().lock();
    let mut entete = String::new();
    if !ligne(&mut input, &mut entete)? {
        return Err("sans entrée");
    }
    let mut champs = entete.split(' ');
    let s = champs.next().ok_or("source")?;
    if s.len() != 64
        || !s
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    {
        return Err("empreinte");
    }
    let nic: usize = entier(champs.next())?;
    let tronque = match champs.next() {
        Some("1") => true,
        Some("0") => false,
        _ => return Err("troncature"),
    };
    if nic == 0 || champs.next().is_some() {
        return Err("désignation");
    }
    let mut usages = Vec::new();
    let mut texte = String::new();
    while ligne(&mut input, &mut texte)? {
        let mut v = texte.split(' ');
        if v.next() != Some(s) {
            return Err("relevé étranger");
        }
        let u = Cas {
            hote: entier(v.next())?,
            agent: entier(v.next())?,
            controleur: entier(v.next())?,
            protocole: entier(v.next())?,
            attribut: entier(v.next())?,
            compte: entier(v.next())?,
        };
        if v.next().is_some()
            || u.hote == 0
            || !matches!(u.protocole, 1 | 2)
            || (u.hote == nic) != (u.protocole == 2)
        {
            return Err("hôte ou protocole");
        }
        usages.try_reserve(1).map_err(|_| "mémoire relevé")?;
        usages.push(u);
    }
    if usages.is_empty() {
        return Err("aucune liste attribuable");
    }
    usages.sort_unstable_by_key(|u| (u.protocole, u.hote));
    transport::relever(|releve| projeter(releve, s, nic, tronque, &usages))
}

#[cfg(test)]
#[path = "../../boot/passif-cible/fixture.rs"]
mod fixture;

#[cfg(test)]
mod tests {
    use super::*;
    use transport::{Protocole::*, entree_fictive as ligne, relever};

    // Le même observer appelle trois fois trouver. Seul l'agent de
    // l'enfant change au passage central. Les agrégats sont invariants.
    struct Echantillons<'r> {
        modele: fixture::Modele,
        releve: Releve<'r>,
        suivi: Suivi<'r>,
        changer: bool,
        passages: u8,
        rendus: u8,
        nic: usize,
    }

    impl novapassif::Bus for Echantillons<'_> {
        fn trouver(&mut self) -> novapassif::R<[usize; 4]> {
            self.passages += 1;
            self.suivi.commencer(self.releve.id_fictif(self.nic));
            self.modele.trouver()
        }

        fn lire(&mut self, i: usize, o: u8) -> novapassif::R<u32> {
            self.modele.lire(i, o)
        }

        fn racine(&mut self, _: usize) -> novapassif::R<novapassif::Rattachement> {
            let mut cumul = Ouverts::default();
            self.releve.projeter(
                &mut self.suivi,
                Racine,
                5,
                self.nic,
                12,
                Some(&[ligne(6, 5, 16, 1), ligne(6, self.nic, 8, 1)]),
                &mut cumul,
                || {
                    self.rendus += 1;
                    Ok(())
                },
            )?;
            Ok(cumul.racine)
        }

        fn ouverts(&mut self, i: usize) -> novapassif::R<Ouverts> {
            let cible = self.modele.trouver()?[i];
            let agent = if self.changer && self.passages == 2 {
                10
            } else {
                8
            };
            let mut c = Ouverts::default();
            let lignes = [ligne(8, cible, 16, 1), ligne(agent, 9, 8, 1)];
            let n = if cible == self.nic { 2 } else { 1 };
            self.releve.projeter(
                &mut self.suivi,
                Pci,
                cible,
                cible,
                12,
                Some(&lignes[..n]),
                &mut c,
                || {
                    self.rendus += 1;
                    Ok(())
                },
            )?;
            Ok(c)
        }
    }

    #[test]
    fn le_diagnostic_intermediaire_survit_sans_emporter_les_identites() {
        for d in [true, false] {
            let observer = |changer| {
                relever(|releve| {
                    let mut bus = Echantillons {
                        modele: fixture::Modele(d, 0x84410001, 0),
                        releve,
                        suivi: Suivi::neuf(),
                        changer,
                        passages: 0,
                        rendus: 0,
                        nic: if d { 2 } else { 4 },
                    };
                    let photo = novapassif::observer(&mut bus).unwrap();
                    assert_eq!((bus.passages, bus.rendus), (3, if d { 9 } else { 12 }));
                    let (faits, dernier, motif) = bus.suivi.terminer();
                    assert_eq!(faits.hors_cible, if d { 1 } else { 2 });
                    assert_eq!(dernier.unwrap().agent_commun, Some(true));
                    (photo, motif)
                })
            };
            let (stable, motif) = observer(false);
            assert_eq!(motif, Veto::CouvertureAbsente);
            let (varie, motif) = observer(true);
            assert_eq!(motif, Veto::Incoherent);
            assert_eq!(stable, varie);
        }
    }

    #[test]
    fn taille_des_etats_sans_table_par_ligne() {
        eprintln!(
            "Suivi={} Faits={} Ouverts={}",
            std::mem::size_of::<Suivi>(),
            std::mem::size_of::<roles_dependances::Faits>(),
            std::mem::size_of::<Ouverts>()
        );
        assert!(!std::mem::needs_drop::<Suivi>());
    }

    #[test]
    fn meme_numero_autre_releve_et_voisin() {
        relever(|r| {
            let mut s = Suivi::neuf();
            let mut c = Ouverts::default();
            let mut libres = 0;
            s.commencer(r.id_fictif(2));
            r.projeter(
                &mut s,
                Pci,
                9,
                9,
                5,
                Some(&[ligne(5, 9, 16, 1)]),
                &mut c,
                || {
                    libres += 1;
                    Ok(())
                },
            )
            .unwrap();
            assert_eq!(s.faits.hors_cible, 1);
            assert_eq!(s.faits.collecteur, 1);
            assert_eq!(s.diagnostic().unwrap().lignes_pci, 0);
            let mut c = Ouverts::default();
            r.projeter(
                &mut s,
                Pci,
                2,
                2,
                5,
                Some(&[ligne(8, 2, 16, 1), ligne(8, 3, 8, 1)]),
                &mut c,
                || {
                    libres += 1;
                    Ok(())
                },
            )
            .unwrap();
            r.projeter(
                &mut s,
                Racine,
                1,
                2,
                5,
                Some(&[ligne(7, 1, 16, 1), ligne(7, 2, 8, 1)]),
                &mut c,
                || {
                    libres += 1;
                    Ok(())
                },
            )
            .unwrap();
            assert_eq!((libres, c.racine.total, c.pilote, c.enfant), (3, 1, 1, 1));
            assert_eq!(s.diagnostic().unwrap().agent_commun, Some(true));
            assert_eq!(s.veto(), Veto::CouvertureAbsente);
            s.commencer(r.id_fictif(2));
            assert_eq!(
                (s.faits.listes, s.faits.hors_cible, s.faits.collecteur),
                (0, 0, 0)
            );
            assert_eq!(s.diagnostic().unwrap().agent_commun, None);
            r.projeter(
                &mut s,
                Pci,
                2,
                2,
                5,
                Some(&[ligne(8, 2, 16, 1), ligne(6, 3, 8, 1)]),
                &mut Ouverts::default(),
                || {
                    libres += 1;
                    Ok(())
                },
            )
            .unwrap();
            let d = s.diagnostic().unwrap();
            assert_eq!(
                (libres, d.agent_commun, d.lignes_racine),
                (4, Some(false), 0)
            );
            assert!(d.incomplet && d.inconnus && d.agent_discordant);
            assert_eq!(s.veto(), Veto::Incoherent);
        });
    }

    #[test]
    fn absence_vide_et_erreur_en_cours() {
        relever(|r| {
            let mut s = Suivi::neuf();
            let mut c = Ouverts::default();
            for xs in [None, Some(&[][..])] {
                s.commencer(r.id_fictif(2));
                r.projeter(&mut s, Racine, 0, 2, 0, xs, &mut c, || {
                    panic!("aucun tampon")
                })
                .unwrap();
                assert_eq!(
                    (s.faits.manque, s.faits.aucun_pont),
                    (xs.is_none(), xs.is_some())
                );
                assert_eq!(s.veto(), Veto::Indisponible);
            }
            s.commencer(r.id_fictif(2));
            r.projeter(&mut s, Racine, 1, 2, 0, Some(&[]), &mut c, || {
                panic!("aucun tampon")
            })
            .unwrap();
            assert_eq!(
                (s.faits.manque, s.faits.aucun_pont, s.faits.listes),
                (false, false, 1)
            );
            let mut n = 0;
            let e = r.projeter(
                &mut s,
                Pci,
                2,
                2,
                0,
                Some(&[ligne(0, 0, 16, 0), ligne(4, 0, 2, 3)]),
                &mut c,
                || {
                    n += 1;
                    Ok(())
                },
            );
            assert!(e.is_err());
            assert_eq!(
                (
                    n,
                    s.faits.sans_agent,
                    s.faits.sans_controleur,
                    s.faits.consultations
                ),
                (1, 1, 2, 1)
            );
            assert!(s.diagnostic().unwrap().invalide);
            assert_eq!(c, Ouverts::default());
        });
    }

    #[test]
    fn releve_inattribuable_et_epuisement_ne_changent_pas_le_cumul() {
        relever(|r| {
            let mut s = Suivi::neuf();
            let mut c = Ouverts::default();
            s.commencer(None);
            r.projeter(
                &mut s,
                Pci,
                1,
                1,
                4,
                Some(&[ligne(4, 0, 2, 1)]),
                &mut c,
                || Ok(()),
            )
            .unwrap();
            assert!(s.diagnostic().is_none());
            assert_eq!(s.veto(), Veto::Indisponible);
            s.commencer(r.id_fictif(2));
            s.faits.listes = u64::MAX;
            r.projeter(
                &mut s,
                Pci,
                2,
                2,
                0,
                Some(&[ligne(4, 2, 16, 1)]),
                &mut c,
                || Ok(()),
            )
            .unwrap();
            assert_eq!(s.veto(), Veto::Epuisement);
            assert_eq!((c.total, c.pilote), (2, 1));
        });
    }
}
