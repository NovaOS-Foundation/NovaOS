// SPDX-License-Identifier: MIT
use core::{mem, ptr, slice};
use novapassif::*;
use r_efi::{efi, protocols::pci_io as pci};
fn succes(s: efi::Status, nom: &'static str) -> R<()> {
    if s == efi::Status::SUCCESS {
        Ok(())
    } else {
        Err(Erreur(nom, s.as_usize()))
    }
}

pub struct Efi<'a> {
    bs: &'a efi::BootServices,
    image: efi::Handle,
    h: [usize; 4],
}

// Seules les listes retournées par le firmware sont allouées. Elles sont
// rendues même si un élément est ambigu ou si une opération échoue.
impl<'a> Efi<'a> {
    pub fn nouveau(bs: &'a efi::BootServices, image: efi::Handle) -> Self {
        Self {
            bs,
            image,
            h: [0; 4],
        }
    }
    unsafe fn liste<T, V>(&self, p: *mut T, n: usize, f: impl FnOnce(&[T]) -> R<V>) -> R<V> {
        if p.is_null() {
            return if n == 0 {
                f(&[])
            } else {
                Err(Erreur("LISTE NULLE", n))
            };
        }
        let bytes = n.checked_mul(mem::size_of::<T>());
        let r = if !p.is_aligned()
            || bytes
                .is_none_or(|b| b > isize::MAX as usize || (p as usize).checked_add(b).is_none())
        {
            Err(Erreur("LONGUEUR", n))
        } else {
            // SAFETY: le contrat EFI garantit n éléments initialisés en cas de succès.
            f(unsafe { slice::from_raw_parts(p, n) })
        };
        succes(unsafe { (self.bs.free_pool)(p.cast()) }, "FREE")?;
        r
    }
    fn avec<T>(&self, h: usize, f: impl FnOnce(*mut pci::Protocol, [usize; 4]) -> R<T>) -> R<T> {
        if h == 0 {
            return Err(Erreur("HANDLE NUL", 0));
        }
        let mut guid = pci::PROTOCOL_GUID;
        let mut io = ptr::null_mut();
        // SAFETY: GET_PROTOCOL seul, agent de cette image. Aucun binding ni
        // attribut matériel. Le handle provient de la liste de ce passage.
        unsafe {
            succes(
                (self.bs.open_protocol)(
                    h as _,
                    &mut guid,
                    &mut io,
                    self.image,
                    ptr::null_mut(),
                    efi::OPEN_PROTOCOL_GET_PROTOCOL,
                ),
                "OPEN",
            )?;
            let io = io.cast::<pci::Protocol>();
            let r = (|| {
                if io.is_null() || !io.is_aligned() {
                    return Err(Erreur("INTERFACE", 0));
                }
                let (mut s, mut b, mut d, mut fct) =
                    (usize::MAX, usize::MAX, usize::MAX, usize::MAX);
                succes(
                    ((*io).get_location)(io, &mut s, &mut b, &mut d, &mut fct),
                    "LOCATION",
                )?;
                f(io, [s, b, d, fct])
            })();
            succes(
                (self.bs.close_protocol)(h as _, &mut guid, self.image, ptr::null_mut()),
                "CLOSE",
            )?;
            r
        }
    }
}
impl Bus for Efi<'_> {
    fn trouver(&mut self) -> R<[usize; 4]> {
        let mut guid = pci::PROTOCOL_GUID;
        let (mut n, mut p) = (0, ptr::null_mut());
        // SAFETY: seule la liste EFI_PCI_IO_PROTOCOL est demandée.
        self.h = unsafe {
            succes(
                (self.bs.locate_handle_buffer)(
                    efi::BY_PROTOCOL,
                    &mut guid,
                    ptr::null_mut(),
                    &mut n,
                    &mut p,
                ),
                "LISTE PCI",
            )?;
            self.liste(p, n, |liste| {
                let mut v = [0; 4];
                for &handle in liste {
                    let h = handle as usize;
                    self.avec(h, |_, loc| ranger(&mut v, h, loc))?;
                }
                Ok(v)
            })?
        };
        Ok(self.h)
    }
    fn lire(&mut self, i: usize, o: u8) -> R<u32> {
        let h = self.h[i];
        self.avec(h, |io, loc| {
            let mut v = [0; 4];
            ranger(&mut v, h, loc)?;
            if v[i] != h || o % 4 != 0 {
                return Err(Erreur("POSITION", o as usize));
            }
            let mut x = u32::MAX;
            // SAFETY: une lecture alignée de configuration, tampon de quatre octets.
            succes(
                unsafe {
                    ((*io).pci.read)(io, pci::WIDTH_UINT32, u32::from(o), 1, (&raw mut x).cast())
                },
                "PCI READ",
            )?;
            Ok(x)
        })
    }
    fn racine(&mut self, i: usize) -> R<Rattachement> {
        // EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL. Consulter uniquement la comptabilité
        // du gestionnaire UEFI, sans appeler le protocole de pont.
        let mut guid = efi::Guid::from_fields(
            0x2f707ebb,
            0x4a1a,
            0x11d4,
            0x9a,
            0x38,
            &[0, 0x90, 0x27, 0x3f, 0xc1, 0x4d],
        );
        let (mut n, mut p) = (0, ptr::null_mut());
        let mut r = Rattachement::default();
        // SAFETY: listes allouées par EFI et libérées par liste().
        unsafe {
            let code = (self.bs.locate_handle_buffer)(
                efi::BY_PROTOCOL,
                &mut guid,
                ptr::null_mut(),
                &mut n,
                &mut p,
            );
            if code == efi::Status::NOT_FOUND {
                return Ok(r);
            }
            succes(code, "LISTE RACINES")?;
            self.liste(p, n, |ponts| {
                for &h in ponts {
                    let (mut m, mut q) = (0, ptr::null_mut());
                    succes(
                        (self.bs.open_protocol_information)(h, &mut guid, &mut q, &mut m),
                        "INFO RACINE",
                    )?;
                    self.liste(q, m, |lignes| {
                        for x in lignes {
                            r.ajouter(
                                self.h[i],
                                x.controller_handle as usize,
                                x.attributes,
                                x.open_count,
                                h as usize,
                                x.agent_handle as usize,
                            )?;
                        }
                        Ok(())
                    })?;
                }
                Ok(r)
            })?;
        }
        Ok(r)
    }
    fn ouverts(&mut self, i: usize) -> R<Ouverts> {
        let mut guid = pci::PROTOCOL_GUID;
        let (mut n, mut p) = (0, ptr::null_mut());
        // SAFETY: hors de notre propre ouverture. Ne publier aucun handle.
        unsafe {
            succes(
                (self.bs.open_protocol_information)(self.h[i] as _, &mut guid, &mut p, &mut n),
                "INFO PCI",
            )?;
            self.liste(p, n, |liste| {
                let mut v = Ouverts::default();
                for x in liste {
                    v.ajouter(x.attributes, x.open_count)?
                }
                Ok(v)
            })
        }
    }
}
