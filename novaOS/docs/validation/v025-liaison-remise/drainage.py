from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def mod(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
mod('    Route,\n    PerteAvantOrdre,','    Route,\n    DrainageIrq,\n    Destination,\n    PerteAvantOrdre,')
mod('            Route,\n            PerteAvantOrdre,','            Route,\n            DrainageIrq,\n            Destination,\n            PerteAvantOrdre,')
mod('Route | PerteAvantOrdre | PerteApresOrdre','Route | DrainageIrq | Destination | PerteAvantOrdre | PerteApresOrdre')
mod('    let prise = unsafe {','''    if panne == Panne::Prise(DrainageIrq) {
        assert!(t.irq.ouvrir() && t.irq.geler());
        assert!(!t.irq.ouvert() && !t.irq.incident());
    }
    let prise = unsafe {''')
mod('''        assert_eq!(
            t.bar.lire(0xf00) & 32,''','''        println!("AVANT {profil:?} {defaut:?} controles={} swflag={}", controles.get(), t.bar.lire(0xf00) & 32);
        if defaut == DrainageIrq {
            assert_eq!(controles.get(), 0, "drainage IRQ en cours");
        }
        if defaut == Destination {
            assert_eq!(controles.get(), 2);
        }
        assert_eq!(
            t.bar.lire(0xf00) & 32,''')
mod('''    fn installation(&self) -> Option<(Option<u32>, bool)> {
        self.poste.vue()
    }''','''    fn installation(&self) -> Option<(Option<u32>, bool)> {
        let (mut d, present) = self.poste.vue()?;
        // Perturbation du transport de l'observation, sans mutation de
        // l'IRTE. La deuxième vue doit contredire le premier destinataire.
        if self.panne == Panne::Prise(DefautPrise::Destination) {
            let n = self.vues.get().checked_add(1)?;
            self.vues.set(n);
            if n == 2 {
                d = Some(d? ^ 1);
            }
        }
        Some((d, present))
    }''')
mod("struct Actif<'a> {","struct Actif<'a> {\n    vues: Cell<usize>,")
mod("    let actif = Actif {","    let actif = Actif {\n        vues: Cell::new(0),")
p.write_text(s)
