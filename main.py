import json
import os
import time
import uuid
from datetime import datetime
from threading import Lock

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

MAX_MESSAGES = 10000

db_file = os.environ.get("CHAT_DB_FILE", "./data/db.json")
db_lock = Lock()


def loadMessages():
    if not os.path.exists(db_file):
        return []
    with open(db_file, "rb") as json_db:
        return json.load(json_db)["messages"]


db = loadMessages()


def saveMessages():
    os.makedirs(os.path.dirname(db_file) or ".", exist_ok=True)
    tmp_file = db_file + ".tmp"
    with open(tmp_file, "w") as json_db:
        json.dump({"messages": db}, json_db)
    os.replace(tmp_file, db_file)


@app.route("/")
def index_page():
    return "Hello, welcome to Skillbox Chat v1"


@app.route("/form")
def form():
    return render_template("form.html")


# POST - как правило означает изменение данных
# GET - запрос, который ничего не меняет

@app.route("/sendMessage", methods=["POST"])
def send_message():
    name = request.form.get("name")
    text = request.form.get("text")

    if name is None or text is None:
        return jsonify({"error": "name and text are required"}), 400

    name_len = len(name)  # длина имени
    text_len = len(text)  # длина текста

    if name_len > 100 or name_len < 3:
        return jsonify({"error": "invalid name length"}), 400

    if text_len < 1 or text_len > 3000:
        return jsonify({"error": "invalid text length"}), 400

    message = {
        "id": str(uuid.uuid4()),
        "name": name,
        "text": text,
        "time": time.time()  # таймстемп
    }

    with db_lock:
        db.append(message)  # Добавляем новое сообщение в список
        del db[:-MAX_MESSAGES]
        saveMessages()

    return jsonify({"status": "ok"})


# Распечатать все сообщения
def print_messages(messages):
    for message in messages:
        name = message["name"]
        text = message["text"]
        message_time = message["time"]
        time_pretty = datetime.fromtimestamp(message_time)

        print(f"[{name}] / {time_pretty}")
        print(text)
        print()


# http://127.0.0.1:5000/messages?after_timestamp=19191
# Собирать все сообщения, после опредленного времени
@app.route("/messages")
def get_messages():
    try:
        after_timestamp = float(request.args.get("after_timestamp", 0))
    except ValueError:
        return jsonify({"error": "after_timestamp must be a number"}), 400

    with db_lock:
        # Все сообщения, отправленные после after_timestamp
        result = [message for message in db if message["time"] > after_timestamp]

    return jsonify({"messages": result})


# https://docs.python.org/3/

if __name__ == "__main__":
    app.run(
        host=os.environ.get("CHAT_HOST", "127.0.0.1"),
        port=int(os.environ.get("CHAT_PORT", "5000")),
        debug=False,
    )
