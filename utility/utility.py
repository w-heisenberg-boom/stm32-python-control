import threading

from modules.BSP.stm32f4xx import *
from modules.BSP.stm32f407xx import *

from modules.BSP.GPIO import * 
from modules.BSP.SPIShell import * 

from modules.JLink import * 
from modules.Flash import * 
from modules.GUI import * 



JLINK_DEVICE    = "STM32F407VG"
JLINK_INTERFACE = pylink.enums.JLinkInterfaces.SWD
JLINK_SPEED_KHZ = 4000



class Application:
    def __init__(self):
        self.root = tk.Tk()
        self._closing = False

        self.jlink = JLinkController(JLINK_DEVICE, JLINK_INTERFACE, JLINK_SPEED_KHZ)
        self.flash = Flash(FlashAccess(self._transfer, self._select_chip))
        
        self.root.protocol("WM_DELETE_WINDOW", self.OnClose)
        Register.access = RegisterAccess(self.jlink.write, self.jlink.read)

        self.spi = SPIShell()
        spi_selections = [  FieldSPISelection.Represent("SPI1", ["PA5", "PB3"], ["PA6","PB4"], ["PA7","PB5"]),  
                            FieldSPISelection.Represent("SPI2", ["PB10", "PB13"], ["PB15","PC3"], ["PB14","PC2"]),
                            FieldSPISelection.Represent("SPI3", ["PB3", "PC10"], ["PB5","PC12"], ["PB4","PC11"]) ]
        nss_ports = [ "GPIOA", "GPIOB", "GPIOC", "GPIOD", "GPIOE", "GPIOF", "GPIOG", "GPIOH" ]

        self.fieldSPI = FieldSPISelection(self.root, spi_selections, nss_ports)
        self.fieldFlash = FieldFlashCommands(self.root, self._cb_flash_Update_Info, self._cb_flash_Chip_Erase)
        self.fieldJLink = FieldJLinkCommands(self.root, self._cb_JLink_HALT, self._cb_JLink_RESET)

        self.fieldJLink.SetDevice(JLINK_DEVICE)
        self.fieldJLink.SetSerialNumber("---")
        self.fieldJLink.SetInterface(f"{self._jlink_interface_enum_to_str(JLINK_INTERFACE)} ({JLINK_SPEED_KHZ} kHz)")

        self.GUI()
        self._config_gui_by_jlink_state(False)


    def mainloop(self):
        self.root.mainloop()

    def OnClose(self):
        if self._closing:
            return
        self._closing = True

        try:
            self.jlink.disconnect()
        finally:
            self.root.destroy()

        
    def GUI(self):
        self.root.title("SPI Flash Proxy")

        self.root.geometry("600x205")
        self.root.resizable(True, True)

        self.fieldJLink.grid(row=0, column=0, sticky="nsew", padx=(10, 5))
        self.fieldSPI.grid(row=0, column=1, sticky="nsew", padx=(5, 5))
        self.fieldFlash.grid(row=0, column=2, sticky="nsew", padx=(5, 10))

        self.root.columnconfigure(1, weight=1, uniform="fields")
        self.root.columnconfigure(2, weight=1, uniform="fields")


    def _jlink_interface_enum_to_str(self, interface: pylink.enums.JLinkInterfaces) -> str:
        return {
            pylink.enums.JLinkInterfaces.JTAG: "JTAG",
            pylink.enums.JLinkInterfaces.SWD: "SWD",
            pylink.enums.JLinkInterfaces.FINE: "FINE",
            pylink.enums.JLinkInterfaces.ICSP: "ICSP",
            pylink.enums.JLinkInterfaces.SPI: "SPI",
            pylink.enums.JLinkInterfaces.C2: "C2"}[interface]

    def _config_gui_by_jlink_state(self, halted: bool):
        self.fieldFlash.SetState(halted)
        if halted:
            self.fieldJLink.SetStateRESET(True)
            self.fieldJLink.SetStateHALT(False)
            self.fieldJLink.SetSerialNumber(str(self.jlink.serialNumber()))
        else:
            self.fieldJLink.SetStateHALT(True)
            self.fieldJLink.SetStateRESET(False)
            self.fieldJLink.SetSerialNumber("---")



    def _parse_pin(self, port_letter: str, pin_part: str) -> PortPin:
        PORTS = { "A": GPIOA, "B": GPIOB, "C": GPIOC, "D": GPIOD, "E": GPIOE, "F": GPIOF, "G": GPIOG, "H": GPIOH }
        return PortPin(PORTS[port_letter], int(pin_part, 0))
    
    def _get_spi_by_name(self, name: str) -> SPIPeriph | None:
        if name == "SPI1":
            return SPI1
        elif name == "SPI2":
            return SPI2
        elif name == "SPI3":
            return SPI3
        return None

    def _configure_spi(self):
        self.spi.Reset() # TODO: Resetting the configuration before each operation is a bad solution
        self.spi.SetSPI(self._get_spi_by_name(self.fieldSPI.spi))
        self.spi.SetAllPins(SPIShell.Pins(
            SCK = self._parse_pin(self.fieldSPI.sck[1], self.fieldSPI.sck[2:]),
            MISO = self._parse_pin(self.fieldSPI.miso[1], self.fieldSPI.miso[2:]),
            MOSI = self._parse_pin(self.fieldSPI.mosi[1], self.fieldSPI.mosi[2:]),
            NSS = self._parse_pin(self.fieldSPI.nss_port[4], self.fieldSPI.nss_pin)))
        self.spi.Begin()


# Callbacks:
# JLink
    def _cb_JLink_HALT(self):
        try:
            self.jlink.halt()
        except Exception as e:
            WindowError(self.root, "JLink", f"HALT failed: {e}")
            return

        self._config_gui_by_jlink_state(True)

    def _cb_JLink_RESET(self):
        try:
            self.jlink.reset()
        except Exception as e:
            WindowError(self.root, "JLink", f"RESET failed: {e}")
            self._config_gui_by_jlink_state(False)
            return

        self._config_gui_by_jlink_state(False)


# SPI
    def _transfer(self, tx_data: bytes = b"", rx_size: int = 0) -> bytes:
        return self.spi.Transfer(tx_data, rx_size)

    def _select_chip(self, state: bool): 
        self.spi.SelectChip(state)


# Flash
    def _cb_flash_Update_Info(self):
        try:
            self._configure_spi()

            if not self.flash.CheckConnection() or self.flash.IsChipBusy():
                raise RuntimeError("Chip is not connected or busy!")
            
            desc = self.flash.GetDescriptor()

        except pylink.errors.JLinkException as e:
            WindowError(self.root, "SPI Flash", f"Read ID failed: {e}")
            self._config_gui_by_jlink_state(False)
            return

        except Exception as e:
            WindowError(self.root, "SPI Flash", f"Read ID failed: {e}")
            return

        self.fieldFlash.SetManufacturer( self._get_str_from_hash(MANUFACTURER, desc.Manufacturer) )
        self.fieldFlash.SetMemoryType( self._get_str_from_hash(MEMORY_TYPE, desc.MemoryType) )
        self.fieldFlash.SetCapacity( self._get_str_from_hash(CAPACITY, desc.Capacity) )
        self.fieldFlash.SetUniqueID( desc.UniqueID.hex(':').upper() )
        WindowInformation(self.root, "SPI Flash", "Successful updated!", True)

    def _get_str_from_hash(self, hash, code):
        result = hash.get(code)
        if not result:
            return f"Unknown (0x{code:02X})"
        return result



# Erase
    def _cb_flash_Chip_Erase(self):
        if WindowSelection.show(self.root, "Chip Erase", "Are you sure?"):
            progress = FlashProcessDotWindow(self.root, "Chip Erase", "Erasing", 20)
            threading.Thread(target=self._chip_erase_thread, args=(progress,), daemon=True).start()

    def _chip_erase_thread(self, progress: FlashProcessDotWindow):
        try:
            if progress.cancelled:
                return

            self._configure_spi()

            if not self.flash.CheckConnection() or self.flash.IsChipBusy():
                raise RuntimeError("Chip is not connected or busy!")

            self.flash.WriteEnable()
            self.flash.EraseChip()

            start = time.monotonic()
            while not progress.cancelled:
                if not self.flash.IsChipBusy():
                    WindowInformation(self.root, "SPI Flash", "Successful erased!", True)
                    return

                if progress.timeout is not None:
                    if time.monotonic() - start >= progress.timeout:
                        WindowError(self.root, "SPI Flash", "Erasing timeout")
                        return

                if progress.cancel_event.wait(0.5):
                    break

                self.root.after(0, progress.update)
            WindowWarning(self.root, "SPI Flash", f"Erase polling cancelled, chip may still be busy")

        except pylink.errors.JLinkException as e:
            WindowError(self.root, "SPI Flash", f"Erasing failed: {e}")
            self._config_gui_by_jlink_state(False)
            return

        except Exception as e:
            WindowError(self.root, "SPI Flash", f"Erasing failed: {e}")

        finally:
            self.root.after(0, progress.close)





app = Application()

try:
    app.mainloop()
except KeyboardInterrupt:
    pass
finally:
    app.OnClose()