import logfire
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource

from src.config import settings

_observability_initialized = False

def setup_observability():
    """
    Initialize observability with Logfire and OpenTelemetry.
    This should be called once at application startup.
    Gracefully handles cases where OTLP collector is not available.
    """
    global _observability_initialized
    
    if _observability_initialized:
        return
    
    # 1. Configure Logfire (if token provided)
    if settings.logfire_token:
        try:
            logfire.configure(token=settings.logfire_token)
            logfire.instrument_pydantic()
            logfire.instrument_pydantic_ai()
            # Uncomment if using OpenAI
            # logfire.instrument_openai()
        except Exception as e:
            print(f"⚠️  Logfire initialization failed: {e}")
    
    # 2. Configure OpenTelemetry for OTLP export
    resource = Resource(attributes={
        "service.name": "second-brain-agent",
        "service.version": "0.1.0",
    })
    
    tracer_provider = TracerProvider(resource=resource)
    
    # Add OTLP exporter (sends to collector) - only if endpoint is configured
    otlp_enabled = False
    if settings.otlp_endpoint:
        try:
            # Create exporter - connection errors will be handled by BatchSpanProcessor
            otlp_exporter = OTLPSpanExporter(
                endpoint=settings.otlp_endpoint,
                # Don't fail on connection errors - just log them
            )
            # Use a processor that won't crash on connection failures
            processor = BatchSpanProcessor(otlp_exporter)
            tracer_provider.add_span_processor(processor)
            otlp_enabled = True
        except Exception as e:
            print(f"⚠️  OTLP exporter initialization failed: {e}")
            print(f"   Tip: Start OTLP collector with: docker-compose up -d")
    
    # Console exporter disabled - traces go to OTLP/Jaeger only
    # Uncomment below if you want console traces for debugging
    # try:
    #     console_exporter = ConsoleSpanExporter()
    #     tracer_provider.add_span_processor(
    #         BatchSpanProcessor(console_exporter)
    #     )
    # except Exception as e:
    #     print(f"⚠️  Console exporter initialization failed: {e}")
    
    # Set the global tracer provider
    trace.set_tracer_provider(tracer_provider)
    
    _observability_initialized = True
    
    print("✅ Observability initialized")
    if otlp_enabled:
        print(f"   OTLP endpoint: {settings.otlp_endpoint}")
        print(f"   View traces: http://localhost:16686 (Jaeger UI)")
    else:
        print(f"   OTLP: Disabled (collector not available)")
        print(f"   To enable: docker-compose up -d")
    if settings.logfire_token:
        print("   Logfire: Enabled")

