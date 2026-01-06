"""
API endpoint tests for IDFS
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    """Create test client"""
    return TestClient(app)


class TestHealthEndpoints:
    """Test health check endpoints"""
    
    def test_health_check(self, client):
        """Test /health endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "simulators" in data
        assert "scenarios" in data
    
    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data


class TestSimulatorsAPI:
    """Test simulators API endpoints"""
    
    def test_list_simulators_empty(self, client):
        """Test listing simulators when none exist"""
        response = client.get("/api/simulators")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "data" in data
        assert "simulators" in data["data"]
    
    def test_create_simulator(self, client):
        """Test creating a new simulator"""
        simulator_data = {
            "name": "TestSim",
            "type": "opcua",
            "tags": [
                {
                    "name": "TestTag",
                    "data_type": "float",
                    "initial_value": 0.0
                }
            ]
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert data["data"]["name"] == "TestSim"
        assert data["data"]["type"] == "opcua"
        assert data["data"]["status"] == "stopped"
    
    def test_create_mqtt_simulator(self, client):
        """Test creating an MQTT simulator"""
        simulator_data = {
            "name": "MQTTSim",
            "type": "mqtt",
            "tags": [
                {
                    "name": "Sensor1",
                    "data_type": "float",
                    "initial_value": 25.0
                }
            ]
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert data["data"]["type"] == "mqtt"
    
    def test_create_modbus_simulator(self, client):
        """Test creating a Modbus simulator"""
        simulator_data = {
            "name": "ModbusSim",
            "type": "modbus",
            "tags": [
                {
                    "name": "Register1",
                    "data_type": "int32",
                    "initial_value": 100
                }
            ]
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert data["data"]["type"] == "modbus"
    
    def test_create_rest_simulator(self, client):
        """Test creating a REST API simulator"""
        simulator_data = {
            "name": "RESTSim",
            "type": "rest",
            "tags": [
                {
                    "name": "Endpoint1",
                    "data_type": "string",
                    "initial_value": "test"
                }
            ]
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert data["data"]["type"] == "rest"
    
    def test_get_nonexistent_simulator(self, client):
        """Test getting a simulator that doesn't exist"""
        response = client.get("/api/simulators/NonExistent")
        assert response.status_code == 404
    
    def test_delete_simulator(self, client):
        """Test deleting a simulator"""
        # First create one
        simulator_data = {
            "name": "ToDelete",
            "type": "opcua",
            "tags": []
        }
        client.post("/api/simulators", json=simulator_data)
        
        # Then delete it
        response = client.delete("/api/simulators/ToDelete")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True


class TestScenariosAPI:
    """Test scenarios API endpoints"""
    
    def test_list_scenarios(self, client):
        """Test listing available scenarios"""
        response = client.get("/api/scenarios")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "data" in data
        assert "scenarios" in data["data"]
        assert "total" in data["data"]
    
    def test_get_scenario(self, client):
        """Test getting a specific scenario"""
        # First get list to find a scenario name
        list_response = client.get("/api/scenarios")
        scenarios = list_response.json()["data"]["scenarios"]
        
        if scenarios:
            scenario_name = scenarios[0]["name"]
            response = client.get(f"/api/scenarios/{scenario_name}")
            assert response.status_code == 200
            data = response.json()
            assert data["success"] == True


class TestMappingsAPI:
    """Test mappings API endpoints"""
    
    def test_list_mappings(self, client):
        """Test listing mappings"""
        response = client.get("/api/mappings")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "data" in data


class TestDataTypes:
    """Test data type handling"""
    
    def test_float_tag(self, client):
        """Test creating simulator with float tag"""
        simulator_data = {
            "name": "FloatTest",
            "type": "opcua",
            "tags": [{"name": "FloatVal", "data_type": "float", "initial_value": 3.14}]
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 200
    
    def test_int_tag(self, client):
        """Test creating simulator with int32 tag"""
        simulator_data = {
            "name": "IntTest",
            "type": "opcua",
            "tags": [{"name": "IntVal", "data_type": "int32", "initial_value": 42}]
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 200
    
    def test_boolean_tag(self, client):
        """Test creating simulator with boolean tag"""
        simulator_data = {
            "name": "BoolTest",
            "type": "opcua",
            "tags": [{"name": "BoolVal", "data_type": "boolean", "initial_value": True}]
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 200
    
    def test_string_tag(self, client):
        """Test creating simulator with string tag"""
        simulator_data = {
            "name": "StringTest",
            "type": "opcua",
            "tags": [{"name": "StringVal", "data_type": "string", "initial_value": "hello"}]
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 200


class TestValidation:
    """Test input validation"""
    
    def test_missing_name(self, client):
        """Test creating simulator without name"""
        simulator_data = {
            "type": "opcua",
            "tags": []
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 422  # Validation error
    
    def test_invalid_type(self, client):
        """Test creating simulator with invalid type"""
        simulator_data = {
            "name": "InvalidType",
            "type": "invalid_type",
            "tags": []
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 422  # Validation error
    
    def test_invalid_data_type(self, client):
        """Test creating simulator with invalid data type"""
        simulator_data = {
            "name": "InvalidDataType",
            "type": "opcua",
            "tags": [{"name": "Tag", "data_type": "invalid_type"}]
        }
        response = client.post("/api/simulators", json=simulator_data)
        assert response.status_code == 422  # Validation error

