# Vertical Slabs Compat in TBA

Added for TBA 2.0.14 after a member request and a test. This page records what the mod does, why it
ships untrimmed, and the measurements behind the decision.

## What it is

- **Vertical Slabs Compat** (CurseForge `vertical-slabs-compat`, project 724387; NeoForge 1.21.1
  build 4.0, file 9484915) by MehVahdJukaar, the Every Compat author. Requires Moonlight Lib, which
  TBA already has. Licence: All Rights Reserved / Supplementaries Team License: store reference only,
  never bundled (it is on both CurseForge and Modrinth, so both exports reference it).
- At startup it finds every `SlabBlock` whose name maps to a parent block and registers a vertical
  slab for it, unless one already exists. With Enchanted Vertical Slabs (`evs`) installed and Quark
  absent, its blocks use Enchanted Vertical Slabs' block class, so they behave like the vertical slabs
  players already have.
- It registers before Every Compat's modules, so it does not make vertical slabs of Every Compat's
  generated blocks.

## What TBA ships: the stock mod, no trimming

Unlike Every Compat, this mod **cannot be trimmed**. Its only config option
(`v_slab_compat-common.toml`, `[general] blacklist`) hides a mod's vertical slabs from the creative
tab; the blocks are still registered and craftable. The only registration-level exclusions are
hard-coded (SecurityCraft, Better End, Better Nether). The source was read to confirm this
(`VSC.registerVerticalSlabs`, `CutBlockTypeRegistry.detectTypeFromBlock`, branch `1.21.1` of
`MehVahdJukaar/vertical_slab_compat`). The cost turned out small enough that trimming isn't needed.

Generated blocks in TBA 2.0.13 + this mod: **421**, all `v_slab_compat:<namespace>/<name>_vertical_slab`.

| Source mod | Vertical slabs |
|---|---|
| Arts and Crafts | 128 |
| Excessive Building | 101 |
| Create | 72 |
| Macaw's Paths and Pavings | 52 |
| Dusty Decorations | 25 |
| Fetzi's Asian Decoration | 16 |
| Meadow | 7 |
| Supplementaries, Macaw's Roofs | 5 each |
| Vinery, Macaw's Lights and Lamps | 4 each |
| Beach Party | 2 |

The 59 vanilla slab types are skipped: Enchanted Vertical Slabs already has them.

### Rules that come with it

- **It changes which blocks exist**, like adding any block mod: client and server must match, so it
  ships only in a pack release.
- **Removing it later turns placed vertical slabs into air.** Treat it as permanent once players build
  with it.
- **New slab mods add blocks automatically.** After adding a mod with slabs, expect more vertical
  slabs; check the client log for model errors.

## Test (2026-12-01)

Laptop `theblockacademy` (32 GB, Windows), packs built from TBA 2.0.13 as-is (**base**) and with this
mod (**vsc**). Scripts and raw results: `files/vertical-slabs-bench/`.

### Block count

Moonlight's `extra_debug` dump listed 480 slab types (`cut_block_type.txt`). Each was probed over
RCON with `/give` on the vsc server: 421 registered, the 59 vanilla ones not (`check.py`,
`vsc_registered.txt`).

### Server (dedicated, mrpack4server)

| | base | vsc |
|---|---|---|
| ModernFix "Dedicated server took" (warm boots) | 35.1–39.9 s | 28.9–30.2 s |
| Idle heap after GC | 1,670–1,682 MB | 1,662–1,665 MB |
| ERROR lines in server log | 28 | 28 |

No server cost. The boot difference is noise (vsc was not slower).

### Client (Prism, launched to the title screen, measured 60 s after "Game took")

| | base | vsc |
|---|---|---|
| ModernFix "Game took" | 129.4 s (136.4 s in a second run) | 161.8 s |
| Heap used after `GC.run` | 3,159 MB | 3,175 MB |
| Metaspace | 326 MB | 330 MB |
| Private memory | 8,374 MB | 7,915 MB |
| Failed models | 94 | 94 (identical set) |

- **Memory: +16 MB heap.** Private memory was lower for vsc (heap sizing noise). The mod only
  generates blockstate/model JSON that points at existing textures (generated in 0.24 s), so there are no
  new textures to stitch, which is where Every Compat's cost came from.
- **No broken models.** The 94 failures in both builds are the known resource-pack leaf models
  (`afc`, `tfc`, `twilightforest`), unrelated to this mod. The only new log lines are two Amendments
  warnings about Excessive Building sign materials (`ancient`, `wintergreen`), cosmetic.
- **Startup: +32 s in one sample.** Only one complete vsc launch, so this may be noise; watch it in
  the release testkit run.

### Caveats

- **One clean client pair.** Other rounds were spoiled by the test harness (a client that didn't stop,
  a log file locked by Crash Assistant's helper process), not by the mod.
- **No in-world measurement.** Server + client no longer fit in the laptop's free RAM (about 11.8 GB at
  idle, with IntelliJ and a second signed-in account), and the sampler's low-memory guard stopped those
  rounds. Every Compat's measured cost showed up at the title screen too, so the title-screen
  numbers are the relevant ones.

### Decision

Ship untrimmed. +16 MB client heap, no server cost, no broken models, for 421 vertical slabs.

## Re-running

`files/vertical-slabs-bench/`: `setup.py servers|clients` builds the laptop server folders, scheduled
tasks and Prism instances from `TBA-<v>-{base,vsc}.mrpack` in a worktree; `sampler.py` runs in the
laptop's interactive session (scheduled task with `/IT`); `bench.py` (server + client rounds, needs
about 20 GB free RAM) or `clientbench.py` (client-only rounds); `check.py` (block-count probe over
RCON). Same caveats as the Every Compat bench: run it on the laptop, never on the business PC, and take a
fleet lease.
