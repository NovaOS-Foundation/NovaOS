//! Programme de vérification autonome de l’ABI. Aucun pointeur noyau importé.
use super::abi::*;
use super::gate::call;

const DATA: u64 = 0x401000;
const OUT: u64 = DATA + 256;
fn word(i: usize) -> u64 {
    // Sûreté : mots du bloc de lancement utilisateur ; la sonde de révocation
    // les charge tous avant de se bloquer et n’y accède plus ensuite.
    unsafe { (DATA as *const u64).add(i).read_volatile() }
}
fn store(i: usize, value: u64) {
    // Sûreté : index constants de la page RW pendant la phase de charge.
    unsafe { (DATA as *mut u64).add(i).write_volatile(value) };
}
/// Aléa du noyau. 19 : deux tirages distincts et non nuls. 119 : aucune source
/// fiable, refus constant et tampon intact. Le noyau sait lequel attendre.
fn random() -> Result<u64, u64> {
    let mut words = [0u64; 8];
    let base = words.as_mut_ptr() as u64;
    let first = call(RANDOM_FILL, base, 32, 0);
    let second = call(RANDOM_FILL, base + 32, 32, 0);
    // Le tampon est écrit par le noyau, à l'insu du compilateur.
    let w = core::hint::black_box(&words);
    let refused = first.status == REFUSED;
    let (status, len) = if refused { (REFUSED, 0) } else { (OK, 32) };
    for (i, r) in [first, second].into_iter().enumerate() {
        if r.status != status || r.value != len {
            return Err(13);
        }
        for k in 0..4 {
            // Refus : tout reste nul. Sinon aucun mot nul ni répété.
            let v = w[4 * i + k];
            if (v == 0) != refused || (!refused && i == 1 && v == w[k]) {
                return Err(13);
            }
        }
    }
    let outside = if refused { REFUSED } else { BAD_ADDRESS };
    for (addr, len, zero, expected) in [
        (DATA, 0, 0, BAD_ARGUMENT),
        (DATA, RANDOM_MAX as u64 + 1, 0, BAD_ARGUMENT),
        (DATA, 8, 1, BAD_ARGUMENT),
        (0x400000, 8, 0, outside),
        (0, 8, 0, outside),
        (0xffff_ffff_8000_0000, 8, 0, outside),
        (u64::MAX - 3, 8, 0, outside),
    ] {
        if call(RANDOM_FILL, addr, len, zero).status != expected {
            return Err(14);
        }
    }
    Ok(if refused { 119 } else { 19 })
}
fn probe() -> Result<u64, u64> {
    let mode = word(0);
    let key = word(5);
    let target = word(6);
    let expected_kind = word(7);
    let expected_code = word(10);
    let p = call(PROCESS_ID, 0, 0, 0);
    let t = call(THREAD_ID, 0, 0, 0);
    if p.status != OK || t.status != OK || p.value == 0 || t.value == 0 {
        return Err(1);
    }
    store(8, p.value);
    store(9, t.value);
    let wait = |key, out, len| call(PROCESS_WAIT, key, out, len);
    // v0.25.2 : filtrage des appels. Mode 17 : seul PROCESS_ID reste permis,
    // puis sortie (toujours permise). Mode 18 : tout retiré, THREAD_ID tue.
    let bit = |id: u64| 1u128 << (id & 0x7f);
    let filter = |m: u128, zero| call(SYSCALL_FILTER, m as u64, (m >> 64) as u64, zero);
    if mode == 17 {
        if filter(u128::MAX, 1).status != BAD_ARGUMENT
            || filter(bit(PROCESS_ID), 0).status != OK
            || call(PROCESS_ID, 0, 0, 0).value != p.value
            || filter(u128::MAX, 0).status != OK
            || call(PROCESS_ID, 0, 0, 0).status != OK
        {
            return Err(15);
        }
        return Ok(17);
    }
    if mode == 18 {
        if filter(0, 0).status != OK {
            return Err(16);
        }
        call(THREAD_ID, 0, 0, 0);
        return Err(17);
    }
    // Modes 20 à 23 : restriction posée en gardant toute la table, puis numéro
    // hors table, qui tue. Mode 24 : sans restriction, une simple erreur.
    if (20..=23).contains(&mode) {
        if filter(u128::MAX, 0).status != OK || call(PROCESS_ID, 0, 0, 0).value != p.value {
            return Err(18);
        }
        call([0x1_0080, 0x1_ffff, 0x2_0001, u64::MAX][mode as usize - 20], 0, 0, 0);
        return Err(19);
    }
    if mode == 25 {
        let text = b"NovaFuite";
        if filter(!bit(DEBUG_WRITE), 0).status != OK {
            return Err(21);
        }
        call(DEBUG_WRITE, text.as_ptr() as u64, 9, 0);
        return Err(22);
    }
    if mode == 24 {
        for (id, expected) in [(0x1_0080, UNKNOWN_CALL), (0x1_ffff, UNKNOWN_CALL), (0x2_0001, BAD_VERSION)] {
            if call(id, 0, 0, 0).status != expected {
                return Err(20);
            }
        }
        return Ok(24);
    }
    if mode == 19 {
        return random();
    }
    if mode == 12 {
        if wait(key, OUT, 32).status != DENIED {
            return Err(2);
        }
        return Ok(12);
    }
    if mode == 11 {
        let text = b"NovaABI";
        let print = |addr, len| call(DEBUG_WRITE, addr, len, 0);
        let first = print(text.as_ptr() as u64, 7);
        if first.status != OK || first.value != 7 {
            return Err(3);
        }
        for (addr, len, expected) in [
            (0, 1, BAD_ADDRESS),
            (u64::MAX - 2, 8, BAD_ADDRESS),
            (0xffffffff80000000, 8, BAD_ADDRESS),
            (DATA + 4090, 16, BAD_ADDRESS),
            (DATA - 2, 4, BAD_ARGUMENT),
            (DATA, 0, BAD_ARGUMENT),
            (DATA, 257, BAD_ARGUMENT),
            (DATA, u64::MAX, BAD_ARGUMENT),
            (DATA + 64, 8, BAD_ARGUMENT),
        ] {
            if print(addr, len).status != expected {
                return Err(4);
            }
        }
        for _ in 1..16 {
            if print(text.as_ptr() as u64, 7).status != OK {
                return Err(5);
            }
        }
        if print(text.as_ptr() as u64, 7).status != LIMIT {
            return Err(6);
        }
        // Alterner appels légitimes et sélecteurs malformés pendant les IRQ réelles.
        let mut n = 0;
        while n < 4096 || word(4) == 0 {
            if call(0x1ffff, n, 0, 0).status != UNKNOWN_CALL
                || call(0x2_0001, 0, n, 0).status != BAD_VERSION
                || call(PROCESS_ID, 0, 0, n).value != p.value
            {
                return Err(7);
            }
            n += 1;
            if n % 256 == 0 {
                store(3, n);
            }
        }
        if wait(key ^ 1, OUT, 32).status != DENIED
            || wait(key, OUT + 1, 32).status != BAD_ARGUMENT
            || wait(key, OUT, 31).status != BAD_ARGUMENT
        {
            return Err(8);
        }
        store(511, 0x12345678);
        for addr in [0x400000, 0xffff_ffff_8000_0000, DATA + 4088, u64::MAX - 7] {
            if wait(key, addr, 32).status != BAD_ADDRESS || word(511) != 0x12345678 {
                return Err(9);
            }
        }
    }
    let mut info = WaitInfo {
        version: 0,
        size: 0,
        process: 0,
        kind: 0,
        code: 0,
    };
    if mode == 13 && wait(key, OUT, 32).status != BAD_ADDRESS {
        return Err(10);
    }
    let r = wait(key, (&raw mut info) as u64, WAIT_SIZE as u64);
    if r.status != OK
        || r.value != 32
        || info.version != VERSION
        || info.size != 32
        || info.process != target
        || info.kind != expected_kind
        || info.code != expected_code
    {
        return Err(11);
    }
    if wait(key, 0x800200, 32).status != DENIED {
        return Err(12);
    }
    Ok(mode)
}

// Sûreté : appelé uniquement par le démarrage utilisateur avec une pile ABI alignée.
#[unsafe(no_mangle)]
pub extern "C" fn nova_abi_probe() -> u64 {
    probe().unwrap_or_else(|n| 0x7000 + n)
}
