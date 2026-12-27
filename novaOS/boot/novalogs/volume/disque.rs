//! Support en mémoire, avec les écritures dans leur ordre.
use novafs::{Block, Device, Error, Result};

#[derive(Clone)]
pub struct Disque {
    pub blocs: Vec<Block>,
    /// Écritures encore acceptées. Au-delà, le support a disparu.
    pub reste: usize,
    pub ecritures: usize,
}
impl Disque {
    pub fn neuf(pages: usize) -> Self {
        Self { blocs: vec![[0; 4096]; pages], reste: usize::MAX, ecritures: 0 }
    }
}
impl Device for Disque {
    fn blocks(&self) -> u64 {
        self.blocs.len() as u64
    }
    fn read(&self, b: u64) -> Result<Block> {
        self.blocs.get(b as usize).copied().ok_or(Error::Invalid("bloc"))
    }
    fn write(&mut self, b: u64, data: &Block) -> Result<()> {
        self.reste = self.reste.checked_sub(1).ok_or(Error::Unavailable)?;
        self.ecritures += 1;
        *self.blocs.get_mut(b as usize).ok_or(Error::Invalid("bloc"))? = *data;
        Ok(())
    }
    fn flush(&mut self) -> Result<()> {
        if self.reste == 0 { Err(Error::Unavailable) } else { Ok(()) }
    }
}
