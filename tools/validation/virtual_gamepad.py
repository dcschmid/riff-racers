"""Linux uinput fixture; exercises Defold's real joystick driver, no game mocks."""
import fcntl,os,struct,time
from pathlib import Path

class Gamepad:
    def __init__(self):
        self.fd=os.open('/dev/uinput',os.O_WRONLY|os.O_NONBLOCK)
        self.created=False
        try:
            for event in (1,3):fcntl.ioctl(self.fd,0x40045564,event)
            for button in (304,305,307,308,310,311,314,315,316,317,318):fcntl.ioctl(self.fd,0x40045565,button)
            axes=(0,1,2,3,4,5,16,17)
            for axis in axes:fcntl.ioctl(self.fd,0x40045567,axis)
            maximum,minimum=[0]*64,[0]*64
            for axis in axes:
                maximum[axis]=1 if axis>=16 else 32767
                minimum[axis]=-1 if axis>=16 else -32768
            # USB version 0x0104 matches the pinned database's normal Xbox 360 hat layout.
            data=struct.pack('80sHHHHI',b'Microsoft X-Box 360 pad',3,0x045e,0x028e,0x0104,0)
            os.write(self.fd,data+struct.pack('256i',*(maximum+minimum+[0]*64+[0]*64)))
            fcntl.ioctl(self.fd,0x5501);self.created=True
            time.sleep(.5)
            assert list(Path('/dev/input').glob('js*')),'No Linux joystick node'
            self.event(3,2,-32768);self.event(3,5,-32768)
        except BaseException:self.close();raise
    def event(self,kind,code,value):
        os.write(self.fd,struct.pack('llHHi',0,0,kind,code,value))
        os.write(self.fd,struct.pack('llHHi',0,0,0,0,0))
    def close(self):
        if self.fd is not None:
            if self.created:fcntl.ioctl(self.fd,0x5502)
            os.close(self.fd);self.fd=None
