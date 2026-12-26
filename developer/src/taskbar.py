"""Makes Windows show the program as itself on the taskbar and not as Python, also when it is pinned."""
import ctypes
import pathlib
import sys

ID = 'PriceOverlay.Custom'
SRC = pathlib.Path(__file__).parent
ICON = SRC / 'logo.ico'


class GUID(ctypes.Structure):
    _fields_ = [('a', ctypes.c_uint32), ('b', ctypes.c_uint16), ('c', ctypes.c_uint16), ('d', ctypes.c_ubyte * 8)]


class KEY(ctypes.Structure):
    _fields_ = [('set', GUID), ('id', ctypes.c_uint32)]


class VALUE(ctypes.Structure):      # PROPVARIANT with a string
    _fields_ = [('type', ctypes.c_uint16), ('r', ctypes.c_uint16 * 3), ('text', ctypes.c_wchar_p), ('more', ctypes.c_void_p)]


def guid(text):
    a, b, c, d, e = text.split('-')
    return GUID(int(a, 16), int(b, 16), int(c, 16), (ctypes.c_ubyte * 8)(*bytes.fromhex(d + e)))


def program():
    """The file that starts the program: the .exe beside the folder "developer", or this one when it is a single file."""
    return pathlib.Path(sys.executable) if getattr(sys, 'frozen', False) else SRC.parents[1] / 'PriceOverlay.exe'


def name_process():
    """Before the first window."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(ID))
    except (AttributeError, OSError) as e:
        print('taskbar name not set:', e)


def pinnable(hwnd):
    """Tells the taskbar what to start, and with which name and picture, when this window is pinned."""
    exe = program()
    if not hasattr(ctypes, 'windll') or not exe.exists():
        return False
    try:
        get = ctypes.windll.shell32.SHGetPropertyStoreForWindow
        get.argtypes, get.restype = (ctypes.c_void_p, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)), ctypes.HRESULT
        store = ctypes.c_void_p()
        get(hwnd, ctypes.byref(guid('886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99')), ctypes.byref(store))
        table = ctypes.cast(ctypes.cast(store, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        put = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, ctypes.POINTER(KEY), ctypes.POINTER(VALUE))(table[6])
        try:
            group = guid('9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3')
            for id, text in ((2, f'"{exe}"'), (3, f'{ICON},0'), (4, 'Overlay POE2 By Chitsanupong'), (5, ID)):      # command, picture, name, and last the ID that makes them count
                put(store, ctypes.byref(KEY(group, id)), ctypes.byref(VALUE(31, text=text)))
        finally:
            ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[2])(store)
        return True
    except (AttributeError, OSError, ValueError) as e:
        print('not pinnable:', e)
        return False
