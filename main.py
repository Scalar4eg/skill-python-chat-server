import uuid
from datetime import datetime
import json
import logging
import os
import tempfile
from flask import Flask, request, jsonify, render_template
from werkzeug.exceptions import HTTPException
import time

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@app.route("/")
def index_page():
    return "Hello, welcome to Skillbox Chat v1"


db_file = "./data/db.json"


def loadMessages():
    try:
        with open(db_file, "rb") as json_db:
            data = json.load(json_db)
    except FileNotFoundError:
        logger.warning("База %s не найдена, начинаем с пустого списка", db_file)
        return []
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError(f"База {db_file} повреждена: {error}") from error

    messages = data.get("messages")
    if not isinstance(messages, list):
        raise RuntimeError(f"База {db_file} не содержит списка messages")

    return messages


db = loadMessages()


def saveMessages():
    data = {
        "messages": db
    }

    db_dir = os.path.dirname(db_file) or "."
    os.makedirs(db_dir, exist_ok=True)

    # Пишем во временный файл и подменяем базу целиком,
    # чтобы ошибка записи не оставила повреждённый db.json
    tmp_fd, tmp_path = tempfile.mkstemp(dir=db_dir, suffix=".tmp")
    try:
        with os.fdopen(tmp_fd, "w") as json_db:
            json.dump(data, json_db)
            json_db.flush()
            os.fsync(json_db.fileno())
        os.replace(tmp_path, db_file)
    except OSError:
        os.unlink(tmp_path)
        raise


@app.route("/form")
def form():
    return render_template("form.html")


# POST - как правило означает изменение данных
# GET - запрос, который ничего не меняет

@app.route("/sendMessage")
def send_message():
    name = request.args.get("name")
    text = request.args.get("text")

    if name is None or text is None:
        return jsonify({"error": "Параметры name и text обязательны"}), 400

    name_len = len(name)  # длина имени
    text_len = len(text)  # длина текста

    if name_len > 100 or name_len < 3:
        return jsonify({"error": "Имя должно быть от 3 до 100 символов"}), 400

    if text_len < 1 or text_len > 3000:
        return jsonify({"error": "Текст должен быть от 1 до 3000 символов"}), 400

    message = {
        "id": str(uuid.uuid4()),
        "name": name,
        "text": text,
        "time": time.time()  # таймстемп
    }
    db.append(message)  # Добавляем новое сообщение в список
    try:
        saveMessages()
    except OSError:
        db.remove(message)
        logger.exception("Не удалось сохранить сообщение в %s", db_file)
        return jsonify({"error": "Не удалось сохранить сообщение"}), 500

    return jsonify({"status": "OK", "id": message["id"]})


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
    raw_timestamp = request.args.get("after_timestamp")
    if raw_timestamp is None:
        return jsonify({"error": "Параметр after_timestamp обязателен"}), 400

    try:
        after_timestamp = float(raw_timestamp)
    except ValueError:
        return jsonify({"error": "Параметр after_timestamp должен быть числом"}), 400

    result = []  # Все сообщения, отправленные после after_timestamp
    for message in db:
        if message["time"] > after_timestamp:
            result.append(message)

    return {"messages": result}


@app.errorhandler(HTTPException)
def handle_http_error(error):
    return jsonify({"error": error.description}), error.code


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    logger.exception("Необработанная ошибка при обработке %s", request.path)
    return jsonify({"error": "Внутренняя ошибка сервера"}), 500


# https://docs.python.org/3/

app.run(host="0.0.0.0", port=80)
