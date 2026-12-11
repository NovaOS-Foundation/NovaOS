from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def mod(x,y):
 global s
 assert s.count(x)==1,x
 s=s.replace(x,y)
mod('    Destination,\n    PerteAvantOrdre,','    Destination,\n    DestinationRetrait,\n    PerteAvantOrdre,')
mod('            Destination,\n            PerteAvantOrdre,','            Destination,\n            DestinationRetrait,\n            PerteAvantOrdre,')
mod('Route | DrainageIrq | Destination | PerteAvantOrdre', 'Route | DrainageIrq | Destination | DestinationRetrait | PerteAvantOrdre')
mod('if self.panne == Panne::Prise(DefautPrise::Destination) {','''if self.panne == Panne::Prise(DefautPrise::Destination)
            || (self.panne == Panne::Prise(DefautPrise::DestinationRetrait)
                && self.vues.get() != usize::MAX)
        {''')
mod('vues: Cell::new(0),','vues: Cell::new(if panne == Panne::Prise(DestinationRetrait) { usize::MAX } else { 0 }),')
mod('''    if let Panne::Prise(defaut) = panne {
        assert!(matches!(prise,''','''    if panne == Panne::Prise(DestinationRetrait) {
        let mut r = prise.unwrap();
        // La première vue confirme la prise. La suivante, à l'entrée du
        // retrait sans programmation, contredit sa destination.
        actif.vues.set(0);
        let debut = t.journal.borrow().len();
        let resultat = r.retirer(&b);
        println!("RETRAIT {profil:?} vues={} journal={:?}", actif.vues.get(), &t.journal.borrow()[debut..]);
        assert_eq!(&t.journal.borrow()[debut..], &["isolement"], "destination discordante au retrait");
        assert_eq!(actif.vues.get(), 2);
        assert!(matches!(resultat, Err(Refus::Quarantaine)));
        assert!(matches!(r.retirer(&b), Err(Refus::Quarantaine)));
        assert!(r.en_quarantaine() && t.isole.get() && t.reserve() && !t.disponible(LOCAL));
        assert!(t.irq.incident() && !t.cpu.get() && !t.route.get() && !t.invalide.get());
        assert_eq!((actif.ecrits.get(), actif.echanges.get()), (0, 0));
        let mut bus = actif.bus.borrow_mut();
        assert_eq!(bus.quarantaine, pages.len());
        assert!(!bus.bme && !bus.retirer(true, true));
        assert!((0..1024).all(|i| t.temoin.lire(i * 4) == 0x195a));
        poste.verifier_parc();
        println!("PRISE {profil:?} DestinationRetrait quarantaine pages={} voisin=ok", bus.quarantaine);
        return;
    }
    if let Panne::Prise(defaut) = panne {
        assert!(matches!(prise,''')
p.write_text(s)
