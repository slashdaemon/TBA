"""Set up the vertical-slabs-compat A/B bench on the laptop.
   py -3 setup.py servers   -> bench-srv-<b> folders + TKSRV<b> scheduled tasks
   py -3 setup.py clients   -> Prism instances TBA-2.0.13-<b> via testkit
"""
import re, subprocess, sys, zipfile, tempfile, os
from pathlib import Path
sys.path.insert(0, r"C:\Users\slash\Projects\LocalServer\scripts")
import testkit as t
t.TBA_ROOT = Path(r"C:\Users\slash\Projects\vsc-bench")
FLEET = ["bash", r"C:\Users\slash\Projects\fleet\bin\fleet"]
BUILDS = ["base", "vsc"]
VER = "2.0.13"
DEAD = "http\\://127.0.0.1\\:9/api/streamcraft"
PROPS = Path(r"C:\Users\slash\Projects\TBA\docs\files\every-compat-bench\bench-server.properties")
JAVA = r"C:\Users\slash\AppData\Roaming\PrismLauncher\java\java-runtime-delta\bin\java.exe"

def fx(*a, check=True):
    r = subprocess.run(FLEET + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(r.stdout[-1500:], r.stderr[-800:])
    if check and r.returncode: raise SystemExit(f"fleet {a[0]} failed")
    return r

def servers():
    tmp = Path(tempfile.mkdtemp(prefix="vscsrv"))
    for b in BUILDS:
        d = tmp / b; d.mkdir()
        src = t.TBA_ROOT / "dist" / f"TBA-{VER}-{b}.mrpack"
        n = 0
        with zipfile.ZipFile(src) as zin, zipfile.ZipFile(d / "local.mrpack", "w", zipfile.ZIP_DEFLATED) as zout:
            for e in zin.infolist():
                data = zin.read(e)
                if e.filename.endswith("config/streamcraft/config.properties"):
                    data = re.sub(rb"(?m)^api_url=.*$", b"api_url=" + DEAD.encode(), data); n += 1
                zout.writestr(e, data)
        assert n, "no streamcraft config to patch"
        (d / "eula.txt").write_text("eula=true\n")
        (d / "server.properties").write_text(PROPS.read_text().replace("motd=TBA bench", f"motd=TBA bench {b}"))
        (d / "start.cmd").write_text(
            "@echo off\r\ncd /d %~dp0\r\nif not exist logs mkdir logs\r\n"
            "set STREAMCRAFT_API_URL=http://127.0.0.1:9/api/streamcraft\r\n"
            f'"{JAVA}" -Dbench={b} -Xms2G -Xmx6G -jar mrpack4server.jar nogui > logs\\server-console.log 2>&1\r\n')
        import shutil
        shutil.copy2(r"C:\Users\slash\Projects\LocalServer\mrpack4server.jar", d / "mrpack4server.jar")
        rdir = f"C:/Users/slash/bench-srv-{b}"
        fx("exec", "laptop", "--", f"New-Item -ItemType Directory -Force '{rdir}' | Out-Null")
        for f in d.iterdir():
            fx("put", "laptop", str(f), f"{rdir}/{f.name}")
        fx("exec", "laptop", "--",
           f"schtasks /Create /F /TN TKSRV{b} /SC ONCE /ST 23:59 /RL LIMITED /IT /TR 'cmd /c C:\\Users\\slash\\bench-srv-{b}\\start.cmd'")

def clients():
    for b in BUILDS:
        t.tba_install(f"{VER}-{b}", "laptop", True)

{"servers": servers, "clients": clients}[sys.argv[1]]()
