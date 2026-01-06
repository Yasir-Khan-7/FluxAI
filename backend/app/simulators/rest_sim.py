"""
REST API Mock Simulator
Simulates REST API endpoints for testing data flows
"""
import asyncio
from typing import Any, Optional
from datetime import datetime
import structlog

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import uvicorn

from app.simulators.base import BaseSimulator
from app.models.schemas import (
    RESTSimulatorConfig,
    SimulatorStatus,
    DataQuality
)

logger = structlog.get_logger()


class RESTSimulator(BaseSimulator):
    """
    REST API Mock Simulator
    
    Creates a mock REST API server that returns simulated data.
    Useful for testing integrations with external APIs.
    """
    
    def __init__(self, config: RESTSimulatorConfig):
        super().__init__(config)
        self.rest_config = config
        self._app: Optional[FastAPI] = None
        self._server_task: Optional[asyncio.Task] = None
        self._server: Optional[uvicorn.Server] = None
    
    def _create_app(self) -> FastAPI:
        """Create the FastAPI application"""
        app = FastAPI(
            title=f"IDFS REST Simulator - {self.name}",
            description="Mock REST API for testing",
            version="1.0.0"
        )
        
        # Health check endpoint
        @app.get("/health")
        async def health():
            return {"status": "healthy", "simulator": self.name}
        
        # Get all tags endpoint
        @app.get("/api/tags")
        async def get_all_tags():
            result = {}
            for tag_name in self._tags:
                result[tag_name] = {
                    "value": self._values.get(tag_name),
                    "quality": self._qualities.get(tag_name, DataQuality.NOT_AVAILABLE).value,
                    "timestamp": self._timestamps.get(tag_name, datetime.utcnow()).isoformat() + "Z"
                }
            return result
        
        # Get single tag endpoint
        @app.get("/api/tags/{tag_path:path}")
        async def get_tag(tag_path: str):
            # Convert path to tag name (e.g., Motor/Speed -> Motor.Speed)
            tag_name = tag_path.replace("/", ".")
            
            if tag_name not in self._tags:
                raise HTTPException(status_code=404, detail=f"Tag not found: {tag_name}")
            
            return {
                "tag": tag_name,
                "value": self._values.get(tag_name),
                "quality": self._qualities.get(tag_name, DataQuality.NOT_AVAILABLE).value,
                "timestamp": self._timestamps.get(tag_name, datetime.utcnow()).isoformat() + "Z"
            }
        
        # Write tag endpoint
        @app.put("/api/tags/{tag_path:path}")
        async def write_tag(tag_path: str, body: dict):
            tag_name = tag_path.replace("/", ".")
            
            if tag_name not in self._tags:
                raise HTTPException(status_code=404, detail=f"Tag not found: {tag_name}")
            
            value = body.get("value")
            if value is None:
                raise HTTPException(status_code=400, detail="Value is required")
            
            # Update internal state
            self._values[tag_name] = value
            self._qualities[tag_name] = DataQuality.GOOD
            self._timestamps[tag_name] = datetime.utcnow()
            
            return {
                "tag": tag_name,
                "value": value,
                "status": "written"
            }
        
        # Batch read endpoint
        @app.post("/api/tags/batch")
        async def batch_read(body: dict):
            tags = body.get("tags", [])
            result = {}
            
            for tag_name in tags:
                if tag_name in self._tags:
                    result[tag_name] = {
                        "value": self._values.get(tag_name),
                        "quality": self._qualities.get(tag_name, DataQuality.NOT_AVAILABLE).value,
                        "timestamp": self._timestamps.get(tag_name, datetime.utcnow()).isoformat() + "Z"
                    }
            
            return result
        
        # Custom endpoints from config
        for endpoint_path, endpoint_config in self.rest_config.endpoints.items():
            self._add_custom_endpoint(app, endpoint_path, endpoint_config)
        
        return app
    
    def _add_custom_endpoint(
        self, 
        app: FastAPI, 
        path: str, 
        config: dict
    ) -> None:
        """Add a custom endpoint from configuration"""
        method = config.get("method", "GET").upper()
        response = config.get("response", {})
        delay_ms = config.get("delay_ms", 0)
        status_code = config.get("status_code", 200)
        
        async def handler():
            if delay_ms > 0:
                await asyncio.sleep(delay_ms / 1000.0)
            
            # Interpolate tag values in response
            interpolated = self._interpolate_response(response)
            
            return JSONResponse(
                content=interpolated,
                status_code=status_code
            )
        
        if method == "GET":
            app.get(path)(handler)
        elif method == "POST":
            app.post(path)(handler)
        elif method == "PUT":
            app.put(path)(handler)
        elif method == "DELETE":
            app.delete(path)(handler)
    
    def _interpolate_response(self, response: Any) -> Any:
        """Interpolate tag values in response template"""
        if isinstance(response, dict):
            return {k: self._interpolate_response(v) for k, v in response.items()}
        elif isinstance(response, list):
            return [self._interpolate_response(v) for v in response]
        elif isinstance(response, str) and response.startswith("${") and response.endswith("}"):
            # Extract tag name
            tag_name = response[2:-1]
            return self._values.get(tag_name, None)
        return response
    
    async def start(self) -> None:
        """Start the REST API server"""
        try:
            self._set_status(SimulatorStatus.STARTING)
            
            # Initialize tag values
            for tag_name, tag_def in self._tags.items():
                if tag_def.initial_value is not None:
                    self._values[tag_name] = tag_def.initial_value
                    self._qualities[tag_name] = DataQuality.GOOD
            
            # Create FastAPI app
            self._app = self._create_app()
            
            # Parse port from base_url
            port = 8080
            if ":" in self.rest_config.base_url:
                try:
                    port = int(self.rest_config.base_url.split(":")[-1])
                except ValueError:
                    pass
            
            # Create uvicorn config
            config = uvicorn.Config(
                self._app,
                host="0.0.0.0",
                port=port,
                log_level="warning"
            )
            
            self._server = uvicorn.Server(config)
            
            # Start server in background
            self._server_task = asyncio.create_task(self._server.serve())
            
            # Start update loop
            self._update_task = asyncio.create_task(self._start_update_loop())
            
            self._set_status(SimulatorStatus.RUNNING)
            logger.info(
                "REST API simulator started",
                simulator=self.name,
                port=port,
                tags=len(self._tags)
            )
            
        except Exception as e:
            self._set_status(SimulatorStatus.ERROR, str(e))
            logger.error(
                "Failed to start REST simulator",
                simulator=self.name,
                error=str(e)
            )
            raise
    
    async def stop(self) -> None:
        """Stop the REST API server"""
        try:
            self._running = False
            
            if self._update_task:
                self._update_task.cancel()
                try:
                    await self._update_task
                except asyncio.CancelledError:
                    pass
            
            if self._server:
                self._server.should_exit = True
            
            if self._server_task:
                self._server_task.cancel()
                try:
                    await self._server_task
                except asyncio.CancelledError:
                    pass
            
            self._app = None
            self._server = None
            self._set_status(SimulatorStatus.STOPPED)
            
            logger.info("REST API simulator stopped", simulator=self.name)
            
        except Exception as e:
            self._set_status(SimulatorStatus.ERROR, str(e))
            logger.error(
                "Error stopping REST simulator",
                simulator=self.name,
                error=str(e)
            )
    
    async def _protocol_write(self, tag: str, value: Any) -> None:
        """Write value - updates internal state"""
        self._values[tag] = value
        self._timestamps[tag] = datetime.utcnow()
    
    async def _protocol_read(self, tag: str) -> Any:
        """Read value - returns cached value"""
        return self._values.get(tag)
    
    async def _update_cycle(self) -> None:
        """Periodic update cycle"""
        self.last_update = datetime.utcnow()
    
    def get_connection_info(self) -> dict:
        """Get REST API connection information"""
        # Parse port from base_url
        port = 8080
        if ":" in self.rest_config.base_url:
            try:
                port = int(self.rest_config.base_url.split(":")[-1])
            except ValueError:
                pass
        
        return {
            "protocol": "REST API",
            "host": "localhost",
            "port": port,
            "base_url": self.rest_config.base_url,
            "update_interval_ms": self.config.update_interval_ms,
            "description": f"REST API server on port {port}, serving data every {self.config.update_interval_ms}ms",
            "connection_string": f"http://localhost:{port}",
            "endpoints": {
                "health": f"http://localhost:{port}/health",
                "all_tags": f"http://localhost:{port}/api/tags",
                "single_tag": f"http://localhost:{port}/api/tags/{{tag_name}}",
            },
            "custom_endpoints": list(self.rest_config.endpoints.keys()),
        }

