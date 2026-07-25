import os
import uuid
from datetime import datetime
import json
from flask import Flask, request, abort, render_template
import time

app = Flask(__name__)


@app.route("/")
def index_page():
    return "Hello, welcome to Skillbox Chat v1"


db_file = os.environ.get("CHAT_DB_FILE", "./data/db.json")
if not os.path.exists(db_file):
    with open(db_file, "w") as new_db:
        json.dump({"messages": []}, new_db)
json_db = open(db_file, "rb")
data = json.load(json_db)
db = data["messages"]


def saveMessages():
    data = {
        "messages": db
    }
    json_db = open(db_file, "w")
    json.dump(data, json_db)


@app.route("/form")
def form():
    return render_template("form.html")


# POST - как правило означает изменение данных
# GET - запрос, который ничего не меняет

@app.route("/sendMessage")
def send_message():
    name = request.args["name"]
    text = request.args["text"]

    name_len = len(name)  # длина имени
    text_len = len(text)  # длина текста

    if name_len > 100 or name_len < 3:
        return "ERROR"  # Невалидный запрос

    if text_len < 1 or text_len > 3000:
        return "ERROR"

    message = {
        "id": str(uuid.uuid4()),
        "name": name,
        "text": text,
        "time": time.time()  # таймстемп
    }
    db.append(message)  # Добавляем новое сообщение в список
    saveMessages()

    return "OK"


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


# print_messages(db)

# http://127.0.0.1:5000/messages?after_timestamp=19191
# Собирать все сообщения, после опредленного времени
@app.route("/messages")
def get_messages():
    after_timestamp = float(request.args["after_timestamp"])
    result = []  # Все сообщения, отправленные после after_timestamp
    for message in db:
        if message["time"] > after_timestamp:
            result.append(message)

    return {"messages": result}


# https://docs.python.org/3/

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80)
