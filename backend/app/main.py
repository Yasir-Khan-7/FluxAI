"""
Industrial Data Flow Simulator (IDFS) - Main Application
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.openapi.docs import get_swagger_ui_html
import structlog
import logging
import os

from app.config import settings
from app.core.state import init_app_state, get_app_state
from app.api import (
    simulators_router,
    scenarios_router,
    websocket_router,
    mappings_router,
    connections_router
)

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.dev.ConsoleRenderer() if settings.debug else structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logging.basicConfig(
    format="%(message)s",
    level=logging.DEBUG if settings.debug else logging.INFO,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info(
        "Starting Industrial Data Flow Simulator",
        version=settings.app_version,
        debug=settings.debug
    )
    
    state = init_app_state()
    
    # Load default scenarios if they exist
    scenarios_path = settings.scenarios_path
    if os.path.exists(scenarios_path):
        import yaml
        from app.models.schemas import ScenarioDefinition
        
        for filename in os.listdir(scenarios_path):
            if filename.endswith(('.yaml', '.yml')):
                try:
                    with open(os.path.join(scenarios_path, filename)) as f:
                        data = yaml.safe_load(f)
                        scenario = ScenarioDefinition(**data)
                        state.scenarios[scenario.name] = scenario
                        logger.info("Loaded scenario", name=scenario.name)
                except Exception as e:
                    logger.warning(
                        "Failed to load scenario",
                        filename=filename,
                        error=str(e)
                    )
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    await state.cleanup()
    logger.info("Shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="""
    Industrial Data Flow Simulator (IDFS) - A powerful internal tool for 
    simulating and validating data flows in industrial automation environments.
    
    ## Features
    
    - **Protocol Simulators**: OPC UA, Modbus TCP, MQTT, REST API
    - **Scenario Engine**: Time-based scenarios with patterns
    - **Data Mapping**: Transform and validate data between sources
    - **Real-time Streaming**: WebSocket support for live data
    
    ## Quick Start
    
    1. Create a simulator using POST /api/simulators
    2. Start the simulator using POST /api/simulators/{name}/start
    3. Connect to WebSocket at /ws/data for real-time updates
    4. Load and run scenarios using /api/scenarios
    """,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(simulators_router)
app.include_router(scenarios_router)
app.include_router(mappings_router)
app.include_router(connections_router)
app.include_router(websocket_router)


# Health check endpoint
@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    state = get_app_state()
    running_simulators = sum(1 for s in state.simulators.values() if s.status.value == "running")
    return {
        "status": "healthy",
        "version": settings.app_version,
        "simulators": len(state.simulators),
        "running_simulators": running_simulators,
        "scenarios": len(state.scenarios),
        "engine_status": state.engine.status
    }


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/api/docs",
        "swagger": "/swagger/index.html",
        "health": "/health",
        "websocket": "/ws/data"
    }


# Swagger UI at /swagger/index.html
@app.get("/swagger/index.html", include_in_schema=False)
@app.get("/swagger", include_in_schema=False)
@app.get("/swagger/", include_in_schema=False)
async def swagger_ui_html():
    """Serve Swagger UI at /swagger/index.html"""
    return get_swagger_ui_html(
        openapi_url="/api/openapi.json",
        title=f"{settings.app_name} - Swagger UI",
        swagger_js_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js",
        swagger_css_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css",
        swagger_favicon_url="https://fastapi.tiangolo.com/img/favicon.png"
    )


# Serve static files for frontend (if exists)
frontend_path = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")
    
    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str):
        """Serve frontend for any unmatched routes"""
        file_path = os.path.join(frontend_path, full_path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(frontend_path, "index.html"))


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="debug" if settings.debug else "info"
    )

