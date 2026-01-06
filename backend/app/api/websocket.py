"""
WebSocket routes for real-time data streaming
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from typing import Set, Optional
import asyncio
import json
from datetime import datetime
import structlog

from app.models.schemas import DataPoint, WebSocketMessage
from app.core.state import get_app_state, AppState

logger = structlog.get_logger()
router = APIRouter(tags=["WebSocket"])


class ConnectionManager:
    """Manages WebSocket connections"""
    
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self._lock = asyncio.Lock()
    
    async def connect(self, websocket: WebSocket):
        """Accept and register a new connection"""
        await websocket.accept()
        async with self._lock:
            self.active_connections.add(websocket)
        logger.info(
            "WebSocket connected",
            total_connections=len(self.active_connections)
        )
    
    async def disconnect(self, websocket: WebSocket):
        """Remove a connection"""
        async with self._lock:
            self.active_connections.discard(websocket)
        logger.info(
            "WebSocket disconnected",
            total_connections=len(self.active_connections)
        )
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connections"""
        if not self.active_connections:
            return
        
        message_str = json.dumps(message, default=str)
        
        # Send to all connections, removing failed ones
        failed = set()
        async with self._lock:
            for connection in self.active_connections:
                try:
                    await connection.send_text(message_str)
                except Exception:
                    failed.add(connection)
            
            self.active_connections -= failed
    
    async def send_personal(self, websocket: WebSocket, message: dict):
        """Send message to specific connection"""
        try:
            await websocket.send_text(json.dumps(message, default=str))
        except Exception as e:
            logger.error("Failed to send personal message", error=str(e))


# Global connection manager
manager = ConnectionManager()


def get_connection_manager() -> ConnectionManager:
    """Get the connection manager"""
    return manager


@router.websocket("/ws/data")
async def websocket_data_stream(
    websocket: WebSocket
):
    """
    WebSocket endpoint for real-time data streaming.
    
    Clients receive:
    - Data updates from all simulators
    - Scenario status changes
    - Validation results
    
    Clients can send:
    - Subscribe/unsubscribe to specific tags
    - Request current values
    """
    await manager.connect(websocket)
    
    # Get app state
    from app.core.state import app_state
    
    # Track subscriptions for this connection
    subscribed_tags: Set[str] = set()
    subscribe_all = True  # Default to all tags
    
    try:
        while True:
            try:
                # Wait for client messages with timeout
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=0.1
                )
                
                message = json.loads(data)
                await handle_client_message(
                    websocket, 
                    message, 
                    subscribed_tags,
                    app_state
                )
                
            except asyncio.TimeoutError:
                # No message received, continue
                pass
            except json.JSONDecodeError:
                await manager.send_personal(websocket, {
                    "type": "error",
                    "payload": "Invalid JSON"
                })
            
            # Small delay to prevent tight loop
            await asyncio.sleep(0.01)
            
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
    except Exception as e:
        logger.error("WebSocket error", error=str(e))
        await manager.disconnect(websocket)


async def handle_client_message(
    websocket: WebSocket,
    message: dict,
    subscribed_tags: Set[str],
    state: AppState
):
    """Handle incoming WebSocket messages from clients"""
    msg_type = message.get("type")
    payload = message.get("payload", {})
    
    if msg_type == "subscribe":
        # Subscribe to specific tags
        tags = payload.get("tags", [])
        subscribed_tags.update(tags)
        await manager.send_personal(websocket, {
            "type": "subscribed",
            "payload": {"tags": list(subscribed_tags)}
        })
    
    elif msg_type == "unsubscribe":
        # Unsubscribe from tags
        tags = payload.get("tags", [])
        subscribed_tags -= set(tags)
        await manager.send_personal(websocket, {
            "type": "unsubscribed",
            "payload": {"tags": list(subscribed_tags)}
        })
    
    elif msg_type == "get_current":
        # Get current values
        values = []
        for name, simulator in state.simulators.items():
            try:
                sim_values = await simulator.read_all_values()
                values.extend([v.model_dump() for v in sim_values])
            except Exception as e:
                logger.warning(
                    "Failed to read simulator values",
                    simulator=name,
                    error=str(e)
                )
        
        await manager.send_personal(websocket, {
            "type": "current_values",
            "payload": values,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })
    
    elif msg_type == "get_state":
        # Get engine state
        await manager.send_personal(websocket, {
            "type": "state",
            "payload": state.engine.get_state(),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })
    
    elif msg_type == "ping":
        # Respond to ping
        await manager.send_personal(websocket, {
            "type": "pong",
            "timestamp": datetime.utcnow().isoformat() + "Z"
        })


async def broadcast_data_point(data_point: DataPoint):
    """Broadcast a data point to all connected clients"""
    await manager.broadcast({
        "type": "data",
        "payload": data_point.model_dump(),
        "timestamp": datetime.utcnow().isoformat() + "Z"
    })


async def broadcast_status(status: str, details: dict = None):
    """Broadcast status update to all connected clients"""
    await manager.broadcast({
        "type": "status",
        "payload": {
            "status": status,
            "details": details or {}
        },
        "timestamp": datetime.utcnow().isoformat() + "Z"
    })


async def broadcast_validation(result: dict):
    """Broadcast validation result to all connected clients"""
    await manager.broadcast({
        "type": "validation",
        "payload": result,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    })

