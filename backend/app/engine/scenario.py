"""
Scenario engine for orchestrating simulations
"""
import asyncio
import yaml
from typing import Any, Optional, Callable
from datetime import datetime
from pathlib import Path
import structlog

from app.engine.patterns import PatternGenerator
from app.engine.scheduler import EventScheduler
from app.simulators.base import BaseSimulator
from app.models.schemas import (
    ScenarioDefinition,
    ScenarioStep,
    ScenarioAction,
    DataQuality,
    PatternConfig
)

logger = structlog.get_logger()


class ScenarioEngine:
    """
    Orchestrates scenario execution across multiple simulators.
    
    Features:
    - Load scenarios from YAML files
    - Execute time-based scenario steps
    - Support for patterns and transformations
    - Fault injection
    - Pause/resume/stop controls
    """
    
    def __init__(self, time_scale: float = 1.0):
        self._simulators: dict[str, BaseSimulator] = {}
        self._scheduler = EventScheduler(time_scale=time_scale)
        self._pattern_generator = PatternGenerator()
        
        # Current scenario state
        self._current_scenario: Optional[ScenarioDefinition] = None
        self._scenario_status = "idle"
        self._current_step_index = 0
        self._started_at: Optional[datetime] = None
        self._error_message: Optional[str] = None
        
        # Active patterns (tag -> pattern config)
        self._active_patterns: dict[str, dict] = {}
        self._pattern_tasks: dict[str, asyncio.Task] = {}
        
        # Callbacks
        self._on_step_callbacks: list[Callable] = []
        self._on_status_callbacks: list[Callable] = []
    
    @property
    def elapsed_time(self) -> float:
        """Get elapsed simulation time"""
        return self._scheduler.elapsed_time
    
    @property
    def status(self) -> str:
        """Get current scenario status"""
        return self._scenario_status
    
    def register_simulator(self, simulator: BaseSimulator) -> None:
        """Register a simulator with the engine"""
        self._simulators[simulator.name] = simulator
        logger.info(
            "Simulator registered",
            name=simulator.name,
            type=simulator.config.type.value
        )
    
    def unregister_simulator(self, name: str) -> None:
        """Unregister a simulator"""
        if name in self._simulators:
            del self._simulators[name]
            logger.info("Simulator unregistered", name=name)
    
    def get_simulator(self, name: str) -> Optional[BaseSimulator]:
        """Get a registered simulator by name"""
        return self._simulators.get(name)
    
    def load_scenario_from_yaml(self, path: str) -> ScenarioDefinition:
        """Load a scenario from a YAML file"""
        with open(path, 'r') as f:
            data = yaml.safe_load(f)
        
        scenario = ScenarioDefinition(**data)
        logger.info(
            "Scenario loaded from file",
            name=scenario.name,
            steps=len(scenario.steps)
        )
        return scenario
    
    def load_scenario(self, scenario: ScenarioDefinition) -> None:
        """Load a scenario definition"""
        self._current_scenario = scenario
        self._current_step_index = 0
        self._scenario_status = "loaded"
        self._error_message = None
        
        # Update time scale
        self._scheduler.time_scale = scenario.time_scale
        
        logger.info(
            "Scenario loaded",
            name=scenario.name,
            steps=len(scenario.steps),
            time_scale=scenario.time_scale
        )
    
    async def start(self) -> None:
        """Start scenario execution"""
        if not self._current_scenario:
            raise ValueError("No scenario loaded")
        
        if self._scenario_status == "running":
            return
        
        try:
            self._scenario_status = "running"
            self._started_at = datetime.utcnow()
            self._current_step_index = 0
            
            # Start scheduler
            await self._scheduler.start()
            
            # Schedule all steps
            for i, step in enumerate(self._current_scenario.steps):
                self._scheduler.schedule(
                    delay=step.time,
                    callback=self._execute_step,
                    step=step,
                    step_index=i,
                    event_id=f"step_{i}"
                )
            
            # Schedule scenario end if duration specified
            if self._current_scenario.duration:
                self._scheduler.schedule(
                    delay=self._current_scenario.duration,
                    callback=self._on_scenario_complete,
                    event_id="scenario_end"
                )
            
            await self._notify_status_change("running")
            
            logger.info(
                "Scenario started",
                name=self._current_scenario.name
            )
            
        except Exception as e:
            self._scenario_status = "error"
            self._error_message = str(e)
            logger.error(
                "Failed to start scenario",
                error=str(e)
            )
            raise
    
    async def stop(self) -> None:
        """Stop scenario execution"""
        self._scenario_status = "stopped"
        
        # Stop all pattern tasks
        for task in self._pattern_tasks.values():
            task.cancel()
        self._pattern_tasks.clear()
        self._active_patterns.clear()
        
        # Stop scheduler
        await self._scheduler.stop()
        
        await self._notify_status_change("stopped")
        
        logger.info("Scenario stopped")
    
    def pause(self) -> None:
        """Pause scenario execution"""
        if self._scenario_status == "running":
            self._scheduler.pause()
            self._scenario_status = "paused"
            logger.info("Scenario paused")
    
    def resume(self) -> None:
        """Resume scenario execution"""
        if self._scenario_status == "paused":
            self._scheduler.resume()
            self._scenario_status = "running"
            logger.info("Scenario resumed")
    
    async def _execute_step(self, step: ScenarioStep, step_index: int) -> None:
        """Execute a scenario step"""
        self._current_step_index = step_index
        
        logger.debug(
            "Executing step",
            step_index=step_index,
            time=step.time,
            actions=len(step.actions)
        )
        
        for action in step.actions:
            await self._execute_action(action)
        
        # Notify callbacks
        for callback in self._on_step_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(step, step_index)
                else:
                    callback(step, step_index)
            except Exception as e:
                logger.error(
                    "Error in step callback",
                    error=str(e)
                )
    
    async def _execute_action(self, action: ScenarioAction) -> None:
        """Execute a single action"""
        # Find the simulator for this tag
        simulator = self._find_simulator_for_tag(action.tag)
        if not simulator:
            logger.warning(
                "No simulator found for tag",
                tag=action.tag
            )
            return
        
        # Set quality if specified
        quality = action.quality or DataQuality.GOOD
        
        if action.value is not None:
            # Direct value assignment
            await simulator.write_value(action.tag, action.value, quality)
            
        elif action.pattern:
            # Start pattern generation
            await self._start_pattern(simulator, action.tag, action.pattern)
    
    async def _start_pattern(
        self, 
        simulator: BaseSimulator, 
        tag: str,
        pattern: PatternConfig
    ) -> None:
        """Start a pattern generator for a tag"""
        pattern_id = f"{simulator.name}.{tag}"
        
        # Stop existing pattern for this tag
        if pattern_id in self._pattern_tasks:
            self._pattern_tasks[pattern_id].cancel()
        
        # Store pattern config
        self._active_patterns[pattern_id] = {
            "simulator": simulator,
            "tag": tag,
            "pattern": pattern,
            "start_time": self.elapsed_time
        }
        
        # Start pattern task
        self._pattern_tasks[pattern_id] = asyncio.create_task(
            self._run_pattern(pattern_id)
        )
    
    async def _run_pattern(self, pattern_id: str) -> None:
        """Run a pattern generator"""
        config = self._active_patterns.get(pattern_id)
        if not config:
            return
        
        simulator = config["simulator"]
        tag = config["tag"]
        pattern = config["pattern"]
        start_time = config["start_time"]
        
        try:
            while True:
                # Calculate elapsed time for this pattern
                pattern_elapsed = self.elapsed_time - start_time
                
                # Check if pattern duration exceeded
                if pattern.duration and pattern_elapsed >= pattern.duration:
                    break
                
                # Generate value
                value = self._pattern_generator.generate(
                    pattern_type=pattern.type.value,
                    elapsed_time=pattern_elapsed,
                    params=pattern.model_dump(exclude_none=True),
                    pattern_id=pattern_id
                )
                
                # Write to simulator
                await simulator.write_value(tag, value)
                
                # Small delay (100ms default)
                await asyncio.sleep(0.1)
                
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(
                "Error in pattern generator",
                pattern_id=pattern_id,
                error=str(e)
            )
        finally:
            # Cleanup
            self._active_patterns.pop(pattern_id, None)
            self._pattern_tasks.pop(pattern_id, None)
    
    def _find_simulator_for_tag(self, tag: str) -> Optional[BaseSimulator]:
        """Find the simulator that owns a tag"""
        # First check if tag includes simulator prefix (e.g., "PLC1.Motor.Speed")
        parts = tag.split(".", 1)
        if len(parts) > 1 and parts[0] in self._simulators:
            return self._simulators[parts[0]]
        
        # Otherwise search all simulators
        for simulator in self._simulators.values():
            for sim_tag in simulator.get_tags():
                if sim_tag.name == tag:
                    return simulator
        
        return None
    
    async def _on_scenario_complete(self) -> None:
        """Called when scenario completes"""
        if self._current_scenario and self._current_scenario.loop:
            # Restart scenario
            logger.info("Looping scenario")
            self._pattern_generator.reset()
            await self.start()
        else:
            self._scenario_status = "completed"
            await self._notify_status_change("completed")
            logger.info("Scenario completed")
    
    async def inject_fault(
        self,
        tag: str,
        fault_type: str,
        duration: Optional[float] = None,
        **kwargs
    ) -> None:
        """
        Inject a fault condition.
        
        Fault types:
        - bad_quality: Set tag quality to Bad
        - disconnect: Simulate disconnect
        - delay: Add delay to updates
        - spike: Inject value spike
        - stuck: Freeze value
        """
        simulator = self._find_simulator_for_tag(tag)
        if not simulator:
            raise ValueError(f"Tag not found: {tag}")
        
        logger.info(
            "Injecting fault",
            tag=tag,
            fault_type=fault_type,
            duration=duration
        )
        
        if fault_type == "bad_quality":
            simulator.set_quality(tag, DataQuality.BAD)
            if duration:
                self._scheduler.schedule(
                    delay=duration,
                    callback=self._clear_fault,
                    simulator=simulator,
                    tag=tag,
                    fault_type=fault_type
                )
                
        elif fault_type == "spike":
            value = kwargs.get("value", 999)
            original = await simulator.read_value(tag)
            await simulator.write_value(tag, value)
            if duration:
                self._scheduler.schedule(
                    delay=duration,
                    callback=self._restore_value,
                    simulator=simulator,
                    tag=tag,
                    value=original.value
                )
    
    async def _clear_fault(
        self, 
        simulator: BaseSimulator, 
        tag: str, 
        fault_type: str
    ) -> None:
        """Clear a fault condition"""
        if fault_type == "bad_quality":
            simulator.set_quality(tag, DataQuality.GOOD)
        logger.info("Fault cleared", tag=tag, fault_type=fault_type)
    
    async def _restore_value(
        self, 
        simulator: BaseSimulator, 
        tag: str, 
        value: Any
    ) -> None:
        """Restore a tag value"""
        await simulator.write_value(tag, value)
    
    def add_step_callback(self, callback: Callable) -> None:
        """Add callback for step execution"""
        self._on_step_callbacks.append(callback)
    
    def add_status_callback(self, callback: Callable) -> None:
        """Add callback for status changes"""
        self._on_status_callbacks.append(callback)
    
    async def _notify_status_change(self, status: str) -> None:
        """Notify callbacks of status change"""
        for callback in self._on_status_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(status)
                else:
                    callback(status)
            except Exception as e:
                logger.error(
                    "Error in status callback",
                    error=str(e)
                )
    
    def get_state(self) -> dict:
        """Get current engine state"""
        return {
            "scenario": self._current_scenario.name if self._current_scenario else None,
            "status": self._scenario_status,
            "current_step": self._current_step_index,
            "total_steps": len(self._current_scenario.steps) if self._current_scenario else 0,
            "elapsed_time": self.elapsed_time,
            "time_scale": self._scheduler.time_scale,
            "started_at": self._started_at.isoformat() if self._started_at else None,
            "error": self._error_message,
            "active_patterns": len(self._active_patterns),
            "simulators": list(self._simulators.keys())
        }

