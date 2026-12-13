// SPDX-License-Identifier: MIT
// Régression de la sonde d'import isolée, compilée avec -Dwarnings.
#[test]
fn trace_agents_bornee() {
    use liaison::agents::{Agent, Agents, MAX_AGENTS};
    let mut a = Agents {
        etape: 100,
        nombre: MAX_AGENTS as u32,
        ..Default::default()
    };
    a.lignes[MAX_AGENTS - 1] = Agent {
        agent: 9,
        binding: 9,
        image: 11,
        octets: u64::MAX - 2,
        ..Default::default()
    };
    let mut lignes = Vec::new();
    a.tracer("bsp", 17, |l| lignes.push(l.to_string()));
    assert_eq!(lignes.len(), 1 + MAX_AGENTS);
    assert_eq!(lignes[0], "AGT bsp generation=17 etape=100 statut=0 nombre=32");
    assert!(lignes[32].starts_with("AGT bsp rang=31 agent=9 binding=9 image=11 "));
    assert!(lignes[32].contains(" octets=18446744073709551613 "));
    for n in [MAX_AGENTS - 1, MAX_AGENTS + 1] {
        a.nombre = n as u32;
        a.tracer("bsp", 17, |_| panic!("trace partielle ou tronquée"));
    }
}
