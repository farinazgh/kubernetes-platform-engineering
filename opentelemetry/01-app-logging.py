import logging
import time

import requests

from flask import Flask, make_response

from user_repository import FaultInjectingRepository, MockUserRepository
from config_logging import create_logging_handler

handler = create_logging_handler("app-logging", "0.1")

logging.basicConfig(level=logging.INFO)

# global variables
app = Flask(__name__)
logger = logging.getLogger()
logger.addHandler(handler)


@app.route("/users", methods=["GET"])
def get_user():
    user, status = user_repository.get_user(123)
    logging.info(f"Found user {user!s} with status {status}")
    data = {}
    if user is not None:
        data = {"id": user.id, "name": user.name, "address": user.address}
    else:
        logging.warning(f"Could not find user with id {123}")
    logging.debug(f"Collected data is {data}")
    response = make_response(data, status)
    logging.debug(f"Generated response {response}")
    return response


def call_echo_service():
    time.sleep(0.1)
    url = "http://localhost:6000/"
    response = requests.get(url)
    logging.info(response.json())
    return response


@app.route("/")
def hello_world():
    call_echo_service()
    logging.info("Info from the hello_world function")
    current_time = time.strftime("%a, %d %b %Y %H:%M:%S", time.gmtime())
    return f"Hello, World! It's currently {current_time}"


if __name__ == "__main__":
    user_repository = FaultInjectingRepository(client=MockUserRepository())
    app.run(host="0.0.0.0", debug=False)
    # app.run(host="0.0.0.0", debug=True)
