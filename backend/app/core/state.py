"""
Application state management
"""
from typing import Optional
import structlog

from app.simulators.base import BaseSimulator
from app.simulators.opcua_sim import OPCUASimulator
from app.simulators.modbus_sim import ModbusSimulator
from app.simulators.mqtt_sim import MQTTSimulator
from app.simulators.rest_sim import RESTSimulator
from app.engine.scenario import ScenarioEngine
from app.mapping.mapper import DataMapper
from app.mapping.validator import MappingValidator
from app.models.schemas import (
    SimulatorConfig,
    SimulatorType,
    OPCUASimulatorConfig,
    ModbusSimulatorConfig,
    MQTTSimulatorConfig,
    RESTSimulatorConfig,
    ScenarioDefinition
)

logger = structlog.get_logger()


class AppState:
    """
    Central application state.
    
    Manages:
    - Registered simulators
    - Scenario engine
    - Data mapper and validator
    - Loaded scenarios
    """
    
    def __init__(self):
        self.simulators: dict[str, BaseSimulator] = {}
        self.scenarios: dict[str, ScenarioDefinition] = {}
        self.engine = ScenarioEngine()
        self.mapper = DataMapper()
        self.validator = MappingValidator(self.mapper)
        
        logger.info("Application state initialized")
    
    def create_simulator(self, config: SimulatorConfig) -> BaseSimulator:
        """Create and register a simulator from config"""
        simulator: BaseSimulator
        
        if config.type == SimulatorType.OPCUA:
            # Convert to specific config if needed
            if isinstance(config, OPCUASimulatorConfig):
                simulator = OPCUASimulator(config)
            else:
                opcua_config = OPCUASimulatorConfig(**config.model_dump())
                simulator = OPCUASimulator(opcua_config)
                
        elif config.type == SimulatorType.MODBUS:
            if isinstance(config, ModbusSimulatorConfig):
                simulator = ModbusSimulator(config)
            else:
                modbus_config = ModbusSimulatorConfig(**config.model_dump())
                simulator = ModbusSimulator(modbus_config)
                
        elif config.type == SimulatorType.MQTT:
            if isinstance(config, MQTTSimulatorConfig):
                simulator = MQTTSimulator(config)
            else:
                mqtt_config = MQTTSimulatorConfig(**config.model_dump())
                simulator = MQTTSimulator(mqtt_config)
                
        elif config.type == SimulatorType.REST:
            if isinstance(config, RESTSimulatorConfig):
                simulator = RESTSimulator(config)
            else:
                rest_config = RESTSimulatorConfig(**config.model_dump())
                simulator = RESTSimulator(rest_config)
        else:
            raise ValueError(f"Unknown simulator type: {config.type}")
        
        # Register with engine
        self.simulators[config.name] = simulator
        self.engine.register_simulator(simulator)
        
        # Setup data callback for WebSocket broadcasting
        from app.api.websocket import broadcast_data_point
        simulator.add_data_callback(broadcast_data_point)
        
        logger.info(
            "Simulator created",
            name=config.name,
            type=config.type.value
        )
        
        return simulator
    
    async def cleanup(self):
        """Cleanup all resources"""
        logger.info("Cleaning up application state")
        
        # Stop scenario engine
        await self.engine.stop()
        
        # Stop all simulators
        for name, simulator in self.simulators.items():
            try:
                await simulator.stop()
                logger.info("Simulator stopped", name=name)
            except Exception as e:
                logger.error(
                    "Error stopping simulator",
                    name=name,
                    error=str(e)
                )
        
        self.simulators.clear()
        logger.info("Application state cleaned up")


# Global application state
app_state: Optional[AppState] = None


def get_app_state() -> AppState:
    """Get the global application state"""
    global app_state
    if app_state is None:
        app_state = AppState()
    return app_state


def init_app_state() -> AppState:
    """Initialize the global application state"""
    global app_state
    app_state = AppState()
    return app_state

