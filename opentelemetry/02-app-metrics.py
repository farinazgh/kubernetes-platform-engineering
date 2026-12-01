import time

import requests

from flask import Flask, Response, make_response, request

from user_repository import FaultInjectingRepository, MockUserRepository
from config_metric import (
    configure_metrics_pipeline,
    create_http_request_metrics,
    create_system_resource_metrics,
)

# global variables
app = Flask(__name__)


@app.before_request
def before_request():
    workload_instruments["traffic_volume"].add(
        1, attributes={"http.route": request.path}
    )
    request.environ["request_start"] = time.time_ns()


@app.after_request
def after_request(response: Response) -> Response:
    workload_instruments["request_latency"].record(
        amount=(time.time_ns() - request.environ["request_start"]) / 1_000_000_000,
        attributes={
            "http.request.method": request.method,
            "http.route": request.path,
            "http.response.status_code": response.status_code,
        },
    )
    return response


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
    # workload_instruments['traffic_volume'].add(1, {"result": choice(['win', 'lose', 'draw']) })
    return f"Hello, World! It's currently {current_time}"


if __name__ == "__main__":
    # setup metrics
    meter = configure_metrics_pipeline("app-metrics", "0.1")
    workload_instruments = create_http_request_metrics(meter)
    rc_instruments = create_system_resource_metrics(meter)

    user_repository = FaultInjectingRepository(client=MockUserRepository())
    app.run(host="0.0.0.0", debug=False)
    # app.run(host="0.0.0.0", debug=True)
