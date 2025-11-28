"""Tests for model endpoints."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Agent, Model


class TestCreateVectorCollection:
    @patch("app.routers.model.vector_service.create_vector_collection")
    def test_create_vector_collection_success(
        self, mock_create_collection: MagicMock, client: TestClient, db_session: Session
    ):
        test_model = Model(
            name="test-embedding-model",
            is_thinking=False,
            temperature=0.7,
        )
        db_session.add(test_model)
        db_session.commit()
        db_session.refresh(test_model)

        mock_collection_name = "examples_test_embedding_model"
        mock_documents_processed = 42
        mock_create_collection.return_value = (
            mock_collection_name,
            mock_documents_processed,
        )

        response = client.post(
            "/model/create-collection",
            json={"model_id": test_model.id},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["collection_name"] == mock_collection_name
        assert data["documents_processed"] == mock_documents_processed

        mock_create_collection.assert_called_once_with(embedding_model=test_model.name)

    def test_create_vector_collection_model_not_found(
        self, client: TestClient, db_session: Session
    ):
        non_existent_id = 99999

        response = client.post(
            "/model/create-collection",
            json={"model_id": non_existent_id},
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()


class TestCreateModel:

    def test_create_model_success(self, client: TestClient, db_session: Session):
        request_data = {
            "name": "test-model-1",
            "is_thinking": True,
            "temperature": 0.8,
        }

        response = client.post("/model", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == request_data["name"]
        assert data["is_thinking"] == request_data["is_thinking"]
        assert data["temperature"] == request_data["temperature"]
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

        db_model = (
            db_session.query(Model).filter(Model.name == request_data["name"]).first()
        )
        assert db_model is not None
        assert db_model.name == request_data["name"]
        assert db_model.is_thinking == request_data["is_thinking"]
        assert db_model.temperature == request_data["temperature"]

    def test_create_model_with_defaults(self, client: TestClient, db_session: Session):
        request_data = {
            "name": "test-model-defaults",
        }

        response = client.post("/model", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == request_data["name"]
        assert data["is_thinking"] is False  # Default value
        assert data["temperature"] == 0.7  # Default value

    def test_create_model_duplicate_name(self, client: TestClient, db_session: Session):
        existing_model = Model(
            name="duplicate-model",
            is_thinking=False,
            temperature=0.7,
        )
        db_session.add(existing_model)
        db_session.commit()

        request_data = {
            "name": "duplicate-model",
            "is_thinking": True,
            "temperature": 0.9,
        }

        response = client.post("/model", json=request_data)

        assert response.status_code == 400
        assert "already exists" in response.json()["detail"].lower()

    @pytest.mark.parametrize(
        "request_data,expected_status",
        [
            # Invalid is_thinking type
            ({"name": "test", "is_thinking": "invalid"}, 422),
            # Invalid temperature type
            ({"name": "test", "temperature": "invalid"}, 422),
            # Empty name
            ({"name": ""}, 422),
            # Long name
            ({"name": "a" * 101}, 422),
            # Invalid name type
            ({"name": 123}, 422),
        ],
    )
    def test_create_model_invalid_data(
        self,
        client: TestClient,
        db_session: Session,
        request_data: dict,
        expected_status: int,
    ):
        response = client.post("/model", json=request_data)
        assert response.status_code == expected_status
        assert db_session.query(Model).count() == 0


class TestListModels:

    def test_list_models_empty(self, client: TestClient, db_session: Session):
        response = client.get("/model")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert len(data["models"]) == 0

    def test_list_models_multiple(self, client: TestClient, db_session: Session):
        models = [
            Model(name=f"model-{i}", is_thinking=False, temperature=0.7)
            for i in range(5)
        ]
        for model in models:
            db_session.add(model)
        db_session.commit()

        response = client.get("/model")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert len(data["models"]) == 5
        assert all("id" in model for model in data["models"])
        assert all("name" in model for model in data["models"])

    def test_list_models_pagination(self, client: TestClient, db_session: Session):
        models = [
            Model(name=f"paginated-model-{i}", is_thinking=False, temperature=0.7)
            for i in range(10)
        ]
        for model in models:
            db_session.add(model)
        db_session.commit()

        response = client.get("/model?skip=2&limit=3")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 10
        assert len(data["models"]) == 3

        response = client.get("/model?skip=100&limit=10")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 10
        assert len(data["models"]) == 0


class TestUpdateModel:

    def test_update_model_success(self, client: TestClient, db_session: Session):

        test_model = Model(
            name="model-to-update",
            is_thinking=False,
            temperature=0.7,
        )
        db_session.add(test_model)
        db_session.commit()
        db_session.refresh(test_model)

        # Update request
        update_data = {
            "is_thinking": True,
            "temperature": 0.9,
        }

        response = client.put(f"/model/{test_model.id}", json=update_data)

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_model.id
        assert data["name"] == test_model.name
        assert data["is_thinking"] == update_data["is_thinking"]
        assert data["temperature"] == update_data["temperature"]

        updated_model = (
            db_session.query(Model).filter(Model.id == test_model.id).first()
        )
        assert updated_model is not None
        assert updated_model.is_thinking == update_data["is_thinking"]
        assert updated_model.temperature == update_data["temperature"]

    def test_update_model_not_found(self, client: TestClient, db_session: Session):
        non_existent_id = 99999
        update_data = {
            "is_thinking": True,
            "temperature": 0.9,
        }

        response = client.put(f"/model/{non_existent_id}", json=update_data)

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize(
        "update_data,expected_status",
        [
            ({}, 422),  # Missing all required fields
            ({"is_thinking": True}, 422),  # Missing temperature
            ({"temperature": 0.9}, 422),  # Missing is_thinking
            (
                {"is_thinking": True, "temperature": "invalid"},
                422,
            ),  # Invalid temperature type
            (
                {"is_thinking": "invalid", "temperature": 0.9},
                422,
            ),  # Invalid is_thinking type
        ],
    )
    def test_update_model_invalid_data(
        self,
        client: TestClient,
        db_session: Session,
        update_data: dict,
        expected_status: int,
    ):
        test_model = Model(
            name="model-invalid-update",
            is_thinking=False,
            temperature=0.7,
        )
        db_session.add(test_model)
        db_session.commit()

        response = client.put(f"/model/{test_model.id}", json=update_data)
        assert response.status_code == expected_status


class TestDeleteModel:

    def test_delete_model_success(self, client: TestClient, db_session: Session):
        test_model = Model(
            name="model-to-delete",
            is_thinking=False,
            temperature=0.7,
        )
        db_session.add(test_model)
        db_session.commit()
        db_session.refresh(test_model)
        model_id = test_model.id

        response = client.delete(f"/model/{model_id}")

        assert response.status_code == 200
        assert "deleted successfully" in response.json()["message"].lower()

        deleted_model = db_session.query(Model).filter(Model.id == model_id).first()
        assert deleted_model is None

    def test_delete_model_not_found(self, client: TestClient, db_session: Session):
        non_existent_id = 99999

        response = client.delete(f"/model/{non_existent_id}")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize(
        "model_field",
        [
            "model_id",
            "first_auxiliary_model_id",
            "second_auxiliary_model_id",
            "retriever_model_id",
            "text_generation_model_id",
        ],
    )
    def test_delete_model_associated_with_agent_model_id(
        self, client: TestClient, db_session: Session, model_field: str
    ):

        model_id = Model(
            name="model_id",
            is_thinking=False,
            temperature=0.7,
        )
        first_auxiliary_model_id = Model(
            name="first_auxiliary_model_id",
            is_thinking=False,
            temperature=0.7,
        )
        second_auxiliary_model_id = Model(
            name="second_auxiliary_model_id",
            is_thinking=False,
            temperature=0.7,
        )
        retriever_model_id = Model(
            name="retriever_model_id",
            is_thinking=False,
            temperature=0.7,
        )
        text_generation_model_id = Model(
            name="text_generation_model_id",
            is_thinking=False,
            temperature=0.7,
        )
        db_session.add_all(
            [
                model_id,
                first_auxiliary_model_id,
                second_auxiliary_model_id,
                retriever_model_id,
                text_generation_model_id,
            ]
        )
        db_session.commit()

        agent = Agent(
            name="Test Agent",
            sex="male",
            model_id=model_id.id,
            retriever_model_id=retriever_model_id.id,
            text_generation_model_id=text_generation_model_id.id,
            first_auxiliary_model_id=first_auxiliary_model_id.id,
            second_auxiliary_model_id=second_auxiliary_model_id.id,
            retriever_chroma="test-collection",
        )
        db_session.add(agent)
        db_session.commit()

        model_to_delete = getattr(agent, model_field)

        response = client.delete(f"/model/{model_to_delete}")

        assert response.status_code == 400
        assert "cannot delete" in response.json()["detail"].lower()
