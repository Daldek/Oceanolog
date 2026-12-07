"""Tests of Oceanolog.

The reference corpus (:mod:`tests.contract.test_reference_corpus`) compares floats to
1e-12, but OpenBLAS picks its kernels by the processor, and another kernel rounds a
matrix product differently. On x86-64, every test run and every recording of the
corpus therefore takes the Haswell kernels (any processor with AVX2 runs them) on one
thread, as Hydrolog's corpus does. OpenBLAS reads the variables when NumPy and SciPy
load it, so they are set here: the package is imported before ``tests.conftest`` under
pytest and before the corpus module run with ``python -m``, each of which imports
NumPy.
"""

import os
import platform

if platform.machine().lower() in {"x86_64", "amd64"}:
    os.environ["OPENBLAS_CORETYPE"] = "Haswell"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
