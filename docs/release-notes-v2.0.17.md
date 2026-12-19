Players can switch their own gamemode again, nobody logs in under the floor any more, StreamCraft
moves to 0.46.0, and the shader list is trimmed and updated.

**Everyone should update, and the server updates at the same time.** Players on older StreamCraft
versions can still join and hear players on 0.46.0, but update to get the fixes.

### Added
- **Switch your own gamemode:** `/gamemode creative`, `/gamemode survival` and `/gamemode spectator`
  work for every player again (Core Curriculum 0.2.5 → 0.2.6). Spectator flies through blocks, which
  also gets you out if you're ever stuck. Changing another player's gamemode is still for admins only,
  and you're back in creative each time you join the server.

### Fixed
- **No more logging in under the floor.** If you logged out while sitting on a couch or chair, you
  could log back in inside the floor and fall through to the space underneath. Now you're put back on
  top (Core Curriculum 0.2.6).

### Updated
- **StreamCraft 0.43.1 → 0.46.0:**
  - **Cameras, drones and CamPros keep streaming with a shader pack on** (they used to pause). Viewers
    get a vanilla-looking picture by default; turn on **Shaded camera feeds** in StreamCraft's
    settings to send the pack's look.
  - **Cameras send 30 frames a second** instead of 15.
  - **Screens stay bright under Solas** instead of being lit like a wall.
  - **Smoother proximity voice** that stays close to real time, with no gap when your mic starts.
  - **Fixed:** a paired Remote no longer also opens the chest or door you're looking at.
  - A newer streaming engine underneath (LiveKit 0.12 → 0.18).
- **Shaders:** six packs, all updated: Solas 3.9 (still preselected), Complementary Reimagined and
  Unbound r5.10.1, Photon v1.4, BSL 10.1.1 and Eclipse. Removed: ARTShade, Mello, Miniature, Alpha
  Piscium, I Like Vanilla and Modern PSX. Shaders still ship off; turn them on in Video Settings →
  Shader Packs. On a Mac, pick BSL: Solas still doesn't run on macOS.
- **Euphoria Patches 1.10.5 → 1.11.7**, the version made for Complementary r5.10.1.

### Removed
- **Font Hinting Guard.** The pack contains no TrueType fonts; the guard only protected against
  fonts in resource packs you add yourself or that another server sends. It returns as SlashGuard,
  its successor, once that is listed on CurseForge and Modrinth.

**Mods:** 184
