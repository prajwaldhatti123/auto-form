from __future__ import annotations

import atexit
import os
import shutil
import tempfile

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="auto-form-test-data-")
atexit.register(shutil.rmtree, _TEST_DATA_DIR, True)
os.environ["AUTO_FORM_DATA_DIR"] = _TEST_DATA_DIR
