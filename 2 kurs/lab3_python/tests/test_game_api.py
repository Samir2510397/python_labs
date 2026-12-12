import pytest
from fastapi.testclient import TestClient

from labs.lab6.app import create_app

pytestmark = pytest.mark.lab6


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "heroes.json")) as client:
        yield client


def test_read_created_hero(client):
    # Arrange
    request = {"name": "Маг Артур", "heroClassCode": "mage"}

    # Act
    created = client.post("/api/v1/heroes", json=request)
    assert created.status_code == 201
    location = created.headers["Location"]
    loaded = client.get(location)

    # Assert
    assert location.startswith("/api/v1/heroes/%D0%9C")
    assert "%20" in location
    assert loaded.status_code == 200
    assert loaded.json() == created.json()
    assert loaded.json()["name"] == "Маг Артур"


def test_blank_name(client):
    # Arrange
    request = {"name": " ", "heroClassCode": "mage"}

    # Act
    response = client.post("/api/v1/heroes", json=request)

    # Assert
    assert response.status_code == 400
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert response.json()["fields"][0]["field"] == "name"


def test_invalid_index_keeps_item(client):
    # Arrange
    created = client.post("/api/v1/heroes", json={"name": "Merlin", "heroClassCode": "mage"})
    assert created.status_code == 201
    location = created.headers["Location"]
    bought = client.post(f"{location}/purchases", json={"itemCode": "chainmail"})
    assert bought.status_code == 200

    # Act
    sale = client.post(f"{location}/sales", json={"inventoryIndex": 1})
    hero = client.get(location)

    # Assert
    assert sale.status_code == 400
    assert sale.json()["code"] == "INVALID_INVENTORY_INDEX"
    assert hero.status_code == 200
    assert hero.json() == bought.json()["hero"]
    assert hero.json()["inventory"][0]["item"]["code"] == "chainmail"
