"""Tests for chat endpoints."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.constants import (
    AgentSex,
    ConversationChannel,
    ConversationStatus,
    TemplateAction,
)
from app.models import Agent, Chat, Conversation, Model, Validator


class TestChat:

    @pytest.fixture
    def test_agent(self, db_session: Session):

        models = [
            Model(name=f"model-{i}", is_thinking=False, temperature=0.7)
            for i in range(5)
        ]
        for model in models:
            db_session.add(model)
        db_session.commit()

        agent = Agent(
            name="Test Agent",
            sex=AgentSex.MALE.value,
            country="USA",
            model_id=models[0].id,
            retriever_model_id=models[1].id,
            text_generation_model_id=models[2].id,
            retriever_chroma="test-collection",
        )
        db_session.add(agent)
        db_session.commit()
        return agent

    @patch("app.routers.chat.ConversationService.add_conversation")
    @patch("app.routers.chat.MessageConstructor")
    def test_chat_success(
        self,
        mock_message_constructor_class: MagicMock,
        mock_add_conversation: MagicMock,
        client: TestClient,
        db_session: Session,
        test_agent: Agent,
    ):

        mock_message_constructor_instance = MagicMock()
        mock_message_constructor_instance.run.return_value = (
            "Hello! Welcome to our service.",
            {"extra": "data"},
        )
        mock_message_constructor_class.return_value = mock_message_constructor_instance

        request_data = {
            "customer": {
                "customer_id": 123,
                "first_name": "John",
                "last_name": "Doe",
            },
            "environment": {
                "url": "https://api.example.com",
                "token": "test-token",
            },
            "channel": ConversationChannel.WHATSAPP.value,
            "agent_id": test_agent.id,
        }

        response = client.post("/chat", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["message"] == "Hello! Welcome to our service."

        # Verify conversation was created
        conversation = (
            db_session.query(Conversation).filter(Conversation.id == data["id"]).first()
        )
        assert conversation is not None
        assert conversation.customer_id == str(request_data["customer"]["customer_id"])
        assert conversation.channel == request_data["channel"]
        assert conversation.agent_id == test_agent.id

        # Verify MessageConstructor was called correctly
        mock_message_constructor_class.assert_called_once()
        call_kwargs = mock_message_constructor_class.call_args[1]
        assert call_kwargs["action"] == TemplateAction.INICIO.value
        assert call_kwargs["message"] == ""
        assert call_kwargs["agent"].id == test_agent.id

        # Verify ConversationService.add_conversation was called
        mock_add_conversation.assert_called_once()

    @patch("app.routers.chat.ConversationService.add_conversation")
    @patch("app.routers.chat.MessageConstructor")
    def test_chat_with_custom_status(
        self,
        mock_message_constructor_class: MagicMock,
        mock_add_conversation: MagicMock,
        client: TestClient,
        db_session: Session,
        test_agent: Agent,
    ):
        """Test conversation creation with custom status."""
        mock_message_constructor_instance = MagicMock()
        mock_message_constructor_instance.run.return_value = ("Hello!", {})
        mock_message_constructor_class.return_value = mock_message_constructor_instance

        request_data = {
            "customer": {
                "customer_id": 456,
                "first_name": "Jane",
                "last_name": "Smith",
            },
            "environment": {
                "url": "https://api.example.com",
                "token": "test-token",
            },
            "channel": ConversationChannel.EMAIL.value,
            "agent_id": test_agent.id,
            "status": ConversationStatus.INACTIVE.value,
        }

        response = client.post("/chat", json=request_data)

        assert response.status_code == 200
        conversation = (
            db_session.query(Conversation)
            .filter(Conversation.id == response.json()["id"])
            .first()
        )
        assert conversation.status == ConversationStatus.INACTIVE.value

    def test_chat_agent_not_found(self, client: TestClient, db_session: Session):
        """Test chat creation with non-existent agent."""
        request_data = {
            "customer": {
                "customer_id": 123,
                "first_name": "John",
                "last_name": "Doe",
            },
            "environment": {
                "url": "https://api.example.com",
                "token": "test-token",
            },
            "channel": ConversationChannel.WHATSAPP.value,
            "agent_id": 99999,
        }

        response = client.post("/chat", json=request_data)

        assert response.status_code == 404

    @pytest.mark.parametrize(
        "request_data,expected_status",
        [
            # Missing customer
            (
                {
                    "environment": {"url": "https://api.example.com", "token": "token"},
                    "channel": ConversationChannel.WHATSAPP.value,
                    "agent_id": 1,
                },
                422,
            ),
            # Missing environment
            (
                {
                    "customer": {"customer_id": 123, "first_name": "John"},
                    "channel": ConversationChannel.WHATSAPP.value,
                    "agent_id": 1,
                },
                422,
            ),
            # Missing channel
            (
                {
                    "customer": {"customer_id": 123, "first_name": "John"},
                    "environment": {"url": "https://api.example.com", "token": "token"},
                    "agent_id": 1,
                },
                422,
            ),
            # Missing agent_id
            (
                {
                    "customer": {"customer_id": 123, "first_name": "John"},
                    "environment": {"url": "https://api.example.com", "token": "token"},
                    "channel": ConversationChannel.WHATSAPP.value,
                },
                422,
            ),
        ],
    )
    def test_chat_invalid_data(
        self,
        client: TestClient,
        db_session: Session,
        request_data: dict,
        expected_status: int,
    ):
        """Test chat creation with invalid data."""
        response = client.post("/chat", json=request_data)
        assert response.status_code == expected_status


class TestConversation:
    """Tests for POST /chat/{conversation_id}/conversation endpoint."""

    @pytest.fixture
    def test_agent(self, db_session: Session):
        """Create test agent with models."""
        models = [
            Model(name=f"model-{i}", is_thinking=False, temperature=0.7)
            for i in range(5)
        ]
        for model in models:
            db_session.add(model)
        db_session.commit()

        agent = Agent(
            name="Test Agent",
            sex=AgentSex.MALE.value,
            country="USA",
            model_id=models[0].id,
            retriever_model_id=models[1].id,
            text_generation_model_id=models[2].id,
            retriever_chroma="test-collection",
        )
        db_session.add(agent)
        db_session.commit()
        return agent

    @pytest.fixture
    def test_conversation(self, db_session: Session, test_agent: Agent):
        """Create test conversation."""
        conversation = Conversation(
            customer_id="123",
            channel=ConversationChannel.WHATSAPP.value,
            status=ConversationStatus.ACTIVE.value,
            agent_id=test_agent.id,
            customer_data={
                "customer_id": 123,
                "first_name": "John",
                "last_name": "Doe",
            },
            environment_data={
                "url": "https://api.example.com",
                "token": "test-token",
            },
        )
        db_session.add(conversation)
        db_session.commit()
        return conversation

    @patch("app.routers.chat.ConversationService.add_conversation")
    @patch("app.routers.chat.MessageConstructor")
    @patch("app.routers.chat.Ensemble")
    @patch("app.routers.chat.get_template")
    def test_conversation_success(
        self,
        mock_get_template: MagicMock,
        mock_ensemble_class: MagicMock,
        mock_message_constructor_class: MagicMock,
        mock_add_conversation: MagicMock,
        client: TestClient,
        db_session: Session,
        test_conversation: Conversation,
    ):
        """Test successful conversation message."""
        # Mock get_template
        mock_template = MagicMock()
        mock_get_template.return_value = mock_template

        # Mock Ensemble
        mock_ensemble_instance = MagicMock()
        mock_ensemble_instance.run.return_value = {
            "category": TemplateAction.SALDO.value,
            "escalate": False,
        }
        mock_ensemble_class.return_value = mock_ensemble_instance

        # Mock MessageConstructor
        mock_message_constructor_instance = MagicMock()
        mock_message_constructor_instance.run.return_value = (
            "Your balance is $100",
            {"balance": 100},
        )
        mock_message_constructor_class.return_value = mock_message_constructor_instance

        request_data = {"message": "What is my balance?"}

        response = client.post(
            f"/chat/{test_conversation.id}/conversation", json=request_data
        )

        assert response.status_code == 200
        data = response.json()
        assert data["response"] == TemplateAction.SALDO.value
        assert data["escalate"] is False
        assert "message" in data

        # Verify Ensemble was called
        mock_ensemble_class.assert_called_once()
        mock_ensemble_instance.run.assert_called_once()

        # Verify MessageConstructor was called
        mock_message_constructor_class.assert_called_once()

        # Verify ConversationService.add_conversation was called twice
        assert mock_add_conversation.call_count == 2

    def test_conversation_not_found(self, client: TestClient, db_session: Session):
        """Test conversation with non-existent conversation ID."""
        request_data = {"message": "Hello"}

        response = client.post("/chat/99999/conversation", json=request_data)

        assert response.status_code == 400
        assert "not found" in response.json()["detail"].lower()

    def test_conversation_inactive_status(
        self, client: TestClient, db_session: Session, test_agent: Agent
    ):
        """Test conversation with inactive conversation."""
        # Create inactive conversation
        conversation = Conversation(
            customer_id="123",
            channel=ConversationChannel.WHATSAPP.value,
            status=ConversationStatus.INACTIVE.value,
            agent_id=test_agent.id,
            customer_data={"customer_id": 123, "first_name": "John"},
            environment_data={"url": "https://api.example.com", "token": "token"},
        )
        db_session.add(conversation)
        db_session.commit()

        request_data = {"message": "Hello"}

        response = client.post(
            f"/chat/{conversation.id}/conversation", json=request_data
        )

        assert response.status_code == 400
        assert "not found" in response.json()["detail"].lower()

    def test_conversation_missing_customer_data(
        self, client: TestClient, db_session: Session, test_agent: Agent
    ):
        """Test conversation with missing customer data."""
        conversation = Conversation(
            customer_id="123",
            channel=ConversationChannel.WHATSAPP.value,
            status=ConversationStatus.ACTIVE.value,
            agent_id=test_agent.id,
            customer_data=None,  # Missing customer data
            environment_data={"url": "https://api.example.com", "token": "token"},
        )
        db_session.add(conversation)
        db_session.commit()

        request_data = {"message": "Hello"}

        response = client.post(
            f"/chat/{conversation.id}/conversation", json=request_data
        )

        assert response.status_code == 400
        assert "customer" in response.json()["detail"].lower()

    def test_conversation_missing_environment_data(
        self, client: TestClient, db_session: Session, test_agent: Agent
    ):
        """Test conversation with missing environment data."""
        conversation = Conversation(
            customer_id="123",
            channel=ConversationChannel.WHATSAPP.value,
            status=ConversationStatus.ACTIVE.value,
            agent_id=test_agent.id,
            customer_data={"customer_id": 123, "first_name": "John"},
            environment_data=None,  # Missing environment data
        )
        db_session.add(conversation)
        db_session.commit()

        request_data = {"message": "Hello"}

        response = client.post(
            f"/chat/{conversation.id}/conversation", json=request_data
        )

        assert response.status_code == 400
        assert "environment" in response.json()["detail"].lower()

    @patch("app.routers.chat.ConversationService.add_conversation")
    @patch("app.routers.chat.MessageConstructor")
    @patch("app.routers.chat.Ensemble")
    @patch("app.routers.chat.get_template")
    def test_conversation_with_escalate(
        self,
        mock_get_template: MagicMock,
        mock_ensemble_class: MagicMock,
        mock_message_constructor_class: MagicMock,
        mock_add_conversation: MagicMock,
        client: TestClient,
        db_session: Session,
        test_conversation: Conversation,
    ):
        """Test conversation that escalates (category is 'otro')."""
        mock_get_template.return_value = MagicMock()

        mock_ensemble_instance = MagicMock()
        mock_ensemble_instance.run.return_value = {
            "category": TemplateAction.OTRO.value,
            "escalate": True,  # Should be True when category is 'otro'
        }
        mock_ensemble_class.return_value = mock_ensemble_instance

        mock_message_constructor_instance = MagicMock()
        mock_message_constructor_instance.run.return_value = (
            "I'll escalate this",
            {},
        )
        mock_message_constructor_class.return_value = mock_message_constructor_instance

        request_data = {"message": "I need help"}

        response = client.post(
            f"/chat/{test_conversation.id}/conversation", json=request_data
        )

        assert response.status_code == 200
        data = response.json()
        assert data["escalate"] is True

        # Verify conversation was closed
        updated_conversation = (
            db_session.query(Conversation)
            .filter(Conversation.id == test_conversation.id)
            .first()
        )
        updated_conversation.status == ConversationStatus.INACTIVE.value

    @pytest.mark.parametrize(
        "request_data,expected_status",
        [
            ({}, 422),  # Missing message
            ({"message": None}, 422),  # None message
            ({"message": ""}, 422),  # Empty message
        ],
    )
    def test_conversation_invalid_data(
        self,
        client: TestClient,
        db_session: Session,
        test_conversation: Conversation,
        request_data: dict,
        expected_status: int,
    ):
        """Test conversation with invalid data."""
        response = client.post(
            f"/chat/{test_conversation.id}/conversation", json=request_data
        )
        assert response.status_code == expected_status


class TestCreateValidator:
    """Tests for POST /chat/{chat_id}/calification endpoint."""

    @pytest.fixture
    def test_agent(self, db_session: Session):
        """Create test agent with models."""
        models = [
            Model(name=f"model-{i}", is_thinking=False, temperature=0.7)
            for i in range(3)
        ]
        for model in models:
            db_session.add(model)
        db_session.commit()

        agent = Agent(
            name="Test Agent",
            sex=AgentSex.MALE.value,
            model_id=models[0].id,
            retriever_model_id=models[1].id,
            text_generation_model_id=models[2].id,
            retriever_chroma="test-collection",
        )
        db_session.add(agent)
        db_session.commit()
        return agent

    @pytest.fixture
    def test_chat(self, db_session: Session, test_agent: Agent):
        """Create test chat."""
        conversation = Conversation(
            customer_id="123",
            channel=ConversationChannel.WHATSAPP.value,
            status=ConversationStatus.ACTIVE.value,
            agent_id=test_agent.id,
            customer_data={"customer_id": 123},
            environment_data={"url": "https://api.example.com", "token": "token"},
        )
        db_session.add(conversation)
        db_session.commit()

        chat = Chat(
            conversation_id=conversation.id,
            text="Test message",
            role="assistant",
        )
        db_session.add(chat)
        db_session.commit()
        return chat

    def test_create_validator_success(
        self, client: TestClient, db_session: Session, test_chat: Chat
    ):

        request_data = {
            "point": 8.5,
            "expected_response": "Good response",
        }
        chat_id = test_chat.id
        response = client.post(f"/chat/{chat_id}/calification", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["chat_id"] == chat_id
        assert data["point"] == request_data["point"]
        assert data["expected_response"] == request_data["expected_response"]
        assert "id" in data

        # Verify validator was saved in database
        validator = (
            db_session.query(Validator).filter(Validator.chat_id == chat_id).first()
        )
        assert validator is not None
        assert validator.point == request_data["point"]
        assert validator.expected_response == request_data["expected_response"]

    def test_create_validator_without_expected_response(
        self, client: TestClient, db_session: Session, test_chat: Chat
    ):
        """Test validator creation without expected_response."""
        request_data = {"point": 7.0}

        response = client.post(f"/chat/{test_chat.id}/calification", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["point"] == request_data["point"]
        assert data["expected_response"] is None

    def test_create_validator_chat_not_found(
        self, client: TestClient, db_session: Session
    ):
        """Test validator creation with non-existent chat ID."""
        request_data = {"point": 8.5}

        response = client.post("/chat/99999/calification", json=request_data)

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize(
        "request_data,expected_status",
        [
            ({}, 422),  # Missing point
            ({"point": -1}, 422),  # Point below minimum
            ({"point": 11}, 422),  # Point above maximum
            ({"point": "invalid"}, 422),  # Invalid point type
        ],
    )
    def test_create_validator_invalid_data(
        self,
        client: TestClient,
        db_session: Session,
        test_chat: Chat,
        request_data: dict,
        expected_status: int,
    ):
        """Test validator creation with invalid data."""
        response = client.post(f"/chat/{test_chat.id}/calification", json=request_data)
        assert response.status_code == expected_status

    def test_create_validator_boundary_values(
        self, client: TestClient, db_session: Session, test_chat: Chat
    ):
        """Test validator creation with boundary point values."""
        # Test minimum value
        request_data = {"point": 0.0}
        chat_id = test_chat.id
        response = client.post(f"/chat/{chat_id}/calification", json=request_data)
        assert response.status_code == 200
        assert response.json()["point"] == 0.0

        # Test maximum value
        request_data = {"point": 10.0}
        response = client.post(f"/chat/{chat_id}/calification", json=request_data)
        assert response.status_code == 200
        assert response.json()["point"] == 10.0
