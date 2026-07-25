import json

import pytest


def stored_messages(main):
    return json.loads(main.test_db_file.read_text())["messages"]


def test_index_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.data.decode() == "Hello, welcome to Skillbox Chat v1"


def test_form_page_renders_template(client):
    response = client.get("/form")
    assert response.status_code == 200
    body = response.data.decode()
    assert 'id="chat_window"' in body
    assert 'id="name"' in body
    assert 'id="text"' in body


def test_db_file_is_created_when_missing(tmp_path, monkeypatch):
    import importlib

    db_file = tmp_path / "missing.json"
    monkeypatch.setenv("CHAT_DB_FILE", str(db_file))
    module = importlib.reload(importlib.import_module("main"))

    assert db_file.exists()
    assert module.db == []


def test_send_message_stores_message(client, main):
    response = client.get("/sendMessage", query_string={"name": "Mike", "text": "hi"})

    assert response.data.decode() == "OK"
    assert len(main.db) == 1
    message = main.db[0]
    assert message["name"] == "Mike"
    assert message["text"] == "hi"
    assert isinstance(message["time"], float)
    assert message["id"]
    assert stored_messages(main) == main.db


def test_send_message_generates_unique_ids(client, main):
    client.get("/sendMessage", query_string={"name": "Mike", "text": "one"})
    client.get("/sendMessage", query_string={"name": "Mike", "text": "two"})

    ids = {message["id"] for message in main.db}
    assert len(ids) == 2


def test_send_message_missing_args_returns_400(client):
    assert client.get("/sendMessage", query_string={"name": "Mike"}).status_code == 400


def test_send_message_rejects_invalid_input(client, main):
    cases = [
        {"name": "ab", "text": "hi"},
        {"name": "a" * 101, "text": "hi"},
        {"name": "Mike", "text": ""},
        {"name": "Mike", "text": "x" * 3001},
    ]
    for query in cases:
        response = client.get("/sendMessage", query_string=query)
        assert response.data.decode() == "ERROR", query

    assert main.db == []
    assert stored_messages(main) == []


def test_send_message_accepts_boundary_lengths(client, main):
    client.get("/sendMessage", query_string={"name": "abc", "text": "x"})
    client.get("/sendMessage", query_string={"name": "a" * 100, "text": "x" * 3000})

    assert len(main.db) == 2


def test_get_messages_filters_by_timestamp(client, main):
    main.db.extend(
        [
            {"id": "1", "name": "a", "text": "old", "time": 10.0},
            {"id": "2", "name": "b", "text": "new", "time": 30.0},
        ]
    )

    response = client.get("/messages", query_string={"after_timestamp": "20"})

    assert response.status_code == 200
    assert [m["text"] for m in response.get_json()["messages"]] == ["new"]


def test_get_messages_is_exclusive_on_boundary(client, main):
    main.db.append({"id": "1", "name": "a", "text": "edge", "time": 20.0})

    response = client.get("/messages", query_string={"after_timestamp": "20"})

    assert response.get_json()["messages"] == []


def test_get_messages_empty_db(client):
    response = client.get("/messages", query_string={"after_timestamp": "0"})
    assert response.get_json() == {"messages": []}


def test_get_messages_invalid_timestamp_raises(client):
    with pytest.raises(ValueError):
        client.get("/messages", query_string={"after_timestamp": "nan-value"})


def test_save_messages_persists_current_db(main):
    main.db.append({"id": "1", "name": "a", "text": "t", "time": 1.0})
    main.saveMessages()

    assert stored_messages(main) == main.db


def test_print_messages_outputs_name_and_text(main, capsys):
    main.print_messages([{"name": "Mike", "text": "hello", "time": 0.0}])

    output = capsys.readouterr().out
    assert "[Mike]" in output
    assert "hello" in output
