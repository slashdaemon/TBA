import sys, time
sys.argv=["x"]
import bench as B
ids=[l.strip() for l in open("cut_block_type.txt",encoding="utf-8") if ":" in l and not l.startswith("─")]
tn=B.tunnel()
try:
    B.start_server("vsc")
    reg, miss = [], []
    for i in ids:
        ns,n=i.split(":")
        rid = f"v_slab_compat:{n}_vertical_slab" if ns=="minecraft" else f"v_slab_compat:{ns}/{n}_vertical_slab"
        r=B.t._rcon(f"give @a[name=nobody] {rid}")
        (miss if ("Unknown item" in r or "Incorrect" in r or "Expected" in r) else reg).append((i,r.strip()[:60]))
    print("registered", len(reg), "not registered", len(miss))
    import collections
    print("reg by ns", collections.Counter(x[0].split(":")[0] for x in reg))
    print("missing by ns", collections.Counter(x[0].split(":")[0] for x in miss))
    print("sample reply reg:", reg[:2]); print("sample miss:", miss[:3])
    open("vsc_registered.txt","w").write("\n".join(x[0] for x in reg))
finally:
    B.stop_server(); tn.terminate()
