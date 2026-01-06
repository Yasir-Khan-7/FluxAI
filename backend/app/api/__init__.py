"""API routes for IDFS"""
from .simulators import router as simulators_router
from .scenarios import router as scenarios_router
from .websocket import router as websocket_router
from .mappings import router as mappings_router
from .connections import router as connections_router

__all__ = [
    "simulators_router",
    "scenarios_router", 
    "websocket_router",
    "mappings_router",
    "connections_router"
]

