"""The one Stop exception of build_screen.py, pictures.py and set_pictures.py. It lives in its own module so
that build_screen.py run as a script (__main__) and pictures.py (which imports build_screen) raise and catch
the same class."""


class Stop(Exception):
    """A value DIAScreen refused or that didn't stick: stop the run (the message says where)."""
