# Randomness and call restriction in the public register

[Français](appels-v0.25.3.md) · [Current register](registre.csv)

On 25 December 2026 the project owner decided to register these two calls at the `design` stage. They are public, but their form may still change before v0.30.0.

| Call | Register entry | Required right | Contract |
|---|---|---|---|
| `RANDOM_FILL` (`0x1007d`) | `services.entropy` | none | [Randomness](../alea-v0.25.1.en.md) |
| `SYSCALL_FILTER` (`0x1007e`) | `process.restrict` | none, the call can only restrict | [Filtering](../filtrage-v0.25.2.en.md) |

## Randomness open to every program

The `services.entropy` entry planned an IPC service guarded by the `crypto.random` right. The delivered call requires no right, by decision of the project owner. Denying randomness to a program would push it towards a weaker local generator.

Without a working hardware generator the call returns `REFUSED` and writes nothing. The implementation remains `partial`: no call reports the state of the sources.

## Call restriction

`process.restrict` is a new entry. A restriction is permanent, it extends to programs launched afterwards, and no call lifts it.

## Scope of the evidence

Qualification remains `not-run`: no public qualification campaign has taken place. Refusals by both calls were exercised under QEMU on x86_64 and AArch64, and never on a physical machine.

Catalogue snapshots, including `audit-cc4f800`, keep the original proposal. `process.restrict` sits at the end of the register because the network sheets cite fixed line numbers.
