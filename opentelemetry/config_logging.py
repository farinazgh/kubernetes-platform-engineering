from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import (
    ConsoleLogExporter,
    SimpleLogRecordProcessor,
)

from resource_utils import create_resource


def create_logging_handler(name: str, version: str) -> LoggingHandler:
    rc = create_resource(name, version)
    provider = LoggerProvider(resource=rc)

    processor = SimpleLogRecordProcessor(ConsoleLogExporter())
    provider.add_log_record_processor(processor)

    return LoggingHandler(logger_provider=provider)
