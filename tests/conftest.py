import importlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def main(tmp_path, monkeypatch):
    db_file = tmp_path / "db.json"
    db_file.write_text(json.dumps({"messages": []}))
    monkeypatch.setenv("CHAT_DB_FILE", str(db_file))

    module = importlib.import_module("main")
    module = importlib.reload(module)
    module.test_db_file = db_file
    return module


@pytest.fixture
def client(main):
    main.app.config["TESTING"] = True
    return main.app.test_client()
