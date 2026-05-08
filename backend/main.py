import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    abdm,
    ambulance,
    appointments,
    auth,
    calls,
    campaigns,
    conversations,
    corporate,
    family,
    graph,
    patients,
    pharmacy,
    pro,
    providers,
    reports,
    subscriptions,
    webhook,
)
from app.config import settings
from app.database import engine
from app.tasks.celery_app import celery_app

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(
        "healthline_startup",
        environment=settings.environment,
        version="0.1.0",
    )

    # Initialize LangGraph checkpointer for conversation persistence
    try:
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        from app.agents.graph import checkpointer, compiled_graph, graph_builder

        checkpointer_instance = AsyncPostgresSaver(conn=engine)
        await checkpointer_instance.setup()

        # Set global checkpointer and compile graph
        import app.agents.graph as graph_module
        graph_module.checkpointer = checkpointer_instance
        graph_module.compiled_graph = graph_builder.compile(checkpointer=checkpointer_instance)

        logger.info("langgraph_checkpointer_initialized")
    except Exception as e:
        logger.warning("langgraph_checkpointer_init_failed", error=str(e))
        # Compile without checkpointer as fallback
        from app.agents.graph import compiled_graph, graph_builder
        import app.agents.graph as graph_module
        graph_module.compiled_graph = graph_builder.compile()
        logger.warning("langgraph_compiled_without_checkpointer")

    yield

    # Shutdown
    logger.info("healthline_shutdown")
    await engine.dispose()


app = FastAPI(
    title="HealthLine API",
    description="WhatsApp-as-a-Healthcare-OS — India's AI health assistant",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(webhook.router, prefix="/webhook", tags=["whatsapp"])
app.include_router(calls.router, prefix="/api/v1/calls", tags=["calls"])
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(providers.router, prefix="/api/v1/providers", tags=["providers"])
app.include_router(patients.router, prefix="/api/v1/patients", tags=["patients"])
app.include_router(appointments.router, prefix="/api/v1/appointments", tags=["appointments"])
app.include_router(pharmacy.router, prefix="/api/v1/pharmacy", tags=["pharmacy"])
app.include_router(ambulance.router, prefix="/api/v1/ambulance", tags=["ambulance"])
app.include_router(reports.router, prefix="/api/v1/reports", tags=["reports"])
app.include_router(conversations.router, prefix="/api/v1/conversations", tags=["conversations"])
app.include_router(graph.router, prefix="/api/v1/graph", tags=["graph"])
app.include_router(subscriptions.router, prefix="/api/v1/subscriptions", tags=["subscriptions"])
app.include_router(campaigns.router, prefix="/api/v1/campaigns", tags=["campaigns"])
app.include_router(pro.router, prefix="/api/v1/pro", tags=["pro"])
app.include_router(family.router, prefix="/api/v1/family", tags=["family"])
app.include_router(corporate.router, prefix="/api/v1/corporate", tags=["corporate"])
app.include_router(abdm.router, prefix="/api/v1/abdm", tags=["abdm"])


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "healthline-api",
        "version": "0.1.0",
    }


@app.get("/")
async def root():
    return {
        "message": "Welcome to HealthLine API",
        "docs": "/docs",
        "version": "0.1.0",
    }
