"""
Modbus TCP Server Simulator
Simulates a Modbus TCP server with configurable registers
"""
import asyncio
from typing import Any, Optional
from datetime import datetime
import struct
import structlog

from pymodbus.server import StartAsyncTcpServer
from pymodbus.datastore import (
    ModbusDeviceContext,
    ModbusServerContext,
    ModbusSequentialDataBlock
)

from app.simulators.base import BaseSimulator
from app.models.schemas import (
    ModbusSimulatorConfig,
    SimulatorStatus,
    DataQuality,
    DataType
)

logger = structlog.get_logger()


class ModbusSimulator(BaseSimulator):
    """
    Modbus TCP Server Simulator
    
    Creates a Modbus TCP server with configurable registers that can be
    read/written by Modbus clients.
    """
    
    def __init__(self, config: ModbusSimulatorConfig):
        super().__init__(config)
        self.modbus_config = config
        self._server_task: Optional[asyncio.Task] = None
        self._context: Optional[ModbusServerContext] = None
        self._slave_context: Optional[ModbusDeviceContext] = None
        
        # Register mappings: tag -> (register_type, address)
        self._register_map: dict[str, tuple[str, int]] = {}
        self._setup_register_map()
    
    def _setup_register_map(self) -> None:
        """Setup register mappings from config"""
        # Holding registers (read/write)
        for tag, addr in self.modbus_config.holding_registers.items():
            self._register_map[tag] = ("hr", addr)
        
        # Input registers (read-only)
        for tag, addr in self.modbus_config.input_registers.items():
            self._register_map[tag] = ("ir", addr)
        
        # Coils (boolean read/write)
        for tag, addr in self.modbus_config.coils.items():
            self._register_map[tag] = ("co", addr)
        
        # Auto-assign unmapped tags to holding registers
        next_addr = max(
            [addr for _, addr in self._register_map.values()] + [0]
        ) + 1
        
        for tag_name in self._tags:
            if tag_name not in self._register_map:
                tag_def = self._tags[tag_name]
                if tag_def.data_type == DataType.BOOLEAN:
                    self._register_map[tag_name] = ("co", next_addr)
                else:
                    self._register_map[tag_name] = ("hr", next_addr)
                next_addr += 2  # Reserve 2 registers for float values
    
    async def start(self) -> None:
        """Start the Modbus TCP server"""
        try:
            self._set_status(SimulatorStatus.STARTING)
            
            # Create data blocks with enough space
            # Using 1000 registers for each type
            coils = ModbusSequentialDataBlock(0, [False] * 1000)
            discrete_inputs = ModbusSequentialDataBlock(0, [False] * 1000)
            holding_registers = ModbusSequentialDataBlock(0, [0] * 1000)
            input_registers = ModbusSequentialDataBlock(0, [0] * 1000)
            
            # Create slave context using new API
            self._slave_context = ModbusDeviceContext(
                di=discrete_inputs,
                co=coils,
                hr=holding_registers,
                ir=input_registers
            )
            
            # Create server context (pymodbus 3.x uses 'devices' instead of 'slaves')
            self._context = ModbusServerContext(
                devices={self.modbus_config.unit_id: self._slave_context},
                single=False
            )
            
            # Set initial values
            for tag_name, tag_def in self._tags.items():
                if tag_def.initial_value is not None:
                    await self._write_to_register(tag_name, tag_def.initial_value)
                    self._values[tag_name] = tag_def.initial_value
                    self._qualities[tag_name] = DataQuality.GOOD
            
            # Start server in background task
            self._server_task = asyncio.create_task(
                self._run_server()
            )
            
            # Start update loop
            self._update_task = asyncio.create_task(self._start_update_loop())
            
            self._set_status(SimulatorStatus.RUNNING)
            logger.info(
                "Modbus TCP server started",
                simulator=self.name,
                host=self.modbus_config.host,
                port=self.modbus_config.port,
                tags=len(self._tags)
            )
            
        except Exception as e:
            self._set_status(SimulatorStatus.ERROR, str(e))
            logger.error(
                "Failed to start Modbus server",
                simulator=self.name,
                error=str(e)
            )
            raise
    
    async def _run_server(self) -> None:
        """Run the Modbus server"""
        try:
            await StartAsyncTcpServer(
                context=self._context,
                address=(self.modbus_config.host, self.modbus_config.port)
            )
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(
                "Modbus server error",
                simulator=self.name,
                error=str(e)
            )
    
    async def stop(self) -> None:
        """Stop the Modbus TCP server"""
        try:
            self._running = False
            
            if self._update_task:
                self._update_task.cancel()
                try:
                    await self._update_task
                except asyncio.CancelledError:
                    pass
            
            if self._server_task:
                self._server_task.cancel()
                try:
                    await self._server_task
                except asyncio.CancelledError:
                    pass
            
            self._context = None
            self._slave_context = None
            self._set_status(SimulatorStatus.STOPPED)
            
            logger.info("Modbus TCP server stopped", simulator=self.name)
            
        except Exception as e:
            self._set_status(SimulatorStatus.ERROR, str(e))
            logger.error(
                "Error stopping Modbus server",
                simulator=self.name,
                error=str(e)
            )
    
    async def _write_to_register(self, tag: str, value: Any) -> None:
        """Write value to Modbus register"""
        if tag not in self._register_map or not self._slave_context:
            return
        
        reg_type, address = self._register_map[tag]
        tag_def = self._tags.get(tag)
        
        if reg_type == "co":
            # Coil - boolean
            self._slave_context.setValues(1, address, [bool(value)])
        elif reg_type in ("hr", "ir"):
            # Register - convert float to two 16-bit registers
            if tag_def and tag_def.data_type in (DataType.FLOAT, DataType.DOUBLE):
                # Pack as 32-bit float
                packed = struct.pack(">f", float(value))
                registers = struct.unpack(">HH", packed)
                func_code = 3 if reg_type == "hr" else 4
                self._slave_context.setValues(func_code, address, list(registers))
            else:
                # Integer value
                func_code = 3 if reg_type == "hr" else 4
                self._slave_context.setValues(func_code, address, [int(value)])
    
    async def _read_from_register(self, tag: str) -> Any:
        """Read value from Modbus register"""
        if tag not in self._register_map or not self._slave_context:
            return self._values.get(tag)
        
        reg_type, address = self._register_map[tag]
        tag_def = self._tags.get(tag)
        
        if reg_type == "co":
            # Coil - boolean
            values = self._slave_context.getValues(1, address, 1)
            return bool(values[0]) if values else False
        elif reg_type in ("hr", "ir"):
            func_code = 3 if reg_type == "hr" else 4
            if tag_def and tag_def.data_type in (DataType.FLOAT, DataType.DOUBLE):
                # Read two registers and unpack as float
                values = self._slave_context.getValues(func_code, address, 2)
                if values and len(values) >= 2:
                    packed = struct.pack(">HH", values[0], values[1])
                    return struct.unpack(">f", packed)[0]
            else:
                values = self._slave_context.getValues(func_code, address, 1)
                return values[0] if values else 0
        
        return self._values.get(tag)
    
    async def _protocol_write(self, tag: str, value: Any) -> None:
        """Write value to Modbus register"""
        await self._write_to_register(tag, value)
    
    async def _protocol_read(self, tag: str) -> Any:
        """Read value from Modbus register"""
        value = await self._read_from_register(tag)
        self._values[tag] = value
        self._timestamps[tag] = datetime.utcnow()
        return value
    
    async def _update_cycle(self) -> None:
        """Periodic update cycle"""
        for tag_name in self._tags:
            if self._qualities[tag_name] == DataQuality.GOOD:
                await self._protocol_read(tag_name)
    
    def get_connection_info(self) -> dict:
        """Get Modbus TCP connection information"""
        return {
            "protocol": "Modbus TCP",
            "host": self.modbus_config.host,
            "port": self.modbus_config.port,
            "unit_id": self.modbus_config.unit_id,
            "update_interval_ms": self.config.update_interval_ms,
            "description": f"Modbus TCP server on port {self.modbus_config.port}, publishing data every {self.config.update_interval_ms}ms",
            "connection_string": f"modbus://{self.modbus_config.host}:{self.modbus_config.port}",
            "register_info": {
                "holding_registers": dict(self.modbus_config.holding_registers),
                "input_registers": dict(self.modbus_config.input_registers),
                "coils": dict(self.modbus_config.coils),
            }
        }
