// SPDX-License-Identifier: MIT
// Même sonde sur l'édition d'entrée et le candidat. Une route présente
// isole la condition de couverture à la formation de la référence.
#[test]
fn refus_avant_de_livrer_une_reference_nvme_partielle() {
    let source = Stockage::detenu(EcartNvme::Conforme);
    let local = source.local.borrow();
    let domaine = local.as_ref().unwrap();
    let [premier, dernier, _] = source.titres;
    let mut trou = premier;
    trou.plage.octets -= 4096;
    let mut conflit = premier;
    conflit.plage.octets += 4096;
    let mut etranger = dernier;
    etranger.proprietaire += 1;
    let mut expire = dernier;
    expire.generation += 1;
    let reference = |titres: &[TitreBar]| {
        let mut a = source.attribution(domaine).unwrap();
        assert!(a.route.is_some() && a.origine.is_some() && a.did.is_some());
        a.titres = Some(titres);
        a.reference().is_some()
    };
    let formes = [
        reference(&[premier, dernier]),
        reference(&[premier]),
        reference(&[trou, dernier]),
        reference(&[conflit, dernier]),
        reference(&[premier, etranger]),
        reference(&[premier, expire]),
    ];
    println!("titres avec route references={formes:?}");
    assert_eq!(formes, [true, false, false, false, false, false]);
}
