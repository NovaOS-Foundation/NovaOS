//! Raccord privé de récupération, inclus exclusivement par le profil QEMU.
use super::*;
use novaos_identity::{Fault,recuperation_port::Port};
include!("selective_exec_scope_vfs.rs");
const TAG:u64=u64::from_le_bytes(*b"NATRX001");
pub(super) fn poll(session:&mut Session<'_, '_>,port:&mut Port,last:&mut u64)->rt::Result<bool> {
    let channel=exec_files_lab::config(464);
    if channel==0 {return Ok(false);}
    let msg=match rt::receive_for(channel,0) {
        Ok(m)=>m,
        Err(rt::WOULD_BLOCK)=>return Ok(false),
        Err(rt::DENIED|rt::CLOSED|rt::REVOKED)=>return Ok(false),
        Err(e)=>return Err(e)
    };
    let mut response=[0;128];
    let result=(|| {
        if msg.kind!=1 || msg.len!=128 || msg.tag<=*last || msg.tag<TAG ||
            rt::config(13)!=0x4e4133 {return Err(rt::DENIED);}
        *last=msg.tag;
        if matches!(&msg.payload[..8],b"NXMGCTX2"|b"NXMGGO01"|b"NXMGDEN1"|b"NXMGCAN1"|b"NXMGRES1"|b"NXMGREL1") {
            response=membership_io::control(session,&msg.payload)?;return Ok(());
        }
        if matches!(&msg.payload[..8],b"NXMGVFS1"|b"NXMGEND1") {
            let mut instance=[0;32];
            for (i,word) in instance.chunks_exact_mut(8).enumerate() {
                word.copy_from_slice(&exec_files_lab::config(468+i).to_le_bytes());
            }
            response=if &msg.payload[..8]==b"NXMGEND1" {session.directory.membership_terminal(&msg.payload,instance)?}
                else {session.directory.membership_close(&msg.payload,instance)?};
            return Ok(());
        }
        if !session.writable || session.failed.is_some() || session.pending.is_some() ||
            session.temporary.any_pending() {return Err(rt::REFUSED);}
        if matches!(&msg.payload[..8],b"NXEXFN01"|b"NXEXFG01"|b"NXEXFD01"|b"NXEXFRS1"|b"NXEXFREL") {
            response=membership_io::child::control(session,&msg.payload)?;
            return Ok(());
        }
        if novaos_identity::exec_file_scope::Probe::supports(&msg.payload) {
            response=scope_seal(session,&msg.payload)?;
            return Ok(());
        }
        session.mount_volume()?;
        let fs=session.fs.as_mut().ok_or(rt::CLOSED)?;
        response=port.execute(fs,[7;16],&msg.payload).map_err(|e|match e {
            Fault::Storage(e)=>error(e),
            Fault::Uncertain=>w::UNCERTAIN,
            Fault::Limit=>rt::LIMIT,
            Fault::Denied=>rt::DENIED,
            Fault::BadInput=>rt::BAD_ARGUMENT,
            _=>rt::REFUSED
        })?;
        Ok(())
    })();
    if let Err(code)=result {response=[0;128];response[..8].copy_from_slice(&code.to_le_bytes());}
    // Rendez-vous borné : aucun dépôt asynchrone sur cette conversation duplex.
    // La perte de réponse ne répète pas execute. Le pair doit interroger l'issue.
    match rt::send_for(channel,msg.tag,&response,25) {
        Ok(())|Err(rt::DENIED|rt::CLOSED|rt::REVOKED|rt::TIMED_OUT)=>Ok(true),
        Err(e)=>Err(e)
    }
}
