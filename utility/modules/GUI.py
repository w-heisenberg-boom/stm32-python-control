import re
import threading
from typing import Callable
from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk



def PlaceOnCenter(window: tk.Toplevel):
        window.update_idletasks()

        parent_x = window.master.winfo_rootx()
        parent_y = window.master.winfo_rooty()

        parent_width = window.master.winfo_width()
        parent_height = window.master.winfo_height()

        window_width = window.winfo_width()
        window_height = window.winfo_height()

        x = parent_x + (parent_width - window_width) // 2
        y = parent_y + (parent_height - window_height) // 2
        
        window.geometry(f"+{x}+{y}")
        window.update()





# ****************************************************************************************************
#
#  Widgets
#
# ****************************************************************************************************

# **************************************************
#  Information label
# **************************************************

class InformationLabel():
    def __init__(self, parent, row: int, text: str, value: str = "-"):
        self._row = row

        self._text = text
        self._value = value

        self._l_text = tk.Label(parent, text=f"{self._text}:", anchor="center")
        self._l_val  = tk.Label(parent, text=self._value, anchor="center")

        self._l_text.grid(row=row, column=0, sticky="ew")
        self._l_val.grid(row=row, column=1, sticky="ew")

# API
    def set(self, value: str):
        self._value = value
        self._l_val.config(text=self._value)

    @property
    def value(self) -> str:
        return self._value


# **************************************************
#  Number entry
# **************************************************

# DEC or HEX
class EntryNumber(ttk.Entry):
    def __init__(self, parent, vmax: int | None, *args, **kwargs):
        self._vmax = vmax
        super().__init__(parent, *args, **kwargs)

        self._validate_cmd = (self.register(self._validate_number), "%P")
        self.configure(validate="key", validatecommand=self._validate_cmd)

    def _validate_number(self, value):
        if not (value == ""
            or re.fullmatch(r"[0-9]+", value) is not None
            or re.fullmatch(r"0[xX][0-9a-fA-F]*", value) is not None):
            return False

        try:
            if int(value, 0) > self._vmax:
                return False
        except Exception:
            return True

        return True





# ****************************************************************************************************
#
#  Windows
#
# ****************************************************************************************************

# **************************************************
#  Status
# **************************************************

class WindowError(tk.Toplevel):
    def __init__(self, parent, title: str, message: str):
        super().__init__(parent)

        self.title(title)
        self.resizable(False, False)
        self.geometry("300x100")

        self.protocol("WM_DELETE_WINDOW", self._close)
        self.transient(parent)
        self.grab_set()
        
        self._frame_message = tk.Frame(self)
        tk.Label(self._frame_message, image="::tk::icons::error").pack(side="left")
        tk.Label(self._frame_message, text=message).pack(side="right")
        self._frame_message.pack(side="top", pady=(10, 0))

        ttk.Button(self, text="OK", command=self._close).pack(anchor="e", side="bottom", padx=15, pady=15)

        PlaceOnCenter(self)
        self.focus_force()

    def _close(self):
        self.destroy()

class WindowWarning(tk.Toplevel):
    def __init__(self, parent, title: str, message: str):
        super().__init__(parent)

        self.title(title)
        self.resizable(False, False)
        self.geometry("300x100")

        self.protocol("WM_DELETE_WINDOW", self._close)
        self.transient(parent)
        self.grab_set()
        
        self._frame_message = tk.Frame(self)
        tk.Label(self._frame_message, image="::tk::icons::warning").pack(side="left")
        tk.Label(self._frame_message, text=message).pack(side="right")
        self._frame_message.pack(side="top", pady=(10, 0))

        ttk.Button(self, text="OK", command=self._close).pack(anchor="e", side="bottom", padx=15, pady=15)

        PlaceOnCenter(self)
        self.focus_force()

    def _close(self):
        self.destroy()

class WindowInformation(tk.Toplevel):
    def __init__(self, parent, title: str, message: str, interactive: bool = False):
        super().__init__(parent)

        self.title(title)
        self.resizable(False, False)
        self.geometry("300x100" if interactive else "300x80")

        self.protocol("WM_DELETE_WINDOW", lambda: None)
        self.transient(parent)
        self.grab_set()
        
        self._frame_message = tk.Frame(self)
        tk.Label(self._frame_message, image="::tk::icons::information").pack(side="left")
        tk.Label(self._frame_message, text=message).pack(side="right")
        self._frame_message.pack(side="top", pady=(10, 0))

        if interactive:
            ttk.Button(self, text="OK", command=self.close).pack(anchor="e", side="bottom", padx=15, pady=15)

        PlaceOnCenter(self)
        self.focus_force()

    def close(self):
        self.destroy()



class WindowSelection(tk.Toplevel):
    def __init__(self, parent, title: str, message: str):
        super().__init__(parent)
        self._result = False

        self.title(title)
        self.resizable(False, False)
        self.geometry("300x100")

        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.transient(parent)

        self._frame_message = tk.Frame(self)
        tk.Label(self._frame_message, image="::tk::icons::information").pack(side="left")
        tk.Label( self._frame_message, text=message).pack(side="right")
        self._frame_message.pack(side="top", pady=(10, 0))

        self._frame_buttons = ttk.Frame(self)
        ttk.Button(self._frame_buttons, text="OK", command=self._ok).pack(side="left", padx=5)
        ttk.Button(self._frame_buttons, text="Cancel", command=self._cancel).pack(side="left", padx=5)
        self._frame_buttons.pack(side="bottom", pady=15)

        PlaceOnCenter(self)

        if not self.winfo_viewable():
            self.wait_visibility()
        self.grab_set()
        self.focus_set()

    def _ok(self):
        self._result = True
        self.destroy()

    def _cancel(self):
        self._result = False
        self.destroy()

    @classmethod
    def show(cls, parent, title: str, message: str) -> bool:
        window = cls(parent, title, message)
        window.wait_window()
        return window._result

    



# **************************************************
#  Progress
# **************************************************

class FlashProcessDotWindow:
    def __init__(self, parent, title: str, process: str, timeout: int | None = None):
        self._process = process
        self._timeout = timeout
        self._step = 0

        self._cancel_event = threading.Event()
        self._closed = False

        self._window = tk.Toplevel(parent)
        self._window.geometry("250x40")
        self._window.title(title)
        self._window.resizable(False, False)

        self._window.protocol("WM_DELETE_WINDOW", self._cancel)
        self._window.transient(parent)
        self._window.grab_set()

        self._window.lift()
        self._window.attributes("-topmost", True)
        self._window.after_idle(lambda: self._window.attributes("-topmost", False))

        self._label = ttk.Label(self._window, text=self._process)
        self._label.pack(anchor="center", expand=True)

        self._center_on_parent()

    def _center_on_parent(self):
        self._window.update_idletasks()

        parent_x = self._window.master.winfo_rootx()
        parent_y = self._window.master.winfo_rooty()

        parent_width = self._window.master.winfo_width()
        parent_height = self._window.master.winfo_height()

        window_width = self._window.winfo_width()
        window_height = self._window.winfo_height()

        x = parent_x + (parent_width - window_width) // 2
        y = parent_y + (parent_height - window_height) // 2

        self._window.geometry(f"+{x}+{y}")

    def _cancel(self):
        self._cancel_event.set()
        self.close()

    def update(self):
        if self._closed:
            return

        self._step += 1
        self._label.configure(text=self._process + "." * self._step)

        if self._step >= 3:
            self._step = 0

    def close(self):
        if self._closed:
            return

        self._closed = True
        self._window.destroy()

    @property
    def cancelled(self) -> bool:
        return self._cancel_event.is_set()

    @property
    def cancel_event(self) -> threading.Event:
        return self._cancel_event

    @property
    def timeout(self) -> int | None:
        return self._timeout




# ****************************************************************************************************
#
#  Fields
#
# ****************************************************************************************************

# **************************************************
#  SPI Selection
# **************************************************

class FieldSPISelection(tk.LabelFrame):
    @dataclass
    class Represent:
        spi:    str
        sck:    list[str]
        miso:   list[str]
        mosi:   list[str]

    def __init__(self, parent, selections: list[Represent], nss_ports: list[str]):
        super().__init__(parent, text=" SPI Selection ", borderwidth=1, relief="solid", padx=10, pady=10)
        self._parent = parent
        self._nss_ports = nss_ports
        self._selections = selections
        self._selections_map = { s.spi: s for s in selections }

        self._val_spi       = tk.StringVar(value=self._selections[0].spi)
        self._val_sck       = tk.StringVar(value=self._selections[0].sck[0])
        self._val_miso      = tk.StringVar(value=self._selections[0].miso[0])
        self._val_mosi      = tk.StringVar(value=self._selections[0].mosi[0])
        self._val_nss_port  = tk.StringVar(value=self._nss_ports[0])
        self._val_nss_pin   = tk.StringVar(value="0")

        self._cbox_spi      = ttk.Combobox(self, state="readonly", textvariable=self._val_spi, values=[selection.spi for selection in self._selections])
        self._cbox_spi.bind("<<ComboboxSelected>>", self._changed_cbox_spi)
        
        self._cbox_sck      = ttk.Combobox(self, state="readonly", textvariable=self._val_sck, values=self._selections[0].sck)
        self._cbox_miso     = ttk.Combobox(self, state="readonly", textvariable=self._val_miso, values=self._selections[0].miso)
        self._cbox_mosi     = ttk.Combobox(self, state="readonly", textvariable=self._val_mosi, values=self._selections[0].mosi)
        self._cbox_nss_port = ttk.Combobox(self, state="readonly", textvariable=self._val_nss_port, values=self._nss_ports)
        self._entry_nss_pin = EntryNumber(self, vmax=15, textvariable=self._val_nss_pin)

        self._draw()


    def _draw(self):
        self._draw_text_cbox_field(self, self._cbox_spi, "SPI: ", 0)
        ttk.Separator(self, orient=tk.HORIZONTAL).grid(row=1, column=0, columnspan=3, sticky="ew", padx=15, pady=(0, 10))
        self._draw_text_cbox_field(self, self._cbox_sck, "SCK: ", 2)
        self._draw_text_cbox_field(self, self._cbox_miso, "MISO: ", 3)
        self._draw_text_cbox_field(self, self._cbox_mosi, "MOSI: ", 4)
        self._draw_text_cbox_entry_field(self, self._cbox_nss_port, self._entry_nss_pin, "NSS: ", 5)

        self.columnconfigure(0, weight=0)
        self.columnconfigure(1, weight=1)
        self.columnconfigure(2, weight=1)


    def _draw_text_cbox_field(self, root, cbox: ttk.Combobox, name: str, row: int):
        ttk.Label(root, text=name).grid(row=row, column=0, sticky="ew", pady=(0, 10))
        cbox.grid(row=row, column=1, sticky="ew", columnspan=3, pady=(0, 10))

    def _draw_text_cbox_entry_field(self, root, cbox: ttk.Combobox, entry: ttk.Entry, name: str, row: int):
        ttk.Label(root, text=name).grid(row=row, column=0, sticky="ew")
        cbox.grid(row=row, column=1, sticky="ew", padx=(0, 10))
        entry.grid(row=row, column=2, sticky="ew")  


    def _changed_cbox_spi(self, event):
        selection = self._selections_map.get(self._val_spi.get())

        if selection is None:
            return

        self._cbox_sck["values"] = selection.sck
        self._cbox_miso["values"] = selection.miso
        self._cbox_mosi["values"] = selection.mosi

        self._val_sck.set(selection.sck[0])
        self._val_miso.set(selection.miso[0])
        self._val_mosi.set(selection.mosi[0])

# API
    @property
    def spi(self) -> str:
        return self._val_spi.get()

    @property
    def sck(self) -> str:
        return self._val_sck.get()

    @property
    def miso(self) -> str:
        return self._val_miso.get()

    @property
    def mosi(self) -> str:
        return self._val_mosi.get()


    @property
    def nss_port(self) -> str:
        return self._val_nss_port.get()

    @property
    def nss_pin(self) -> str:
        return self._val_nss_pin.get()        



# **************************************************
#  Flash commands
# **************************************************    

class FieldFlashCommands(tk.LabelFrame):
    def __init__(self, parent, cb_Update_Info: Callable[[None], None], cb_Chip_Erase: Callable[[None], None]):
        super().__init__(parent, text=" Flash ", borderwidth=1, relief="solid", padx=10, pady=10)
        self._parent = parent

        self._f_flash_info = ttk.Frame(self)
        self._manufacturer = InformationLabel(self._f_flash_info, row=0, text="Manufacturer")
        self._memory_type  = InformationLabel(self._f_flash_info, row=1, text="Memory Type")
        self._capacity     = InformationLabel(self._f_flash_info, row=2, text="Capacity")

        self._f_flash_id = ttk.Frame(self)
        self._unique_id  = tk.Label(self._f_flash_id, text="--:--:--:--:--:--:--:--", anchor="center")

        self._f_buttons = ttk.Frame(self)
        self._btn_Update_Info   = ttk.Button(self._f_buttons, text="Update Info", command=cb_Update_Info)
        self._btn_Chip_Erase    = ttk.Button(self._f_buttons, text="Chip Erase", command=cb_Chip_Erase)

        self._draw()

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

    def _draw(self):
        self._unique_id.grid(row=0, column=0)

        self._btn_Update_Info.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        self._btn_Chip_Erase.grid(row=1, column=0, sticky="ew")

        self._f_flash_info.grid(row=0, column=0)
        self._f_flash_id.grid(row=1, column=0, sticky="ns", pady=(5,0))

        self._f_buttons.grid(row=2, column=0, sticky="sew")
        self._f_buttons.columnconfigure(0, weight=1)


    def _validate_str_none_val(self, val: str | None) -> str:
        return '-' if val == None else val


    def SetManufacturer(self, val: str | None):
        self._manufacturer.set(f"{ self._validate_str_none_val(val) }")

    def SetMemoryType(self, val: str | None):
        self._memory_type.set(f"{ self._validate_str_none_val(val) }")

    def SetCapacity(self, val: str | None):
        self._capacity.set(f"{ self._validate_str_none_val(val) }")

    def SetUniqueID(self, val: str | None):
        self._unique_id.configure(text=f"{ self._validate_str_none_val(val) }")


    def SetState(self, state: bool):
        self._btn_Update_Info.configure(state="normal" if state else "disabled")
        self._btn_Chip_Erase.configure(state="normal" if state else "disabled")



# **************************************************
#  JLink commands
# **************************************************    

class FieldJLinkCommands(tk.LabelFrame):
    def __init__(self, parent, cb_HALT: Callable[[None], None], cb_RESET: Callable[[None], None]):
        super().__init__(parent, text=" JLink ", borderwidth=1, relief="solid", padx=10, pady=10)
        self._parent = parent

        self._jlink_info = ttk.Frame(self)
        self._device = tk.Label(self._jlink_info, text="-", anchor="w")
        self._serial_number = tk.Label(self._jlink_info, text="-", anchor="w")
        self._interface = tk.Label(self._jlink_info, text="-", anchor="w")

        self._buttons = ttk.Frame(self)
        self._halt = ttk.Button(self._buttons, text="HALT", command=cb_HALT)
        self._reset = ttk.Button(self._buttons, text="RESET", command=cb_RESET)
        
        self._draw()

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)


    def _draw(self):
        self._draw_jlink_info()
        self._jlink_info.grid(row=0, column=0, sticky="ew", padx=(0, 5))

        self._draw_buttons()
        self._buttons.grid(row=1, column=0, sticky="sew", padx=5)
        self._buttons.columnconfigure(0, weight=1)

    def _draw_jlink_info(self):
        tk.Label(self._jlink_info, text="Device:", anchor="w").grid(row=0, column=0, sticky="ew")
        self._device.grid(row=0, column=1, sticky="w")

        tk.Label(self._jlink_info, text="S/N:", anchor="w").grid(row=1, column=0, sticky="ew")
        self._serial_number.grid(row=1, column=1, sticky="w")

        tk.Label(self._jlink_info, text="Interface:", anchor="w").grid(row=2, column=0, sticky="ew")
        self._interface.grid(row=2, column=1, sticky="w")

    def _draw_buttons(self):
        self._halt.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        self._reset.grid(row=1, column=0, sticky="ew")


    def _validate_str_none_val(self, val: str | None) -> str:
        return '-' if val == None else val

# API
    def SetDevice(self, val: str | None):
        self._device.config(text=f"{ self._validate_str_none_val(val) }")

    def SetSerialNumber(self, val: str | None):
        self._serial_number.config(text=f"{ self._validate_str_none_val(val) }")

    def SetInterface(self, val: str | None):
        self._interface.config(text=f"{ self._validate_str_none_val(val) }")                


    def SetStateHALT(self, state: bool):
        self._halt.configure(state="normal" if state else "disabled")

    def SetStateRESET(self, state: bool):
        self._reset.configure(state="normal" if state else "disabled")