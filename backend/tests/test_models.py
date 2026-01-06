"""
Model and schema tests for IDFS
"""
import pytest
from datetime import datetime
from pydantic import ValidationError

from app.models.schemas import (
    TagDefinition,
    DataPoint,
    SimulatorConfig,
    OPCUASimulatorConfig,
    ModbusSimulatorConfig,
    MQTTSimulatorConfig,
    RESTSimulatorConfig,
    ScenarioStep,
    ScenarioAction,
    ScenarioDefinition,
    PatternConfig,
    DataMapping,
    MappingSource,
    MappingTarget,
    SimulatorType,
    SimulatorStatus,
    DataQuality,
    PatternType,
    DataType,
)


class TestTagDefinition:
    """Test TagDefinition model"""
    
    def test_basic_tag(self):
        """Test creating basic tag"""
        tag = TagDefinition(name="Temperature")
        assert tag.name == "Temperature"
        assert tag.data_type == DataType.FLOAT  # Default
    
    def test_tag_with_all_fields(self):
        """Test creating tag with all fields"""
        tag = TagDefinition(
            name="Pressure",
            data_type=DataType.DOUBLE,
            unit="PSI",
            description="Tank pressure",
            initial_value=100.0,
            min_value=0.0,
            max_value=500.0
        )
        assert tag.name == "Pressure"
        assert tag.data_type == DataType.DOUBLE
        assert tag.unit == "PSI"
        assert tag.initial_value == 100.0
    
    def test_tag_missing_name(self):
        """Test that name is required"""
        with pytest.raises(ValidationError):
            TagDefinition()


class TestDataPoint:
    """Test DataPoint model"""
    
    def test_basic_data_point(self):
        """Test creating basic data point"""
        point = DataPoint(
            source="Simulator1",
            tag="Temperature",
            value=25.5
        )
        assert point.source == "Simulator1"
        assert point.tag == "Temperature"
        assert point.value == 25.5
        assert point.quality == DataQuality.GOOD  # Default
    
    def test_data_point_with_quality(self):
        """Test data point with quality"""
        point = DataPoint(
            source="Simulator1",
            tag="Temperature",
            value=25.5,
            quality=DataQuality.BAD
        )
        assert point.quality == DataQuality.BAD


class TestSimulatorConfig:
    """Test SimulatorConfig models"""
    
    def test_opcua_config(self):
        """Test OPC UA config"""
        config = OPCUASimulatorConfig(
            name="OPCUAServer",
            tags=[TagDefinition(name="Tag1")]
        )
        assert config.name == "OPCUAServer"
        assert config.type == SimulatorType.OPCUA
        assert config.port == 4840  # Default
    
    def test_modbus_config(self):
        """Test Modbus config"""
        config = ModbusSimulatorConfig(
            name="ModbusServer",
            tags=[TagDefinition(name="Tag1")]
        )
        assert config.type == SimulatorType.MODBUS
        assert config.port == 5020  # Default
        assert config.unit_id == 1  # Default
    
    def test_mqtt_config(self):
        """Test MQTT config"""
        config = MQTTSimulatorConfig(
            name="MQTTPublisher",
            tags=[TagDefinition(name="Tag1")]
        )
        assert config.type == SimulatorType.MQTT
        assert config.broker == "localhost"  # Default
        assert config.port == 1883  # Default
    
    def test_rest_config(self):
        """Test REST API config"""
        config = RESTSimulatorConfig(
            name="RESTServer",
            tags=[TagDefinition(name="Tag1")]
        )
        assert config.type == SimulatorType.REST
        assert config.base_url == "http://localhost:8080"  # Default


class TestPatternConfig:
    """Test PatternConfig model"""
    
    def test_constant_pattern(self):
        """Test constant pattern"""
        pattern = PatternConfig(type=PatternType.CONSTANT, value=50.0)
        assert pattern.type == PatternType.CONSTANT
        assert pattern.value == 50.0
    
    def test_random_pattern(self):
        """Test random pattern"""
        pattern = PatternConfig(
            type=PatternType.RANDOM,
            min_value=0.0,
            max_value=100.0
        )
        assert pattern.type == PatternType.RANDOM
    
    def test_ramp_pattern(self):
        """Test ramp pattern"""
        pattern = PatternConfig(
            type=PatternType.RAMP,
            from_value=0.0,
            to_value=100.0,
            duration=60.0
        )
        assert pattern.type == PatternType.RAMP
    
    def test_sine_pattern(self):
        """Test sine wave pattern"""
        pattern = PatternConfig(
            type=PatternType.SINE,
            amplitude=10.0,
            frequency=0.5,
            offset=50.0
        )
        assert pattern.type == PatternType.SINE
        assert pattern.amplitude == 10.0


class TestScenarioModels:
    """Test scenario-related models"""
    
    def test_scenario_action(self):
        """Test scenario action"""
        action = ScenarioAction(
            tag="Temperature",
            value=75.0,
            description="Set temperature"
        )
        assert action.tag == "Temperature"
        assert action.value == 75.0
    
    def test_scenario_step(self):
        """Test scenario step"""
        step = ScenarioStep(
            time=0.0,
            actions=[
                ScenarioAction(tag="Temperature", value=25.0)
            ],
            description="Initial state"
        )
        assert step.time == 0.0
        assert len(step.actions) == 1
    
    def test_scenario_definition(self):
        """Test scenario definition"""
        scenario = ScenarioDefinition(
            name="Test Scenario",
            description="A test scenario",
            steps=[
                ScenarioStep(time=0.0, actions=[]),
                ScenarioStep(time=10.0, actions=[])
            ],
            loop=False,
            duration=60.0
        )
        assert scenario.name == "Test Scenario"
        assert len(scenario.steps) == 2
        assert scenario.loop == False


class TestMappingModels:
    """Test mapping-related models"""
    
    def test_mapping_source(self):
        """Test mapping source"""
        source = MappingSource(
            simulator="Simulator1",
            tag="Temperature"
        )
        assert source.simulator == "Simulator1"
        assert source.tag == "Temperature"
    
    def test_mapping_target(self):
        """Test mapping target"""
        target = MappingTarget(
            server_field="temp_value",
            client_field="temperature",
            database_column="temp"
        )
        assert target.server_field == "temp_value"
    
    def test_data_mapping(self):
        """Test complete data mapping"""
        mapping = DataMapping(
            source=MappingSource(simulator="Sim1", tag="Temp"),
            target=MappingTarget(server_field="temp", client_field="temperature"),
            transform="value * 1.8 + 32",
            enabled=True
        )
        assert mapping.transform == "value * 1.8 + 32"
        assert mapping.enabled == True


class TestEnums:
    """Test enum values"""
    
    def test_simulator_types(self):
        """Test simulator type enum"""
        assert SimulatorType.OPCUA.value == "opcua"
        assert SimulatorType.MODBUS.value == "modbus"
        assert SimulatorType.MQTT.value == "mqtt"
        assert SimulatorType.REST.value == "rest"
    
    def test_simulator_status(self):
        """Test simulator status enum"""
        assert SimulatorStatus.STOPPED.value == "stopped"
        assert SimulatorStatus.STARTING.value == "starting"
        assert SimulatorStatus.RUNNING.value == "running"
        assert SimulatorStatus.ERROR.value == "error"
    
    def test_data_quality(self):
        """Test data quality enum"""
        assert DataQuality.GOOD.value == "Good"
        assert DataQuality.BAD.value == "Bad"
        assert DataQuality.UNCERTAIN.value == "Uncertain"
    
    def test_pattern_types(self):
        """Test pattern type enum"""
        assert PatternType.CONSTANT.value == "constant"
        assert PatternType.RANDOM.value == "random"
        assert PatternType.RAMP.value == "ramp"
        assert PatternType.SINE.value == "sine"
    
    def test_data_types(self):
        """Test data type enum"""
        assert DataType.BOOLEAN.value == "boolean"
        assert DataType.INT32.value == "int32"
        assert DataType.FLOAT.value == "float"
        assert DataType.STRING.value == "string"

