import pylink


class JLinkController:
    def __init__(self, device: str, interface=pylink.enums.JLinkInterfaces.SWD, speed_khz: int = 4000):
        self._device = device
        self._interface = interface
        self._speed = speed_khz
        self._jlink: pylink.JLink | None = None

    def _get_connection_error(self) -> str:
        if self._jlink is None:
            return "J-Link is not connected"

        try:
            _ = self._jlink.serial_number    
        except pylink.errors.JLinkException:
            return "J-Link is not connected"
        
        return "Check connection of target MCU"
    


    def write(self, address: int, value: int):
        if self._jlink is None:
            raise RuntimeError("J-Link is not connected")

        try:
            self._jlink.memory_write32(address, [value & 0xFFFFFFFF])
        except pylink.errors.JLinkException:
            self._jlink = None
            raise pylink.errors.JLinkException(self._get_connection_error())
        except Exception:
            raise

    def read(self, address: int) -> int:
        if self._jlink is None:
            raise RuntimeError("J-Link is not connected")

        try:
            return self._jlink.memory_read32(address, 1)[0]
        except pylink.errors.JLinkException:
            self._jlink = None
            raise pylink.errors.JLinkException(self._get_connection_error())
        except Exception:
            raise   


# HALT / RESET
    def halt(self):
        if self._jlink is not None:
            return

        jlink = pylink.JLink()
        opened = False

        try:
            jlink.open()
            opened = True
            self._jlink = jlink

            jlink.set_tif(self._interface)
            jlink.set_speed(self._speed)
            jlink.connect(self._device)

            jlink.reset(halt=True)

        except pylink.errors.JLinkException:
            res = self._get_connection_error()
            if opened:
                jlink.close()
            self._jlink = None
            raise pylink.errors.JLinkException(res)
        except Exception:
            if opened:
                jlink.close()
            self._jlink = None            
            raise


    def reset(self):
        if self._jlink is None:
            raise RuntimeError("J-Link is not connected")

        try:
            self._jlink.reset(halt=False)
        except pylink.errors.JLinkException:
            self._jlink = None
            raise pylink.errors.JLinkException(self._get_connection_error())
        except Exception:
            raise   

        finally:
            self.disconnect()



# Connection state
    @property
    def connected(self) -> bool:
        if self._jlink is None:
            return False

        try:
            _ = self._jlink.serial_number    
        except pylink.errors.JLinkException:
            self._jlink = None
            return False

        return True

    def disconnect(self):
        if self._jlink is None:
            return

        jlink = self._jlink
        self._jlink = None

        jlink.close()


# Serial Number
    def serialNumber(self) -> int:
        if self._jlink is None:
            raise RuntimeError("J-Link is not connected")
        
        return self._jlink.serial_number