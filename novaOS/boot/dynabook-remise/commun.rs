// SPDX-License-Identifier: MIT
// Contre-lecture Darwin des seuls octets synthétiques émis par essai.c.
// Ici le bus du pont est une donnée indépendante et explicite du témoin.
use novaos_vtd_multi::{Adresse, Fonction, Position, decrire_localise, structures};

fn main() {
    let fichier = std::env::args_os().nth(1).unwrap();
    let journal = std::fs::read_to_string(fichier).unwrap();
    let mut vus = Vec::new();
    for ligne in journal.lines().filter(|l| l.starts_with("table-")) {
        let (nom, brut) = ligne.split_once(' ').unwrap();
        assert_eq!(brut.len() % 2, 0);
        let dmar: Vec<u8> = (0..brut.len()).step_by(2)
            .map(|i| u8::from_str_radix(&brut[i..i+2],16).unwrap()).collect();
        let d = structures(&dmar).unwrap();
        assert_eq!(d.drhd, [(0,0x101000,false),(0,0x102000,true)]);
        let fonctions = [(8,0x060400,Some((17,17))), (0xfe,0x020000,None),
                         (0x1110,0x010802,None)].map(|(rid, classe, pont)| Fonction {
            adresse: Adresse { segment: 0, rid }, titulaire: None, classe, pont
        });
        let c = decrire_localise(&dmar,&fonctions,&mut Position::default()).unwrap();
        let (a,b) = (0x101000,0x102000);
        let attendu = match nom {
            "table-COMPLET" => [b,b,a],
            "table-DIRECT" => [b,a,b],
            "table-PORT_RACINE" => [a,b,a],
            _ => panic!("table inattendue"),
        };
        assert_eq!(c.affectations,attendu);
        assert!(c.reservations.is_empty());
        assert_eq!(c.sources_irq.len(),1);
        assert!(!vus.contains(&nom));
        let explicites = attendu.iter().filter(|&&base| base == a).count();
        println!("{nom} 5U explicites={explicites} residuelles={} irq=1",3-explicites);
        vus.push(nom);
    }
    assert_eq!(vus.len(),3);
}
