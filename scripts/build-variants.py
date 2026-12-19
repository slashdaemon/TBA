#!/usr/bin/env python3
"""
Build the TBA modpack files for both stores.

Since TBA 2.0.12 (StreamCraft 0.38.1) there is ONE pack per store: StreamCraft's store primary is a
universal jar carrying the Windows x64, Linux x64 and Mac Apple Silicon natives and picking its own
at runtime, so one .mrpack and one .zip work on every OS:
    dist/TBA-<version>.mrpack   (Modrinth, Prism, the server via mrpack4server)
    dist/TBA-<version>.zip      (CurseForge app)

Older StreamCraft versions shipped one jar per OS (native LiveKit FFI / JavaCV / JNA), and packwiz
pins one file per mod, so those registry entries still build one pack per platform:
    dist/TBA-<version>[-<platform>].{mrpack,zip}

Usage:
    python scripts/build-variants.py                       # build (universal, or all platforms)
    python scripts/build-variants.py --platform windows    # one platform (per-OS StreamCraft only)
    python scripts/build-variants.py --version 1.0.4       # override pack.toml
    python scripts/build-variants.py --streamcraft 0.38.1+mc1.21.1-neoforge
    python scripts/build-variants.py --stores modrinth     # .mrpack only (StreamCraft not on CurseForge yet)
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKWIZ = REPO_ROOT / "packwiz.exe"
STREAMCRAFT_TOML = REPO_ROOT / "mods" / "streamcraft-live.pw.toml"
PACK_TOML = REPO_ROOT / "pack.toml"
DIST = REPO_ROOT / "dist"

# Per-OS StreamCraft (before 0.38.1): Windows is canonical (no classifier in the file name), the other
# platforms get a suffix. A registry version with a "universal" entry builds one unsuffixed pack.
PLATFORMS = ["windows", "linux", "macos-arm64", "macos-x86_64"]
UNIVERSAL = "universal"


@dataclass(frozen=True)
class StreamCraftFile:
    """A registered StreamCraft artifact: the CurseForge file (cf_file_id) and/or the same file
    on Modrinth (mr_url + mr_filename + mr_sha512). The .zip always uses the CurseForge file; the
    .mrpack uses the Modrinth URL when registered (a CurseForge file would be bundled as an
    override jar, which Modrinth's review rejects)."""
    filename: str
    sha1: str
    cf_file_id: int | None = None
    mr_url: str | None = None
    mr_filename: str | None = None
    mr_sha512: str | None = None

    def __post_init__(self) -> None:
        if self.cf_file_id is None and self.mr_url is None:
            raise ValueError(f"StreamCraftFile {self.filename}: set cf_file_id and/or mr_url")


MR_SC_BASE = "https://cdn.modrinth.com/data/UUUunIAe/versions"


# Registry of StreamCraft files per version + platform.
#
# CurseForge mode (preferred — CurseForge-First Policy):
#   StreamCraftFile(filename=..., sha1=..., cf_file_id=NNNNNNN)
#
# Modrinth URL mode (fallback when CF approval is pending or unavailable):
#   StreamCraftFile(filename=..., sha1=..., mr_url="https://cdn.modrinth.com/...")
#   When using mr_url, mrpack4server needs `cdn.modrinth.com` in
#   whitelisted_domains (server-config.py update_modpack_info handles this).
#
# When CurseForge later approves a Modrinth-pinned version, swap the entry to
# cf_file_id mode so we're back on CF for downstream CurseForge App users.
STREAMCRAFT_REGISTRY: dict[str, dict[str, StreamCraftFile]] = {
    "0.6.2+mc1.21.1": {
        "windows": StreamCraftFile(
            filename="streamcraft-0.6.2+mc1.21.1.jar",
            sha1="681de053207181b5672da0cba78696fa71f58390",
            cf_file_id=7952947,
        ),
    },
    "0.7.26+mc1.21.1": {
        "windows": StreamCraftFile(
            filename="streamcraft-0.7.26+mc1.21.1.jar",
            sha1="69c5de6703750e88e0fffee9d74e0ad6cad141df",
            cf_file_id=7996534,
        ),
        "linux": StreamCraftFile(
            filename="streamcraft-0.7.26+mc1.21.1-linux.jar",
            sha1="e0b4e084263b54cdcffe49a6b7867a66f9746d72",
            cf_file_id=7996556,
        ),
        "macos-arm64": StreamCraftFile(
            filename="streamcraft-0.7.26+mc1.21.1-macos-arm64.jar",
            sha1="bdaae7d1b1097488326bbdb7ffda8dc409ffaa27",
            cf_file_id=7996538,
        ),
        "macos-x86_64": StreamCraftFile(
            filename="streamcraft-0.7.26+mc1.21.1-macos-x86_64.jar",
            sha1="3a85e944b38260ff573f7bef8da55f6229a5b65e",
            cf_file_id=7996545,
        ),
    },
    "0.8.25+mc1.21.1": {
        "windows": StreamCraftFile(
            filename="streamcraft-0.8.25+mc1.21.1.jar",
            sha1="b9dd7d132508566c2b3d1b0b1c42185941134b11",
            cf_file_id=8124065,
        ),
        "linux": StreamCraftFile(
            filename="streamcraft-0.8.25+mc1.21.1-linux.jar",
            sha1="701dc95e1d2080f5c48bd31841a8f4ae316bffcc",
            cf_file_id=8124066,
        ),
        "macos-arm64": StreamCraftFile(
            filename="streamcraft-0.8.25+mc1.21.1-macos-arm64.jar",
            sha1="92a93cb03065ab2af25e773d2257fde7832aa86d",
            cf_file_id=8124068,
        ),
        "macos-x86_64": StreamCraftFile(
            filename="streamcraft-0.8.25+mc1.21.1-macos-x86_64.jar",
            sha1="2fd599a4c75dd012ec8865c8d0543c5ee8d1b816",
            cf_file_id=8124069,
        ),
    },
    "0.33.0+mc1.21.1": {
        "windows": StreamCraftFile(
            filename="streamcraft-pc-0.33.0-mc1.21.1-cf.jar",
            sha1="46ecb6b729aaaa897eb3bc5b3b687cd25b044747",
            cf_file_id=9445720,
        ),
        "linux": StreamCraftFile(
            filename="streamcraft-linux-x64-0.33.0-mc1.21.1-cf.jar",
            sha1="dbaac0062767f6b785a4da44fa7b8f993040f950",
            cf_file_id=9445725,
        ),
        "macos-arm64": StreamCraftFile(
            filename="streamcraft-mac-arm64-0.33.0-mc1.21.1-cf.jar",
            sha1="fafabaadd496fb829b1006e345fe2c03f72f5d7a",
            cf_file_id=9445722,
        ),
        "macos-x86_64": StreamCraftFile(
            filename="streamcraft-mac-x64-0.33.0-mc1.21.1-cf.jar",
            sha1="da28b3e34cd22cd5465a8cd39fdf62b0ebb64142",
            cf_file_id=9445724,
        ),
    },
    # TBA 2.0.0+ runs NeoForge 1.21.1.
    # Modrinth version cD7cUqAn holds byte-identical copies (same sha1) of the CurseForge files.
    "0.33.0+mc1.21.1-neoforge": {
        "windows": StreamCraftFile(
            filename="streamcraft-pc-0.33.0-mc1.21.1-neoforge-cf.jar",
            sha1="4fbf6f367eb694afb430d95540c3e17c93346785",
            cf_file_id=9445871,
            mr_url=f"{MR_SC_BASE}/cD7cUqAn/streamcraft-pc-0.33.0%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-pc-0.33.0+mc1.21.1-neoforge.jar",
            mr_sha512="03135afe2139047d4aa3769cfe65e0b124a0092b4c885eb59bf81805a18ddf296affc1d90ad4a8831fc49aa55636cc0f9435eadf2fc29d85b2eaf5d3f83ba0ab",
        ),
        "linux": StreamCraftFile(
            filename="streamcraft-linux-x64-0.33.0-mc1.21.1-neoforge-cf.jar",
            sha1="727970610a4f553a3b2a13e1b0a89045f761c0cd",
            cf_file_id=9445875,
            mr_url=f"{MR_SC_BASE}/cD7cUqAn/streamcraft-linux-x64-0.33.0%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-linux-x64-0.33.0+mc1.21.1-neoforge.jar",
            mr_sha512="75abb72edfc037d22cfc7dc947ff11f315225ceab3ff401d4af7d0c6490ec9e31ba5556ebc95bf29fd33a59740cf3734b325e858a3345dae3d573c1d04a2df76",
        ),
        "macos-arm64": StreamCraftFile(
            filename="streamcraft-mac-arm64-0.33.0-mc1.21.1-neoforge-cf.jar",
            sha1="a2cf47f26c17856f9f2eafa07288c13ff7047b4f",
            cf_file_id=9445872,
            mr_url=f"{MR_SC_BASE}/cD7cUqAn/streamcraft-mac-arm64-0.33.0%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-mac-arm64-0.33.0+mc1.21.1-neoforge.jar",
            mr_sha512="484b270e7386febb540e5aac57593a07d4986feadbddbc4649b35025027669bca6147ed74d8411a20f801b28ca0da02e4b2b0207056b0573387f228132e5d39f",
        ),
        "macos-x86_64": StreamCraftFile(
            filename="streamcraft-mac-x64-0.33.0-mc1.21.1-neoforge-cf.jar",
            sha1="088f3d49e0fe81950be8f6c769015ee22f1782a5",
            cf_file_id=9445874,
            mr_url=f"{MR_SC_BASE}/cD7cUqAn/streamcraft-mac-x64-0.33.0%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-mac-x64-0.33.0+mc1.21.1-neoforge.jar",
            mr_sha512="be6af31149a3b845c8e10518a3dba3aa9321b2fb5f9fd1bcb85e83489d7c2091d5bf0bd12ac9b2a3d4ec43a938dfe36243f3af93691b2a1767f9029e11811196",
        ),
    },
    # Modrinth version NKljHEpr holds byte-identical copies (same sha1) of the CurseForge files.
    "0.34.1+mc1.21.1-neoforge": {
        "windows": StreamCraftFile(
            filename="streamcraft-pc-0.34.1-mc1.21.1-neoforge-cf.jar",
            sha1="940ba5d4357df9bc8fa7e1b8836ebcac9bbf468f",
            cf_file_id=9522886,
            mr_url=f"{MR_SC_BASE}/NKljHEpr/streamcraft-pc-0.34.1%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-pc-0.34.1+mc1.21.1-neoforge.jar",
            mr_sha512="88293e1fa913015b3589b621d299f767afa990223813fbf92e893dfc8d72e982a301f6fa08ea45533f0fb6de68471f9a1dec1f9c2cc76000aa0cad12eb6d68e9",
        ),
        "linux": StreamCraftFile(
            filename="streamcraft-linux-x64-0.34.1-mc1.21.1-neoforge-cf.jar",
            sha1="b564c05024e69d994937aef42381fbc19b803168",
            cf_file_id=9522890,
            mr_url=f"{MR_SC_BASE}/NKljHEpr/streamcraft-linux-x64-0.34.1%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-linux-x64-0.34.1+mc1.21.1-neoforge.jar",
            mr_sha512="cd4b2ded813207ed453fdcd9fba7e052a6d9e445d50225f3d6ba4d865cad9b7557c45d7c6b57daa6b77409e4bc57bc1e3a1c1668627c97b564f705121e0c3ec2",
        ),
        "macos-arm64": StreamCraftFile(
            filename="streamcraft-mac-arm64-0.34.1-mc1.21.1-neoforge-cf.jar",
            sha1="17b82c899860c2242abf13b08234abc8f1a816eb",
            cf_file_id=9522887,
            mr_url=f"{MR_SC_BASE}/NKljHEpr/streamcraft-mac-arm64-0.34.1%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-mac-arm64-0.34.1+mc1.21.1-neoforge.jar",
            mr_sha512="1927c501507bad370fcaa1663d7aa14a1db9cd1ddc994fa526dbbbbf4e636ae1e2809fc3718b56e26d7de84a437ccf3c1e403a97be4fbeb801050a13b5c56710",
        ),
        "macos-x86_64": StreamCraftFile(
            filename="streamcraft-mac-x64-0.34.1-mc1.21.1-neoforge-cf.jar",
            sha1="b2a99410b1bc02883a562f94b716fcf20af665ee",
            cf_file_id=9522888,
            mr_url=f"{MR_SC_BASE}/NKljHEpr/streamcraft-mac-x64-0.34.1%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-mac-x64-0.34.1+mc1.21.1-neoforge.jar",
            mr_sha512="08e14adda3d6b2bf02985267cebeb6a7e6749dad91fba6ad06a2ed8970330168c2fbabb584cd922b3cd50a871a5e6bb1923747c8df35d1c2f07a0b3e1593fb77",
        ),
    },
    # Includes the KitScreen Discover-crash fix (replaces the TBA-only 0.34.1-tba1 hotfix).
    # Modrinth version AZFztOiz holds byte-identical copies (same sha1) of the CurseForge files.
    "0.38.0+mc1.21.1-neoforge": {
        "windows": StreamCraftFile(
            filename="streamcraft-pc-0.38.0-mc1.21.1-neoforge-cf.jar",
            sha1="e9e388e3edee8f47bd70c89da5fad364b88226ba",
            cf_file_id=9712104,
            mr_url=f"{MR_SC_BASE}/AZFztOiz/streamcraft-pc-0.38.0%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-pc-0.38.0+mc1.21.1-neoforge.jar",
            mr_sha512="cf878be6967931e7f0cfe0810936350ae64da6b1b751baef6e4d9a3f707e8b74c1abaf43e80e0b87932d07ad187d40119c969e0c58c08aa530b47e3e52e7dfed",
        ),
        "linux": StreamCraftFile(
            filename="streamcraft-linux-x64-0.38.0-mc1.21.1-neoforge-cf.jar",
            sha1="5c6afe7a5c2928e2649340fd5aa2cc24d9da26d6",
            cf_file_id=9712108,
            mr_url=f"{MR_SC_BASE}/AZFztOiz/streamcraft-linux-x64-0.38.0%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-linux-x64-0.38.0+mc1.21.1-neoforge.jar",
            mr_sha512="4f53f6589580a9500af67875eff10dde2756f5dd481d9edc8a141ba180621e4be2736a02a9786ca115311bd688b9369c6ba604a33a6d13c525ac1f9fef572245",
        ),
        "macos-arm64": StreamCraftFile(
            filename="streamcraft-mac-arm64-0.38.0-mc1.21.1-neoforge-cf.jar",
            sha1="b1a759efc4e7d4e9b6f939b386508f9e141b8a14",
            cf_file_id=9712107,
            mr_url=f"{MR_SC_BASE}/AZFztOiz/streamcraft-mac-arm64-0.38.0%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-mac-arm64-0.38.0+mc1.21.1-neoforge.jar",
            mr_sha512="1bf972db1d13afb14f6a15d882b2f7b324088e8e9f0f6cbdd9e1a70979cd34c4782b9abebcc3159d7cc038dfc52d383ad984c4f62a0cd3ce237eccb252733161",
        ),
        "macos-x86_64": StreamCraftFile(
            filename="streamcraft-mac-x64-0.38.0-mc1.21.1-neoforge-cf.jar",
            sha1="4d2b1cd597bbdccd0f965c287551f51058486d39",
            cf_file_id=9712109,
            mr_url=f"{MR_SC_BASE}/AZFztOiz/streamcraft-mac-x64-0.38.0%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-mac-x64-0.38.0+mc1.21.1-neoforge.jar",
            mr_sha512="8abed778ba1b408ec638e81426940169c6de1ce020680c1932013949980302e8138bed4d3a1baf7baff0dae7e6b0fb6c3b03cc82bf786aa2aa54d37893e6cd6c",
        ),
    },
    # Universal jar (Windows x64 + Linux x64 + Mac Apple Silicon natives), the store PRIMARY on both
    # stores, byte-identical (same sha1). One TBA pack per store from here on (TBA 2.0.12).
    # Mac Intel / Linux arm64 have their own additional files (CF 9719366 / 9719365, same Modrinth
    # version); TBA does not ship them.
    "0.38.1+mc1.21.1-neoforge": {
        UNIVERSAL: StreamCraftFile(
            filename="streamcraft-0.38.1-mc1.21.1-neoforge-cf.jar",
            sha1="99039fe0f1b58f1f3ea8b7716661dbd9474daab0",
            cf_file_id=9719364,
            mr_url=f"{MR_SC_BASE}/aTjANHGG/streamcraft-0.38.1%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-0.38.1+mc1.21.1-neoforge.jar",
            mr_sha512="00fd42b5c180e7eb197f67f0dde8d56f46d2e08273cc7a92d2008dea6294c8334aed624225d34f4c5c23e4b232f3762d9aa26558ae4774be5845bb12256d106c",
        ),
    },
    # 0.43.1 (TBA 2.0.16): on both stores. CurseForge stores the jar as streamcraft-0.43.1-mc1.21.1-
    # neoforge.jar (it turns "+" into "-"); same bytes as Modrinth's (sha1 checked 2026-12-10).
    "0.46.0+mc1.21.1-neoforge": {
        UNIVERSAL: StreamCraftFile(
            filename="streamcraft-0.46.0-mc1.21.1-neoforge.jar",
            sha1="c459f518c242bdd572305c7c191d5ebd60fa3740",
            cf_file_id=10404721,
            mr_url=f"{MR_SC_BASE}/CgbvuOgX/streamcraft-0.46.0%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-0.46.0+mc1.21.1-neoforge.jar",
            mr_sha512="95e9a3d3ad68b8b30a180bb096822085e4a4665fbf6c72ae3984021e83a722c7044cd9bbc35d9b83980bf5c71b5dbb5eb1c2dbaf9cb8ded04a65ca02cbfd6c00",
        ),
    },
    "0.43.1+mc1.21.1-neoforge": {
        UNIVERSAL: StreamCraftFile(
            filename="streamcraft-0.43.1-mc1.21.1-neoforge.jar",
            sha1="49205bcc53bb384307ffeace941f580d316d4818",
            cf_file_id=10204265,
            mr_url=f"{MR_SC_BASE}/RZnzVE3x/streamcraft-0.43.1%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-0.43.1+mc1.21.1-neoforge.jar",
            mr_sha512="846b2053f2056e56f691e8ce0db83c12b4c79a7d4cf6aee5e2510c805c4540a97d8eccd62da00ebeac087f9073e48b815372591fbeac9ef4eb144786037d24fc",
        ),
    },
    # 0.43.0 (TBA 2.0.15): on Modrinth only so far. CurseForge has not approved the 1.21.1 NeoForge
    # file, so TBA builds with --stores modrinth. When CurseForge approves it, add cf_file_id (and its
    # filename/sha1 if the CurseForge jar differs) and build the .zip. No 0.39.0 entry: it never
    # cleared CurseForge and TBA went from 0.38.1 straight to 0.43.0.
    "0.43.0+mc1.21.1-neoforge": {
        UNIVERSAL: StreamCraftFile(
            filename="streamcraft-0.43.0+mc1.21.1-neoforge.jar",
            sha1="5a199f19305cf4641efe67af93d2f891d58e5229",
            mr_url=f"{MR_SC_BASE}/QW8ZaezH/streamcraft-0.43.0%2Bmc1.21.1-neoforge.jar",
            mr_filename="streamcraft-0.43.0+mc1.21.1-neoforge.jar",
            mr_sha512="d28bfe38366327151af325d234569246d48f04c822b3dd0e5f0d676c5265d750e4c9220d23bd889a20301f2569e810e592534a7f1bab328cbd5f6031af914ff4",
        ),
    },
}


def read_pack_version() -> str:
    for line in PACK_TOML.read_text(encoding="utf-8").splitlines():
        if line.startswith("version"):
            return line.split("=", 1)[1].strip().strip('"')
    raise RuntimeError("Could not parse version from pack.toml")


def read_current_streamcraft_version() -> str:
    """Infer the StreamCraft version currently pinned in mods/streamcraft-live.pw.toml.

    Returns the registry key (e.g., '0.6.2+mc1.21.1') by matching the filename.
    """
    text = STREAMCRAFT_TOML.read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("filename"):
            filename = line.split("=", 1)[1].strip().strip('"')
            for key, variants in STREAMCRAFT_REGISTRY.items():
                for v in variants.values():
                    if v.filename == filename:
                        return key
    raise RuntimeError(
        f"Cannot infer StreamCraft version from {STREAMCRAFT_TOML}. "
        "Pass --streamcraft <version> explicitly."
    )


def write_streamcraft_toml(file: StreamCraftFile, store: str = "curseforge") -> None:
    """store="curseforge": CurseForge metadata (the .zip, and the canonical pack).
    store="modrinth": the Modrinth URL when registered, else falls back to CurseForge."""
    if store == "modrinth" and file.mr_url is not None and file.mr_sha512 is not None:
        body = f'''name = "StreamCraft Live"
filename = "{file.mr_filename or file.filename}"
side = "both"

[download]
url = "{file.mr_url}"
hash-format = "sha512"
hash = "{file.mr_sha512}"
'''
    elif file.cf_file_id is not None:
        body = f'''name = "StreamCraft Live"
filename = "{file.filename}"
side = "both"

[download]
hash-format = "sha1"
hash = "{file.sha1}"
mode = "metadata:curseforge"

[update]
[update.curseforge]
file-id = {file.cf_file_id}
project-id = 1451729
'''
    else:
        body = f'''name = "StreamCraft Live"
filename = "{file.filename}"
side = "both"

[download]
hash-format = "sha1"
hash = "{file.sha1}"
url = "{file.mr_url}"
'''
    STREAMCRAFT_TOML.write_text(body, encoding="utf-8")


def run(cmd: list[str]) -> None:
    print(f"  $ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise RuntimeError(f"Command failed: {' '.join(cmd)}")


# Per-store source layers (same mechanism as TBS-client's scripts/publish.py).
# The canonical pack is CurseForge-first. Each store's export overlays its own layer, mirroring
# the pack layout, so every entry is a store reference instead of a bundled file:
#   scripts/cf-sources/  hand-made CurseForge entries for the few Modrinth-canonical files
#   scripts/mr-sources/  Modrinth entries for every CurseForge file, generated by
#                        scripts/sync-mr-sources.py (must be current; checked before building)
# CurseForge rejects bundled jars of CurseForge-hosted projects; Modrinth rejects bundled files
# that are on Modrinth or that we have no right to redistribute. Entries in *_EXCLUDED are left
# out of that store's export: files on neither store whose licence forbids redistribution.
CF_SOURCES = REPO_ROOT / "scripts" / "cf-sources"
MR_SOURCES = REPO_ROOT / "scripts" / "mr-sources"
CF_EXCLUDED = {
    "resourcepacks/unobtrusive-weather.pw.toml": "Modrinth-only, All Rights Reserved",
    # CurseForge rejected TBA 2.0.16 for bundling it (not on its approved Non-CurseForge list).
    # Swap the raw jar for the store-hosted SlashGuard once CurseForge and Modrinth serve it.
    "mods/fonthintguard-1.0.0-neoforge-1.21.1.jar": "Font Hinting Guard raw jar, not on CurseForge's approved Non-CurseForge list",
}
MR_EXCLUDED: dict[str, str] = {}
LAYERS = {
    "curseforge": (CF_SOURCES, CF_EXCLUDED),
    "modrinth": (MR_SOURCES, MR_EXCLUDED),
}


def check_layers() -> None:
    """Fail before touching the pack: orphan swaps, unknown exclusions, stale Modrinth layer."""
    problems = []
    for store, (src_dir, excluded) in LAYERS.items():
        for src in sorted(src_dir.rglob("*.pw.toml")) if src_dir.exists() else []:
            rel = src.relative_to(src_dir).as_posix()
            if not (REPO_ROOT / rel).exists():
                problems.append(f"orphan {store} swap {src.relative_to(REPO_ROOT).as_posix()} "
                                f"(no canonical {rel}): delete it or restore the entry")
        for rel in excluded:
            if not (REPO_ROOT / rel).exists():
                problems.append(f"{store} exclusion {rel} has no canonical entry")
    r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync-mr-sources.py"), "--check"],
                       cwd=REPO_ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        problems.append("Modrinth layer out of date (run: py -3 scripts/sync-mr-sources.py):\n      "
                        + r.stdout.strip().replace("\n", "\n      "))
    if problems:
        raise SystemExit("ERR: store layer problem(s):\n  " + "\n  ".join(problems))


def export_for_store(store: str) -> None:
    """Overlay the store's layer, export, then restore the canonical pack (even on failure)."""
    src_dir, excluded = LAYERS[store]
    saved: dict[Path, bytes | None] = {}
    try:
        for rel in excluded:
            canon = REPO_ROOT / rel
            saved[canon] = canon.read_bytes()
            canon.unlink()
        swaps = sorted(src_dir.rglob("*.pw.toml")) if src_dir.exists() else []
        for src in swaps:
            canon = REPO_ROOT / src.relative_to(src_dir)
            if canon in saved:
                continue
            saved[canon] = canon.read_bytes()
            shutil.copyfile(src, canon)
        print(f"  ({store}: {len(swaps)} swapped, {len(excluded)} excluded)")
        run([str(PACKWIZ), "refresh"])
        run([str(PACKWIZ), store, "export"])
    finally:
        for canon, data in saved.items():
            if data is not None:
                canon.write_bytes(data)
        run([str(PACKWIZ), "refresh"])


STORE_EXT = {"modrinth": "mrpack", "curseforge": "zip"}


def suffix_for(platform: str) -> str:
    return "" if platform in ("windows", UNIVERSAL) else f"-{platform}"


def build_one(platform: str, pack_version: str, sc_version: str, stores: list[str]) -> None:
    if platform not in STREAMCRAFT_REGISTRY[sc_version]:
        raise RuntimeError(
            f"StreamCraft {sc_version} has no '{platform}' variant in the registry. "
            f"Available: {sorted(STREAMCRAFT_REGISTRY[sc_version])}"
        )

    suffix = suffix_for(platform)
    sc_file = STREAMCRAFT_REGISTRY[sc_version][platform]

    print(f"\n=== Building {platform} (StreamCraft {sc_file.filename}) ===")
    DIST.mkdir(exist_ok=True)
    for store in stores:
        write_streamcraft_toml(sc_file, store)
        export_for_store(store)
        # Packwiz writes <pack-name>-<version>.<ext> to repo root.
        ext = STORE_EXT[store]
        dst = DIST / f"TBA-{pack_version}{suffix}.{ext}"
        shutil.move(str(REPO_ROOT / f"TBA-{pack_version}.{ext}"), str(dst))
        print(f"  -> {dst.name}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--platform",
        choices=PLATFORMS,
        help="Build only this platform (per-OS StreamCraft versions only; default: all four).",
    )
    parser.add_argument(
        "--version",
        help="Override pack version (default: read from pack.toml).",
    )
    parser.add_argument(
        "--streamcraft",
        help="StreamCraft registry key (e.g., '0.7.26+mc1.21.1'). "
             "Default: infer from current mods/streamcraft-live.pw.toml.",
    )
    parser.add_argument(
        "--stores",
        choices=["both", "modrinth"],
        default="both",
        help="'modrinth' builds only the .mrpack (Modrinth, Prism, the server), for a StreamCraft "
             "version CurseForge has not approved yet. Default: both.",
    )
    args = parser.parse_args()
    stores = ["modrinth", "curseforge"] if args.stores == "both" else ["modrinth"]

    if not PACKWIZ.exists():
        print(f"error: {PACKWIZ} not found", file=sys.stderr)
        return 1

    pack_version = args.version or read_pack_version()
    sc_version = args.streamcraft or read_current_streamcraft_version()

    if sc_version not in STREAMCRAFT_REGISTRY:
        print(
            f"error: StreamCraft '{sc_version}' not in registry. "
            f"Known: {sorted(STREAMCRAFT_REGISTRY)}",
            file=sys.stderr,
        )
        return 1

    if UNIVERSAL in STREAMCRAFT_REGISTRY[sc_version]:
        if args.platform:
            print(f"error: StreamCraft {sc_version} is one universal jar; there are no per-platform packs",
                  file=sys.stderr)
            return 1
        platforms = [UNIVERSAL]
    else:
        platforms = [args.platform] if args.platform else PLATFORMS
    if "curseforge" in stores:
        no_cf = [p for p in platforms if p in STREAMCRAFT_REGISTRY[sc_version]
                 and STREAMCRAFT_REGISTRY[sc_version][p].cf_file_id is None]
        if no_cf:
            print(f"error: StreamCraft {sc_version} has no CurseForge file ({', '.join(no_cf)}): "
                  "CurseForge hasn't approved it, so the .zip would bundle the jar. "
                  "Build with --stores modrinth.", file=sys.stderr)
            return 1
    # Skip platforms missing from this StreamCraft version's registry, with a warning.
    available = []
    for p in platforms:
        if p in STREAMCRAFT_REGISTRY[sc_version]:
            available.append(p)
        else:
            print(f"warn: skipping {p} (no StreamCraft {sc_version} file registered)")
    if not available:
        print("error: no platforms to build", file=sys.stderr)
        return 1

    print(f"Pack version:       {pack_version}")
    print(f"StreamCraft:        {sc_version}")
    print(f"Platforms to build: {', '.join(available)}")
    print(f"Stores:             {', '.join(stores)}")

    check_layers()
    if platforms == [UNIVERSAL]:
        # Per-OS files of this version from an earlier build would shadow the single pack
        # (update-pack and the testkit prefer "-linux" etc. when present).
        for p in PLATFORMS[1:]:
            for ext in ("mrpack", "zip"):
                stale = DIST / f"TBA-{pack_version}-{p}.{ext}"
                if stale.exists():
                    stale.unlink()
                    print(f"  removed stale per-OS build {stale.name}")
    original_toml = STREAMCRAFT_TOML.read_text(encoding="utf-8")
    try:
        for platform in available:
            build_one(platform, pack_version, sc_version, stores)
    finally:
        STREAMCRAFT_TOML.write_text(original_toml, encoding="utf-8")
        run([str(PACKWIZ), "refresh"])
        print(f"\nRestored {STREAMCRAFT_TOML.name} to original.")

    # Store-compliance gate over everything just built.
    built = [DIST / f"TBA-{pack_version}{suffix_for(p)}.{ext}"
             for p in available for ext in (STORE_EXT[s] for s in stores)]
    gate = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "audit-artifacts.py"),
                           *map(str, built)], cwd=REPO_ROOT)
    if gate.returncode != 0:
        print("\nERROR: artifact gate failed; do not publish these files.", file=sys.stderr)
        return 1
    print(f"\nDone. Artifacts in {DIST}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
