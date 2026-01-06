"""
Validation layer for data mappings
"""
from typing import Any, Optional
from datetime import datetime
import structlog

from app.models.schemas import (
    DataMapping,
    MappingValidation,
    MappingValidationResult,
    DataPoint,
    DataQuality
)
from app.mapping.mapper import DataMapper

logger = structlog.get_logger()


class MappingValidator:
    """
    Validates data against mapping rules.
    
    Features:
    - Range validation (min/max)
    - Allowed values validation
    - Alarm threshold checking
    - Type validation
    - Required field validation
    """
    
    def __init__(self, mapper: DataMapper):
        self._mapper = mapper
        self._validation_history: list[MappingValidationResult] = []
        self._max_history = 1000
    
    def validate(
        self,
        data_point: DataPoint,
        mapping: Optional[DataMapping] = None
    ) -> MappingValidationResult:
        """
        Validate a data point against its mapping rules.
        
        Returns:
            MappingValidationResult with validation details
        """
        # Get mapping if not provided
        if mapping is None:
            mapping = self._mapper.get_mapping_by_source(
                data_point.source,
                data_point.tag
            )
        
        # Get transformed value
        transformed_value, _, _ = self._mapper.transform_value(data_point, mapping)
        
        errors = []
        warnings = []
        is_valid = True
        
        # Basic quality check
        if data_point.quality != DataQuality.GOOD:
            warnings.append(f"Data quality is {data_point.quality.value}")
        
        # If no mapping, return basic result
        if mapping is None:
            return MappingValidationResult(
                mapping_id="unmapped",
                source_tag=f"{data_point.source}.{data_point.tag}",
                is_valid=True,
                source_value=data_point.value,
                transformed_value=transformed_value,
                warnings=["No mapping defined for this tag"],
                timestamp=datetime.utcnow()
            )
        
        validation = mapping.validation
        
        if validation:
            # Range validation
            if validation.min_value is not None and transformed_value is not None:
                if transformed_value < validation.min_value:
                    errors.append(
                        f"Value {transformed_value} below minimum {validation.min_value}"
                    )
                    is_valid = False
            
            if validation.max_value is not None and transformed_value is not None:
                if transformed_value > validation.max_value:
                    errors.append(
                        f"Value {transformed_value} above maximum {validation.max_value}"
                    )
                    is_valid = False
            
            # Allowed values validation
            if validation.allowed_values is not None:
                if transformed_value not in validation.allowed_values:
                    errors.append(
                        f"Value {transformed_value} not in allowed values"
                    )
                    is_valid = False
            
            # Alarm thresholds (warnings, not errors)
            if validation.alarm_low is not None and transformed_value is not None:
                if transformed_value <= validation.alarm_low:
                    warnings.append(
                        f"Value {transformed_value} at or below low alarm threshold {validation.alarm_low}"
                    )
            
            if validation.alarm_high is not None and transformed_value is not None:
                if transformed_value >= validation.alarm_high:
                    warnings.append(
                        f"Value {transformed_value} at or above high alarm threshold {validation.alarm_high}"
                    )
            
            # Required validation
            if validation.required and transformed_value is None:
                errors.append("Required value is missing")
                is_valid = False
        
        result = MappingValidationResult(
            mapping_id=mapping.id or "unknown",
            source_tag=f"{data_point.source}.{data_point.tag}",
            is_valid=is_valid,
            source_value=data_point.value,
            transformed_value=transformed_value,
            errors=errors,
            warnings=warnings,
            timestamp=datetime.utcnow()
        )
        
        # Store in history
        self._add_to_history(result)
        
        return result
    
    def validate_batch(
        self,
        data_points: list[DataPoint]
    ) -> list[MappingValidationResult]:
        """Validate a batch of data points"""
        return [self.validate(dp) for dp in data_points]
    
    def validate_all_mappings(
        self,
        current_values: dict[str, DataPoint]
    ) -> list[MappingValidationResult]:
        """
        Validate all mappings against current values.
        
        Args:
            current_values: Dict of source_key -> DataPoint
            
        Returns:
            List of validation results
        """
        results = []
        
        for mapping in self._mapper.get_all_mappings():
            source_key = f"{mapping.source.simulator}.{mapping.source.tag}"
            
            if source_key in current_values:
                result = self.validate(current_values[source_key], mapping)
            else:
                # Missing value
                result = MappingValidationResult(
                    mapping_id=mapping.id or "unknown",
                    source_tag=source_key,
                    is_valid=not (mapping.validation and mapping.validation.required),
                    source_value=None,
                    transformed_value=None,
                    errors=["No data available for source tag"] if (
                        mapping.validation and mapping.validation.required
                    ) else [],
                    warnings=["No data available for source tag"] if not (
                        mapping.validation and mapping.validation.required
                    ) else [],
                    timestamp=datetime.utcnow()
                )
            
            results.append(result)
        
        return results
    
    def get_validation_summary(
        self,
        results: list[MappingValidationResult]
    ) -> dict:
        """Get a summary of validation results"""
        total = len(results)
        valid = sum(1 for r in results if r.is_valid)
        invalid = total - valid
        with_warnings = sum(1 for r in results if r.warnings)
        
        return {
            "total": total,
            "valid": valid,
            "invalid": invalid,
            "with_warnings": with_warnings,
            "validation_rate": valid / total if total > 0 else 1.0,
            "errors": [
                {
                    "mapping_id": r.mapping_id,
                    "source_tag": r.source_tag,
                    "errors": r.errors
                }
                for r in results if not r.is_valid
            ],
            "warnings": [
                {
                    "mapping_id": r.mapping_id,
                    "source_tag": r.source_tag,
                    "warnings": r.warnings
                }
                for r in results if r.warnings
            ]
        }
    
    def _add_to_history(self, result: MappingValidationResult) -> None:
        """Add result to history, maintaining max size"""
        self._validation_history.append(result)
        
        if len(self._validation_history) > self._max_history:
            self._validation_history = self._validation_history[-self._max_history:]
    
    def get_history(
        self,
        mapping_id: Optional[str] = None,
        limit: int = 100
    ) -> list[MappingValidationResult]:
        """Get validation history"""
        history = self._validation_history
        
        if mapping_id:
            history = [r for r in history if r.mapping_id == mapping_id]
        
        return history[-limit:]
    
    def get_error_rate(
        self,
        mapping_id: Optional[str] = None,
        window_size: int = 100
    ) -> float:
        """Calculate error rate from recent history"""
        history = self.get_history(mapping_id, window_size)
        
        if not history:
            return 0.0
        
        errors = sum(1 for r in history if not r.is_valid)
        return errors / len(history)
    
    def clear_history(self) -> None:
        """Clear validation history"""
        self._validation_history.clear()


class ComparisonValidator:
    """
    Compares expected vs actual values for testing.
    """
    
    def __init__(self, tolerance: float = 0.001):
        self.tolerance = tolerance
    
    def compare(
        self,
        expected: Any,
        actual: Any,
        tolerance: Optional[float] = None
    ) -> dict:
        """
        Compare expected and actual values.
        
        Returns:
            Dict with comparison results
        """
        tol = tolerance or self.tolerance
        
        if expected is None and actual is None:
            return {
                "match": True,
                "expected": expected,
                "actual": actual,
                "difference": None,
                "message": "Both values are None"
            }
        
        if expected is None or actual is None:
            return {
                "match": False,
                "expected": expected,
                "actual": actual,
                "difference": None,
                "message": "One value is None"
            }
        
        # Numeric comparison
        if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
            difference = abs(expected - actual)
            match = difference <= tol
            
            return {
                "match": match,
                "expected": expected,
                "actual": actual,
                "difference": difference,
                "tolerance": tol,
                "message": "Within tolerance" if match else f"Difference {difference} exceeds tolerance {tol}"
            }
        
        # Boolean comparison
        if isinstance(expected, bool) and isinstance(actual, bool):
            return {
                "match": expected == actual,
                "expected": expected,
                "actual": actual,
                "difference": None,
                "message": "Match" if expected == actual else "Mismatch"
            }
        
        # String comparison
        if isinstance(expected, str) and isinstance(actual, str):
            return {
                "match": expected == actual,
                "expected": expected,
                "actual": actual,
                "difference": None,
                "message": "Match" if expected == actual else "Mismatch"
            }
        
        # Generic comparison
        return {
            "match": expected == actual,
            "expected": expected,
            "actual": actual,
            "difference": None,
            "message": "Match" if expected == actual else "Mismatch"
        }
    
    def compare_batch(
        self,
        expected_values: dict[str, Any],
        actual_values: dict[str, Any]
    ) -> dict:
        """
        Compare batches of expected and actual values.
        
        Args:
            expected_values: Dict of tag -> expected value
            actual_values: Dict of tag -> actual value
            
        Returns:
            Dict with comparison results for each tag
        """
        results = {}
        all_tags = set(expected_values.keys()) | set(actual_values.keys())
        
        for tag in all_tags:
            expected = expected_values.get(tag)
            actual = actual_values.get(tag)
            results[tag] = self.compare(expected, actual)
        
        # Summary
        matches = sum(1 for r in results.values() if r["match"])
        total = len(results)
        
        return {
            "results": results,
            "summary": {
                "total": total,
                "matches": matches,
                "mismatches": total - matches,
                "match_rate": matches / total if total > 0 else 1.0
            }
        }

