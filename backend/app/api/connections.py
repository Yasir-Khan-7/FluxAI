"""
API routes for data source connections and validation
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
import asyncio
import time
import socket
import structlog

from app.models.schemas import (
    APIResponse,
    DataSourceConnection,
    ConnectionTestResult,
    DataValidationRequest,
    DataValidationResult,
    PublishConfig,
    ClientServerMessage,
    SimulatorType,
    DataType
)
from app.core.state import get_app_state, AppState

logger = structlog.get_logger()
router = APIRouter(prefix="/api/connections", tags=["Connections"])

# Store for communication logs
_communication_logs: list[ClientServerMessage] = []
MAX_LOG_SIZE = 500


@router.post("/test", response_model=APIResponse)
async def test_connection(
    connection: DataSourceConnection,
    state: AppState = Depends(get_app_state)
):
    """Test connection to a data source"""
    start_time = time.time()
    
    try:
        result = ConnectionTestResult(
            success=False,
            connection_name=connection.name,
            protocol=connection.type.value,
            host=connection.host,
            port=connection.port
        )
        
        # Test based on protocol type
        if connection.type == SimulatorType.OPCUA:
            result = await _test_opcua_connection(connection)
        elif connection.type == SimulatorType.MODBUS:
            result = await _test_modbus_connection(connection)
        elif connection.type == SimulatorType.MQTT:
            result = await _test_mqtt_connection(connection)
        elif connection.type == SimulatorType.REST:
            result = await _test_rest_connection(connection)
        
        result.latency_ms = (time.time() - start_time) * 1000
        
        return APIResponse(
            success=True,
            data=result.model_dump()
        )
        
    except Exception as e:
        logger.error("Connection test failed", error=str(e))
        return APIResponse(
            success=True,
            data=ConnectionTestResult(
                success=False,
                connection_name=connection.name,
                protocol=connection.type.value,
                host=connection.host,
                port=connection.port,
                error=str(e),
                latency_ms=(time.time() - start_time) * 1000
            ).model_dump()
        )


async def _test_opcua_connection(connection: DataSourceConnection) -> ConnectionTestResult:
    """Test OPC UA connection"""
    try:
        from asyncua import Client
        
        endpoint = f"opc.tcp://{connection.host}:{connection.port}/freeopcua/server/"
        
        async with Client(url=endpoint) as client:
            # Try to get server info
            server_name = await client.get_namespace_array()
            
            return ConnectionTestResult(
                success=True,
                connection_name=connection.name,
                protocol="opcua",
                host=connection.host,
                port=connection.port,
                details={
                    "endpoint": endpoint,
                    "namespaces": server_name[:5] if len(server_name) > 5 else server_name
                }
            )
    except Exception as e:
        return ConnectionTestResult(
            success=False,
            connection_name=connection.name,
            protocol="opcua",
            host=connection.host,
            port=connection.port,
            error=str(e)
        )


async def _test_modbus_connection(connection: DataSourceConnection) -> ConnectionTestResult:
    """Test Modbus TCP connection"""
    try:
        # Simple TCP connection test
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        result = sock.connect_ex((connection.host, connection.port))
        sock.close()
        
        if result == 0:
            return ConnectionTestResult(
                success=True,
                connection_name=connection.name,
                protocol="modbus",
                host=connection.host,
                port=connection.port,
                details={
                    "unit_id": connection.unit_id or 1,
                    "connection_string": f"modbus://{connection.host}:{connection.port}"
                }
            )
        else:
            return ConnectionTestResult(
                success=False,
                connection_name=connection.name,
                protocol="modbus",
                host=connection.host,
                port=connection.port,
                error=f"Connection refused (error code: {result})"
            )
    except Exception as e:
        return ConnectionTestResult(
            success=False,
            connection_name=connection.name,
            protocol="modbus",
            host=connection.host,
            port=connection.port,
            error=str(e)
        )


async def _test_mqtt_connection(connection: DataSourceConnection) -> ConnectionTestResult:
    """Test MQTT broker connection"""
    try:
        import paho.mqtt.client as mqtt
        
        connected = False
        error_msg = None
        
        def on_connect(client, userdata, flags, rc, properties=None):
            nonlocal connected
            if rc == 0:
                connected = True
        
        def on_connect_fail(client, userdata):
            nonlocal error_msg
            error_msg = "Connection failed"
        
        client = mqtt.Client(
            client_id="idfs-connection-test",
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2
        )
        client.on_connect = on_connect
        
        try:
            client.connect(connection.host, connection.port, keepalive=5)
            client.loop_start()
            
            # Wait for connection
            for _ in range(30):
                if connected:
                    break
                await asyncio.sleep(0.1)
            
            client.loop_stop()
            client.disconnect()
            
            if connected:
                return ConnectionTestResult(
                    success=True,
                    connection_name=connection.name,
                    protocol="mqtt",
                    host=connection.host,
                    port=connection.port,
                    details={
                        "topic_prefix": connection.topic_prefix or "idfs/",
                        "connection_string": f"mqtt://{connection.host}:{connection.port}"
                    }
                )
            else:
                return ConnectionTestResult(
                    success=False,
                    connection_name=connection.name,
                    protocol="mqtt",
                    host=connection.host,
                    port=connection.port,
                    error=error_msg or "Connection timeout"
                )
        except Exception as e:
            return ConnectionTestResult(
                success=False,
                connection_name=connection.name,
                protocol="mqtt",
                host=connection.host,
                port=connection.port,
                error=str(e)
            )
    except Exception as e:
        return ConnectionTestResult(
            success=False,
            connection_name=connection.name,
            protocol="mqtt",
            host=connection.host,
            port=connection.port,
            error=str(e)
        )


async def _test_rest_connection(connection: DataSourceConnection) -> ConnectionTestResult:
    """Test REST API connection"""
    try:
        import httpx
        
        base_url = connection.base_url or f"http://{connection.host}:{connection.port}"
        
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{base_url}/health")
            
            if response.status_code == 200:
                return ConnectionTestResult(
                    success=True,
                    connection_name=connection.name,
                    protocol="rest",
                    host=connection.host,
                    port=connection.port,
                    details={
                        "base_url": base_url,
                        "status_code": response.status_code
                    }
                )
            else:
                return ConnectionTestResult(
                    success=False,
                    connection_name=connection.name,
                    protocol="rest",
                    host=connection.host,
                    port=connection.port,
                    error=f"HTTP {response.status_code}"
                )
    except Exception as e:
        return ConnectionTestResult(
            success=False,
            connection_name=connection.name,
            protocol="rest",
            host=connection.host,
            port=connection.port,
            error=str(e)
        )


@router.post("/validate", response_model=APIResponse)
async def validate_data(
    request: DataValidationRequest,
    state: AppState = Depends(get_app_state)
):
    """Validate data points against a simulator's schema"""
    if request.simulator_name not in state.simulators:
        raise HTTPException(
            status_code=404, 
            detail=f"Simulator '{request.simulator_name}' not found"
        )
    
    simulator = state.simulators[request.simulator_name]
    tags = {tag.name: tag for tag in simulator.get_tags()}
    
    results = []
    
    for data_point in request.data_points:
        tag_name = data_point.get("tag") or data_point.get("name")
        value = data_point.get("value")
        
        if tag_name not in tags:
            results.append(DataValidationResult(
                tag=tag_name or "unknown",
                is_valid=False,
                provided_value=value,
                expected_type="unknown",
                actual_type=type(value).__name__,
                in_range=False,
                errors=[f"Tag '{tag_name}' not found in simulator"]
            ))
            continue
        
        tag_def = tags[tag_name]
        errors = []
        warnings = []
        
        # Type validation
        expected_type = tag_def.data_type.value
        actual_type = type(value).__name__
        
        type_valid = _validate_type(value, tag_def.data_type)
        if not type_valid:
            errors.append(f"Type mismatch: expected {expected_type}, got {actual_type}")
        
        # Range validation
        in_range = True
        if isinstance(value, (int, float)):
            if tag_def.min_value is not None and value < tag_def.min_value:
                in_range = False
                warnings.append(f"Value {value} is below minimum {tag_def.min_value}")
            if tag_def.max_value is not None and value > tag_def.max_value:
                in_range = False
                warnings.append(f"Value {value} is above maximum {tag_def.max_value}")
        
        results.append(DataValidationResult(
            tag=tag_name,
            is_valid=type_valid and len(errors) == 0,
            provided_value=value,
            expected_type=expected_type,
            actual_type=actual_type,
            in_range=in_range,
            min_value=tag_def.min_value,
            max_value=tag_def.max_value,
            errors=errors,
            warnings=warnings
        ))
    
    all_valid = all(r.is_valid for r in results)
    
    return APIResponse(
        success=True,
        message="All data points valid" if all_valid else "Some data points have validation errors",
        data={
            "simulator": request.simulator_name,
            "total": len(results),
            "valid": sum(1 for r in results if r.is_valid),
            "invalid": sum(1 for r in results if not r.is_valid),
            "results": [r.model_dump() for r in results]
        }
    )


def _validate_type(value: any, expected_type: DataType) -> bool:
    """Validate value type against expected data type"""
    if value is None:
        return False
    
    if expected_type == DataType.BOOLEAN:
        return isinstance(value, bool)
    elif expected_type in (DataType.INT16, DataType.INT32, DataType.INT64):
        return isinstance(value, int) and not isinstance(value, bool)
    elif expected_type in (DataType.FLOAT, DataType.DOUBLE):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    elif expected_type == DataType.STRING:
        return isinstance(value, str)
    
    return True


@router.post("/publish", response_model=APIResponse)
async def publish_data(
    config: PublishConfig,
    state: AppState = Depends(get_app_state)
):
    """Publish data points to a simulator"""
    if config.simulator_name not in state.simulators:
        raise HTTPException(
            status_code=404, 
            detail=f"Simulator '{config.simulator_name}' not found"
        )
    
    simulator = state.simulators[config.simulator_name]
    
    if simulator.status.value != "running":
        raise HTTPException(
            status_code=400,
            detail=f"Simulator '{config.simulator_name}' is not running"
        )
    
    published = []
    errors = []
    
    for data_point in config.data_points:
        tag_name = data_point.get("tag") or data_point.get("name")
        value = data_point.get("value")
        
        try:
            await simulator.write_value(tag_name, value)
            published.append({
                "tag": tag_name,
                "value": value,
                "success": True
            })
            
            # Log the communication
            _log_communication(
                direction="client_to_server",
                protocol=simulator.config.type.value,
                source="client",
                destination=config.simulator_name,
                message_type="write",
                payload={"tag": tag_name, "value": value}
            )
            
        except Exception as e:
            errors.append({
                "tag": tag_name,
                "error": str(e)
            })
    
    return APIResponse(
        success=len(errors) == 0,
        message=f"Published {len(published)} data points" if len(errors) == 0 else f"Published {len(published)}, {len(errors)} failed",
        data={
            "simulator": config.simulator_name,
            "published": published,
            "errors": errors
        }
    )


@router.get("/logs", response_model=APIResponse)
async def get_communication_logs(
    limit: int = 50,
    protocol: Optional[str] = None
):
    """Get client-server communication logs"""
    logs = _communication_logs[-limit:]
    
    if protocol:
        logs = [l for l in logs if l.protocol == protocol]
    
    return APIResponse(
        success=True,
        data={
            "logs": [l.model_dump() for l in logs],
            "total": len(logs)
        }
    )


@router.delete("/logs", response_model=APIResponse)
async def clear_communication_logs():
    """Clear communication logs"""
    global _communication_logs
    _communication_logs = []
    
    return APIResponse(
        success=True,
        message="Communication logs cleared"
    )


def _log_communication(
    direction: str,
    protocol: str,
    source: str,
    destination: str,
    message_type: str,
    payload: any,
    latency_ms: float = None
):
    """Log a client-server communication"""
    global _communication_logs
    
    import json
    size_bytes = len(json.dumps(payload)) if payload else 0
    
    log = ClientServerMessage(
        direction=direction,
        protocol=protocol,
        source=source,
        destination=destination,
        message_type=message_type,
        payload=payload,
        size_bytes=size_bytes,
        latency_ms=latency_ms
    )
    
    _communication_logs.append(log)
    
    # Keep only last MAX_LOG_SIZE entries
    if len(_communication_logs) > MAX_LOG_SIZE:
        _communication_logs = _communication_logs[-MAX_LOG_SIZE:]


@router.get("/{simulator_name}/messages", response_model=APIResponse)
async def get_simulator_messages(
    simulator_name: str,
    limit: int = 20,
    state: AppState = Depends(get_app_state)
):
    """Get published messages from a simulator (MQTT mock mode)"""
    if simulator_name not in state.simulators:
        raise HTTPException(
            status_code=404, 
            detail=f"Simulator '{simulator_name}' not found"
        )
    
    simulator = state.simulators[simulator_name]
    
    # Check if it's an MQTT simulator with mock mode
    if hasattr(simulator, 'get_published_messages'):
        messages = simulator.get_published_messages(limit)
        return APIResponse(
            success=True,
            data={
                "simulator": simulator_name,
                "messages": messages,
                "total": len(messages)
            }
        )
    else:
        return APIResponse(
            success=True,
            data={
                "simulator": simulator_name,
                "messages": [],
                "total": 0,
                "note": "Message history only available for MQTT simulators in mock mode"
            }
        )

