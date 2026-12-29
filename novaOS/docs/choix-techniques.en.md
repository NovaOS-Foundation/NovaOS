# NovaOS technical choices

[Français](choix-techniques.md) · [Release order](reconciliation-v0300/jalon-prestable.en.md#release-order) · [Decision register, in French](reconciliation-v0300/decisions.md)

As of 29 December 2026. This page keeps the choices that guide the next releases, with their reasons. It describes work to be done, not shipped features.

- **Decided**: chosen by Théo.
- **Proposed**: the current design direction, to be confirmed when the work starts.
- **To be measured**: a starting number or an estimate, to be checked by tests.

A decided choice approves neither a PC trial nor a release.

## Limits and quotas

**Decided on 29 December 2026.** The kernel will no longer have a fixed ceiling for threads and channels. It will apply adjustable quotas.

| Resource | v0.26.11 | Decided rule |
|---|---|---|
| Threads in a program | 8 besides the first | Starting quota of 1,024, adjustable |
| Threads in the whole system | 32 | Depends on the PC’s memory |
| Channels created by a program | 4 | Starting quota of 1,024, adjustable |
| Channels in the whole system | 64 | Depends on the PC’s memory |

- **Per program and per account.** The administrator can change the quota of a given program without rebuilding the kernel.
- **System reserve.** A share stays free for logging in and stopping a program, even when an account has reached its quota.
- **Clean refusal.** Beyond the quota, the program receives an error and NovaOS carries on.

### Why quotas

Why quotas rather than no limit? Every thread and channel takes memory. Without a quota, a single faulty or malicious program could fill the memory and prevent anyone from stopping it.

### Why no fixed total

With a total of 1,024, three or four large programs would be enough to fill it.

### Measurements to make

- memory taken by each thread and channel;
- speed with 1,024 open channels;
- the scheduler, designed for 32 threads today, to be reworked and then measured up to 4,096.

Estimated needs, not measured: 4 to 8 threads for NovaWM, 200 to 500 threads for a system with a desktop, about 300 channels for 100 applications with three channels each.

## Seven general APIs before v0.32.0

**Order decided on 29 December 2026.** The first three come before networking, each with its own release and PC trial.

| Order | API | Stage | Why then |
|---|---|---|---|
| 1 | Limits and quotas | Before v0.27.0 | SSH and several sessions need more threads and channels |
| 2 | Shared memory | Before v0.27.0 | Large exchanges between programs, limited to 4,096 bytes per exchange |
| 3 | Threads for services, and floating point | Before v0.27.0 | Rust standard library and native compiler |
| 4 | Monotonic clock and timers | v0.27.0 | Network timeouts and retries |
| 5 | Grouped wait | v0.27.0 | Wait for several connections at once |
| 6 | Sender identity | v0.27.1 | Know which session makes a request |
| 7 | Launch with chosen rights | v0.28 or v0.29 | Launch an installed program, outside the catalogue |

### Why before v0.32.0

The pre-stable freezes the kernel’s public contracts. Changing the shape of rights or waits afterwards would force programs already compiled to be rebuilt. NovaWM will build on these APIs, but the graphical interface stays after v0.32.0.

### Proposed security rules

- **Shared memory.** Random addresses, strict rights, never executable, size frozen once granted, counted in the quota, erased before reuse.
- **Threads and floating point.** Registers saved, then cleared between programs.
- **Clock.** Limited precision for applications, to hinder timing attacks.
- **Grouped wait.** A program only waits on objects it holds a right to.
- **Sender identity.** The kernel attaches it to the message. The sender cannot choose it.
- **Launch.** No right inherited by default. The system call filter is set before the first instruction.

### Proposed ABI precautions

Reserve a range of system call numbers for display, give each right a type in one shared table, and keep press, release, device and time in the input format.

## Graphical interface

The graphical interface comes after v0.32.0.

### Isolation

**Proposed.**

1. **An application only talks to NovaWM.** It has no access to the screen, to other applications’ keys or to the graphics card.
2. **NovaWM does not touch the hardware.** It hands a final image to a separate screen service.
3. **The kernel has the last word.** Locking, password entry and the return to the console work even if NovaWM has failed or is compromised.

NovaOS will offer ordinary applications no global keyboard listening, no synthetic keystrokes sent to another application and no reading of the whole screen. Accessibility tools will have a separate right.

### Contract between NovaWM and applications

**Proposed.**

- validate dimensions received by message, bound every read and trust nothing written in the shared area;
- use random tokens for user gestures;
- keep the bar and security dialogs above applications;
- never let a slow application block NovaWM: it loses its own events and is told so;
- if NovaWM fails, lock the session and return the kernel console.

### Five display APIs

**Decided:** they wait for the graphical stage. **Proposed:** their content.

| API | Who receives it |
|---|---|
| Screen lease | The screen service only |
| Display pacing | The screen service, then NovaWM |
| Raw input | NovaWM only |
| Security keys and locking | Kept by the kernel |
| Graphics command queue | NovaGPU, applications later |

The screen prepared at boot does not signal the end of a frame. A timer will therefore set the pace until the first real graphics card driver. Processor drawing will only send the changed area: copying a full 1920 × 1080 image 60 times a second takes about 500 MB per second.

### Rust applications with windows

**Decided on 29 December 2026:** egui on NovaWM first, then winit.

- **Why egui first?** It asks little of the system: the Rust standard library, floating point, input, and a program that displays its shapes.
- **Why winit next?** It welcomes existing applications, but needs a NovaOS version, built mainly on the clock, grouped wait and shared memory.
- **softbuffer, proposed.** It displays a processor-drawn image in a winit window.
- **Compilation.** From a Mac, or on NovaOS with the v0.32.0 compiler.

### Order of the graphical stages

**Proposed:** input and mouse, screen service, NovaWM alone, two applications including a hostile one, NovaUI and text, egui then winit, and finally NovaGPU. Each stage is tried under QEMU, then on a PC with Théo’s approval.

## Other decided choices

### SSH and parallel sessions

**SSH ships with several parallel sessions.** Work remotely without closing the local session.

### Backup before networking

**Backup of accounts and files before networking.** Protect data before adding features. It stays encrypted and does not reopen a withdrawn access.

### Fuzzing

**Fuzzing of USB, networking and files.** These parts receive data from strangers. Criterion: 24 hours in a row without a defect for each part.

### ACLs before NFS

**ACLs before NFS.** File sharing needs finer rights than `chmod`.

### Wi-Fi and tethering

**Wi-Fi and tethering between the pre-stable and the first stable release.** Needed for daily use, without delaying v0.32.0.

### Processor power

**Processor power managed by the kernel alone.** Programs neither set nor read the frequency.

### Linux applications

**No direct Linux compatibility.** Linux applications will run in the hypervisor, after the first stable release.

### Command options

**Command options in English.** One form for every command, such as `fido --add`.

## Open points

- Write speed into the boot image on a real PC, which will tell whether processor drawing is smooth enough.
- Text engine and redistributable fonts for NovaUI.
- macOS and Windows compatibility: to be confirmed, the hypervisor could replace it.
- Exact place of Wi-Fi, tethering and full SSD encryption.
