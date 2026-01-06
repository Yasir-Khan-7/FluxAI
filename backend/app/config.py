"""
Configuration management for IDFS
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Server Settings
    app_name: str = "Industrial Data Flow Simulator"
    app_version: str = "0.1.0"
    debug: bool = Field(default=True, alias="IDFS_DEBUG")
    host: str = Field(default="0.0.0.0", alias="IDFS_HOST")
    port: int = Field(default=8000, alias="IDFS_PORT")
    
    # OPC UA Simulator Settings
    opcua_port: int = Field(default=4840, alias="OPCUA_PORT")
    opcua_namespace: str = Field(
        default="http://industrial-simulator.local",
        alias="OPCUA_NAMESPACE"
    )
    opcua_endpoint: str = Field(
        default="opc.tcp://localhost:4840/freeopcua/server/",
        alias="OPCUA_ENDPOINT"
    )
    
    # Modbus Simulator Settings
    modbus_host: str = Field(default="localhost", alias="MODBUS_HOST")
    modbus_port: int = Field(default=5020, alias="MODBUS_PORT")
    
    # MQTT Settings
    mqtt_broker: str = Field(default="localhost", alias="MQTT_BROKER")
    mqtt_port: int = Field(default=1883, alias="MQTT_PORT")
    mqtt_client_id: str = Field(default="idfs-simulator", alias="MQTT_CLIENT_ID")
    
    # Data Settings
    data_retention_hours: int = Field(default=24, alias="DATA_RETENTION_HOURS")
    max_history_points: int = Field(default=10000, alias="MAX_HISTORY_POINTS")
    
    # Paths
    scenarios_path: str = Field(default="scenarios", alias="SCENARIOS_PATH")
    mappings_path: str = Field(default="mappings", alias="MAPPINGS_PATH")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Global settings instance
settings = get_settings()

