"""
Value generation patterns for simulation
"""
import math
import random
from typing import Any, Optional, Callable
from datetime import datetime


class PatternGenerator:
    """
    Generates values based on different patterns.
    
    Supported patterns:
    - constant: Fixed value
    - random: Random value within range
    - ramp: Linear interpolation from start to end
    - sine: Sinusoidal wave
    - step: Step through a list of values
    - spike: Sudden spike to a value then return
    - noise: Add noise to a base value
    """
    
    def __init__(self):
        self._pattern_start_time: dict[str, float] = {}
        self._step_indices: dict[str, int] = {}
        self._last_step_time: dict[str, float] = {}
    
    def generate(
        self,
        pattern_type: str,
        elapsed_time: float,
        params: dict,
        pattern_id: str = "default"
    ) -> Any:
        """
        Generate a value based on the pattern type.
        
        Args:
            pattern_type: Type of pattern (constant, random, ramp, etc.)
            elapsed_time: Time elapsed since pattern started (seconds)
            params: Pattern-specific parameters
            pattern_id: Unique identifier for this pattern instance
            
        Returns:
            Generated value
        """
        generators = {
            "constant": self._constant,
            "random": self._random,
            "ramp": self._ramp,
            "sine": self._sine,
            "step": self._step,
            "spike": self._spike,
            "noise": self._noise,
            "sawtooth": self._sawtooth,
            "square": self._square,
            "triangle": self._triangle,
        }
        
        generator = generators.get(pattern_type, self._constant)
        return generator(elapsed_time, params, pattern_id)
    
    def reset(self, pattern_id: str = None) -> None:
        """Reset pattern state"""
        if pattern_id:
            self._pattern_start_time.pop(pattern_id, None)
            self._step_indices.pop(pattern_id, None)
            self._last_step_time.pop(pattern_id, None)
        else:
            self._pattern_start_time.clear()
            self._step_indices.clear()
            self._last_step_time.clear()
    
    def _constant(
        self, 
        elapsed_time: float, 
        params: dict, 
        pattern_id: str
    ) -> Any:
        """Return a constant value"""
        return params.get("value", 0)
    
    def _random(
        self, 
        elapsed_time: float, 
        params: dict, 
        pattern_id: str
    ) -> float:
        """Generate random value within range"""
        min_val = params.get("min", params.get("min_value", 0))
        max_val = params.get("max", params.get("max_value", 100))
        
        # Support different distributions
        distribution = params.get("distribution", "uniform")
        
        if distribution == "uniform":
            return random.uniform(min_val, max_val)
        elif distribution == "gaussian":
            mean = (min_val + max_val) / 2
            stddev = (max_val - min_val) / 6  # 99.7% within range
            value = random.gauss(mean, stddev)
            return max(min_val, min(max_val, value))
        else:
            return random.uniform(min_val, max_val)
    
    def _ramp(
        self, 
        elapsed_time: float, 
        params: dict, 
        pattern_id: str
    ) -> float:
        """Linear interpolation from start to end value"""
        from_val = params.get("from", params.get("from_value", 0))
        to_val = params.get("to", params.get("to_value", 100))
        duration = params.get("duration", 10)
        
        if duration <= 0:
            return to_val
        
        progress = min(1.0, elapsed_time / duration)
        return from_val + (to_val - from_val) * progress
    
    def _sine(
        self, 
        elapsed_time: float, 
        params: dict, 
        pattern_id: str
    ) -> float:
        """Sinusoidal wave pattern"""
        amplitude = params.get("amplitude", 1.0)
        frequency = params.get("frequency", 1.0)  # Hz
        offset = params.get("offset", 0.0)
        phase = params.get("phase", 0.0)  # radians
        
        return offset + amplitude * math.sin(
            2 * math.pi * frequency * elapsed_time + phase
        )
    
    def _step(
        self, 
        elapsed_time: float, 
        params: dict, 
        pattern_id: str
    ) -> Any:
        """Step through a list of values"""
        values = params.get("values", params.get("step_values", [0, 1]))
        interval = params.get("interval", params.get("step_interval", 1.0))
        loop = params.get("loop", True)
        
        if not values:
            return 0
        
        # Initialize state
        if pattern_id not in self._step_indices:
            self._step_indices[pattern_id] = 0
            self._last_step_time[pattern_id] = 0
        
        # Check if it's time to advance
        time_since_last = elapsed_time - self._last_step_time[pattern_id]
        if time_since_last >= interval:
            self._step_indices[pattern_id] += 1
            self._last_step_time[pattern_id] = elapsed_time
        
        index = self._step_indices[pattern_id]
        
        if loop:
            index = index % len(values)
        else:
            index = min(index, len(values) - 1)
        
        return values[index]
    
    def _spike(
        self, 
        elapsed_time: float, 
        params: dict, 
        pattern_id: str
    ) -> float:
        """Sudden spike to a value then return to base"""
        base_value = params.get("base", params.get("base_value", 0))
        spike_value = params.get("value", params.get("spike_value", 100))
        spike_duration = params.get("duration", params.get("spike_duration", 1.0))
        rise_time = params.get("rise_time", 0.1)
        fall_time = params.get("fall_time", 0.1)
        
        if elapsed_time < rise_time:
            # Rising edge
            progress = elapsed_time / rise_time
            return base_value + (spike_value - base_value) * progress
        elif elapsed_time < spike_duration - fall_time:
            # At spike value
            return spike_value
        elif elapsed_time < spike_duration:
            # Falling edge
            progress = (elapsed_time - (spike_duration - fall_time)) / fall_time
            return spike_value + (base_value - spike_value) * progress
        else:
            # Back to base
            return base_value
    
    def _noise(
        self, 
        elapsed_time: float, 
        params: dict, 
        pattern_id: str
    ) -> float:
        """Add Gaussian noise to a base value"""
        base = params.get("base", params.get("base_value", 0))
        stddev = params.get("stddev", params.get("noise_stddev", 0.1))
        
        return base + random.gauss(0, stddev)
    
    def _sawtooth(
        self, 
        elapsed_time: float, 
        params: dict, 
        pattern_id: str
    ) -> float:
        """Sawtooth wave pattern"""
        amplitude = params.get("amplitude", 1.0)
        period = params.get("period", 1.0)
        offset = params.get("offset", 0.0)
        
        if period <= 0:
            return offset
        
        phase = (elapsed_time % period) / period
        return offset + amplitude * (2 * phase - 1)
    
    def _square(
        self, 
        elapsed_time: float, 
        params: dict, 
        pattern_id: str
    ) -> float:
        """Square wave pattern"""
        high = params.get("high", 1.0)
        low = params.get("low", 0.0)
        period = params.get("period", 1.0)
        duty_cycle = params.get("duty_cycle", 0.5)
        
        if period <= 0:
            return high
        
        phase = (elapsed_time % period) / period
        return high if phase < duty_cycle else low
    
    def _triangle(
        self, 
        elapsed_time: float, 
        params: dict, 
        pattern_id: str
    ) -> float:
        """Triangle wave pattern"""
        amplitude = params.get("amplitude", 1.0)
        period = params.get("period", 1.0)
        offset = params.get("offset", 0.0)
        
        if period <= 0:
            return offset
        
        phase = (elapsed_time % period) / period
        
        if phase < 0.5:
            # Rising
            return offset + amplitude * (4 * phase - 1)
        else:
            # Falling
            return offset + amplitude * (3 - 4 * phase)


# Convenience functions for common patterns
def ramp(from_val: float, to_val: float, duration: float) -> dict:
    """Create a ramp pattern configuration"""
    return {
        "type": "ramp",
        "from": from_val,
        "to": to_val,
        "duration": duration
    }


def random_value(min_val: float, max_val: float) -> dict:
    """Create a random pattern configuration"""
    return {
        "type": "random",
        "min": min_val,
        "max": max_val
    }


def sine_wave(
    amplitude: float = 1.0, 
    frequency: float = 1.0, 
    offset: float = 0.0
) -> dict:
    """Create a sine wave pattern configuration"""
    return {
        "type": "sine",
        "amplitude": amplitude,
        "frequency": frequency,
        "offset": offset
    }


def spike(
    value: float, 
    duration: float = 1.0, 
    base: float = 0.0
) -> dict:
    """Create a spike pattern configuration"""
    return {
        "type": "spike",
        "value": value,
        "duration": duration,
        "base": base
    }

