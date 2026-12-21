"""What each exported Stitch element should be in DIAScreen 1.9, with the settings to apply.

Names come from DIAScreen 1.9's own Element palette (ScrEditApp/Language/English.dll):
  Button (types: Set to On, Set to Off, Momentary, Maintained, Multistate, Set Value, Set Constant,
          Increment, Decrement, Goto Screen ...)
  Indicator > Simple Indicator | Multistate Indicator | Range Indicator
  Graphic > State Graphic      Data Display > Numeric Display | Character Display
  Drawing > Text               Analog > Slider
The choice of element per kind is a judgement, kept in this one table so it is easy to change.
"""
import re

BUTTON = "Button"
LAMP = "Indicator > Simple Indicator"
PICTURE = "Graphic > State Graphic"
SLIDER = "Analog > Slider"
NUMERIC = "Data Display > Numeric Display"
TIME = "Data Display > Time Display"
DATE = "Data Display > Date Display"
TEXT = "Drawing > Text"

_VALUE_RE = re.compile(r"^[-+]?\d[\d\s.,:/]*\s*(%|°\s?[CF]?|[A-Za-zµ°%/³²]{1,6})?$")
_HAS_NUMBER_RE = re.compile(r"\d")
_TIME_RE = re.compile(r"^\d{1,2}:\d{2}(:\d{2})?\s*(AM|PM|UTC|GMT|[A-Z]{3,4})?$", re.I)
_DATE_RE = re.compile(r"^(\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4})$")


def is_value(text: str) -> bool:
    return bool(_VALUE_RE.match((text or "").strip()))


def button_type(html_id: str, text: str) -> str:
    n = f"{html_id} {text}".lower().strip()
    t = (text or "").strip()
    if "nav" in n or re.search(r"\b(tab|page|screen)\b", n):
        return "Goto Screen"
    if re.search(r"plus|\binc", n) or re.match(r"^\+\s?\d", t):
        return "Increment"
    if re.search(r"minus|\bdec", n) or re.match(r"^[-−–]\s?\d", t):
        return "Decrement"
    return "Momentary"


def _f(files: list[str], i: int) -> str:
    return files[i] if i < len(files) else ""


def map_element(kind: str, html_id: str, text: str, files: list[str], generated_pressed: bool | None,
                boxes_differ: bool) -> tuple[str, str]:
    """(DIAScreen object, settings text) for one exported element."""
    pos = ("Position/size = the picture box in the X/Y/W/H columns, so the artwork is not scaled."
           if not boxes_differ else
           "Position/size = the picture box (X/Y/W/H) so the artwork is not scaled; the control's touch area is "
           "smaller (see the touch box column), e.g. keep the Button at the picture box and ignore the glow edge.")
    if kind == "button":
        bt = button_type(html_id, text)
        s = (f"Button Type: {bt} (suggestion; change to match the function). "
             f"State 0 picture = {_f(files, 0)}; State 1 picture = {_f(files, 1)}"
             + (" (generated: 15% darker, Stitch had no pressed design)" if generated_pressed else " (Stitch's own pressed design)")
             + f". {pos} Address: yours.")
        return BUTTON, s
    if kind == "lamp":
        return LAMP, (f"State 1 (ON) picture = {_f(files, 0)}. State 0 (OFF) picture: not exported, Stitch draws one look "
                      f"(make a dimmed copy or use the same file at lower brightness). {pos} Address: a bit device.")
    if kind == "slider":
        return SLIDER, (f"Track/background picture = {_f(files, 0)} (the thumb is drawn at the sample position, so set a "
                        f"separate thumb graphic in DIAScreen). Set the min/max range and Address. {pos}")
    if kind in ("indicator", "panel", "icon"):
        extra = ""
        if kind == "indicator" and is_value(text):
            extra = (f" The value \"{text}\" is baked into the picture: add Data Display > Numeric Display on top for the "
                     f"live value (and re-run with --as panel=<selector> for a blank tile).")
        elif kind == "indicator" and _HAS_NUMBER_RE.search(text or ""):
            extra = " Contains a number that may be live: check the text rows for a matching Numeric Display."
        return PICTURE, (f"Single state; picture = {_f(files, 0)}. {pos}{extra}")
    return PICTURE, f"Picture = {_f(files, 0)}. {pos}"


def map_text(text: str, font_family: str, font_px: float, font_weight: str, color: str, align: str) -> tuple[str, str]:
    font = f"Font {font_family or 'default'}, {font_px:g} px, weight {font_weight}, colour {color}, align {align}."
    t = (text or "").strip()
    if _TIME_RE.match(t):
        return TIME, f"Clock (sample \"{text}\"): link to the HMI's RTC or a PLC time register. {font} Position/size = the text box."
    if _DATE_RE.match(t):
        return DATE, f"Date (sample \"{text}\"): link to the HMI's RTC or a PLC date register. {font} Position/size = the text box."
    if is_value(text):
        return NUMERIC, (f"Live value (sample \"{text}\"): set Address, digits/decimals and unit. {font} "
                         f"Position/size = the text box in the X/Y/W/H columns.")
    return TEXT, f"Static label. {font} Position/size = the text box in the X/Y/W/H columns."
