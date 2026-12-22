"""Load images over XMODEM into RAM, run each one, and keep one UART log per image. Never writes the SD card."""
import os,sys,fcntl,termios,time,select,tty,re,binascii,gzip
from pathlib import Path
root=Path(__file__).resolve().parent.parent/'work'; PROMPT=b'U-Boot> '
fd=os.open(os.environ.get('SERIAL_PORT','/dev/cu.usbserial-0001'),os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK)
fcntl.ioctl(fd,termios.TIOCEXCL); os.set_blocking(fd,True); old=termios.tcgetattr(fd)
def send(b):
    while b: b=b[os.write(fd,b):]
def read(tokens,sec,log=None):
    end=time.monotonic()+sec; buf=bytearray()
    while time.monotonic()<end:
        if not select.select([fd],[],[],1)[0]: continue
        c=os.read(fd,1)
        if not c: raise EOFError
        if log: log.write(c)
        buf+=c
        if buf.endswith(tokens): return bytes(buf)
    raise TimeoutError(tokens)
def crc_ok(addr,data,log):
    send(b'crc32 %x %x\r'%(addr,len(data)))
    return re.search(rb'==>\s*%08x\b'%binascii.crc32(data),read(PROMPT,10,log),re.I)
def load_chunk(addr,chunk,log):
    send(b'loadx 0x%x\r'%addr); read(b'115200 bps...',10,log); read(b'C',10)
    for i in range(0,len(chunk),1024):
        n=(i//1024+1)%256; b=chunk[i:i+1024].ljust(1024,b'\0')
        pkt=bytes([2,n,255-n])+b+binascii.crc_hqx(b,0).to_bytes(2,'big')
        for _ in range(6):
            send(pkt[:512]); time.sleep(.048); send(pkt[512:])
            ack=read((b'\x06',b'\x15',b'\x18'),14)[-1]
            if ack==6: break
            if ack==24: raise RuntimeError('cancelled')
        else: raise RuntimeError('block rejected')
    send(b'\x04'); read(b'\x06',10)
    r=read(PROMPT,15,log)
    if b'Total Size' not in r or b'aborted' in r: raise RuntimeError(r)
def run(name):
    raw=(root/'out'/name/'sel4test.bin').read_bytes(); data=gzip.compress(raw,6,mtime=0)
    path=root/'out'/name/time.strftime('uart-%H%M%S.txt')
    with open(path,'xb',buffering=0) as log:
        termios.tcflush(fd,termios.TCIFLUSH)
        print('WAITING_REBOOT',name,time.strftime('%T'),flush=True)
        print('Power-cycle the board now.',flush=True)
        boot=read(b'Hit any key to stop autoboot:',1500,log)
        assert b'RPI Zero 2 W' in boot,'unexpected board'
        send(b' '); read(PROMPT,10,log)
        print('LOADING',name,len(data),time.strftime('%T'),flush=True)
        for s in range(0,len(data),131072):
            chunk=data[s:s+131072]
            for _ in range(5):
                try:
                    load_chunk(0x11000000+s,chunk,log)
                    if crc_ok(0x11000000+s,chunk,log): break
                except (TimeoutError,RuntimeError) as e:
                    print('retry',s,e,flush=True)
                    send(b'\x18'*4); time.sleep(1); send(b'\r'); read(PROMPT,12,log); time.sleep(.5); termios.tcflush(fd,termios.TCIFLUSH)
            else: raise RuntimeError('chunk failed')
        send(b'unzip 11000000 10000000 800000\r'); read(PROMPT,12,log)
        assert crc_ok(0x10000000,raw,log),'image CRC mismatch'
        send(b'go 0x10000000\r'); print('RUNNING',name,time.strftime('%T'),flush=True)
        buf=b''
        while select.select([fd],[],[],180)[0]:
            b=os.read(fd,8192); log.write(b); buf=(buf+b)[-2000:]
            if b'All is well in the universe' in buf or b'FAILURES DETECTED' in buf or b'halting' in buf: break
        s=re.search(rb'Test suite [^\r\n]*',buf)
        print('RESULT',name,s.group().decode() if s else 'NO SUMMARY',path.name,time.strftime('%T'),flush=True)
try:
    tty.setraw(fd); a=termios.tcgetattr(fd); a[4]=a[5]=termios.B115200; termios.tcsetattr(fd,termios.TCSANOW,a)
    for name in sys.argv[1:]: run(name)
finally:
    termios.tcsetattr(fd,termios.TCSANOW,old); os.close(fd)
