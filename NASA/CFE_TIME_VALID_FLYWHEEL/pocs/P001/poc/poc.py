#!/usr/bin/env python3
import json,pathlib,subprocess,sys
root=pathlib.Path(__file__).resolve().parents[1]
pkg=pathlib.Path(__file__).resolve().parent
out=root/'poc-evidence';out.mkdir(exist_ok=True)
def rt(*args):
    return subprocess.run([sys.executable,str(root/'qemu_runtime.py'),*args],cwd=root,text=True,capture_output=True)
state_path=root/'qemu_state.json'
rt('stop','--state',str(state_path))
try:
    r=rt('start','--manifest',str(root/'qemu_assets'/'manifest.json'),'--timeout','120','--state',str(state_path),'--artifact-root',str(out/'qemu'),'--udp-port','11834','--gdb-port','11835')
    if r.returncode:
        print(r.stdout,r.stderr);sys.exit(2)
    st=json.loads((root/'qemu_state.json').read_text());port=st['udp_port'];gdb_port=st['gdb_port']
    (out/'startup.json').write_text(json.dumps({'state':st,'stdout':r.stdout,'stderr':r.stderr},indent=2))
    frames=json.loads((pkg/'frames.json').read_text())['frames']
    script=out/'trace.gdb'
    # Numeric offsets are verified from CFE_TIME_SetState machine code and runtime facts.
    body = r"""set pagination off
set confirm off
set $hits=0
target remote 127.0.0.1:GDBNUM
break *0x44e854
commands
silent
set $hits=$hits+1
printf "STATE version=%u set=%d fly=%d server=%d forced=%d\n", *(unsigned int*)$x0, *(short*)($x0+6), *(short*)($x0+8), *(short*)0x5e126c, *(unsigned char*)0x5e12a8
if *(short*)($x0+6)==1 && *(short*)($x0+8)==1
 printf "PREDICATE ClockSetState=WAS_SET ClockFlyState=IS_FLY calculated_clock_state=FLYWHEEL\n"
end
if $hits==2
 quit
end
continue
end
python
import socket,threading,time
def send():
 s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
 for h in FRAMES:
  s.sendto(bytes.fromhex(h),('127.0.0.1',PORTNUM));time.sleep(.5)
threading.Thread(target=send,daemon=True).start()
end
continue
"""
    body=body.replace('PORTNUM',str(port)).replace('GDBNUM',str(gdb_port)).replace('FRAMES',repr([f['frame_hex'] for f in frames]))
    script.write_text(body)
    g=subprocess.run(['gdb-multiarch','-q','-batch',str(root/'qemu_assets'/'core-cpu1'),'-x',str(script)],text=True,capture_output=True,timeout=30)
    (out/'trace.log').write_text(g.stdout+'\n'+g.stderr)
    print(g.stdout)
    ok=('STATE version=' in g.stdout and 'set=1 fly=1 server=4 forced=0' in g.stdout and 'PREDICATE ' in g.stdout)
    sys.exit(0 if ok else 3)
finally:
    rt('stop','--state',str(state_path))
