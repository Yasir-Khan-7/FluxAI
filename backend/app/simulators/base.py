"""
Base simulator class that all protocol simulators inherit from
"""
from abc import ABC, abstractmethod
from typing import Any, Optional, Callable
from datetime import datetime
import asyncio
import structlog

from app.models.schemas import (
    SimulatorConfig, 
    SimulatorStatus, 
    DataPoint, 
    DataQuality,
    TagDefinition
)

logger = structlog.get_logger()


class BaseSimulator(ABC):
    """
    Abstract base class for all protocol simulators.
    
    Each simulator must implement:
    - start(): Initialize and start the simulator
    - stop(): Cleanup and stop the simulator
    - write_value(): Write a value to a tag
    - read_value(): Read a value from a tag
    """
    
    def __init__(self, config: SimulatorConfig):
        self.config = config
        self.name = config.name
        self.status = SimulatorStatus.STOPPED
        self.started_at: Optional[datetime] = None
        self.last_update: Optional[datetime] = None
        self.error_message: Optional[str] = None
        
        # Tag storage
        self._tags: dict[str, TagDefinition] = {}
        self._values: dict[str, Any] = {}
        self._qualities: dict[str, DataQuality] = {}
        self._timestamps: dict[str, datetime] = {}
        
        # Callbacks for data updates
        self._on_data_callbacks: list[Callable[[DataPoint], None]] = []
        
        # Update task
        self._update_task: Optional[asyncio.Task] = None
        self._running = False
        
        # Initialize tags
        for tag in config.tags:
            self._tags[tag.name] = tag
            self._values[tag.name] = tag.initial_value
            self._qualities[tag.name] = DataQuality.NOT_AVAILABLE
            self._timestamps[tag.name] = datetime.utcnow()
    
    @abstractmethod
    async def start(self) -> None:
        """Start the simulator"""
        pass
    
    @abstractmethod
    async def stop(self) -> None:
        """Stop the simulator"""
        pass
    
    @abstractmethod
    async def _protocol_write(self, tag: str, value: Any) -> None:
        """Protocol-specific write implementation"""
        pass
    
    @abstractmethod
    async def _protocol_read(self, tag: str) -> Any:
        """Protocol-specific read implementation"""
        pass
    
    async def write_value(
        self, 
        tag: str, 
        value: Any, 
        quality: DataQuality = DataQuality.GOOD
    ) -> None:
        """Write a value to a tag"""
        if tag not in self._tags:
            raise ValueError(f"Unknown tag: {tag}")
        
        # Update internal state
        self._values[tag] = value
        self._qualities[tag] = quality
        self._timestamps[tag] = datetime.utcnow()
        self.last_update = datetime.utcnow()
        
        # Write to protocol
        await self._protocol_write(tag, value)
        
        # Create and broadcast data point
        data_point = DataPoint(
            source=self.name,
            tag=tag,
            value=value,
            quality=quality,
            timestamp=self._timestamps[tag]
        )
        
        await self._notify_data_update(data_point)
        
        logger.debug(
            "Value written",
            simulator=self.name,
            tag=tag,
            value=value,
            quality=quality.value
        )
    
    async def read_value(self, tag: str) -> DataPoint:
        """Read current value of a tag"""
        if tag not in self._tags:
            raise ValueError(f"Unknown tag: {tag}")
        
        # Read from protocol (may update internal state)
        value = await self._protocol_read(tag)
        
        return DataPoint(
            source=self.name,
            tag=tag,
            value=self._values[tag],
            quality=self._qualities[tag],
            timestamp=self._timestamps[tag]
        )
    
    async def read_all_values(self) -> list[DataPoint]:
        """Read all tag values"""
        points = []
        for tag in self._tags:
            points.append(await self.read_value(tag))
        return points
    
    def set_quality(self, tag: str, quality: DataQuality) -> None:
        """Set the quality of a tag"""
        if tag not in self._tags:
            raise ValueError(f"Unknown tag: {tag}")
        self._qualities[tag] = quality
    
    def get_tags(self) -> list[TagDefinition]:
        """Get all tag definitions"""
        return list(self._tags.values())
    
    def add_data_callback(self, callback: Callable[[DataPoint], None]) -> None:
        """Add a callback for data updates"""
        self._on_data_callbacks.append(callback)
    
    def remove_data_callback(self, callback: Callable[[DataPoint], None]) -> None:
        """Remove a data callback"""
        if callback in self._on_data_callbacks:
            self._on_data_callbacks.remove(callback)
    
    async def _notify_data_update(self, data_point: DataPoint) -> None:
        """Notify all registered callbacks of a data update"""
        for callback in self._on_data_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(data_point)
                else:
                    callback(data_point)
            except Exception as e:
                logger.error(
                    "Error in data callback",
                    error=str(e),
                    simulator=self.name
                )
    
    async def _start_update_loop(self) -> None:
        """Start the periodic update loop"""
        self._running = True
        interval = self.config.update_interval_ms / 1000.0
        
        while self._running:
            try:
                await self._update_cycle()
                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(
                    "Error in update cycle",
                    error=str(e),
                    simulator=self.name
                )
                await asyncio.sleep(1)  # Back off on error
    
    async def _update_cycle(self) -> None:
        """Single update cycle - can be overridden by subclasses"""
        pass
    
    def _set_status(self, status: SimulatorStatus, error: Optional[str] = None) -> None:
        """Update simulator status"""
        self.status = status
        self.error_message = error
        
        if status == SimulatorStatus.RUNNING:
            self.started_at = datetime.utcnow()
        
        logger.info(
            "Simulator status changed",
            simulator=self.name,
            status=status.value,
            error=error
        )
    
    def get_state(self) -> dict:
        """Get current simulator state"""
        return {
            "name": self.name,
            "type": self.config.type.value,
            "status": self.status.value,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "error_message": self.error_message,
            "tags_count": len(self._tags),
            "last_update": self.last_update.isoformat() if self.last_update else None,
        }
    
    def get_connection_info(self) -> dict:
        """Get connection information - override in subclasses"""
        return {
            "protocol": self.config.type.value,
            "update_interval_ms": self.config.update_interval_ms,
        }
    
    def get_detailed_state(self) -> dict:
        """Get detailed simulator state including connection info and tags"""
        base_state = self.get_state()
        connection_info = self.get_connection_info()
        
        # Get current tag values
        tags_data = []
        for tag_name, tag_def in self._tags.items():
            tags_data.append({
                "name": tag_name,
                "data_type": tag_def.data_type.value if hasattr(tag_def.data_type, 'value') else str(tag_def.data_type),
                "current_value": self._values.get(tag_name),
                "quality": self._qualities.get(tag_name, DataQuality.NOT_AVAILABLE).value,
                "last_updated": self._timestamps.get(tag_name).isoformat() if self._timestamps.get(tag_name) else None,
                "unit": tag_def.unit,
                "description": tag_def.description,
            })
        
        return {
            **base_state,
            "connection": connection_info,
            "tags": tags_data,
            "update_interval_ms": self.config.update_interval_ms,
        }

