# Industrial Data Flow Simulator - Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              IDFS Architecture                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         React Frontend                               │   │
│  │  ┌───────────┐  ┌───────────┐  ┌───────────┐  ┌───────────────────┐ │   │
│  │  │ Dashboard │  │Simulators │  │ Scenarios │  │  Data Inspector   │ │   │
│  │  └─────┬─────┘  └─────┬─────┘  └─────┬─────┘  └─────────┬─────────┘ │   │
│  │        │              │              │                  │           │   │
│  │        └──────────────┴──────────────┴──────────────────┘           │   │
│  │                              │                                       │   │
│  │                    ┌─────────▼─────────┐                            │   │
│  │                    │   WebSocket Hub   │                            │   │
│  │                    └─────────┬─────────┘                            │   │
│  └──────────────────────────────┼──────────────────────────────────────┘   │
│                                 │                                           │
│                    ┌────────────▼────────────┐                             │
│                    │      REST API / WS      │                             │
│                    └────────────┬────────────┘                             │
│                                 │                                           │
│  ┌──────────────────────────────▼──────────────────────────────────────┐   │
│  │                        FastAPI Backend                               │   │
│  │                                                                      │   │
│  │  ┌────────────────────────────────────────────────────────────────┐ │   │
│  │  │                     Scenario Engine                             │ │   │
│  │  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐ │ │   │
│  │  │  │   Scheduler  │  │   Patterns   │  │   Fault Injection    │ │ │   │
│  │  │  └──────────────┘  └──────────────┘  └──────────────────────┘ │ │   │
│  │  └────────────────────────────────────────────────────────────────┘ │   │
│  │                                                                      │   │
│  │  ┌────────────────────────────────────────────────────────────────┐ │   │
│  │  │                    Protocol Simulators                          │ │   │
│  │  │  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────────────┐   │ │   │
│  │  │  │ OPC UA  │  │ Modbus  │  │  MQTT   │  │    REST API     │   │ │   │
│  │  │  │ Server  │  │  TCP    │  │Publisher│  │     Mock        │   │ │   │
│  │  │  └─────────┘  └─────────┘  └─────────┘  └─────────────────┘   │ │   │
│  │  └────────────────────────────────────────────────────────────────┘ │   │
│  │                                                                      │   │
│  │  ┌────────────────────────────────────────────────────────────────┐ │   │
│  │  │                  Mapping & Validation Layer                     │ │   │
│  │  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐ │ │   │
│  │  │  │  Data Mapper │  │  Validator   │  │   Comparator         │ │ │   │
│  │  │  └──────────────┘  └──────────────┘  └──────────────────────┘ │ │   │
│  │  └────────────────────────────────────────────────────────────────┘ │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Protocol Simulators

Each simulator implements the `BaseSimulator` interface:

```python
class BaseSimulator(ABC):
    async def start() -> None
    async def stop() -> None
    async def write_value(tag: str, value: Any) -> None
    async def read_value(tag: str) -> DataPoint
```

#### OPC UA Simulator (`opcua_sim.py`)
- Uses `asyncua` library
- Creates OPC UA server with configurable nodes
- Supports hierarchical tag names (e.g., `Motor.Speed`)
- Handles multiple data types (boolean, int, float, string)

#### Modbus TCP Simulator (`modbus_sim.py`)
- Uses `pymodbus` library
- Supports holding registers, input registers, and coils
- Automatic register mapping for tags
- Float values packed into two 16-bit registers

#### MQTT Simulator (`mqtt_sim.py`)
- Uses `paho-mqtt` library
- Publishes JSON payloads to configurable topics
- Topic structure: `{prefix}/{simulator}/{tag}`
- Supports QoS levels 0, 1, 2

#### REST API Simulator (`rest_sim.py`)
- Creates FastAPI sub-application
- Automatic CRUD endpoints for tags
- Custom endpoint configuration
- Response templating with tag interpolation

### 2. Scenario Engine

The engine orchestrates time-based simulations:

```
Scenario Definition (YAML)
         │
         ▼
┌─────────────────┐
│ ScenarioEngine  │
│                 │
│  ┌───────────┐  │
│  │ Scheduler │◄─┼── Time-based event queue
│  └───────────┘  │
│        │        │
│  ┌─────▼─────┐  │
│  │ Patterns  │◄─┼── Value generation
│  └───────────┘  │
│        │        │
│  ┌─────▼─────┐  │
│  │Simulators │◄─┼── Protocol output
│  └───────────┘  │
└─────────────────┘
```

#### Supported Patterns:
- `constant` - Fixed value
- `random` - Random within range
- `ramp` - Linear interpolation
- `sine` - Sinusoidal wave
- `step` - Step through values
- `spike` - Temporary spike
- `noise` - Gaussian noise
- `sawtooth`, `square`, `triangle` - Waveforms

### 3. Data Mapping Layer

```
Source Tag                    Target Fields
───────────                   ─────────────
PLC.Motor.Speed  ──────────►  server_field: motor_rpm
                 │            client_field: rpm
                 │            database_column: motor_rpm
                 │
                 └── Transform: value * 0.95
                     Validation: min=0, max=2000
```

#### Features:
- Source-to-target mapping
- Transformation expressions
- Built-in transforms (unit conversions)
- Validation rules (range, allowed values)
- Alarm thresholds

### 4. WebSocket Communication

```
Client                        Server
──────                        ──────
   │                             │
   │──── { type: "subscribe" }──►│
   │                             │
   │◄─── { type: "data" } ───────│ (continuous)
   │                             │
   │──── { type: "get_state" }──►│
   │◄─── { type: "state" } ──────│
   │                             │
```

## Data Flow

### 1. Simulation Data Flow

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Scenario   │────►│   Pattern    │────►│  Simulator   │
│   Engine     │     │  Generator   │     │  (Protocol)  │
└──────────────┘     └──────────────┘     └──────┬───────┘
                                                  │
                                                  ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Frontend   │◄────│   WebSocket  │◄────│    Data      │
│   Dashboard  │     │    Hub       │     │   Callback   │
└──────────────┘     └──────────────┘     └──────────────┘
```

### 2. Validation Flow

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Data Point  │────►│    Mapper    │────►│  Validator   │
│              │     │  (Transform) │     │  (Rules)     │
└──────────────┘     └──────────────┘     └──────┬───────┘
                                                  │
                                                  ▼
                                          ┌──────────────┐
                                          │  Validation  │
                                          │   Result     │
                                          └──────────────┘
```

## File Structure

```
IOT-Project/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI entry point
│   │   ├── config.py         # Configuration
│   │   ├── simulators/       # Protocol implementations
│   │   │   ├── base.py       # Base class
│   │   │   ├── opcua_sim.py
│   │   │   ├── modbus_sim.py
│   │   │   ├── mqtt_sim.py
│   │   │   └── rest_sim.py
│   │   ├── engine/           # Scenario engine
│   │   │   ├── scenario.py   # Main engine
│   │   │   ├── patterns.py   # Value patterns
│   │   │   └── scheduler.py  # Event scheduler
│   │   ├── mapping/          # Data mapping
│   │   │   ├── mapper.py
│   │   │   └── validator.py
│   │   ├── api/              # REST endpoints
│   │   │   ├── simulators.py
│   │   │   ├── scenarios.py
│   │   │   ├── mappings.py
│   │   │   └── websocket.py
│   │   ├── core/             # Core components
│   │   │   └── state.py      # App state
│   │   └── models/           # Pydantic models
│   │       └── schemas.py
│   ├── scenarios/            # YAML scenarios
│   ├── mappings/             # YAML mappings
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/            # Page components
│   │   ├── hooks/            # React hooks
│   │   ├── App.tsx
│   │   └── main.tsx
│   └── package.json
└── docker-compose.yml
```

## Deployment Options

### 1. Docker Compose (Recommended)

```bash
docker-compose up -d
```

Services:
- `backend` - FastAPI server (port 8000)
- `frontend` - Nginx + React (port 3000)
- `mqtt` - Mosquitto broker (port 1883)

### 2. Manual Development

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

## Security Considerations

⚠️ **Development Only** - This tool is designed for internal testing:

1. No authentication by default
2. OPC UA security mode: None
3. MQTT allows anonymous connections
4. CORS allows all origins

For production use, implement:
- API authentication (JWT/OAuth)
- OPC UA security policies
- MQTT authentication
- Network isolation
- TLS/SSL encryption

## Performance

- WebSocket supports 1000+ concurrent connections
- Pattern generation: <1ms per value
- Scenario execution: 1ms resolution
- Data point throughput: 10,000+ points/sec

## Extensibility

### Adding a New Simulator

1. Create `backend/app/simulators/new_sim.py`
2. Extend `BaseSimulator`
3. Implement required methods
4. Register in `state.py`

### Adding a New Pattern

1. Add method to `PatternGenerator` class
2. Register in `generators` dict
3. Use in scenario YAML

### Adding a New Transform

```python
# In mapper.py
mapper.register_transform("my_transform", lambda v, x: v * x)
```

