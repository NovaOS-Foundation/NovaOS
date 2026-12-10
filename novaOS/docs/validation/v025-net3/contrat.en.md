# Ethernet v0.25.0 · lot 3 · private lab contract

[Français](contrat.md) · [Results](README.en.md)

## Boundary

The explicit `ethernet-net3-ram` profile retains the historical BAIL control then runs four station, driver and peer groups. Each group has separate address spaces, directional channels and one call capability per role. The kernel binds each role to the process, node and SEND right. It checks generation on every call and refuses calls after closure or death. Lab capabilities grant no Live access. No model descriptor address is dereferenced.

The integrator owns the [guest dialogue](../../../tests/ethernet_pci/net2/courtier.rs), station and peer. The driver uses NovaDrivers Port and checked actor calls. The station executes pinned NovaNet modules. The kernel reuses the IPC domain lease, PORTAL access checks, departure event, private frame allocator and ring plan validation. Variable frame states are specific to this profile. Physical paths and public contracts do not expose this extension.

## Frame path

1. The station deposits expected contents under its own authority and sends bytes to the driver by IPC. The driver filters locally before proposing TX.
2. The kernel checks the deposit, generation, absolute sequence, fragment, geometry and descriptor. It keeps bytes and descriptor in its frame. The peer channel signals readiness and lengths. The peer must fetch bytes through the broker.
3. The peer reads the proposal, checks the descriptor, models Intel DD or the ALX consumer and announces return length. The broker reconstructs expected fields. The driver consumes completion, checks local credit and acknowledges it to the kernel. A completed TX may have zero return bytes.
4. If there is a response the driver offers an RX loan. The kernel checks position and retains the descriptor. The peer checks the offer then deposits completion and bytes. The driver retrieves them, validates through Port, acknowledges the loan and sends bytes to the station.
5. The kernel compares station-confirmed delivery with the peer response before advancing. Its workload digest must match all three roles and the Python reader. The first 46 frames are also individually compared at all three user points.

The peer is a guest fixture process representing device events. It establishes no hardware observation. The IRQ supplied to the driver decoder is synthetic. The dialogue exercises network modules and port calls without starting the full daemon suite.

## Bounds and refusals

The private 128-byte message carries up to 80 data bytes per fragment. One ordered transaction fits a 4 KiB frame with two distinct areas, descriptors and generation marker. The broker rejects out-of-profile lengths (60 to 1,514 bytes excluding FCS for a frame), overflow, gaps, repeats, role confusion and field mismatches. The 256 ring indices wrap while absolute sequence advances. The single transaction window, lab addresses, two retention slots and sample sizes are fixed test choices. More concurrency requires a resource-sized loan ledger and qualification of completion orders. These choices define no server limit.

Guest assertions exercise refusal of a stale generation, station closure, incorrect descriptor and contents, premature closure and duplicate TX acknowledgement. Output copy failure after transition makes the lease uncertain. Group termination precludes release unless the driver finished normal closure.

Before transmission 27 the peer signals link loss with no outstanding loan. Port reports link down and refuses submission. A broker proposal also fails. After recovery notification and a new active sample, transmission succeeds in the same generation. This transition falls in the first timed 16-byte batch. Physical loss with transactions outstanding, actual PHY renegotiation and multi-interface failover remain unproven.

## Withdrawal

- Generations 10 TGP and 11 ALX settle all 410 TX credits and 404 RX loans. Port withdraws, the broker closes and further calls fail. After exit and rights checks the frame is cleared and returned.
- Generations 12 TGP and 13 ALX repeat the path then issue a 411th proposal read by the peer without completion and an RX loan without return. A receive actually expires after two ticks. The driver deliberately exits with code 8 after the measurement barrier without retiring the port or certifying drainage. The extra proposal is outside settled counts.
- In all four cases, after driver exit is collected, station and peer actually retry the portal and their old IPC receive. The kernel requires REVOKED and DENIED respectively. For both uncertain exits it compares the entire frame with a pre-death copy, keeps the frame and lease ledger until VM shutdown and checks mapping exclusion on subsequent launch. Seven historical retentions are separate.

Retention involves real guest kernel frames. Each represents two logical resources. Keeping it proves neither physical confinement nor PCIe transaction termination. No hardware reset, uncertain frame reuse or abrupt asynchronous driver termination was exercised.
