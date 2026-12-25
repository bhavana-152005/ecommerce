"""Every test file uses a temporary database, never the one your local shop runs on."""
import os
import tempfile

os.environ.setdefault("DATABASE_URL", "sqlite:///" + tempfile.mkdtemp().replace("\\", "/") + "/test.db")

import app  # noqa: E402,F401
