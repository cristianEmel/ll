"""Tests for agent endpoints."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.constants import AgentSex
from app.models import Agent, Model


class TestCreateAgent:

    @pytest.fixture
    def test_models(self, db_session: Session):
        models = [
            Model(name=f"model-{i}", is_thinking=False, temperature=0.7)
            for i in range(5)
        ]
        for model in models:
            db_session.add(model)
        db_session.commit()
        return models

    @patch("app.routers.agent.validate_chroma_collection")
    def test_create_agent_success(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
    ):
        mock_validate_chroma.return_value = True

        request_data = {
            "name": "Test Agent",
            "sex": AgentSex.MALE.value,
            "model_id": test_models[0].id,
            "retriever_model_id": test_models[1].id,
            "text_generation_model_id": test_models[2].id,
            "retriever_chroma": "test-collection",
        }

        response = client.post("/agent", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == request_data["name"]
        assert data["sex"] == request_data["sex"]
        assert data["model_id"] == request_data["model_id"]
        assert data["retriever_model_id"] == request_data["retriever_model_id"]
        assert (
            data["text_generation_model_id"] == request_data["text_generation_model_id"]
        )
        assert data["retriever_chroma"] == request_data["retriever_chroma"]
        assert "id" in data

        db_agent = (
            db_session.query(Agent).filter(Agent.name == request_data["name"]).first()
        )
        assert db_agent is not None
        assert db_agent.name == request_data["name"]
        assert db_agent.sex == request_data["sex"]

        mock_validate_chroma.assert_called_once_with(request_data["retriever_chroma"])

    @patch("app.routers.agent.validate_chroma_collection")
    def test_create_agent_with_optional_fields(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
    ):

        mock_validate_chroma.return_value = True

        request_data = {
            "name": "Complete Agent",
            "sex": AgentSex.FEMALE.value,
            "country": "USA",
            "model_id": test_models[0].id,
            "first_auxiliary_model_id": test_models[1].id,
            "second_auxiliary_model_id": test_models[2].id,
            "retriever_model_id": test_models[3].id,
            "text_generation_model_id": test_models[4].id,
            "params": {"key1": "value1", "key2": 123},
            "retriever_chroma": "test-collection",
        }

        response = client.post("/agent", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["country"] == request_data["country"]
        assert (
            data["first_auxiliary_model_id"] == request_data["first_auxiliary_model_id"]
        )
        assert (
            data["second_auxiliary_model_id"]
            == request_data["second_auxiliary_model_id"]
        )
        assert data["params"] == request_data["params"]

        db_agent = (
            db_session.query(Agent).filter(Agent.name == request_data["name"]).first()
        )
        assert db_agent is not None
        assert db_agent.name == request_data["name"]
        assert db_agent.sex == request_data["sex"]
        assert db_agent.country == request_data["country"]
        assert (
            db_agent.first_auxiliary_model_id
            == request_data["first_auxiliary_model_id"]
        )
        assert (
            db_agent.second_auxiliary_model_id
            == request_data["second_auxiliary_model_id"]
        )
        assert db_agent.params == request_data["params"]
        assert db_agent.retriever_chroma == request_data["retriever_chroma"]

    @pytest.mark.parametrize("sex", [AgentSex.MALE.value, AgentSex.FEMALE.value])
    @patch("app.routers.agent.validate_chroma_collection")
    def test_create_agent_with_different_sex(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
        sex: str,
    ):
        mock_validate_chroma.return_value = True

        request_data = {
            "name": f"Agent {sex}",
            "sex": sex,
            "model_id": test_models[0].id,
            "retriever_model_id": test_models[1].id,
            "text_generation_model_id": test_models[2].id,
            "retriever_chroma": "test-collection",
        }

        response = client.post("/agent", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["sex"] == sex

    @pytest.mark.parametrize(
        "model_field,model_index",
        [
            ("model_id", 0),
            ("retriever_model_id", 1),
            ("text_generation_model_id", 2),
        ],
    )
    @patch("app.routers.agent.validate_chroma_collection")
    def test_create_agent_model_not_found_required(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
        model_field: str,
        model_index: int,
    ):

        mock_validate_chroma.return_value = True

        request_data = {
            "name": "Test Agent",
            "sex": AgentSex.MALE.value,
            "model_id": test_models[0].id,
            "retriever_model_id": test_models[1].id,
            "text_generation_model_id": test_models[2].id,
            "retriever_chroma": "test-collection",
        }

        non_existent_id = 99999
        request_data[model_field] = non_existent_id

        response = client.post("/agent", json=request_data)

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize(
        "model_field",
        ["first_auxiliary_model_id", "second_auxiliary_model_id"],
    )
    @patch("app.routers.agent.validate_chroma_collection")
    def test_create_agent_model_not_found_optional(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
        model_field: str,
    ):

        mock_validate_chroma.return_value = True

        request_data = {
            "name": "Test Agent",
            "sex": AgentSex.MALE.value,
            "model_id": test_models[0].id,
            "retriever_model_id": test_models[1].id,
            "text_generation_model_id": 99999,
            "retriever_chroma": "test-collection",
        }

        response = client.post("/agent", json=request_data)

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @patch("app.routers.agent.validate_chroma_collection")
    def test_create_agent_chroma_collection_not_found(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
    ):

        mock_validate_chroma.return_value = False

        request_data = {
            "name": "Test Agent",
            "sex": AgentSex.MALE.value,
            "model_id": test_models[0].id,
            "retriever_model_id": test_models[1].id,
            "text_generation_model_id": test_models[2].id,
            "retriever_chroma": "non-existent-collection",
        }

        response = client.post("/agent", json=request_data)

        assert response.status_code == 404
        assert "collection" in response.json()["detail"].lower()
        mock_validate_chroma.assert_called_once_with(request_data["retriever_chroma"])

    @patch("app.routers.agent.validate_chroma_collection")
    def test_create_agent_chroma_validation_exception(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
    ):

        mock_validate_chroma.return_value = True

        request_data = {
            "name": "Test Agent",
            "sex": AgentSex.MALE.value,
            "model_id": test_models[0].id,
            "retriever_model_id": test_models[1].id,
            "text_generation_model_id": test_models[2].id,
            "retriever_chroma": "test-collection",
        }

        response = client.post("/agent", json=request_data)

        assert response.status_code == 200

    @pytest.mark.parametrize(
        "request_data,expected_status",
        [
            # Missing name
            (
                {
                    "sex": AgentSex.MALE.value,
                    "model_id": 1,
                    "retriever_model_id": 2,
                    "text_generation_model_id": 3,
                    "retriever_chroma": "collection",
                },
                422,
            ),
            # Missing sex
            (
                {
                    "name": "Agent",
                    "model_id": 1,
                    "retriever_model_id": 2,
                    "text_generation_model_id": 3,
                    "retriever_chroma": "collection",
                },
                422,
            ),
            # Missing model_id
            (
                {
                    "name": "Agent",
                    "sex": AgentSex.MALE.value,
                    "retriever_model_id": 2,
                    "text_generation_model_id": 3,
                    "retriever_chroma": "collection",
                },
                422,
            ),
            # Missing retriever_model_id
            (
                {
                    "name": "Agent",
                    "sex": AgentSex.MALE.value,
                    "model_id": 1,
                    "text_generation_model_id": 3,
                    "retriever_chroma": "collection",
                },
                422,
            ),
            # Missing text_generation_model_id
            (
                {
                    "name": "Agent",
                    "sex": AgentSex.MALE.value,
                    "model_id": 1,
                    "retriever_model_id": 2,
                    "retriever_chroma": "collection",
                },
                422,
            ),
            # Missing retriever_chroma
            (
                {
                    "name": "Agent",
                    "sex": AgentSex.MALE.value,
                    "model_id": 1,
                    "retriever_model_id": 2,
                    "text_generation_model_id": 3,
                },
                422,
            ),
            # Invalid sex enum
            (
                {
                    "name": "Agent",
                    "sex": "invalid_sex",
                    "model_id": 1,
                    "retriever_model_id": 2,
                    "text_generation_model_id": 3,
                    "retriever_chroma": "collection",
                },
                422,
            ),
            # Invalid params type
            (
                {
                    "name": "Agent",
                    "sex": AgentSex.MALE.value,
                    "model_id": 1,
                    "retriever_model_id": 2,
                    "text_generation_model_id": 3,
                    "retriever_chroma": "collection",
                    "params": "invalid",  # Should be dict
                },
                422,
            ),
        ],
    )
    @patch("app.routers.agent.validate_chroma_collection")
    def test_create_agent_invalid_data(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
        request_data: dict,
        expected_status: int,
    ):
        """Test agent creation with invalid data."""
        mock_validate_chroma.return_value = True

        # Replace placeholder IDs with actual model IDs if present
        if "model_id" in request_data and request_data["model_id"] == 1:
            request_data["model_id"] = test_models[0].id
        if (
            "retriever_model_id" in request_data
            and request_data["retriever_model_id"] == 2
        ):
            request_data["retriever_model_id"] = test_models[1].id
        if (
            "text_generation_model_id" in request_data
            and request_data["text_generation_model_id"] == 3
        ):
            request_data["text_generation_model_id"] = test_models[2].id

        response = client.post("/agent", json=request_data)
        assert response.status_code == expected_status


class TestListAgents:

    @pytest.fixture
    def test_models(self, db_session: Session):
        models = [
            Model(name=f"model-{i}", is_thinking=False, temperature=0.7)
            for i in range(5)
        ]
        for model in models:
            db_session.add(model)
        db_session.commit()
        return models

    @patch("app.routers.agent.validate_chroma_collection")
    def test_list_agents_empty(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
    ):
        """Test listing agents when no agents exist."""
        mock_validate_chroma.return_value = True

        response = client.get("/agent")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert len(data["agents"]) == 0

    @patch("app.routers.agent.validate_chroma_collection")
    def test_list_agents_multiple(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
    ):
        """Test listing multiple agents."""
        mock_validate_chroma.return_value = True

        # Create multiple agents
        agents = []
        for i in range(5):
            agent = Agent(
                name=f"Agent {i}",
                sex=AgentSex.MALE.value if i % 2 == 0 else AgentSex.FEMALE.value,
                model_id=test_models[0].id,
                retriever_model_id=test_models[1].id,
                text_generation_model_id=test_models[2].id,
                retriever_chroma=f"collection-{i}",
            )
            agents.append(agent)
            db_session.add(agent)
        db_session.commit()

        response = client.get("/agent")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert len(data["agents"]) == 5
        assert all("id" in agent for agent in data["agents"])
        assert all("name" in agent for agent in data["agents"])
        assert all("sex" in agent for agent in data["agents"])

    @patch("app.routers.agent.validate_chroma_collection")
    def test_list_agents_pagination(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
    ):
        """Test pagination with skip and limit."""
        mock_validate_chroma.return_value = True

        # Create 10 agents
        agents = []
        for i in range(10):
            agent = Agent(
                name=f"Paginated Agent {i}",
                sex=AgentSex.MALE.value,
                model_id=test_models[0].id,
                retriever_model_id=test_models[1].id,
                text_generation_model_id=test_models[2].id,
                retriever_chroma=f"collection-{i}",
            )
            agents.append(agent)
            db_session.add(agent)
        db_session.commit()

        # Test with skip and limit
        response = client.get("/agent?skip=2&limit=3")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 10
        assert len(data["agents"]) == 3

        # Test with skip beyond total
        response = client.get("/agent?skip=100&limit=10")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 10
        assert len(data["agents"]) == 0

    @patch("app.routers.agent.validate_chroma_collection")
    def test_list_agents_default_pagination(
        self,
        mock_validate_chroma: MagicMock,
        client: TestClient,
        db_session: Session,
        test_models: list,
    ):
        """Test default pagination values."""
        mock_validate_chroma.return_value = True

        # Create 5 agents
        agents = []
        for i in range(5):
            agent = Agent(
                name=f"Default Agent {i}",
                sex=AgentSex.MALE.value,
                model_id=test_models[0].id,
                retriever_model_id=test_models[1].id,
                text_generation_model_id=test_models[2].id,
                retriever_chroma=f"collection-{i}",
            )
            agents.append(agent)
            db_session.add(agent)
        db_session.commit()

        response = client.get("/agent")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert len(data["agents"]) == 5
