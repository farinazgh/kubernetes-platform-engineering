from typing import Any

# Raw system measurements
import psutil

# OpenTelemetry Metrics API and instruments
from opentelemetry import metrics
from opentelemetry.metrics import Counter, Histogram, ObservableGauge

# SDK: manages collection, aggregation and metric configuration
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.view import (
    DropAggregation,
    ExplicitBucketHistogramAggregation,
    View,
)

# Readers and exporters
from opentelemetry.sdk.metrics.export import (
    ConsoleMetricExporter,
    MetricReader,
    PeriodicExportingMetricReader,
)
from opentelemetry.exporter.prometheus import PrometheusMetricReader

# HTTP endpoint for Prometheus scraping
from prometheus_client import start_http_server

# Service and host identity
from resource_utils import create_resource


def create_metric_transformation_rules() -> list[View]:
    """Views: control how measurements are aggregated and exposed."""

    return [
        # Rename an exported metric
        View(
            instrument_type=Counter,
            instrument_name="traffic_volume",
            name="test",
        ),
        # Exclude an instrument from metric output
        View(
            instrument_type=ObservableGauge,
            instrument_name="process.cpu.utilization",
            aggregation=DropAggregation(),
        ),
        # Customize aggregation buckets for all histograms
        View(
            instrument_type=Histogram,
            instrument_name="*",
            aggregation=ExplicitBucketHistogramAggregation((1, 21, 50, 100, 1000)),
        ),
    ]


def create_console_metric_reader(export_interval: int) -> MetricReader:
    """Push: collect and export metrics to console periodically."""

    return PeriodicExportingMetricReader(
        exporter=ConsoleMetricExporter(),
        export_interval_millis=export_interval,
    )


def create_prometheus_metric_reader(
    http_server_port: int = 8000,
) -> MetricReader:
    """Pull: expose metrics over HTTP for Prometheus scraping."""

    start_http_server(port=http_server_port, addr="localhost")

    return PrometheusMetricReader()


def configure_metrics_pipeline(name: str, version: str) -> metrics.Meter:
    """MeterProvider: configure resource, views and readers."""

    resource = create_resource(name, version)
    views = create_metric_transformation_rules()

    console_reader = create_console_metric_reader(5000)
    prometheus_reader = create_prometheus_metric_reader(8000)

    provider = MeterProvider(
        resource=resource,
        views=views,
        metric_readers=[console_reader, prometheus_reader],
    )

    # Register the global MeterProvider
    metrics.set_meter_provider(provider)

    # Obtain a meter for creating instruments
    return metrics.get_meter(name, version)


def create_http_request_metrics(
    meter: metrics.Meter,
) -> dict[str, Any]:
    """Synchronous instruments: application records measurements."""

    # Counter: how many requests?
    traffic_volume = meter.create_counter(
        name="traffic_volume",
        unit="request",
        description="Total number of requests",
    )

    # Counter: how many failed requests?
    error_rate = meter.create_counter(
        name="error_rate",
        unit="request",
        description="Total number of failed requests",
    )

    # Histogram: how long did requests take?
    request_latency = meter.create_histogram(
        name="http.server.request.duration",
        unit="s",
        description="Request duration in seconds",
    )

    return {
        "traffic_volume": traffic_volume,
        "error_rate": error_rate,
        "request_latency": request_latency,
    }


def create_system_resource_metrics(
    meter: metrics.Meter,
) -> dict[str, Any]:
    """Asynchronous instruments: SDK invokes measurement callbacks."""

    # ObservableGauge: current host CPU utilization (0–1)
    cpu_util_gauge = meter.create_observable_gauge(
        name="process.cpu.utilization",
        callbacks=[
            lambda x: [metrics.Observation(psutil.cpu_percent(interval=1) / 100)]
        ],
        unit="1",
        description="Host CPU utilization",
    )

    # ObservableUpDownCounter: current host memory usage in bytes
    memory_usage = meter.create_observable_up_down_counter(
        name="process.memory.usage",
        callbacks=[lambda x: [metrics.Observation(psutil.virtual_memory().used)]],
        unit="By",
        description="Host memory usage",
    )

    return {
        "cpu_utilization": cpu_util_gauge,
        "memory_used": memory_usage,
    }
