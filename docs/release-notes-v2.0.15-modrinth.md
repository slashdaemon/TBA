**TBA 2 is here, and this is its first release on Modrinth.** We moved the pack from Fabric to
NeoForge 1.21.1 so it could include Create: trains, contraptions, copycat blocks and much more.

**Coming from TBA 1.x?** Make a **new instance** instead of updating: Fabric worlds, configs and mod
data don't carry over. Give the instance at least 6 GB of RAM (8 GB recommended).

**Playing on The Block Academy server?** The server runs 2.0.15. StreamCraft 0.43.0 and older versions
can't join each other, so update before joining.

### Added
- **StreamCraft 0.38.1 → 0.43.0: the StreamCraft Camera, Drone, CamPro and Remote.**
  - **Camera:** a block that streams the world from where it stands, with sound. Watch it on a
    Display Block, TV, laptop, tablet or phone. It keeps streaming while a Create contraption, train or
    Aeronautics ship carries it.
  - **Drone:** a flying camera that follows you (Chase, Overhead or Orbit).
  - **CamPro:** a camera you wear on your head that streams what you see.
  - **Remote:** opens any screen's settings from up to 64 blocks away, or pair it with one screen.
  - On the server, switching a camera's feed on needs a StreamCraft paid license or Server Plan. In
    single player cameras are free, and watching your own camera on your own screens never uses minutes.
  - The StreamCraft menu is reorganised: **Screen share**, **Cameras**, **Voice**, and **Web & YouTube**
    (was Streaming).
- **Vertical Slabs Compat: vertical slabs for modded slabs.** 421 new blocks: a vertical slab for every
  slab in the pack that didn't have one (Arts and Crafts, Excessive Building, Create, Macaw's Paths,
  Dusty Decorations, Fetzi's and a few more). They behave like the Enchanted Vertical Slabs ones you
  already have, which still cover the vanilla slabs. Requested in the community. Measured cost: about
  16 MB more memory per player, no change to server start or memory, no broken models. Details in
  `docs/vertical-slabs-compat.md`.

### Changed
- **Quieter footsteps.** Presence Footsteps' overall volume now starts at 15% instead of 70%.
  Note: a pack update resets this file, so your own setting returns to 15% after each update until we
  stop shipping it.

### Fixed
- **The tablet and phone no longer vanish from your hands** (or show the wrong way) with First-person
  Model and Punchy, both in the pack (StreamCraft 0.43.0).
- **The game no longer closes without a crash report** a moment after your screen or camera share
  stops (StreamCraft's video library; seen on Windows as `livekit_ffi.dll`).
- **Proximity voice no longer cuts out** when you travel fast together by elytra, boat or minecart.
- **Server backups work again.** Advanced Backups' size cap (5 GB) was smaller than one world backup
  (21 GB), so after each backup its clean-up step crashed and the mod refused every later backup
  until the next restart. The cap is now 50 GB, room for two full backups. Server only; nothing
  changes for players.

### Removed
- StreamCraft's Gesture Detection (Beta, off by default) is gone. If you used gesture diagnostics,
  you can delete `config/streamcraft/gesture-recordings`.

**Mods:** 185
