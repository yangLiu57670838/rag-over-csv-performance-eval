# Purpose: keep FAISS, scikit-learn, and PyTorch from crashing each other.
#
# On macOS each of those wheels ships its own libomp.dylib. If FAISS is
# imported first, the next PyTorch OpenMP region (BGE encode) can segfault
# with EXC_BAD_ACCESS inside __kmp_suspend_64. Pinning OpenMP to one thread
# avoids that fork. Import this module before faiss or torch.

import os
import sys


def configure_runtime():
    """Set native-thread defaults before FAISS or PyTorch load."""
    if sys.platform != "darwin":
        return
    for key in (
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        os.environ.setdefault(key, "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")


configure_runtime()
