import os
import sys
import tempfile

# Must be set BEFORE config/database are imported anywhere.
_TMP = tempfile.mkdtemp(prefix="chatbot_tests_")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["EMBEDDING_BACKEND"] = "hash"
os.environ["GROQ_API_KEY"] = "test-key"
os.environ["CHROMA_DIR"] = f"{_TMP}/chroma"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402

from database import SessionLocal, init_db  # noqa: E402
from models import User  # noqa: E402
from services.container import build_services  # noqa: E402
from tests.fakes import FakeChat  # noqa: E402

init_db()


@pytest.fixture
def svc(tmp_path):
    return build_services(llm=FakeChat(), persist_dir=str(tmp_path / "chroma"))


@pytest.fixture
def make_user():
    def _make(name="Test"):
        db = SessionLocal()
        user = User(name=name, email=f"{name}-{os.urandom(3).hex()}@example.com", password_hash="x")
        db.add(user)
        db.commit()
        uid = user.id
        db.close()
        return uid
    return _make
