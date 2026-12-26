#!/usr/bin/env python3
import json, pathlib, subprocess, sys, time, socket
ROOT=pathlib.Path(__file__).resolve().parents[1]
RUNTIME=ROOT/'qemu_runtime.py'
STATE=ROOT/'qemu_state_poc.json'
UDP=31834; GDBPORT=31835

def rt(*args):
    p=subprocess.run([sys.executable,str(RUNTIME),*args,'--state',str(STATE)],cwd=ROOT,text=True,capture_output=True)
    if p.returncode: raise RuntimeError(p.stdout+p.stderr)
    return p.stdout

def pkt(mid,fc,payload=b'',seq=0):
    total=8+len(payload)
    m=bytearray(mid.to_bytes(2,'big')+(0xc000|seq).to_bytes(2,'big')+(total-7).to_bytes(2,'big')+bytes([fc,0])+payload)
    m[7]=(-sum(m[6:]))&255
    return bytes(m)

def send(frame):
    return rt('send','--frame-hex',frame.hex())

def evtype(app,value,seq):
    return pkt(0x1801,6,app.encode().ljust(20,b'\0')+bytes([value,0]),seq)

rt('stop')
rt('start','--manifest',str(ROOT/'qemu_assets/manifest.json'),'--timeout','120','--udp-port',str(UDP),'--gdb-port',str(GDBPORT))
rt('wait','--marker','PI_RUNTIME_UDP_READY','--timeout','30')
try:
    send(evtype('CFE_EVS',4,0))
    time.sleep(1)
    send(evtype('CFE_SB',2,1))
    time.sleep(1)
    send(evtype('CFE_EVS',4,2))
    time.sleep(2)
    script=ROOT/'cross.gdb'
    script.write_text(f'''set pagination off
set confirm off
set architecture aarch64
target remote 127.0.0.1:{GDBPORT}
set $n = 0
hbreak CFE_SB_NoopCmd
commands
silent
set $n = $n + 1
if $n == 1
  printf "CONTROL_ENABLED\\n"
else
  set $sp = $sp + 0x130
  set $x0 = 4
  set $x1 = 4
  set $x2 = 1114114
  set $x3 = 0x495770
  set $pc = CFE_EVS_SendEventWithAppID
  if $n == 2
    printf "INJECT_ENABLED\\n"
  else
    printf "INJECT_DISABLED\\n"
  end
end
if $n == 3
  detach
  quit
end
continue
end
continue
''')
    g=subprocess.Popen(['gdb-multiarch','-q','-batch',str(ROOT/'qemu_assets/core-cpu1'),'-x',str(script)],cwd=ROOT,stdout=open(ROOT/'gdb-live.log','w'),stderr=subprocess.STDOUT,text=True)
    time.sleep(1.5)
    noop=pkt(0x1803,0,b'',0)
    send(noop); time.sleep(2)                 # enabled normal SB control
    send(noop); time.sleep(2)                 # identical EVS event admitted with SB enabled
    send(evtype('CFE_SB',2,3)); time.sleep(1) # disable caller SB INFORMATION
    send(pkt(0x1803,0,b'',1))               # identical EVS event wrongly suppressed
    send(pkt(0x1803,0,b'',2))               # retry after scheduling delay
    time.sleep(2)
    try: g.wait(timeout=5)
    except Exception: g.kill()
    out=(ROOT/'gdb-live.log').read_text()
    (ROOT/'gdb.log').write_text(out)
    serial=pathlib.Path(json.loads(STATE.read_text())['artifact_dir'])/'serial.log'
    text=serial.read_text(errors='replace')
    (ROOT/'serial.log').write_text(text)
    eid4=[l for l in text.splitlines() if ' EVS Port1 ' in l and ' 4: v7.0.0' in l]
    control=[l for l in text.splitlines() if ' EVS Port1 ' in l and ' 4: v7.0.0' in l]
    ok=all(x in out for x in ('CONTROL_ENABLED','INJECT_ENABLED','INJECT_DISABLED')) and len(control)==2 and len(eid4)==2
    print(json.dumps({'predicate':ok,'normal_enabled_count':len(control),'injected_event4_count':len(eid4),'gdb':out},indent=2))
    sys.exit(0 if ok else 1)
finally:
    rt('stop')
