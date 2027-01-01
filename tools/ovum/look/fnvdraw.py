"""The FNV HUD renderer core (assets from MO2 + BSAs, bitmap fonts, tiles, bethXML operators, drawing).

In the repo this is B.A.N.K.'s tools/bank/preview.py, loaded as it is. A hand-off folder gets a copy of that file
under this name (tools/ovum/look/export.py), so the look tools work there alone.
"""
import importlib.util as _u
import os as _os

_p = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'bank', 'preview.py'))
_s = _u.spec_from_file_location('_bank_preview', _p)
_m = _u.module_from_spec(_s)
_s.loader.exec_module(_m)
globals().update({k: v for k, v in _m.__dict__.items() if not k.startswith('__')})
_mod = _m   # the module itself: set its globals (PX, TEXT_TOP ...) through this
