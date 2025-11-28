"""Tests for template endpoints."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.constants import TemplateAction
from app.models import Template


class TestCreateTemplate:

    @pytest.mark.parametrize(
        "action",
        [
            TemplateAction.INTENCION.value,
            TemplateAction.INICIO.value,
            TemplateAction.FIN.value,
            TemplateAction.OTRO.value,
            TemplateAction.CAMBIARPLAN.value,
            TemplateAction.NUEVOSERVICIO.value,
            TemplateAction.SALDO.value,
            TemplateAction.BOLETASIMPAGAS.value,
            TemplateAction.ULTIMABOLETA.value,
        ],
    )
    def test_create_template_with_different_actions(
        self, client: TestClient, db_session: Session, action: str
    ):

        request_data = {
            "action": action,
            "template": f"Template for {action}",
        }

        response = client.post("/template", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["action"] == action
        assert data["template"] == request_data["template"]

        # Verify template was saved in database
        db_template = (
            db_session.query(Template).filter(Template.action == action).first()
        )
        assert db_template is not None
        assert db_template.action == action
        assert db_template.template == request_data["template"]

    def test_create_template_duplicate_action(
        self, client: TestClient, db_session: Session
    ):

        existing_template = Template(
            action=TemplateAction.INICIO.value,
            template="Original template",
        )
        db_session.add(existing_template)
        db_session.commit()

        request_data = {
            "action": TemplateAction.INICIO.value,
            "template": "Duplicate template",
        }

        response = client.post("/template", json=request_data)

        assert response.status_code == 400
        assert "already exists" in response.json()["detail"].lower()

    @pytest.mark.parametrize(
        "request_data,expected_status",
        [
            # Missing action
            ({"template": "Some template"}, 422),
            # Missing template
            ({"action": TemplateAction.INICIO.value}, 422),
            # Invalid action enum value
            ({"action": "invalid_action", "template": "Template"}, 422),
            # Empty template
            ({"action": TemplateAction.INICIO.value, "template": ""}, 422),
            # Invalid action type
            ({"action": 123, "template": "Template"}, 422),
            # Invalid template type
            ({"action": TemplateAction.INICIO.value, "template": 123}, 422),
        ],
    )
    def test_create_template_invalid_data(
        self,
        client: TestClient,
        db_session: Session,
        request_data: dict,
        expected_status: int,
    ):
        """Test template creation with invalid data."""
        response = client.post("/template", json=request_data)
        assert response.status_code == expected_status
        assert db_session.query(Template).count() == 0


class TestListTemplates:

    def test_list_templates_empty(self, client: TestClient, db_session: Session):
        response = client.get("/template")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert len(data["templates"]) == 0

    def test_list_templates_multiple(self, client: TestClient, db_session: Session):

        action_values = [
            TemplateAction.INICIO.value,
            TemplateAction.FIN.value,
            TemplateAction.OTRO.value,
            TemplateAction.CAMBIARPLAN.value,
        ]
        templates = [
            Template(
                action=action_values[i],
                template=f"Template {i}",
            )
            for i in range(len(action_values))
        ]
        for template in templates:
            db_session.add(template)
        db_session.commit()

        response = client.get("/template")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 4
        assert len(data["templates"]) == 4
        assert all("id" in template for template in data["templates"])
        assert all("action" in template for template in data["templates"])
        assert all("template" in template for template in data["templates"])

    def test_list_templates_pagination(self, client: TestClient, db_session: Session):

        templates = [
            Template(
                action=f"{TemplateAction.INICIO.value}_{i}",
                template=f"Template {i}",
            )
            for i in range(10)
        ]
        for template in templates:
            db_session.add(template)
        db_session.commit()

        response = client.get("/template?skip=2&limit=3")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 10
        assert len(data["templates"]) == 3

        response = client.get("/template?skip=100&limit=10")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 10
        assert len(data["templates"]) == 0

    def test_list_templates_default_pagination(
        self, client: TestClient, db_session: Session
    ):

        templates = [
            Template(
                action=f"{TemplateAction.INICIO.value}_{i}",
                template=f"Template {i}",
            )
            for i in range(5)
        ]
        for template in templates:
            db_session.add(template)
        db_session.commit()

        response = client.get("/template")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert len(data["templates"]) == 5


class TestUpdateTemplateByAction:
    @patch("app.routers.template.TemplateService")
    def test_update_template_success(
        self,
        mock_template_service_class: MagicMock,
        client: TestClient,
        db_session: Session,
    ):

        test_template = Template(
            action=TemplateAction.INICIO.value,
            template="Original template content",
        )
        db_session.add(test_template)
        db_session.commit()
        template_id = test_template.id

        mock_service_instance = MagicMock()
        mock_template_service_class.return_value = mock_service_instance

        update_data = {"template": "Updated template content"}

        response = client.put(
            f"/template/action/{TemplateAction.INICIO.value}",
            json=update_data,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == template_id
        assert data["action"] == TemplateAction.INICIO.value
        assert data["template"] == update_data["template"]

        # Verify database was updated
        updated_template = (
            db_session.query(Template).filter(Template.id == template_id).first()
        )
        assert updated_template is not None
        assert updated_template.template == update_data["template"]

        # Verify cache invalidation was called
        mock_service_instance.invalidate_cache_by_action_string.assert_called_once_with(
            TemplateAction.INICIO
        )

    def test_update_template_not_found(self, client: TestClient, db_session: Session):
        non_existent_action = "nonexistent_action"
        update_data = {"template": "Updated template"}

        response = client.put(
            f"/template/action/{non_existent_action}", json=update_data
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize(
        "update_data,expected_status",
        [
            ({}, 422),  # Missing template field
            ({"template": 123}, 422),  # Invalid template type
            ({"template": None}, 422),  # None template
        ],
    )
    def test_update_template_invalid_data(
        self,
        client: TestClient,
        db_session: Session,
        update_data: dict,
        expected_status: int,
    ):
        """Test update with invalid data."""
        # Create a template first
        test_template = Template(
            action=TemplateAction.INICIO.value,
            template="Original template",
        )
        db_session.add(test_template)
        db_session.commit()

        response = client.put(
            f"/template/action/{TemplateAction.INICIO.value}",
            json=update_data,
        )
        assert response.status_code == expected_status

    @patch("app.routers.template.TemplateService")
    def test_update_template_cache_invalidation_called(
        self,
        mock_template_service_class: MagicMock,
        client: TestClient,
        db_session: Session,
    ):
        test_template = Template(
            action=TemplateAction.FIN.value,
            template="Original template",
        )
        db_session.add(test_template)
        db_session.commit()

        mock_service_instance = MagicMock()
        mock_template_service_class.return_value = mock_service_instance

        update_data = {"template": "Updated template"}

        response = client.put(
            f"/template/action/{TemplateAction.FIN.value}", json=update_data
        )

        assert response.status_code == 200
        mock_service_instance.invalidate_cache_by_action_string.assert_called_once_with(
            TemplateAction.FIN
        )

    @patch("app.routers.template.TemplateService")
    def test_update_template_cache_invalidation_exception_handled(
        self,
        mock_template_service_class: MagicMock,
        client: TestClient,
        db_session: Session,
    ):

        test_template = Template(
            action=TemplateAction.INICIO.value,
            template="Original template",
        )
        db_session.add(test_template)
        db_session.commit()

        mock_service_instance = MagicMock()
        mock_service_instance.invalidate_cache.side_effect = Exception("Cache error")
        mock_template_service_class.return_value = mock_service_instance

        update_data = {"template": "Updated template"}

        response = client.put(
            f"/template/action/{TemplateAction.INICIO.value}", json=update_data
        )

        assert response.status_code == 200
        assert response.json()["template"] == update_data["template"]

    def test_update_template_preserves_action(
        self, client: TestClient, db_session: Session
    ):
        test_template = Template(
            action=TemplateAction.INICIO.value,
            template="Original template",
        )
        db_session.add(test_template)
        db_session.commit()
        template_id = test_template.id

        update_data = {"template": "Updated template"}

        response = client.put(
            f"/template/action/{TemplateAction.INICIO.value}", json=update_data
        )

        assert response.status_code == 200
        data = response.json()
        assert data["action"] == TemplateAction.INICIO.value  # Action should not change

        updated_template = (
            db_session.query(Template).filter(Template.id == template_id).first()
        )
        assert updated_template.action == TemplateAction.INICIO.value
