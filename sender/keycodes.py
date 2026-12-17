LETTER_CODES = {
    chr(ord("a") + index): 0x04 + index for index in range(26)
}
NUMBER_CODES = {
    "1": 0x1E,
    "2": 0x1F,
    "3": 0x20,
    "4": 0x21,
    "5": 0x22,
    "6": 0x23,
    "7": 0x24,
    "8": 0x25,
    "9": 0x26,
    "0": 0x27,
}

SPECIAL_CODES = {
    "Return": 0x28,
    "KP_Enter": 0x28,
    "Escape": 0x29,
    "BackSpace": 0x2A,
    "Tab": 0x2B,
    "space": 0x2C,
    "minus": 0x2D,
    "equal": 0x2E,
    "bracketleft": 0x2F,
    "bracketright": 0x30,
    "backslash": 0x31,
    "numbersign": 0x32,
    "semicolon": 0x33,
    "apostrophe": 0x34,
    "grave": 0x35,
    "comma": 0x36,
    "period": 0x37,
    "slash": 0x38,
    "Caps_Lock": 0x39,
    "Print": 0x46,
    "Scroll_Lock": 0x47,
    "Pause": 0x48,
    "Insert": 0x49,
    "Home": 0x4A,
    "Prior": 0x4B,
    "Delete": 0x4C,
    "End": 0x4D,
    "Next": 0x4E,
    "Right": 0x4F,
    "Left": 0x50,
    "Down": 0x51,
    "Up": 0x52,
    "Num_Lock": 0x53,
    "Control_L": 0xE0,
    "Shift_L": 0xE1,
    "Alt_L": 0xE2,
    "Super_L": 0xE3,
    "Meta_L": 0xE3,
    "Control_R": 0xE4,
    "Shift_R": 0xE5,
    "Alt_R": 0xE6,
    "Super_R": 0xE7,
    "Meta_R": 0xE7,
}

for number in range(1, 13):
    SPECIAL_CODES["F{}".format(number)] = 0x39 + number

for number in range(1, 10):
    SPECIAL_CODES["KP_{}".format(number)] = 0x58 + number
SPECIAL_CODES["KP_0"] = 0x62


def hid_code(keysym):
    if keysym in SPECIAL_CODES:
        return SPECIAL_CODES[keysym]
    if len(keysym) == 1:
        lowered = keysym.lower()
        if lowered in LETTER_CODES:
            return LETTER_CODES[lowered]
        if keysym in NUMBER_CODES:
            return NUMBER_CODES[keysym]
    return None

