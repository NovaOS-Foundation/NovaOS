# SPDX-License-Identifier: MIT
"""Rejouer le seul contrôle de retour historique, avec transport fictif en mémoire."""
from pathlib import Path
import subprocess
import sys

repo, out = map(Path, sys.argv[1:])
rev = "38799c105f02494b4f5020d7c0ce185ceec5ed3d"
path = "novaOS/user/ethernet-pci/acteur.rs"
body = """        fn appel(&mut self, cle: u64) -> Result<()> {
            let v = value(call(PORTAL, cle, self.0.as_mut_ptr() as u64, 128))?;
            if v != 128 {
                return Err(REFUSED);
            }
            Ok(())
        }"""
for sha in (rev, "627789da558e092657d367536920fa60aaa39afc"):
    src = subprocess.check_output(["git", "-C", repo, "show", sha + ":" + path]).decode()
    if src.count(body) != 1:
        raise ValueError("méthode historique différente")

# Aucun appel système NovaOS. Le faux transport modifie uniquement le tampon local
# fourni par la méthode ci-dessus. L'assertion documente l'ancienne acceptation.
with out.open("x") as f:
    f.write("""type Result<T> = core::result::Result<T, u64>;
const REFUSED:u64=12;
const PORTAL:u64=0;
fn value(n:u64)->Result<u64>{Ok(n)}
fn call(_:u64,_:u64,p:u64,n:u64)->u64 {
    assert_eq!(n,128);
    // SAFETY: seul appel dans Fil::appel avec le tableau local exclusif de 128 octets.
    unsafe { *(p as *mut u8).add(8) = 8; }
    n
}
struct Fil([u8;128]);
impl Fil {
""" + body + """
}
fn main(){
    let mut f=Fil([0;128]);
    f.0[0]=8;
    f.0[8]=7;
    assert_eq!(f.appel(1),Ok(()));
    assert_eq!(f.0[8],8);
    println!("Ancien lecteur RAM : retour de 128 octets accepté malgré génération différente");
}
""")
