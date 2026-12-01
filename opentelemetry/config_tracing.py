from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider

# from opentelemetry.sdk.trace.export import BatchSpanProcessor
# from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
)

from resource_utils import create_resource


def create_tracing_pipeline() -> BatchSpanProcessor:
    """Create a span processor that exports spans to the console."""
    exporter = ConsoleSpanExporter()
    span_processor = BatchSpanProcessor(exporter)
    return span_processor


def create_tracer(name: str, version: str) -> trace.Tracer:
    """Configure the global tracer provider and return a tracer for the given service."""
    rc = create_resource(name, version)
    processor = create_tracing_pipeline()
    provider = TracerProvider(resource=rc)
    provider.add_span_processor(processor)
    trace.set_tracer_provider(provider)
    tracer = trace.get_tracer(name, version)
    return tracer
