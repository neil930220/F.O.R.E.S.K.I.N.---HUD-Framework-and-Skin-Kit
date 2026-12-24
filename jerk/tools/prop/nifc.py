import time, warnings, logging
warnings.filterwarnings('ignore'); logging.disable(logging.WARNING)
if not hasattr(time,'clock'): time.clock=time.perf_counter
from pyffi.formats.nif import NifFormat
