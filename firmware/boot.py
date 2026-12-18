import usb_hid
import os
import storage

usb_hid.enable((usb_hid.Device.KEYBOARD, usb_hid.Device.MOUSE))

try:
    os.stat("/config.json")
except OSError:
    try:
        os.stat("/provision.json")
    except OSError:
        pass
    else:
        storage.disable_usb_drive()
else:
    storage.disable_usb_drive()

