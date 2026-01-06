"""
API routes for data mapping management
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from typing import Optional
import yaml
import structlog

from app.models.schemas import (
    DataMapping,
    MappingSet,
    APIResponse
)
from app.core.state import get_app_state, AppState

logger = structlog.get_logger()
router = APIRouter(prefix="/api/mappings", tags=["Mappings"])


@router.get("", response_model=APIResponse)
async def list_mappings(state: AppState = Depends(get_app_state)):
    """List all data mappings"""
    mappings = state.mapper.get_all_mappings()
    
    return APIResponse(
        success=True,
        data={
            "mappings": [m.model_dump() for m in mappings],
            "total": len(mappings),
            "summary": state.mapper.get_mapping_summary()
        }
    )


@router.post("", response_model=APIResponse)
async def create_mapping(
    mapping: DataMapping,
    state: AppState = Depends(get_app_state)
):
    """Create a new data mapping"""
    mapping_id = state.mapper.add_mapping(mapping)
    
    return APIResponse(
        success=True,
        message=f"Mapping '{mapping_id}' created",
        data=mapping.model_dump()
    )


@router.post("/set", response_model=APIResponse)
async def create_mapping_set(
    mapping_set: MappingSet,
    state: AppState = Depends(get_app_state)
):
    """Create a mapping set"""
    state.mapper.load_mapping_set(mapping_set)
    
    return APIResponse(
        success=True,
        message=f"Mapping set '{mapping_set.name}' created with {len(mapping_set.mappings)} mappings",
        data=mapping_set.model_dump()
    )


@router.post("/upload", response_model=APIResponse)
async def upload_mapping_set(
    file: UploadFile = File(...),
    state: AppState = Depends(get_app_state)
):
    """Upload a mapping set from YAML file"""
    if not file.filename.endswith(('.yaml', '.yml')):
        raise HTTPException(
            status_code=400,
            detail="File must be a YAML file"
        )
    
    try:
        content = await file.read()
        data = yaml.safe_load(content)
        mapping_set = MappingSet(**data)
        
        state.mapper.load_mapping_set(mapping_set)
        
        return APIResponse(
            success=True,
            message=f"Mapping set '{mapping_set.name}' uploaded",
            data=mapping_set.model_dump()
        )
    except yaml.YAMLError as e:
        raise HTTPException(status_code=400, detail=f"Invalid YAML: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{mapping_id}", response_model=APIResponse)
async def get_mapping(
    mapping_id: str,
    state: AppState = Depends(get_app_state)
):
    """Get a specific mapping"""
    mapping = state.mapper.get_mapping(mapping_id)
    
    if not mapping:
        raise HTTPException(status_code=404, detail=f"Mapping '{mapping_id}' not found")
    
    return APIResponse(
        success=True,
        data=mapping.model_dump()
    )


@router.delete("/{mapping_id}", response_model=APIResponse)
async def delete_mapping(
    mapping_id: str,
    state: AppState = Depends(get_app_state)
):
    """Delete a mapping"""
    if not state.mapper.remove_mapping(mapping_id):
        raise HTTPException(status_code=404, detail=f"Mapping '{mapping_id}' not found")
    
    return APIResponse(
        success=True,
        message=f"Mapping '{mapping_id}' deleted"
    )


@router.post("/validate", response_model=APIResponse)
async def validate_mappings(state: AppState = Depends(get_app_state)):
    """Validate all mappings against current values"""
    # Collect current values from all simulators
    current_values = {}
    
    for name, simulator in state.simulators.items():
        try:
            values = await simulator.read_all_values()
            for v in values:
                key = f"{v.source}.{v.tag}"
                current_values[key] = v
        except Exception as e:
            logger.warning(
                "Failed to read values from simulator",
                simulator=name,
                error=str(e)
            )
    
    # Validate
    results = state.validator.validate_all_mappings(current_values)
    summary = state.validator.get_validation_summary(results)
    
    return APIResponse(
        success=True,
        data={
            "results": [r.model_dump() for r in results],
            "summary": summary
        }
    )


@router.get("/validate/history", response_model=APIResponse)
async def get_validation_history(
    mapping_id: Optional[str] = None,
    limit: int = 100,
    state: AppState = Depends(get_app_state)
):
    """Get validation history"""
    history = state.validator.get_history(mapping_id, limit)
    
    return APIResponse(
        success=True,
        data={
            "history": [h.model_dump() for h in history],
            "total": len(history)
        }
    )


@router.post("/transform/test", response_model=APIResponse)
async def test_transform(
    body: dict,
    state: AppState = Depends(get_app_state)
):
    """Test a transformation expression"""
    value = body.get("value")
    transform = body.get("transform")
    
    if value is None or not transform:
        raise HTTPException(
            status_code=400,
            detail="value and transform are required"
        )
    
    try:
        result = state.mapper._apply_transform(value, transform)
        
        return APIResponse(
            success=True,
            data={
                "input": value,
                "transform": transform,
                "output": result
            }
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

