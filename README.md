# 🏭 Industrial Data Flow Simulator (IDFS)

A powerful internal tool for simulating and validating data flows in industrial automation environments. Test your SCADA systems, data pipelines, and client-server mappings without touching production equipment.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)
![React](https://img.shields.io/badge/React-18+-61DAFB.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## 🎯 What Problem Does This Solve?

In industrial automation, testing data flows is challenging because:
- **Physical equipment is expensive** and not always available
- **Production systems can't be used for testing** without risk
- **Data mapping errors** between PLCs, servers, and UIs cause costly downtime
- **Integration testing** across protocols (OPC UA, Modbus, MQTT) is complex

IDFS provides a **safe, repeatable simulation environment** for:
- ✅ Validating tag structures before PLC deployment
- ✅ Testing data pipelines (OPC → Kafka → DB → UI)
- ✅ Verifying client-server data mappings
- ✅ Simulating fault conditions and edge cases
- ✅ Training new engineers without production risk

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     React Frontend                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │  Dashboard  │  │  Scenarios  │  │  Data Inspector     │ │
│  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────┬───────────────────────────────────┘
                          │ WebSocket / REST
┌─────────────────────────▼───────────────────────────────────┐
│                    FastAPI Backend                          │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Simulation Engine                       │   │
│  │  • Scenario Management  • Time Control               │   │
│  │  • Rule Engine          • Event Scheduling           │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │            Data Source Simulators                     │  │
│  │  ┌─────────┐ ┌─────────┐ ┌──────┐ ┌──────────────┐  │  │
│  │  │ OPC UA  │ │ Modbus  │ │ MQTT │ │ REST API     │  │  │
│  │  └─────────┘ └─────────┘ └──────┘ └──────────────┘  │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌──────────────────────────────────────────────────────┐  │
│  │         Mapping & Validation Layer                    │  │
│  │  • Tag Mapping    • Type Validation                   │  │
│  │  • Transformations • Quality Monitoring               │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## ✨ Features

### 🔌 Protocol Simulators
- **OPC UA Server** - Simulate industrial equipment nodes with quality/timestamp
- **Modbus TCP** - Emulate PLC registers (holding, input, coils)
- **MQTT Publisher** - Stream sensor data with configurable topics
- **REST API Mock** - Simulate external API responses

### 🎬 Scenario Engine
- Define time-based scenarios in YAML
- Support for ramp, spike, random, and step patterns
- Fault injection (bad quality, disconnects, delays)
- Accelerated time for faster testing

### 🔗 Data Mapping
- Visual tag-to-field mapping
- Transformation rules (scaling, unit conversion)
- Validation with detailed error reporting
- Side-by-side comparison (expected vs actual)

### 📊 Real-time Monitoring
- Live data inspector with filtering
- Quality and latency metrics
- Historical playback
- Export to CSV/JSON

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Docker (optional)

### Option 1: Docker (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/IOT-Project.git
cd IOT-Project

# Start with Docker Compose
docker-compose up -d

# Access the UI at http://localhost:3000
```

### Option 2: Manual Installation

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

## 📁 Project Structure

```
IOT-Project/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application
│   │   ├── config.py            # Configuration
│   │   ├── simulators/          # Protocol simulators
│   │   │   ├── opcua_sim.py
│   │   │   ├── modbus_sim.py
│   │   │   ├── mqtt_sim.py
│   │   │   └── rest_sim.py
│   │   ├── engine/              # Simulation engine
│   │   │   ├── scenario.py
│   │   │   ├── patterns.py
│   │   │   └── scheduler.py
│   │   ├── mapping/             # Data mapping
│   │   │   ├── mapper.py
│   │   │   └── validator.py
│   │   ├── api/                 # API routes
│   │   │   ├── simulators.py
│   │   │   ├── scenarios.py
│   │   │   └── websocket.py
│   │   └── models/              # Pydantic models
│   │       └── schemas.py
│   ├── scenarios/               # YAML scenario files
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   └── services/
│   └── package.json
├── docker-compose.yml
└── README.md
```

## 📖 Usage Guide

### 1. Create a Scenario

```yaml
# scenarios/compressor_startup.yaml
name: Compressor Startup Sequence
description: Simulates a compressor starting up with temperature monitoring

sources:
  - type: opcua
    name: PLC_Compressor
    tags:
      - name: Motor.State
        type: boolean
      - name: Motor.Speed
        type: float
        unit: RPM
      - name: Temperature
        type: float
        unit: Celsius

steps:
  - time: 0
    actions:
      - tag: Motor.State
        value: true
  - time: 5
    actions:
      - tag: Motor.Speed
        pattern: ramp
        from: 0
        to: 1500
        duration: 10
  - time: 20
    actions:
      - tag: Temperature
        pattern: random
        min: 60
        max: 80
  - time: 40
    actions:
      - tag: Temperature
        pattern: spike
        value: 120
        description: "Overheat condition"
```

### 2. Define Data Mappings

```yaml
# mappings/compressor_mapping.yaml
name: Compressor Data Mapping
description: Maps PLC tags to server fields and UI components

mappings:
  - source:
      simulator: PLC_Compressor
      tag: Motor.Speed
    target:
      server_field: motor_rpm
      client_field: rpm
    transform: "value * 0.95"
    validation:
      min: 0
      max: 2000
      
  - source:
      simulator: PLC_Compressor
      tag: Temperature
    target:
      server_field: temp_celsius
      client_field: temperature
    transform: null
    validation:
      min: -40
      max: 150
      alarm_high: 100
```

### 3. Run Simulation

```python
from idfs import SimulationEngine

# Load and run scenario
engine = SimulationEngine()
engine.load_scenario("compressor_startup.yaml")
engine.load_mapping("compressor_mapping.yaml")

# Start simulation
await engine.start()

# Inject a fault
await engine.inject_fault("Motor.Speed", "bad_quality", duration=5)

# Get current values
values = engine.get_current_values()
```

## 🔧 Configuration

### Environment Variables

```env
# .env
IDFS_HOST=0.0.0.0
IDFS_PORT=8000
IDFS_DEBUG=true

# OPC UA Simulator
OPCUA_PORT=4840
OPCUA_NAMESPACE=http://industrial-simulator.local

# Modbus Simulator  
MODBUS_PORT=5020

# MQTT Settings
MQTT_BROKER=localhost
MQTT_PORT=1883
```

## 🧪 API Reference

### REST Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/simulators` | List all simulators |
| POST | `/api/simulators/{type}/start` | Start a simulator |
| POST | `/api/simulators/{type}/stop` | Stop a simulator |
| GET | `/api/scenarios` | List scenarios |
| POST | `/api/scenarios/{name}/run` | Run a scenario |
| GET | `/api/mappings` | Get data mappings |
| POST | `/api/mappings/validate` | Validate mappings |
| GET | `/api/data/current` | Get current values |
| GET | `/api/data/history` | Get historical data |

### WebSocket

```javascript
// Connect to real-time data stream
const ws = new WebSocket('ws://localhost:8000/ws/data');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  // {
  //   "source": "PLC_Compressor",
  //   "tag": "Motor.Speed",
  //   "value": 1450.5,
  //   "quality": "Good",
  //   "timestamp": "2026-01-05T08:00:00.123Z"
  // }
};
```

## 🛠️ Extending the Tool

### Adding a New Simulator

```python
# backend/app/simulators/custom_sim.py
from app.simulators.base import BaseSimulator

class CustomSimulator(BaseSimulator):
    def __init__(self, config):
        super().__init__(config)
        
    async def start(self):
        # Initialize your protocol
        pass
        
    async def stop(self):
        # Cleanup
        pass
        
    async def write_value(self, tag: str, value: any):
        # Write to simulated device
        pass
        
    async def read_value(self, tag: str) -> any:
        # Read from simulated device
        pass
```

### Adding a New Pattern

```python
# backend/app/engine/patterns.py
def custom_pattern(t: float, params: dict) -> float:
    """Custom value pattern"""
    amplitude = params.get("amplitude", 1.0)
    frequency = params.get("frequency", 1.0)
    return amplitude * math.sin(2 * math.pi * frequency * t)
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [opcua-asyncio](https://github.com/FreeOpcUa/opcua-asyncio) - OPC UA implementation
- [pymodbus](https://github.com/pymodbus-dev/pymodbus) - Modbus protocol
- [paho-mqtt](https://github.com/eclipse/paho.mqtt.python) - MQTT client
- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework

---

**Built with ❤️ for Industrial Automation Engineers**

