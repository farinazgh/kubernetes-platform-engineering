import logging
import time

import requests
from flask import Flask, Response, make_response, request
from opentelemetry import context
from opentelemetry.propagate import extract, inject
from opentelemetry.trace import SpanKind, Status, StatusCode, get_current_span

from config_logging import create_logging_handler
from config_metric import (
    create_http_request_metrics,
    create_system_resource_metrics,
    configure_metrics_pipeline,
)
from config_tracing import create_tracer
from user_repository import FaultInjectingRepository, MockUserRepository

# Shared identity for all three telemetry signals
SERVICE_NAME = "app-all-signals"
SERVICE_VERSION = "0.1"

app = Flask(__name__)
tracer = create_tracer(SERVICE_NAME, SERVICE_VERSION)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger()

handler = create_logging_handler(SERVICE_NAME, SERVICE_VERSION)
logger.addHandler(handler)


# Traces: extract incoming context before processing the request.
@app.before_request
def attach_context_with_trace_header():
    ctx = extract(request.headers)
    request.environ["previous_ctx_token"] = context.attach(ctx)


# Metrics: count requests and start the timer.
@app.before_request
def before_request():
    request.environ["request_start"] = time.perf_counter_ns()
    workload_instruments["traffic_volume"].add(
        1, attributes={"http.route": request.path}
    )


# Metrics: record request duration and count unsuccessful HTTP responses.
@app.after_request
def after_request(response: Response) -> Response:
    attributes = {
        "http.request.method": request.method,
        "http.route": request.path,
        "http.response.status_code": response.status_code,
    }
    workload_instruments["request_latency"].record(
        amount=(time.perf_counter_ns() - request.environ["request_start"])
        / 1_000_000_000,
        attributes=attributes,
    )
    if response.status_code >= 400:
        workload_instruments["error_rate"].add(1, attributes=attributes)
    return response


# Traces: restore the previous context even when a request fails.
@app.teardown_request
def restore_context_on_teardown(err):
    previous_ctx_token = request.environ.pop("previous_ctx_token", None)
    if previous_ctx_token is not None:
        context.detach(previous_ctx_token)


@app.route("/users", methods=["GET"])
@tracer.start_as_current_span("users", kind=SpanKind.SERVER)
def get_user():
    user, status = user_repository.get_user(123)
    logging.info("User lookup completed with status %s", status)
    data = {}
    if user is not None:
        data = {"id": user.id, "name": user.name, "address": user.address}
    else:
        logging.warning("Could not find user with id %s", 123)
    logging.debug("User data present: %s", bool(data))
    response = make_response(data, status)
    logging.debug("Generated response with status %s", response.status_code)

    span = get_current_span()
    span.set_attributes(
        {
            "http.request.method": request.method,
            "url.path": request.path,
            "http.response.status_code": response.status_code,
        }
    )
    if response.status_code >= 500:
        span.set_status(Status(StatusCode.ERROR))
    return response


@tracer.start_as_current_span("call_echo_service")
def call_echo_service():
    headers = {}
    inject(headers)

    time.sleep(0.1)
    url = "http://localhost:6000/"
    response = requests.get(url, headers=headers)

    # Logs: emitted while the child span is active.
    logging.info("Echo service responded with status %s", response.status_code)
    echoed_headers = response.json()["request"]["headers"]
    logging.info("Echoed traceparent: %s", echoed_headers.get("traceparent"))
    return response


@app.route("/")
@tracer.start_as_current_span("hello_world", kind=SpanKind.SERVER)
def hello_world():
    call_echo_service()
    logging.info("Info from the hello_world function")
    current_time = time.strftime("%a, %d %b %Y %H:%M:%S", time.gmtime())
    response = make_response(f"Hello, World! It's currently {current_time}")

    span = get_current_span()
    span.set_attributes(
        {
            "http.request.method": request.method,
            "url.path": request.path,
            "http.response.status_code": response.status_code,
        }
    )
    return response


if __name__ == "__main__":
    # Metrics: initialize readers and instruments once.
    meter = configure_metrics_pipeline(SERVICE_NAME, SERVICE_VERSION)
    workload_instruments = create_http_request_metrics(meter)
    rc_instruments = create_system_resource_metrics(meter)

    user_repository = FaultInjectingRepository(client=MockUserRepository())
    # The Flask reloader would initialize providers and the metrics port twice.
    app.run(host="0.0.0.0", debug=False)
