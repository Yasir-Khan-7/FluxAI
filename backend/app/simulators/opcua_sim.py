"""
OPC UA Server Simulator
Simulates an OPC UA server with configurable nodes
"""
import asyncio
from typing import Any, Optional
from datetime import datetime
import structlog

from asyncua import Server, ua
from asyncua.common.node import Node

from app.simulators.base import BaseSimulator
from app.models.schemas import (
    OPCUASimulatorConfig,
    SimulatorStatus,
    DataQuality,
    DataType
)

logger = structlog.get_logger()


class OPCUASimulator(BaseSimulator):
    """
    OPC UA Server Simulator
    
    Creates an OPC UA server with configurable nodes that can be
    read/written by OPC UA clients.
    """
    
    def __init__(self, config: OPCUASimulatorConfig):
        super().__init__(config)
        self.opcua_config = config
        self._server: Optional[Server] = None
        self._namespace_idx: int = 0
        self._nodes: dict[str, Node] = {}
    
    async def start(self) -> None:
        """Start the OPC UA server"""
        try:
            self._set_status(SimulatorStatus.STARTING)
            
            # Create server
            self._server = Server()
            await self._server.init()
            
            # Configure server
            endpoint = f"opc.tcp://0.0.0.0:{self.opcua_config.port}/freeopcua/server/"
            self._server.set_endpoint(endpoint)
            self._server.set_server_name(f"IDFS OPC UA Simulator - {self.name}")
            
            # Register namespace
            self._namespace_idx = await self._server.register_namespace(
                self.opcua_config.namespace
            )
            
            # Create folder for our tags
            objects = self._server.nodes.objects
            simulator_folder = await objects.add_folder(
                self._namespace_idx, 
                self.name
            )
            
            # Create nodes for each tag
            for tag_name, tag_def in self._tags.items():
                node = await self._create_node(simulator_folder, tag_name, tag_def)
                self._nodes[tag_name] = node
                
                # Set initial value (already set in _create_node, but store in our state)
                initial = self._convert_value(tag_def.initial_value, tag_def.data_type)
                self._values[tag_name] = initial
                self._qualities[tag_name] = DataQuality.GOOD
            
            # Start server
            await self._server.start()
            
            # Start update loop
            self._update_task = asyncio.create_task(self._start_update_loop())
            
            self._set_status(SimulatorStatus.RUNNING)
            logger.info(
                "OPC UA server started",
                simulator=self.name,
                endpoint=endpoint,
                tags=len(self._tags)
            )
            
        except Exception as e:
            self._set_status(SimulatorStatus.ERROR, str(e))
            logger.error(
                "Failed to start OPC UA server",
                simulator=self.name,
                error=str(e)
            )
            raise
    
    async def stop(self) -> None:
        """Stop the OPC UA server"""
        try:
            self._running = False
            
            if self._update_task:
                self._update_task.cancel()
                try:
                    await self._update_task
                except asyncio.CancelledError:
                    pass
            
            if self._server:
                await self._server.stop()
                self._server = None
            
            self._nodes.clear()
            self._set_status(SimulatorStatus.STOPPED)
            
            logger.info("OPC UA server stopped", simulator=self.name)
            
        except Exception as e:
            self._set_status(SimulatorStatus.ERROR, str(e))
            logger.error(
                "Error stopping OPC UA server",
                simulator=self.name,
                error=str(e)
            )
    
    async def _create_node(
        self, 
        parent: Node, 
        tag_name: str, 
        tag_def: Any
    ) -> Node:
        """Create an OPC UA node for a tag"""
        # Map our data types to OPC UA variant types
        variant_type = self._get_variant_type(tag_def.data_type)
        
        # Handle nested tag names (e.g., "Motor.Speed" -> folder structure)
        parts = tag_name.split(".")
        current_parent = parent
        
        # Create intermediate folders
        for folder_name in parts[:-1]:
            # Check if folder exists
            children = await current_parent.get_children()
            folder_exists = False
            for child in children:
                browse_name = await child.read_browse_name()
                if browse_name.Name == folder_name:
                    current_parent = child
                    folder_exists = True
                    break
            
            if not folder_exists:
                current_parent = await current_parent.add_folder(
                    self._namespace_idx,
                    folder_name
                )
        
        # Create the actual variable node with properly typed initial value
        initial_value = self._convert_value(tag_def.initial_value, tag_def.data_type)
        node = await current_parent.add_variable(
            self._namespace_idx,
            parts[-1],
            initial_value,
            varianttype=variant_type
        )
        
        # Make it writable
        await node.set_writable()
        
        return node
    
    def _convert_value(self, value: Any, data_type: DataType) -> Any:
        """Convert value to the correct Python type for OPC UA"""
        if value is None:
            # Default values for each type
            defaults = {
                DataType.BOOLEAN: False,
                DataType.INT16: 0,
                DataType.INT32: 0,
                DataType.INT64: 0,
                DataType.FLOAT: 0.0,
                DataType.DOUBLE: 0.0,
                DataType.STRING: "",
            }
            return defaults.get(data_type, 0.0)
        
        try:
            if data_type == DataType.BOOLEAN:
                return bool(value)
            elif data_type == DataType.INT16:
                return int(value)
            elif data_type == DataType.INT32:
                return int(value)
            elif data_type == DataType.INT64:
                return int(value)
            elif data_type == DataType.FLOAT:
                return float(value)
            elif data_type == DataType.DOUBLE:
                return float(value)
            elif data_type == DataType.STRING:
                return str(value)
            else:
                return float(value)
        except (ValueError, TypeError):
            return 0.0
    
    def _get_variant_type(self, data_type: DataType) -> ua.VariantType:
        """Convert our data type to OPC UA variant type"""
        type_map = {
            DataType.BOOLEAN: ua.VariantType.Boolean,
            DataType.INT16: ua.VariantType.Int16,
            DataType.INT32: ua.VariantType.Int32,
            DataType.INT64: ua.VariantType.Int64,
            DataType.FLOAT: ua.VariantType.Float,
            DataType.DOUBLE: ua.VariantType.Double,
            DataType.STRING: ua.VariantType.String,
        }
        return type_map.get(data_type, ua.VariantType.Float)
    
    async def _protocol_write(self, tag: str, value: Any) -> None:
        """Write value to OPC UA node"""
        if tag in self._nodes and self._server:
            node = self._nodes[tag]
            await node.write_value(value)
    
    async def _protocol_read(self, tag: str) -> Any:
        """Read value from OPC UA node"""
        if tag in self._nodes and self._server:
            node = self._nodes[tag]
            value = await node.read_value()
            self._values[tag] = value
            self._timestamps[tag] = datetime.utcnow()
            return value
        return self._values.get(tag)
    
    async def _update_cycle(self) -> None:
        """Periodic update cycle - broadcast current values"""
        for tag_name in self._tags:
            if self._qualities[tag_name] == DataQuality.GOOD:
                # Read current value from node
                await self._protocol_read(tag_name)
    
    def get_connection_info(self) -> dict:
        """Get OPC UA connection information"""
        endpoint = f"opc.tcp://localhost:{self.opcua_config.port}/freeopcua/server/"
        return {
            "protocol": "OPC UA",
            "host": "localhost",
            "port": self.opcua_config.port,
            "endpoint": endpoint,
            "namespace": self.opcua_config.namespace,
            "security_mode": self.opcua_config.security_mode,
            "update_interval_ms": self.config.update_interval_ms,
            "description": f"OPC UA server publishing data every {self.config.update_interval_ms}ms",
            "connection_string": endpoint,
        }

