"""
API routes for scenario management
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from typing import Optional
import yaml
import structlog

from app.models.schemas import (
    ScenarioDefinition,
    ScenarioState,
    APIResponse
)
from app.core.state import get_app_state, AppState

logger = structlog.get_logger()
router = APIRouter(prefix="/api/scenarios", tags=["Scenarios"])


@router.get("", response_model=APIResponse)
async def list_scenarios(state: AppState = Depends(get_app_state)):
    """List all available scenarios"""
    return APIResponse(
        success=True,
        data={
            "scenarios": [s.model_dump() for s in state.scenarios.values()],
            "total": len(state.scenarios)
        }
    )


@router.post("", response_model=APIResponse)
async def create_scenario(
    scenario: ScenarioDefinition,
    state: AppState = Depends(get_app_state)
):
    """Create a new scenario"""
    if scenario.name in state.scenarios:
        raise HTTPException(
            status_code=400,
            detail=f"Scenario '{scenario.name}' already exists"
        )
    
    state.scenarios[scenario.name] = scenario
    
    return APIResponse(
        success=True,
        message=f"Scenario '{scenario.name}' created",
        data=scenario.model_dump()
    )


@router.post("/upload", response_model=APIResponse)
async def upload_scenario(
    file: UploadFile = File(...),
    state: AppState = Depends(get_app_state)
):
    """Upload a scenario from YAML file"""
    if not file.filename.endswith(('.yaml', '.yml')):
        raise HTTPException(
            status_code=400,
            detail="File must be a YAML file"
        )
    
    try:
        content = await file.read()
        data = yaml.safe_load(content)
        scenario = ScenarioDefinition(**data)
        
        state.scenarios[scenario.name] = scenario
        
        return APIResponse(
            success=True,
            message=f"Scenario '{scenario.name}' uploaded",
            data=scenario.model_dump()
        )
    except yaml.YAMLError as e:
        raise HTTPException(status_code=400, detail=f"Invalid YAML: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{name}", response_model=APIResponse)
async def get_scenario(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Get scenario details"""
    if name not in state.scenarios:
        raise HTTPException(status_code=404, detail=f"Scenario '{name}' not found")
    
    return APIResponse(
        success=True,
        data=state.scenarios[name].model_dump()
    )


@router.delete("/{name}", response_model=APIResponse)
async def delete_scenario(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Delete a scenario"""
    if name not in state.scenarios:
        raise HTTPException(status_code=404, detail=f"Scenario '{name}' not found")
    
    del state.scenarios[name]
    
    return APIResponse(
        success=True,
        message=f"Scenario '{name}' deleted"
    )


@router.post("/{name}/load", response_model=APIResponse)
async def load_scenario(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Load a scenario into the engine"""
    if name not in state.scenarios:
        raise HTTPException(status_code=404, detail=f"Scenario '{name}' not found")
    
    scenario = state.scenarios[name]
    state.engine.load_scenario(scenario)
    
    return APIResponse(
        success=True,
        message=f"Scenario '{name}' loaded",
        data=state.engine.get_state()
    )


@router.post("/{name}/run", response_model=APIResponse)
async def run_scenario(
    name: str,
    state: AppState = Depends(get_app_state)
):
    """Run a scenario"""
    if name not in state.scenarios:
        raise HTTPException(status_code=404, detail=f"Scenario '{name}' not found")
    
    try:
        scenario = state.scenarios[name]
        state.engine.load_scenario(scenario)
        await state.engine.start()
        
        return APIResponse(
            success=True,
            message=f"Scenario '{name}' started",
            data=state.engine.get_state()
        )
    except Exception as e:
        logger.error("Failed to run scenario", name=name, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stop", response_model=APIResponse)
async def stop_scenario(state: AppState = Depends(get_app_state)):
    """Stop the current scenario"""
    try:
        await state.engine.stop()
        return APIResponse(
            success=True,
            message="Scenario stopped",
            data=state.engine.get_state()
        )
    except Exception as e:
        logger.error("Failed to stop scenario", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/pause", response_model=APIResponse)
async def pause_scenario(state: AppState = Depends(get_app_state)):
    """Pause the current scenario"""
    state.engine.pause()
    return APIResponse(
        success=True,
        message="Scenario paused",
        data=state.engine.get_state()
    )


@router.post("/resume", response_model=APIResponse)
async def resume_scenario(state: AppState = Depends(get_app_state)):
    """Resume the current scenario"""
    state.engine.resume()
    return APIResponse(
        success=True,
        message="Scenario resumed",
        data=state.engine.get_state()
    )


@router.get("/engine/state", response_model=APIResponse)
async def get_engine_state(state: AppState = Depends(get_app_state)):
    """Get current engine state"""
    return APIResponse(
        success=True,
        data=state.engine.get_state()
    )


@router.post("/fault/inject", response_model=APIResponse)
async def inject_fault(
    body: dict,
    state: AppState = Depends(get_app_state)
):
    """Inject a fault condition"""
    tag = body.get("tag")
    fault_type = body.get("fault_type")
    duration = body.get("duration")
    
    if not tag or not fault_type:
        raise HTTPException(
            status_code=400,
            detail="tag and fault_type are required"
        )
    
    try:
        await state.engine.inject_fault(
            tag=tag,
            fault_type=fault_type,
            duration=duration,
            **{k: v for k, v in body.items() if k not in ["tag", "fault_type", "duration"]}
        )
        
        return APIResponse(
            success=True,
            message=f"Fault '{fault_type}' injected for tag '{tag}'"
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("Failed to inject fault", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

