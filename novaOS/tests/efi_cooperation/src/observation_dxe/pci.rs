// SPDX-License-Identifier: MIT
//! Chemin de démarrage direct Q35, virtio-blk-pci legacy. Cohérence de
//! métadonnées EFI et de configuration PCI conventionnelle uniquement.
use super::*;
use core::mem::offset_of;
use r_efi::protocols::{device_path, pci_io};

pub(super) const RACINE: Guid = Guid::from_fields(
    0x2f707ebb,
    0x4a1a,
    0x11d4,
    0x9a,
    0x38,
    &[0, 0x90, 0x27, 0x3f, 0xc1, 0x4d],
);
const FIN: [u8; 4] = [0x7f, 0xff, 4, 0];
const PCI: usize = 12;
const MEDIA: usize = PCI + 6;
const INDEX: u8 = 1;
const REGISTRE: u32 = 0x14;

// UEFI EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL x64, MdePkg/Include/Protocol/
// PciRootBridgeIo.h. ParentHandle, deux Poll, trois paires d'accès,
// Copy, Map, Unmap, Allocate, Free, Flush et deux méthodes d'attributs.
const CONFIGURATION: usize = 17 * 8;
const SEGMENT: usize = CONFIGURATION + 8;
type Configuration = unsafe extern "efiapi" fn(*mut c_void, *mut *mut c_void) -> Status;

pub(super) struct Cible {
    pub(super) enfant: Handle,
    pub(super) racine: Handle,
    io: *mut pci_io::Protocol,
    pont: *mut c_void,
}

unsafe fn protocole(bs: &BootServices, h: Handle, mut id: Guid, etape: u64) -> R<*mut c_void> {
    let mut p = null_mut();
    succes((bs.handle_protocol)(h, &mut id, &mut p), etape)?;
    exiger(!p.is_null(), etape)?;
    Ok(p)
}

unsafe fn localiser(
    bs: &BootServices,
    p: *mut c_void,
    mut id: Guid,
    n: usize,
    etape: u64,
) -> R<Handle> {
    let mut suite = p.cast::<device_path::Protocol>();
    let mut h = null_mut();
    succes((bs.locate_device_path)(&mut id, &mut suite, &mut h), etape)?;
    exiger(
        !h.is_null() && suite.cast::<c_void>() == p.wrapping_byte_add(n),
        etape,
    )?;
    Ok(h)
}

// OvmfPkg/PciHostBridgeUtilityLib, ACPI PNP0A03 UID 0, PCI 05.0.
// Le suffixe du volume ne sert jamais à choisir une autre fonction.
const NOEUD_RACINE: [u8; PCI] = [2, 1, 12, 0, 0xd0, 0x41, 3, 10, 0, 0, 0, 0];
const NOEUD_PCI: [u8; 6] = [1, 1, 6, 0, 0, 5];

// Vérifier les en-têtes avant les corps. La fin de la région RAM
// ne détermine pas la longueur de l'objet renvoyé par EFI.
unsafe fn direct(m: &Carte<'_>, p: *mut c_void, taille: usize, etape: u64) -> R<()> {
    for (offset, attendu) in [(0, NOEUD_RACINE.as_slice()), (PCI, NOEUD_PCI.as_slice())] {
        if offset == taille {
            break;
        }
        let q = p.wrapping_byte_add(offset);
        let entete = m.lire(q.cast::<[u8; 4]>(), etape)?;
        exiger(
            entete == attendu[..4] && m.couvre(q.addr(), attendu.len(), false),
            etape,
        )?;
        exiger(
            slice::from_raw_parts(q.cast::<u8>(), attendu.len()) == attendu,
            etape,
        )?;
    }
    Ok(())
}

unsafe fn chemin(m: &Carte<'_>, p: *mut c_void) -> R<()> {
    direct(m, p, MEDIA, 3)?;
    // Même budget de chemin que passif-gestion. Exiger une instance et
    // n'accepter après le contrôleur que les noeuds de support HD/CDROM.
    let mut i = MEDIA;
    loop {
        exiger(i + 4 <= 4096 && m.couvre(p.addr(), i + 4, false), 3)?;
        let n = p.byte_add(i).cast::<[u8; 4]>().read_unaligned();
        match n {
            FIN => return Ok(()),
            [4, 1, 42, 0] | [4, 2, 24, 0] => i += usize::from(n[2]),
            _ => return Err((3, INCONNU)),
        }
    }
}

unsafe fn prefixe(m: &Carte<'_>, p: *mut c_void, longueur: usize) -> R<()> {
    direct(m, p, longueur, 6)?;
    let fin = m.lire(p.wrapping_byte_add(longueur).cast::<[u8; 4]>(), 6)?;
    exiger(fin == FIN, 6)
}

pub(super) unsafe fn identifier(
    bs: &BootServices,
    disque: Handle,
    tampon: &mut [u64],
    o: &mut ObservationDxe,
    suivi: Option<&mut utilisateurs::Suivi>,
) -> R<Cible> {
    let p = protocole(bs, disque, device_path::PROTOCOL_GUID, 3)?;
    chemin(&carte(bs, tampon, 2)?, p)?;
    let enfant = localiser(bs, p, pci_io::PROTOCOL_GUID, MEDIA, 4)?;
    let racine = localiser(bs, p, RACINE, PCI, 5)?;
    exiger(racine != enfant, 6)?;
    let ep = protocole(bs, enfant, device_path::PROTOCOL_GUID, 6)?;
    let rp = protocole(bs, racine, device_path::PROTOCOL_GUID, 6)?;
    // Les consultations de Device Path précèdent la fenêtre. Chaque
    // protocole mesuré est ensuite obtenu une seule fois, comme en v4.
    if let Some(s) = suivi {
        s.avant(bs, tampon, enfant, racine);
    }
    let io = protocole(bs, enfant, pci_io::PROTOCOL_GUID, 6)?.cast();
    let pont = protocole(bs, racine, RACINE, 6)?;
    let m = carte(bs, tampon, 6)?;
    prefixe(&m, ep, MEDIA)?;
    prefixe(&m, rp, PCI)?;
    let cible = Cible {
        enfant,
        racine,
        io,
        pont,
    };
    o.racine = 1;
    o.chemin = 1;
    let (seg, bus, devfn) = cible.adresse(&m, 7)?;
    exiger((seg, bus, devfn) == (0, 0, 0x28), 7)?;
    (o.segment, o.bus, o.devfn) = (seg, bus, devfn);
    let id = cible.lire(&m, 0, 8)?;
    let classe = cible.lire(&m, 8, 8)?;
    let entete = cible.lire(&m, 12, 8)?;
    exiger(
        id == 0x1001_1af4 && classe >> 8 == 0x010000 && (entete >> 16) & 127 == 0,
        8,
    )?;
    (o.ident, o.classe) = (id, classe);
    let io = cible.lire(&m, 16, 9)?;
    let mem = cible.lire(&m, REGISTRE, 9)?;
    // Ce témoin a BAR0 I/O et BAR1 mémoire 32 bits. Aucun sizing écrit.
    exiger(
        io & 3 == 1
            && (io & !3) != 0
            && io < 65536
            && (io & !3) % 128 == 0
            && mem & 7 == 0
            && (mem & !15) != 0,
        9,
    )?;
    (o.bar0, o.index, o.registre, o.brut) = (io, INDEX.into(), REGISTRE.into(), mem);
    Ok(cible)
}

impl Cible {
    unsafe fn adresse(&self, m: &Carte<'_>, etape: u64) -> R<(u64, u64, u64)> {
        let localiser: pci_io::ProtocolGetLocation = m.methode(
            self.io.cast(),
            offset_of!(pci_io::Protocol, get_location),
            etape,
        )?;
        let (mut segment, mut bus, mut dev, mut f) = (0, 0, 0, 0);
        succes(
            localiser(self.io, &mut segment, &mut bus, &mut dev, &mut f),
            etape,
        )?;
        let s = m.lire(self.pont.wrapping_byte_add(SEGMENT).cast::<u32>(), etape)?;
        exiger(
            segment <= 65535 && segment == s as usize && bus <= 255 && dev < 32 && f < 8,
            etape,
        )?;
        Ok((segment as u64, bus as u64, (dev * 8 + f) as u64))
    }

    unsafe fn lire(&self, m: &Carte<'_>, reg: u32, etape: u64) -> R<u64> {
        let lire: pci_io::ProtocolConfig = m.methode(
            self.io.cast(),
            offset_of!(pci_io::Protocol, pci.read),
            etape,
        )?;
        let mut v = 0u32;
        succes(
            lire(self.io, pci_io::WIDTH_UINT32, reg, 1, (&raw mut v).cast()),
            etape,
        )?;
        Ok(v.into())
    }

    pub(super) unsafe fn ressources(
        &self,
        bs: &BootServices,
        tampon: &mut [u64],
        o: &mut ObservationDxe,
    ) -> R<()> {
        let m = carte(bs, tampon, 10)?;
        let bar: pci_io::ProtocolGetBarAttributes = m.methode(
            self.io.cast(),
            offset_of!(pci_io::Protocol, get_bar_attributes),
            10,
        )?;
        let mut p = null_mut();
        succes(bar(self.io, INDEX, null_mut(), &mut p), 10)?;
        exiger(!p.is_null(), 10)?;
        // GetBarAttributes alloue une copie. Libérer aussi sur échec de
        // décodage. Configuration prête son tampon, qui reste au pont.
        let lecture = carte(bs, tampon, 11).and_then(|m| {
            let tete = m.lire(p.cast::<[u8; 2]>(), 11)?;
            exiger(
                tete == [0x8a, 43] && m.lire(p.wrapping_byte_add(2).cast::<u8>(), 11)? == 0,
                11,
            )?;
            let b = m.lire(p.cast::<[u8; OCTETS + 2]>(), 11)?;
            decoder_bar(o, &b)
        });
        succes((bs.free_pool)(p), 12)?;
        lecture?;
        let m = carte(bs, tampon, 13)?;
        let configuration: Configuration = m.methode(self.pont, CONFIGURATION, 13)?;
        let mut q = null_mut();
        succes(configuration(self.pont, &mut q), 13)?;
        exiger(!q.is_null(), 13)?;
        let m = carte(bs, tampon, 14)?;
        // EDK II PciHostBridgeDxe, TypeIo..TypeBus. Une entrée QWORD
        // par type au plus. Refuser toute septième avant de la parcourir.
        let mut b = [0; 6 * OCTETS + 2];
        for i in 0..=6 {
            let j = i * OCTETS;
            let a = q.wrapping_byte_add(j);
            let tete = m.lire(a.cast::<[u8; 2]>(), 14)?;
            if tete[0] == 0x79 {
                b[j..j + 2].copy_from_slice(&tete);
                return decoder_pont(o, &b[..j + 2]);
            }
            exiger(i < 6 && tete == [0x8a, 43], 14)?;
            exiger(m.lire(a.wrapping_byte_add(2).cast::<u8>(), 14)? == 0, 14)?;
            let d = m.lire(a.cast::<[u8; OCTETS]>(), 14)?;
            b[j..j + OCTETS].copy_from_slice(&d);
        }
        Err((14, INCONNU))
    }

    pub(super) unsafe fn reverifier(&self, m: &Carte<'_>, o: &ObservationDxe) -> R<()> {
        exiger(self.adresse(m, 22)? == (o.segment, o.bus, o.devfn), 22)?;
        for (reg, valeur) in [
            (0, o.ident),
            (8, o.classe),
            (16, o.bar0),
            (REGISTRE, o.brut),
        ] {
            exiger(self.lire(m, reg, 22)? == valeur, 22)?;
        }
        Ok(())
    }
}

// Sous-ensemble QWORD x64 de normalisation_pci.h, volontairement limité
// à la racine Q35 sans translation. EndTag avec somme omise ou valide.
const OCTETS: usize = 46;
struct Ressource {
    espace: u8,
    attributs: u8,
    largeur: u64,
    debut: u64,
    maximum: u64,
    traduction: u64,
    octets: u64,
}

fn liste(brut: &[u8], etape: u64) -> R<&[u8]> {
    let n = brut.len().checked_sub(2).ok_or((etape, INCONNU))?;
    exiger(
        n != 0
            && n % OCTETS == 0
            && brut[n] == 0x79
            && (brut[n + 1] == 0 || brut.iter().fold(0u8, |s, v| s.wrapping_add(*v)) == 0),
        etape,
    )?;
    Ok(&brut[..n])
}

fn qword(d: &[u8], etape: u64) -> R<Ressource> {
    exiger(
        d.len() == OCTETS && d[..3] == [0x8a, 43, 0] && d[4] == 0,
        etape,
    )?;
    let mot = |i: usize| u64::from_le_bytes(d[i..i + 8].try_into().unwrap());
    let r = Ressource {
        espace: d[3],
        attributs: d[5],
        largeur: mot(6),
        debut: mot(14),
        maximum: mot(22),
        traduction: mot(30),
        octets: mot(38),
    };
    exiger(
        r.traduction == 0 && r.debut.checked_add(r.octets).is_some(),
        etape,
    )?;
    Ok(r)
}

fn decoder_bar(o: &mut ObservationDxe, donnees: &[u8]) -> R<()> {
    let b = qword(liste(donnees, 11)?, 11)?;
    // EDK II PciIoGetBarAttributes expose PciBar.Alignment, pas forcément
    // le dernier octet. La longueur est lue, puis confrontée au profil.
    let m = b.maximum;
    let masque = m != u64::MAX && m & (m + 1) == 0 && b.debut & m == 0;
    exiger(
        b.espace == 0
            && b.largeur == 32
            && b.octets == 4096
            && b.debut == (o.brut & !15)
            && b.debut % b.octets == 0
            && (m == b.debut + b.octets - 1 || masque)
            && (b.attributs == 0 || (b.attributs == 6 && o.brut & 8 != 0)),
        11,
    )?;
    o.hote = b.debut;
    o.octets = b.octets;
    o.traduction = b.traduction;
    o.granularite = b.largeur;
    o.attributs = b.attributs.into();
    Ok(())
}

fn decoder_pont(o: &ObservationDxe, donnees: &[u8]) -> R<()> {
    let mut bus = false;
    let mut fenetre = false;
    let z = o.hote.checked_add(o.octets).ok_or((14, INCONNU))?;
    for d in liste(donnees, 14)?.chunks_exact(OCTETS) {
        let p = qword(d, 14)?;
        if p.espace == 0
            && matches!(p.largeur, 32 | 64)
            && matches!(p.attributs, 0 | 6)
            && p.debut == 0
            && p.maximum == 0
            && p.octets == 0
        {
            continue;
        }
        let fin = p.debut + p.octets;
        exiger(p.octets != 0 && fin - 1 == p.maximum, 14)?;
        match p.espace {
            0 => {
                exiger(
                    matches!(p.largeur, 32 | 64) && matches!(p.attributs, 0 | 6),
                    14,
                )?;
                if p.debut < z && fin > o.hote {
                    exiger(!fenetre && p.debut <= o.hote && fin >= z, 14)?;
                    fenetre = true;
                }
            }
            1 => exiger(p.maximum <= 65535 && p.attributs & 0xf0 == 0, 14)?,
            2 => {
                exiger(p.attributs == 0 && p.maximum <= 255, 14)?;
                if p.debut <= o.bus && o.bus < fin {
                    exiger(!bus, 14)?;
                    bus = true;
                }
            }
            _ => return Err((14, INCONNU)),
        }
    }
    exiger(bus && fenetre, 14)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn descriptor(espace: u8, debut: u64, n: u64, max: u64) -> [u8; 46] {
        let mut b = [0; 46];
        b[0..4].copy_from_slice(&[0x8a, 43, 0, espace]);
        if espace == 0 {
            b[6] = 32;
        }
        b[14..22].copy_from_slice(&debut.to_le_bytes());
        b[22..30].copy_from_slice(&max.to_le_bytes());
        b[38..46].copy_from_slice(&n.to_le_bytes());
        b
    }

    #[test]
    fn chemin_du_volume_limite_au_port_direct() {
        #[repr(align(4096))]
        struct Chemin([u8; 64]);
        let mut v = Chemin([0; 64]);
        v.0[..MEDIA]
            .copy_from_slice(&[2, 1, 12, 0, 0xd0, 0x41, 3, 10, 0, 0, 0, 0, 1, 1, 6, 0, 0, 5]);
        v.0[MEDIA..MEDIA + 4].copy_from_slice(&[4, 1, 42, 0]);
        v.0[60..].copy_from_slice(&FIN);
        let brut = page_test(v.0.as_ptr().addr(), efi::BOOT_SERVICES_DATA, 0);
        let m = Carte {
            brute: &brut,
            pas: 48,
        };
        assert!(unsafe { chemin(&m, v.0.as_mut_ptr().cast()) }.is_ok());
        assert!(unsafe { prefixe(&m, v.0.as_mut_ptr().cast(), MEDIA) }.is_err());
        for i in [3, 8, 16, 17, 18, 20, 60] {
            v.0[i] ^= 1;
            assert_eq!(
                unsafe { chemin(&m, v.0.as_mut_ptr().cast()) },
                Err((3, INCONNU))
            );
            v.0[i] ^= 1;
        }
    }

    #[test]
    fn bar_alignment_edk_ou_extremite_et_aucun_repli() {
        for max in [4095, 0xffff] {
            let b = [&descriptor(0, 0xf000, 4096, max)[..], &[0x79, 0]].concat();
            let mut o = ObservationDxe {
                brut: 0xf000,
                ..Default::default()
            };
            decoder_bar(&mut o, &b).unwrap();
            assert_eq!((o.hote, o.octets, o.granularite), (0xf000, 4096, 32));
            for i in [0, 1, 3, 4, 5, 6, 14, 22, 30, 38, 46, 47] {
                let mut autre = b.clone();
                autre[i] ^= 1;
                assert_eq!(decoder_bar(&mut o, &autre), Err((11, INCONNU)));
            }
        }
        let mut o = ObservationDxe {
            brut: 0xf000,
            ..Default::default()
        };
        assert!(decoder_bar(&mut o, &[0x79, 0]).is_err());
    }

    #[test]
    fn le_bus_et_la_fenetre_doivent_couvrir_le_bar_sans_ambiguite() {
        let o = ObservationDxe {
            hote: 0xf000,
            octets: 4096,
            ..Default::default()
        };
        let bus = descriptor(2, 0, 256, 255);
        let mem = descriptor(0, 0x8000, 32768, 0xffff);
        let partiel = descriptor(0, 0x8000, 32767, 0xfffe);
        let mut b = [&bus[..], &mem, &[0x79, 0]].concat();
        assert_eq!(decoder_pont(&o, &b), Ok(()));
        *b.last_mut().unwrap() = b.iter().fold(0u8, |s, v| s.wrapping_sub(*v));
        assert_eq!(decoder_pont(&o, &b), Ok(()));
        for liste in [
            vec![bus],
            vec![mem],
            vec![bus, partiel],
            vec![bus, bus, mem],
            vec![bus, mem, mem],
        ] {
            let octets = [liste.as_flattened(), &[0x79, 0]].concat();
            assert_eq!(decoder_pont(&o, &octets), Err((14, INCONNU)));
        }
    }
}
