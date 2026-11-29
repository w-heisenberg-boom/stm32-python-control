# STM32 SPI Flash Proxy

> [!NOTE]
> Content of this README file were generated automatically and verified.

A small Tkinter utility that uses a SEGGER J-Link and a halted STM32F407VG to communicate with an external SPI flash chip. It configures the STM32's SPI and GPIO registers through the debug interface; no firmware needs to run on the target.

## Requirements

- Python 3.10 or newer
- [`pylink-square`](https://pypi.org/project/pylink-square/)
- SEGGER J-Link software and a compatible J-Link probe
- An STM32F407VG connected over SWD, with an SPI flash chip wired to a selectable SPI interface and a GPIO chip-select pin

Install the Python dependency:

```sh
python -m pip install pylink-square
```

Place `JLinkARM.dll` in the `utility/` directory. It is typically available in a SEGGER installation such as `C:\Program Files\SEGGER\JLink_V<version>\`.

## Run

From the repository root:

```sh
python utility/utility.py
```

The current target settings are defined in `utility/utility.py`: STM32F407VG, SWD, and a 4,000 kHz J-Link connection speed. The application supports SPI1, SPI2, and SPI3; choose the pins connected to your flash chip and set NSS to its GPIO chip-select pin. Check the selected pin functions against the STM32F407VG datasheet and your board wiring before operating the chip. PA13 and PA14 are reserved for SWD.

## Controls

1. Click **HALT** to connect to the target and **reset it into a halted state**. This is a reset, not a pause that preserves the running firmware's state.
2. Select the SPI peripheral, SCK, MISO, MOSI, and NSS pins.
3. Click **Update Info** to read the JEDEC identification and unique ID. Unknown identification values are displayed as hexadecimal codes.
4. Click **Chip Erase** to request a full-chip erase after a confirmation prompt.
5. Click **RESET** to reset and release the target and disconnect the J-Link.

**Chip Erase permanently deletes the entire flash contents.** The progress window polls the chip's busy flag for up to 20 seconds. Closing that window cancels *polling only*: it does not stop an erase already issued to the chip. Likewise, a polling timeout does not mean the erase has stopped. Do not reset, disconnect, or start another operation while the chip may still be busy.

The flash commands assume a compatible SPI NOR flash device supporting the commands used in `utility/modules/Flash.py` (including JEDEC ID `0x9F`, status `0x05`, write enable `0x06`, and chip erase `0xC7`). Identification alone does not verify that a particular chip supports this erase command. Verify the chip datasheet before using **Chip Erase**.
