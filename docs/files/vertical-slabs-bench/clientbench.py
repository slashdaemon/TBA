"""Client-only A/B on the laptop: launch to title screen, settle, measure, stop.
   py -3 clientbench.py <round> <b1,b2>
"""
import json, re, subprocess, sys, time
from pathlib import Path
LAPTOP = "slash@100.111.19.52"
OUT = Path(__file__).resolve().parent / "results"; OUT.mkdir(exist_ok=True)
PYW = r"C:\Users\slash\AppData\Local\Programs\Python\Python312\pythonw.exe"

def rssh(cmd, timeout=120):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", LAPTOP, cmd], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)

def ps(script, timeout=120):
    import base64
    enc = base64.b64encode(script.encode("utf-16le")).decode()
    return rssh(f"powershell -NoProfile -EncodedCommand {enc}", timeout).stdout

def log(b): return rf"C:\Users\slash\AppData\Roaming\PrismLauncher\instances\TBA-2.0.13-{b}\minecraft\logs\latest.log"

def kill_clients():
    ps("Get-CimInstance Win32_Process | ? { $_.Name -eq 'javaw.exe' -and $_.CommandLine -match 'TBA-2.0.13-' } | "
       "% { Stop-Process -Id $_.ProcessId -Force }; Start-Sleep 8")

def run(b, n):
    tag = f"cli-{b}-{n}"
    kill_clients()
    if "STILL" in ps(f"Remove-Item '{log(b)}' -EA SilentlyContinue; if (Test-Path '{log(b)}') {{ 'STILL' }}"):
        return {"error": "old log still present"}
    ps(f"Remove-Item '{log(b)}' -EA SilentlyContinue; "
       f"schtasks /Create /F /TN TKCLI /SC ONCE /ST 23:59 /RL LIMITED /IT /TR '{PYW} C:\\Users\\slash\\tk\\drive.py --instance TBA-2.0.13-{b} launch' | Out-Null; "
       "schtasks /Run /TN TKCLI | Out-Null")
    kills = lambda: ps(r"(Select-String -Path C:\Users\slash\tk\bench-vsc\sampler.log -Pattern KILL).Count").strip()
    k0 = kills()
    t0 = time.time(); started = None
    while time.time() - t0 < 600:
        time.sleep(10)
        txt = ps(f"if (Test-Path '{log(b)}') {{ Select-String -Path '{log(b)}' -Pattern 'Game took|---- Minecraft Crash' | % {{ $_.Line }} }}")
        if "Crash" in txt: return {"error": "crash", "txt": txt[-500:]}
        m = re.search(r"Game took ([\d.]+) seconds", txt)
        if m: started = float(m.group(1)); break
        if kills() != k0:
            return {"error": "sampler low-memory kill"}
    if started is None: return {"error": "no title screen in 600 s"}
    time.sleep(60)  # settle on the title screen
    ps(rf"New-Item -ItemType File -Force C:\Users\slash\tk\bench-vsc\measure-{tag}.txt | Out-Null")
    res = None
    for _ in range(40):
        time.sleep(5)
        r = ps(rf"if (Test-Path C:\Users\slash\tk\bench-vsc\{tag}.json) {{ Get-Content -Raw C:\Users\slash\tk\bench-vsc\{tag}.json }}")
        if r.strip().startswith("{"): res = json.loads(r); break
    errs = ps(f"$l='{log(b)}'; (Select-String -Path $l -Pattern '/ERROR\\]').Count; '---'; "
              f"Select-String -Path $l -Pattern 'v_slab_compat|could not be loaded|vertical_slab' | "
              "Where-Object { $_.Line -match 'ERROR|WARN|could not' } | Select -First 40 | % { $_.Line.Substring(0,[Math]::Min(300,$_.Line.Length)) }")
    kill_clients()
    out ={"tag": tag, "startup_s": started, "measure": res, "errors": errs}
    (OUT / f"{tag}.json").write_text(json.dumps(out, indent=1))
    c = (res or {}).get("client", {})
    print(tag, "startup", started, "heap_used", c.get("heap_used_mb"), "private", c.get("private_mb"),
          "avail", (res or {}).get("avail_mb"), "errors", errs.split("---")[0].strip(), flush=True)
    return out

n = sys.argv[1]
for b in sys.argv[2].split(","):
    r = run(b, n)
    if "error" in r:
        print(b, n, "ERROR", r, flush=True)
        kill_clients()
    time.sleep(20)
