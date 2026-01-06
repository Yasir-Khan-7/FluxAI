"""
MQTT Publisher Simulator
Simulates MQTT message publishing for IoT sensors
"""
import asyncio
import json
from typing import Any, Optional
from datetime import datetime
import structlog

import paho.mqtt.client as mqtt

from app.simulators.base import BaseSimulator
from app.models.schemas import (
    MQTTSimulatorConfig,
    SimulatorStatus,
    DataQuality
)

logger = structlog.get_logger()


class MQTTSimulator(BaseSimulator):
    """
    MQTT Publisher Simulator
    
    Publishes simulated sensor data to MQTT topics.
    Supports both real broker connection and mock mode for testing.
    """
    
    def __init__(self, config: MQTTSimulatorConfig):
        super().__init__(config)
        self.mqtt_config = config
        self._client: Optional[mqtt.Client] = None
        self._connected = False
        self._mock_mode = False  # Falls back to mock mode if broker unavailable
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._published_messages: list[dict] = []  # Store messages in mock mode
        self._message_count = 0
    
    def _get_topic(self, tag: str) -> str:
        """Get MQTT topic for a tag"""
        # Replace dots with slashes for topic hierarchy
        tag_path = tag.replace(".", "/")
        return f"{self.mqtt_config.topic_prefix}{self.name}/{tag_path}"
    
    def _on_connect(
        self, 
        client: mqtt.Client, 
        userdata: Any, 
        flags: dict, 
        rc: int,
        properties=None
    ) -> None:
        """Callback when connected to broker"""
        if rc == 0:
            self._connected = True
            logger.info(
                "Connected to MQTT broker",
                simulator=self.name,
                broker=self.mqtt_config.broker
            )
        else:
            self._connected = False
            logger.error(
                "Failed to connect to MQTT broker",
                simulator=self.name,
                rc=rc
            )
    
    def _on_disconnect(
        self, 
        client: mqtt.Client, 
        userdata: Any, 
        rc: int,
        properties=None
    ) -> None:
        """Callback when disconnected from broker"""
        self._connected = False
        if rc != 0:
            logger.warning(
                "Unexpected MQTT disconnect",
                simulator=self.name,
                rc=rc
            )
    
    async def start(self) -> None:
        """Start the MQTT publisher"""
        try:
            self._set_status(SimulatorStatus.STARTING)
            self._loop = asyncio.get_event_loop()
            self._mock_mode = False
            self._message_count = 0
            self._published_messages = []
            
            # Try to connect to broker
            try:
                # Create MQTT client
                self._client = mqtt.Client(
                    client_id=f"idfs-{self.name}",
                    callback_api_version=mqtt.CallbackAPIVersion.VERSION2
                )
                
                # Set callbacks
                self._client.on_connect = self._on_connect
                self._client.on_disconnect = self._on_disconnect
                
                # Connect to broker
                self._client.connect_async(
                    self.mqtt_config.broker,
                    self.mqtt_config.port,
                    keepalive=60
                )
                
                # Start network loop in background
                self._client.loop_start()
                
                # Wait for connection (shorter timeout)
                for _ in range(30):  # 3 second timeout
                    if self._connected:
                        break
                    await asyncio.sleep(0.1)
                
                if not self._connected:
                    raise ConnectionError("Broker not reachable")
                    
            except Exception as broker_error:
                # Fall back to mock mode
                logger.warning(
                    "MQTT broker not available, running in mock mode",
                    simulator=self.name,
                    broker=self.mqtt_config.broker,
                    error=str(broker_error)
                )
                self._mock_mode = True
                self._connected = True  # Simulated connection
                if self._client:
                    try:
                        self._client.loop_stop()
                    except:
                        pass
                    self._client = None
            
            # Initialize tag values
            for tag_name, tag_def in self._tags.items():
                if tag_def.initial_value is not None:
                    self._values[tag_name] = tag_def.initial_value
                    self._qualities[tag_name] = DataQuality.GOOD
                    await self._publish_value(tag_name, tag_def.initial_value)
            
            # Start update loop
            self._update_task = asyncio.create_task(self._start_update_loop())
            
            self._set_status(SimulatorStatus.RUNNING)
            logger.info(
                "MQTT simulator started",
                simulator=self.name,
                broker=self.mqtt_config.broker,
                port=self.mqtt_config.port,
                tags=len(self._tags),
                mock_mode=self._mock_mode
            )
            
        except Exception as e:
            self._set_status(SimulatorStatus.ERROR, str(e))
            logger.error(
                "Failed to start MQTT simulator",
                simulator=self.name,
                error=str(e)
            )
            raise
    
    async def stop(self) -> None:
        """Stop the MQTT publisher"""
        try:
            self._running = False
            
            if self._update_task:
                self._update_task.cancel()
                try:
                    await self._update_task
                except asyncio.CancelledError:
                    pass
            
            if self._client:
                self._client.loop_stop()
                self._client.disconnect()
                self._client = None
            
            self._connected = False
            self._set_status(SimulatorStatus.STOPPED)
            
            logger.info("MQTT simulator stopped", simulator=self.name)
            
        except Exception as e:
            self._set_status(SimulatorStatus.ERROR, str(e))
            logger.error(
                "Error stopping MQTT simulator",
                simulator=self.name,
                error=str(e)
            )
    
    async def _publish_value(self, tag: str, value: Any) -> None:
        """Publish a value to MQTT"""
        if not self._connected:
            return
        
        topic = self._get_topic(tag)
        
        # Create message payload
        payload = {
            "source": self.name,
            "tag": tag,
            "value": value,
            "quality": self._qualities.get(tag, DataQuality.GOOD).value,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
        
        self._message_count += 1
        
        if self._mock_mode:
            # Store in mock message buffer (keep last 100)
            self._published_messages.append({
                "topic": topic,
                "payload": payload,
                "qos": self.mqtt_config.qos,
                "timestamp": datetime.utcnow().isoformat()
            })
            if len(self._published_messages) > 100:
                self._published_messages = self._published_messages[-100:]
        elif self._client:
            # Publish to real broker
            self._client.publish(
                topic,
                json.dumps(payload),
                qos=self.mqtt_config.qos
            )
    
    async def _protocol_write(self, tag: str, value: Any) -> None:
        """Write value - publishes to MQTT"""
        await self._publish_value(tag, value)
    
    async def _protocol_read(self, tag: str) -> Any:
        """Read value - returns cached value"""
        return self._values.get(tag)
    
    async def _update_cycle(self) -> None:
        """Periodic update cycle - publish all values"""
        for tag_name in self._tags:
            if self._qualities[tag_name] == DataQuality.GOOD:
                value = self._values.get(tag_name)
                if value is not None:
                    await self._publish_value(tag_name, value)
    
    def get_connection_info(self) -> dict:
        """Get MQTT connection information"""
        topics = [self._get_topic(tag) for tag in self._tags]
        mode = "mock" if self._mock_mode else "live"
        return {
            "protocol": "MQTT",
            "broker": self.mqtt_config.broker,
            "port": self.mqtt_config.port,
            "client_id": f"idfs-{self.name}",
            "topic_prefix": self.mqtt_config.topic_prefix,
            "qos": self.mqtt_config.qos,
            "connected": self._connected,
            "mock_mode": self._mock_mode,
            "message_count": self._message_count,
            "update_interval_ms": self.config.update_interval_ms,
            "description": f"MQTT publisher ({mode} mode) publishing every {self.config.update_interval_ms}ms",
            "connection_string": f"mqtt://{self.mqtt_config.broker}:{self.mqtt_config.port}",
            "topics": topics,
        }
    
    def get_published_messages(self, limit: int = 20) -> list[dict]:
        """Get recently published messages (mock mode only)"""
        return self._published_messages[-limit:]

