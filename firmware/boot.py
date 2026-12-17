import usb_hid
import os
import storage
import usb_cdc

usb_hid.enable((usb_hid.Device.KEYBOARD, usb_hid.Device.MOUSE))

try:
    os.stat("/configured.ok")
except OSError:
    pass
else:
    storage.disable_usb_drive()
    usb_cdc.disable()

