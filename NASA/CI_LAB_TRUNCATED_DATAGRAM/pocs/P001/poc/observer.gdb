set pagination off
set confirm off
set architecture aarch64
target remote 127.0.0.1:11835
python
import gdb, socket, threading, json, time
CI=0x5f0748
TRIGGER=bytes.fromhex('1884c00100010000')+bytes(761)
def state():
    m=bytes(gdb.selected_inferior().read_memory(CI,112))
    return {'command_counter':m[72], 'ingest_packets':int.from_bytes(m[84:88],'little'), 'ingest_errors':int.from_bytes(m[88:92],'little')}
def emit(tag, **kw):
    print('OBS '+json.dumps({'tag':tag,**kw}),flush=True)
def send():
    time.sleep(1)
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    n=s.sendto(TRIGGER,('127.0.0.1',11834));s.close()
    emit('sent',bytes=n)
class Decode(gdb.Breakpoint):
    def stop(self):
        n=int(gdb.parse_and_eval('$x1'))
        if n==768:
            p=int(gdb.parse_and_eval('$x0'))
            emit('decode',source_size=n,header=bytes(gdb.selected_inferior().read_memory(p,8)).hex(),state=state())
            self.enabled=False
            Noop('CI_LAB_NoopCmd',internal=True)
        return False
class Noop(gdb.Breakpoint):
    def stop(self):
        p=int(gdb.parse_and_eval('$x0'))
        emit('noop',header=bytes(gdb.selected_inferior().read_memory(p,8)).hex(),state=state())
        After('CI_LAB_ReadUpLink',internal=True)
        return False
class After(gdb.Breakpoint):
    def stop(self):
        emit('after',state=state())
        gdb.execute('detach')
        gdb.execute('quit')
        return True
Decode('CI_LAB_DecodeInputMessage',internal=True)
threading.Thread(target=send,daemon=True).start()
end
continue
