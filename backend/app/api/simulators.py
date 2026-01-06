"""
API routes for simulator management
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
import structlog

from app.models.schemas import (
    SimulatorConfig,
    OPCUASimulatorConfig,
    ModbusSimulatorConfig,
    MQTTSimulatorConfig,
    RESTSimulatorConfig,
    SimulatorState,
    SimulatorType,
    APIResponse,
    TagDefinition,
    DataPoint
)
from app.core.state import get_app_state, AppState

logger = structlog.get_logger()
router = APIRouter(prefix="/api/simulators", tags=["Simulators"])


@router.get("", response_model=APIResponse)
async def list_simulators(state: AppState = Depends(get_app_state)):
    """List all registered simulators"""
    simulators = []
    for name, sim in state.simulators.items():
        simulators.append(sim.get_state())
    
    return APIResponse(
        success=True,
        data={
            "simulators": simulators,
            "total": len(simulators)
        }
    )


@router.post("", response_model=APIResponse)
async def create_simulator(
    config: SimulatorConfig,
    state: AppState = Depends(get_app_state)
):
    """Create a new simulator"""
    if config.name in state.simulators:
        raise HTTPException(
            status_code=400,
            detail=f"Simulator '{config.name}' already exists"
        )
    
    try:
        simulator = state.create_simulator(config)
        return APIResponse(
            success=True,
            message=f"Simulator '{config.name}' created",
            data=simulator.get_state()
        )
    except Exception as e:
        logger.error("Failed to create simulator", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{name}", response_model=APIResponse)
async def get_simulator(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Get simulator details"""
    if name not in state.simulators:
        raise HTTPException(status_code=404, detail=f"Simulator '{name}' not found")
    
    simulator = state.simulators[name]
    return APIResponse(
        success=True,
        data=simulator.get_state()
    )


@router.get("/{name}/details", response_model=APIResponse)
async def get_simulator_details(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Get detailed simulator information including connection info and tags"""
    if name not in state.simulators:
        raise HTTPException(status_code=404, detail=f"Simulator '{name}' not found")
    
    simulator = state.simulators[name]
    return APIResponse(
        success=True,
        data=simulator.get_detailed_state()
    )


@router.delete("/{name}", response_model=APIResponse)
async def delete_simulator(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Delete a simulator"""
    if name not in state.simulators:
        raise HTTPException(status_code=404, detail=f"Simulator '{name}' not found")
    
    try:
        simulator = state.simulators[name]
        await simulator.stop()
        del state.simulators[name]
        state.engine.unregister_simulator(name)
        
        return APIResponse(
            success=True,
            message=f"Simulator '{name}' deleted"
        )
    except Exception as e:
        logger.error("Failed to delete simulator", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{name}/start", response_model=APIResponse)
async def start_simulator(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Start a simulator"""
    if name not in state.simulators:
        raise HTTPException(status_code=404, detail=f"Simulator '{name}' not found")
    
    try:
        simulator = state.simulators[name]
        await simulator.start()
        
        return APIResponse(
            success=True,
            message=f"Simulator '{name}' started",
            data=simulator.get_state()
        )
    except Exception as e:
        logger.error("Failed to start simulator", name=name, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{name}/stop", response_model=APIResponse)
async def stop_simulator(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Stop a simulator"""
    if name not in state.simulators:
        raise HTTPException(status_code=404, detail=f"Simulator '{name}' not found")
    
    try:
        simulator = state.simulators[name]
        await simulator.stop()
        
        return APIResponse(
            success=True,
            message=f"Simulator '{name}' stopped",
            data=simulator.get_state()
        )
    except Exception as e:
        logger.error("Failed to stop simulator", name=name, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{name}/tags", response_model=APIResponse)
async def get_simulator_tags(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Get all tags for a simulator"""
    if name not in state.simulators:
        raise HTTPException(status_code=404, detail=f"Simulator '{name}' not found")
    
    simulator = state.simulators[name]
    tags = [tag.model_dump() for tag in simulator.get_tags()]
    
    return APIResponse(
        success=True,
        data={
            "simulator": name,
            "tags": tags,
            "total": len(tags)
        }
    )


@router.get("/{name}/values", response_model=APIResponse)
async def get_simulator_values(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Get current values for all tags"""
    if name not in state.simulators:
        raise HTTPException(status_code=404, detail=f"Simulator '{name}' not found")
    
    simulator = state.simulators[name]
    
    try:
        values = await simulator.read_all_values()
        return APIResponse(
            success=True,
            data={
                "simulator": name,
                "values": [v.model_dump() for v in values]
            }
        )
    except Exception as e:
        logger.error("Failed to read values", name=name, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{name}/tags/{tag_path:path}/write", response_model=APIResponse)
async def write_tag_value(
    name: str,
    tag_path: str,
    body: dict,
    state: AppState = Depends(get_app_state)
):
    """Write a value to a tag"""
    if name not in state.simulators:
        raise HTTPException(status_code=404, detail=f"Simulator '{name}' not found")
    
    # Convert path to tag name
    tag_name = tag_path.replace("/", ".")
    value = body.get("value")
    
    if value is None:
        raise HTTPException(status_code=400, detail="Value is required")
    
    simulator = state.simulators[name]
    
    try:
        await simulator.write_value(tag_name, value)
        data_point = await simulator.read_value(tag_name)
        
        return APIResponse(
            success=True,
            message=f"Value written to {tag_name}",
            data=data_point.model_dump()
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Failed to write value", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

