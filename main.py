import uuid
from datetime import datetime
from flask import Flask, request, render_template
import time

from utils import read_json, write_json, is_valid_length

app = Flask(__name__)


@app.route("/")
def index_page():
    return "Hello, welcome to Skillbox Chat v1"


db_file = "./data/db.json"
db = read_json(db_file)["messages"]


def saveMessages():
    write_json(db_file, {"messages": db})


@app.route("/form")
def form():
    return render_template("form.html")


# POST - как правило означает изменение данных
# GET - запрос, который ничего не меняет

@app.route("/sendMessage")
def send_message():
    name = request.args["name"]
    text = request.args["text"]

    if not is_valid_length(name, 3, 100):
        return "ERROR"  # Невалидный запрос

    if not is_valid_length(text, 1, 3000):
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

app.run(host="0.0.0.0", port=80)
