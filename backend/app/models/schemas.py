"""
Pydantic schemas for IDFS
"""
from pydantic import BaseModel, Field
from typing import Optional, Any, Literal
from datetime import datetime
from enum import Enum


# ============= Enums =============

class SimulatorType(str, Enum):
    """Types of available simulators"""
    OPCUA = "opcua"
    MODBUS = "modbus"
    MQTT = "mqtt"
    REST = "rest"


class SimulatorStatus(str, Enum):
    """Simulator status"""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    ERROR = "error"


class DataQuality(str, Enum):
    """OPC UA style data quality"""
    GOOD = "Good"
    BAD = "Bad"
    UNCERTAIN = "Uncertain"
    NOT_AVAILABLE = "NotAvailable"


class PatternType(str, Enum):
    """Value generation patterns"""
    CONSTANT = "constant"
    RANDOM = "random"
    RAMP = "ramp"
    SINE = "sine"
    STEP = "step"
    SPIKE = "spike"
    NOISE = "noise"


class DataType(str, Enum):
    """Supported data types"""
    BOOLEAN = "boolean"
    INT16 = "int16"
    INT32 = "int32"
    INT64 = "int64"
    FLOAT = "float"
    DOUBLE = "double"
    STRING = "string"


# ============= Base Models =============

class TagDefinition(BaseModel):
    """Definition of a data tag"""
    name: str = Field(..., description="Tag name (e.g., Motor.Speed)")
    data_type: DataType = Field(default=DataType.FLOAT, description="Data type")
    unit: Optional[str] = Field(default=None, description="Engineering unit")
    description: Optional[str] = Field(default=None, description="Tag description")
    initial_value: Optional[Any] = Field(default=None, description="Initial value")
    min_value: Optional[float] = Field(default=None, description="Minimum valid value")
    max_value: Optional[float] = Field(default=None, description="Maximum valid value")


class DataPoint(BaseModel):
    """A single data point from a simulator"""
    source: str = Field(..., description="Source simulator name")
    tag: str = Field(..., description="Tag name")
    value: Any = Field(..., description="Current value")
    quality: DataQuality = Field(default=DataQuality.GOOD, description="Data quality")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Timestamp")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() + "Z"
        }


class DataPointBatch(BaseModel):
    """Batch of data points"""
    points: list[DataPoint] = Field(default_factory=list)
    batch_timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============= Simulator Models =============

class SimulatorConfig(BaseModel):
    """Base configuration for simulators"""
    name: str = Field(..., description="Unique simulator name")
    type: SimulatorType = Field(..., description="Simulator type")
    enabled: bool = Field(default=True, description="Whether simulator is enabled")
    tags: list[TagDefinition] = Field(default_factory=list, description="Tags to simulate")
    update_interval_ms: int = Field(default=1000, description="Update interval in milliseconds")


class OPCUASimulatorConfig(SimulatorConfig):
    """OPC UA specific configuration"""
    type: Literal[SimulatorType.OPCUA] = SimulatorType.OPCUA
    port: int = Field(default=4840, description="OPC UA server port")
    namespace: str = Field(default="http://industrial-simulator.local", description="Namespace URI")
    security_mode: str = Field(default="None", description="Security mode")


class ModbusSimulatorConfig(SimulatorConfig):
    """Modbus specific configuration"""
    type: Literal[SimulatorType.MODBUS] = SimulatorType.MODBUS
    host: str = Field(default="localhost", description="Modbus server host")
    port: int = Field(default=5020, description="Modbus server port")
    unit_id: int = Field(default=1, description="Modbus unit ID")
    # Register mappings
    holding_registers: dict[str, int] = Field(default_factory=dict, description="Tag to holding register mapping")
    input_registers: dict[str, int] = Field(default_factory=dict, description="Tag to input register mapping")
    coils: dict[str, int] = Field(default_factory=dict, description="Tag to coil mapping")


class MQTTSimulatorConfig(SimulatorConfig):
    """MQTT specific configuration"""
    type: Literal[SimulatorType.MQTT] = SimulatorType.MQTT
    broker: str = Field(default="localhost", description="MQTT broker host")
    port: int = Field(default=1883, description="MQTT broker port")
    topic_prefix: str = Field(default="idfs/", description="Topic prefix")
    qos: int = Field(default=1, description="MQTT QoS level")


class RESTSimulatorConfig(SimulatorConfig):
    """REST API simulator configuration"""
    type: Literal[SimulatorType.REST] = SimulatorType.REST
    base_url: str = Field(default="http://localhost:8080", description="Base URL for mock API")
    endpoints: dict[str, dict] = Field(default_factory=dict, description="Endpoint configurations")


class SimulatorState(BaseModel):
    """Current state of a simulator"""
    name: str
    type: SimulatorType
    status: SimulatorStatus
    started_at: Optional[datetime] = None
    error_message: Optional[str] = None
    tags_count: int = 0
    last_update: Optional[datetime] = None
    updates_per_second: float = 0.0


# ============= Pattern Models =============

class PatternConfig(BaseModel):
    """Configuration for value generation patterns"""
    type: PatternType = Field(..., description="Pattern type")
    # Common parameters
    duration: Optional[float] = Field(default=None, description="Duration in seconds")
    # Pattern-specific parameters
    value: Optional[float] = Field(default=None, description="Constant/spike value")
    min_value: Optional[float] = Field(default=None, alias="min", description="Minimum value for random")
    max_value: Optional[float] = Field(default=None, alias="max", description="Maximum value for random")
    from_value: Optional[float] = Field(default=None, alias="from", description="Start value for ramp")
    to_value: Optional[float] = Field(default=None, alias="to", description="End value for ramp")
    amplitude: Optional[float] = Field(default=1.0, description="Amplitude for sine wave")
    frequency: Optional[float] = Field(default=1.0, description="Frequency for sine wave (Hz)")
    offset: Optional[float] = Field(default=0.0, description="Offset for sine wave")
    step_values: Optional[list[float]] = Field(default=None, description="Values for step pattern")
    step_interval: Optional[float] = Field(default=1.0, description="Interval between steps")
    noise_stddev: Optional[float] = Field(default=0.1, description="Standard deviation for noise")


# ============= Scenario Models =============

class ScenarioAction(BaseModel):
    """Single action in a scenario step"""
    tag: str = Field(..., description="Target tag name")
    value: Optional[Any] = Field(default=None, description="Direct value to set")
    pattern: Optional[PatternConfig] = Field(default=None, description="Pattern configuration")
    quality: Optional[DataQuality] = Field(default=None, description="Set quality")
    description: Optional[str] = Field(default=None, description="Action description")


class ScenarioStep(BaseModel):
    """A step in a scenario"""
    time: float = Field(..., description="Time offset in seconds from scenario start")
    actions: list[ScenarioAction] = Field(default_factory=list, description="Actions to execute")
    description: Optional[str] = Field(default=None, description="Step description")


class ScenarioDefinition(BaseModel):
    """Complete scenario definition"""
    name: str = Field(..., description="Scenario name")
    description: Optional[str] = Field(default=None, description="Scenario description")
    sources: list[SimulatorConfig] = Field(default_factory=list, description="Source simulators")
    steps: list[ScenarioStep] = Field(default_factory=list, description="Scenario steps")
    loop: bool = Field(default=False, description="Whether to loop the scenario")
    duration: Optional[float] = Field(default=None, description="Total duration in seconds")
    time_scale: float = Field(default=1.0, description="Time scale factor (>1 = faster)")


class ScenarioState(BaseModel):
    """Current state of a running scenario"""
    name: str
    status: Literal["idle", "running", "paused", "completed", "error"]
    current_time: float = 0.0
    elapsed_time: float = 0.0
    current_step: int = 0
    total_steps: int = 0
    started_at: Optional[datetime] = None
    error_message: Optional[str] = None


# ============= Mapping Models =============

class MappingSource(BaseModel):
    """Source definition for a mapping"""
    simulator: str = Field(..., description="Simulator name")
    tag: str = Field(..., description="Tag name")


class MappingTarget(BaseModel):
    """Target definition for a mapping"""
    server_field: str = Field(..., description="Server-side field name")
    client_field: str = Field(..., description="Client-side field name")
    database_column: Optional[str] = Field(default=None, description="Database column name")


class MappingValidation(BaseModel):
    """Validation rules for a mapping"""
    min_value: Optional[float] = Field(default=None, alias="min", description="Minimum valid value")
    max_value: Optional[float] = Field(default=None, alias="max", description="Maximum valid value")
    allowed_values: Optional[list[Any]] = Field(default=None, description="List of allowed values")
    alarm_low: Optional[float] = Field(default=None, description="Low alarm threshold")
    alarm_high: Optional[float] = Field(default=None, description="High alarm threshold")
    required: bool = Field(default=True, description="Whether value is required")


class DataMapping(BaseModel):
    """Single data mapping definition"""
    id: Optional[str] = Field(default=None, description="Mapping ID")
    source: MappingSource = Field(..., description="Source configuration")
    target: MappingTarget = Field(..., description="Target configuration")
    transform: Optional[str] = Field(default=None, description="Transformation expression (e.g., 'value * 0.95')")
    validation: Optional[MappingValidation] = Field(default=None, description="Validation rules")
    enabled: bool = Field(default=True, description="Whether mapping is active")
    description: Optional[str] = Field(default=None, description="Mapping description")


class MappingSet(BaseModel):
    """Collection of data mappings"""
    name: str = Field(..., description="Mapping set name")
    description: Optional[str] = Field(default=None, description="Description")
    mappings: list[DataMapping] = Field(default_factory=list, description="List of mappings")


class MappingValidationResult(BaseModel):
    """Result of mapping validation"""
    mapping_id: str
    source_tag: str
    is_valid: bool
    source_value: Any
    transformed_value: Any
    target_value: Optional[Any] = None
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============= API Response Models =============

class APIResponse(BaseModel):
    """Standard API response wrapper"""
    success: bool = True
    message: Optional[str] = None
    data: Optional[Any] = None
    errors: Optional[list[str]] = None


class SimulatorListResponse(BaseModel):
    """Response for listing simulators"""
    simulators: list[SimulatorState]
    total: int


class ScenarioListResponse(BaseModel):
    """Response for listing scenarios"""
    scenarios: list[ScenarioDefinition]
    total: int


class WebSocketMessage(BaseModel):
    """WebSocket message format"""
    type: Literal["data", "status", "error", "command"]
    payload: Any
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============= Data Source Connection Models =============

class DataSourceConnection(BaseModel):
    """Configuration to connect to an external data source"""
    name: str = Field(..., description="Connection name")
    type: SimulatorType = Field(..., description="Protocol type")
    host: str = Field(default="localhost", description="Host address")
    port: int = Field(..., description="Port number")
    # Protocol-specific options
    namespace: Optional[str] = Field(default=None, description="OPC UA namespace")
    unit_id: Optional[int] = Field(default=1, description="Modbus unit ID")
    topic_prefix: Optional[str] = Field(default=None, description="MQTT topic prefix")
    base_url: Optional[str] = Field(default=None, description="REST API base URL")


class ConnectionTestResult(BaseModel):
    """Result of testing a data source connection"""
    success: bool
    connection_name: str
    protocol: str
    host: str
    port: int
    latency_ms: Optional[float] = None
    error: Optional[str] = None
    details: Optional[dict] = None


class DataValidationRequest(BaseModel):
    """Request to validate data against a source"""
    simulator_name: str = Field(..., description="Simulator to validate against")
    data_points: list[dict] = Field(..., description="Data points to validate")


class DataValidationResult(BaseModel):
    """Result of data validation"""
    tag: str
    is_valid: bool
    provided_value: Any
    expected_type: str
    actual_type: str
    in_range: bool
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class PublishConfig(BaseModel):
    """Configuration for publishing data"""
    simulator_name: str = Field(..., description="Target simulator")
    interval_ms: int = Field(default=1000, description="Publish interval in milliseconds")
    data_points: list[dict] = Field(..., description="Data points to publish")


class ClientServerMessage(BaseModel):
    """Message for client-server communication log"""
    direction: Literal["client_to_server", "server_to_client"]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    protocol: str
    source: str
    destination: str
    message_type: str
    payload: Any
    size_bytes: int = 0
    latency_ms: Optional[float] = None

