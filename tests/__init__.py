"""Everything the tests and gates write to the temp folder goes into one folder, removed when Python ends."""

import atexit
import shutil
import tempfile

tempfile.tempdir = tempfile.mkdtemp(prefix="rad2v-tests-")
atexit.register(shutil.rmtree, tempfile.tempdir, ignore_errors=True)
