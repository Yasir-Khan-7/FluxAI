"""
Data mapping layer for transforming values between sources and targets
"""
import re
from typing import Any, Optional, Callable
from datetime import datetime
import structlog

from app.models.schemas import (
    DataMapping,
    MappingSet,
    DataPoint,
    MappingValidationResult
)

logger = structlog.get_logger()


class DataMapper:
    """
    Maps and transforms data between sources and targets.
    
    Features:
    - Tag name mapping (source -> server -> client)
    - Value transformations (expressions, scaling)
    - Type conversions
    - Validation
    """
    
    def __init__(self):
        self._mappings: dict[str, DataMapping] = {}
        self._mapping_sets: dict[str, MappingSet] = {}
        
        # Source tag index: source_key -> mapping_id
        self._source_index: dict[str, str] = {}
        
        # Custom transform functions
        self._custom_transforms: dict[str, Callable] = {}
        
        # Register built-in transforms
        self._register_builtin_transforms()
    
    def _register_builtin_transforms(self) -> None:
        """Register built-in transformation functions"""
        self._custom_transforms["scale"] = lambda v, factor: v * factor
        self._custom_transforms["offset"] = lambda v, offset: v + offset
        self._custom_transforms["clamp"] = lambda v, min_val, max_val: max(min_val, min(max_val, v))
        self._custom_transforms["round"] = lambda v, decimals=2: round(v, decimals)
        self._custom_transforms["abs"] = lambda v: abs(v)
        self._custom_transforms["celsius_to_fahrenheit"] = lambda v: v * 9/5 + 32
        self._custom_transforms["fahrenheit_to_celsius"] = lambda v: (v - 32) * 5/9
        self._custom_transforms["rpm_to_hz"] = lambda v: v / 60
        self._custom_transforms["hz_to_rpm"] = lambda v: v * 60
        self._custom_transforms["psi_to_bar"] = lambda v: v * 0.0689476
        self._custom_transforms["bar_to_psi"] = lambda v: v / 0.0689476
    
    def load_mapping_set(self, mapping_set: MappingSet) -> None:
        """Load a set of mappings"""
        self._mapping_sets[mapping_set.name] = mapping_set
        
        for mapping in mapping_set.mappings:
            self.add_mapping(mapping)
        
        logger.info(
            "Mapping set loaded",
            name=mapping_set.name,
            mappings=len(mapping_set.mappings)
        )
    
    def add_mapping(self, mapping: DataMapping) -> str:
        """Add a single mapping"""
        # Generate ID if not provided
        if not mapping.id:
            mapping.id = f"{mapping.source.simulator}.{mapping.source.tag}"
        
        self._mappings[mapping.id] = mapping
        
        # Index by source
        source_key = f"{mapping.source.simulator}.{mapping.source.tag}"
        self._source_index[source_key] = mapping.id
        
        logger.debug(
            "Mapping added",
            id=mapping.id,
            source=source_key,
            target_server=mapping.target.server_field
        )
        
        return mapping.id
    
    def remove_mapping(self, mapping_id: str) -> bool:
        """Remove a mapping"""
        if mapping_id in self._mappings:
            mapping = self._mappings[mapping_id]
            source_key = f"{mapping.source.simulator}.{mapping.source.tag}"
            self._source_index.pop(source_key, None)
            del self._mappings[mapping_id]
            return True
        return False
    
    def get_mapping(self, mapping_id: str) -> Optional[DataMapping]:
        """Get a mapping by ID"""
        return self._mappings.get(mapping_id)
    
    def get_mapping_by_source(
        self, 
        simulator: str, 
        tag: str
    ) -> Optional[DataMapping]:
        """Get mapping by source simulator and tag"""
        source_key = f"{simulator}.{tag}"
        mapping_id = self._source_index.get(source_key)
        if mapping_id:
            return self._mappings.get(mapping_id)
        return None
    
    def get_all_mappings(self) -> list[DataMapping]:
        """Get all mappings"""
        return list(self._mappings.values())
    
    def transform_value(
        self, 
        data_point: DataPoint,
        mapping: Optional[DataMapping] = None
    ) -> tuple[Any, Optional[str], Optional[str]]:
        """
        Transform a data point value.
        
        Returns:
            Tuple of (transformed_value, server_field, client_field)
        """
        # Find mapping if not provided
        if mapping is None:
            mapping = self.get_mapping_by_source(
                data_point.source, 
                data_point.tag
            )
        
        if mapping is None or not mapping.enabled:
            return (data_point.value, None, None)
        
        value = data_point.value
        
        # Apply transformation if specified
        if mapping.transform:
            value = self._apply_transform(value, mapping.transform)
        
        return (
            value,
            mapping.target.server_field,
            mapping.target.client_field
        )
    
    def _apply_transform(self, value: Any, transform: str) -> Any:
        """Apply a transformation expression to a value"""
        if value is None:
            return None
        
        try:
            # Check for custom transform function
            if transform in self._custom_transforms:
                return self._custom_transforms[transform](value)
            
            # Check for function call syntax (e.g., "scale(2.5)")
            func_match = re.match(r'(\w+)\((.*)\)', transform)
            if func_match:
                func_name = func_match.group(1)
                args_str = func_match.group(2)
                
                if func_name in self._custom_transforms:
                    # Parse arguments
                    args = [float(a.strip()) for a in args_str.split(',') if a.strip()]
                    return self._custom_transforms[func_name](value, *args)
            
            # Evaluate as expression (e.g., "value * 0.95")
            # Safe evaluation with limited scope
            safe_dict = {
                "value": value,
                "abs": abs,
                "round": round,
                "min": min,
                "max": max,
                "int": int,
                "float": float,
            }
            
            return eval(transform, {"__builtins__": {}}, safe_dict)
            
        except Exception as e:
            logger.error(
                "Transform error",
                transform=transform,
                value=value,
                error=str(e)
            )
            return value
    
    def register_transform(
        self, 
        name: str, 
        func: Callable
    ) -> None:
        """Register a custom transform function"""
        self._custom_transforms[name] = func
        logger.info("Custom transform registered", name=name)
    
    def map_data_point(self, data_point: DataPoint) -> dict:
        """
        Map a data point to all target fields.
        
        Returns dict with server_field, client_field, and database_column values.
        """
        mapping = self.get_mapping_by_source(
            data_point.source,
            data_point.tag
        )
        
        if not mapping or not mapping.enabled:
            return {
                "source": f"{data_point.source}.{data_point.tag}",
                "value": data_point.value,
                "quality": data_point.quality.value,
                "timestamp": data_point.timestamp.isoformat() + "Z"
            }
        
        transformed_value, server_field, client_field = self.transform_value(
            data_point, mapping
        )
        
        return {
            "source": f"{data_point.source}.{data_point.tag}",
            "server_field": server_field,
            "client_field": client_field,
            "database_column": mapping.target.database_column,
            "original_value": data_point.value,
            "transformed_value": transformed_value,
            "quality": data_point.quality.value,
            "timestamp": data_point.timestamp.isoformat() + "Z"
        }
    
    def get_mapping_summary(self) -> dict:
        """Get a summary of all mappings"""
        return {
            "total_mappings": len(self._mappings),
            "mapping_sets": list(self._mapping_sets.keys()),
            "enabled_mappings": sum(
                1 for m in self._mappings.values() if m.enabled
            ),
            "transforms_registered": list(self._custom_transforms.keys())
        }

