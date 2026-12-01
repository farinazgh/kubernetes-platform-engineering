import time

import requests
from flask import Flask, make_response

from user_repository import FaultInjectingRepository, MockUserRepository

# global variables
app = Flask(__name__)


@app.route("/users", methods=["GET"])
def get_user():
    user, status = user_repository.get_user(123)
    data = {}
    if user is not None:
        data = {"id": user.id, "name": user.name, "address": user.address}
    response = make_response(data, status)
    return response


def call_echo_service():
    time.sleep(0.1)
    url = "http://localhost:6000/"
    response = requests.get(url)
    return response


@app.route("/")
def hello_world():
    call_echo_service()
    current_time = time.strftime("%a, %d %b %Y %H:%M:%S", time.gmtime())
    return f"Hello, World! It's currently {current_time}"


if __name__ == "__main__":
    user_repository = FaultInjectingRepository(client=MockUserRepository())
    app.run(host="0.0.0.0", debug=False)
    # app.run(host="0.0.0.0", debug=True)
