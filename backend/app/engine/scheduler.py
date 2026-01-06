"""
Event scheduler for time-based scenario execution
"""
import asyncio
import heapq
from typing import Any, Callable, Coroutine, Optional
from datetime import datetime
from dataclasses import dataclass, field
import structlog

logger = structlog.get_logger()


@dataclass(order=True)
class ScheduledEvent:
    """A scheduled event with priority based on execution time"""
    execution_time: float
    event_id: str = field(compare=False)
    callback: Callable[[], Coroutine] = field(compare=False)
    args: tuple = field(default_factory=tuple, compare=False)
    kwargs: dict = field(default_factory=dict, compare=False)
    repeating: bool = field(default=False, compare=False)
    interval: float = field(default=0.0, compare=False)
    cancelled: bool = field(default=False, compare=False)


class EventScheduler:
    """
    Time-based event scheduler for scenario execution.
    
    Supports:
    - One-time events at specific times
    - Repeating events with intervals
    - Time scaling (accelerated/slowed time)
    - Pause/resume functionality
    """
    
    def __init__(self, time_scale: float = 1.0):
        self._events: list[ScheduledEvent] = []
        self._event_counter = 0
        self._running = False
        self._paused = False
        self._time_scale = time_scale
        
        # Time tracking
        self._start_time: Optional[float] = None
        self._elapsed_time: float = 0.0
        self._pause_time: Optional[float] = None
        self._total_pause_duration: float = 0.0
        
        # Scheduler task
        self._scheduler_task: Optional[asyncio.Task] = None
        
        # Event callbacks
        self._on_event_callbacks: list[Callable] = []
    
    @property
    def elapsed_time(self) -> float:
        """Get current elapsed time (accounting for pause and time scale)"""
        if self._start_time is None:
            return 0.0
        
        if self._paused and self._pause_time is not None:
            real_elapsed = self._pause_time - self._start_time - self._total_pause_duration
        else:
            real_elapsed = asyncio.get_event_loop().time() - self._start_time - self._total_pause_duration
        
        return real_elapsed * self._time_scale
    
    @property
    def time_scale(self) -> float:
        """Get current time scale"""
        return self._time_scale
    
    @time_scale.setter
    def time_scale(self, value: float) -> None:
        """Set time scale (must be > 0)"""
        if value <= 0:
            raise ValueError("Time scale must be positive")
        self._time_scale = value
    
    def schedule(
        self,
        delay: float,
        callback: Callable[[], Coroutine],
        *args,
        event_id: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Schedule a one-time event.
        
        Args:
            delay: Delay in seconds (simulation time) from now
            callback: Async function to call
            event_id: Optional custom event ID
            
        Returns:
            Event ID
        """
        if event_id is None:
            self._event_counter += 1
            event_id = f"event_{self._event_counter}"
        
        execution_time = self.elapsed_time + delay
        
        event = ScheduledEvent(
            execution_time=execution_time,
            event_id=event_id,
            callback=callback,
            args=args,
            kwargs=kwargs
        )
        
        heapq.heappush(self._events, event)
        
        logger.debug(
            "Event scheduled",
            event_id=event_id,
            execution_time=execution_time,
            delay=delay
        )
        
        return event_id
    
    def schedule_repeating(
        self,
        interval: float,
        callback: Callable[[], Coroutine],
        *args,
        initial_delay: float = 0.0,
        event_id: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Schedule a repeating event.
        
        Args:
            interval: Interval between executions (simulation time)
            callback: Async function to call
            initial_delay: Delay before first execution
            event_id: Optional custom event ID
            
        Returns:
            Event ID
        """
        if event_id is None:
            self._event_counter += 1
            event_id = f"repeating_{self._event_counter}"
        
        execution_time = self.elapsed_time + initial_delay
        
        event = ScheduledEvent(
            execution_time=execution_time,
            event_id=event_id,
            callback=callback,
            args=args,
            kwargs=kwargs,
            repeating=True,
            interval=interval
        )
        
        heapq.heappush(self._events, event)
        
        logger.debug(
            "Repeating event scheduled",
            event_id=event_id,
            interval=interval,
            initial_delay=initial_delay
        )
        
        return event_id
    
    def cancel(self, event_id: str) -> bool:
        """
        Cancel a scheduled event.
        
        Args:
            event_id: ID of event to cancel
            
        Returns:
            True if event was found and cancelled
        """
        for event in self._events:
            if event.event_id == event_id:
                event.cancelled = True
                logger.debug("Event cancelled", event_id=event_id)
                return True
        return False
    
    def cancel_all(self) -> None:
        """Cancel all scheduled events"""
        for event in self._events:
            event.cancelled = True
        logger.debug("All events cancelled")
    
    async def start(self) -> None:
        """Start the scheduler"""
        if self._running:
            return
        
        self._running = True
        self._paused = False
        self._start_time = asyncio.get_event_loop().time()
        self._total_pause_duration = 0.0
        
        self._scheduler_task = asyncio.create_task(self._run_scheduler())
        
        logger.info("Scheduler started", time_scale=self._time_scale)
    
    async def stop(self) -> None:
        """Stop the scheduler"""
        self._running = False
        
        if self._scheduler_task:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        
        self._events.clear()
        self._start_time = None
        
        logger.info("Scheduler stopped")
    
    def pause(self) -> None:
        """Pause the scheduler"""
        if not self._paused and self._running:
            self._paused = True
            self._pause_time = asyncio.get_event_loop().time()
            logger.info("Scheduler paused", elapsed_time=self.elapsed_time)
    
    def resume(self) -> None:
        """Resume the scheduler"""
        if self._paused and self._running:
            if self._pause_time is not None:
                pause_duration = asyncio.get_event_loop().time() - self._pause_time
                self._total_pause_duration += pause_duration
            
            self._paused = False
            self._pause_time = None
            logger.info("Scheduler resumed", elapsed_time=self.elapsed_time)
    
    def add_event_callback(self, callback: Callable) -> None:
        """Add a callback to be called when events execute"""
        self._on_event_callbacks.append(callback)
    
    async def _run_scheduler(self) -> None:
        """Main scheduler loop"""
        while self._running:
            try:
                if self._paused:
                    await asyncio.sleep(0.01)
                    continue
                
                current_time = self.elapsed_time
                
                # Process due events
                while self._events and self._events[0].execution_time <= current_time:
                    event = heapq.heappop(self._events)
                    
                    if event.cancelled:
                        continue
                    
                    # Execute event
                    try:
                        await event.callback(*event.args, **event.kwargs)
                        
                        # Notify callbacks
                        for callback in self._on_event_callbacks:
                            try:
                                if asyncio.iscoroutinefunction(callback):
                                    await callback(event)
                                else:
                                    callback(event)
                            except Exception as e:
                                logger.error(
                                    "Error in event callback",
                                    error=str(e)
                                )
                        
                    except Exception as e:
                        logger.error(
                            "Error executing scheduled event",
                            event_id=event.event_id,
                            error=str(e)
                        )
                    
                    # Reschedule if repeating
                    if event.repeating and not event.cancelled:
                        event.execution_time = current_time + event.interval
                        heapq.heappush(self._events, event)
                
                # Sleep briefly
                await asyncio.sleep(0.001)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Scheduler error", error=str(e))
                await asyncio.sleep(0.1)
    
    def get_pending_events(self) -> list[dict]:
        """Get list of pending events"""
        return [
            {
                "event_id": e.event_id,
                "execution_time": e.execution_time,
                "repeating": e.repeating,
                "interval": e.interval,
                "cancelled": e.cancelled
            }
            for e in self._events
            if not e.cancelled
        ]

