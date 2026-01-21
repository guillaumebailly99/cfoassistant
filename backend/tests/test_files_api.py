import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
import duckdb
from app.db.schema import init_schema

@pytest.fixture
def test_client():
    """Create a test client with a clean temporary database."""
    test_db_path = "test_files_api.duckdb"
    original_db_path = settings.DATABASE_PATH
    settings.DATABASE_PATH = test_db_path
    
    # Initialize schema
    conn = duckdb.connect(test_db_path)
    init_schema(conn)
    conn.close()
    
    with TestClient(app) as client:
        yield client
    
    # Teardown
    if os.path.exists(test_db_path):
        try:
            os.remove(test_db_path)
        except PermissionError:
            pass
    
    # Restore settings
    settings.DATABASE_PATH = original_db_path


def test_get_files_metadata_success(test_client):
    """Test fetching metadata for uploaded files."""
    # 1. Upload a file first
    file_path = os.path.join(os.path.dirname(__file__), "data", "sample_fec_standard.txt")
    filename = "sample_fec_standard.txt"
    
    with open(file_path, "rb") as f:
        files = {"file": (filename, f, "text/plain")}
        test_client.post("/api/upload", files=files)
    
    # 2. Call GET /api/files
    response = test_client.get(f"/api/files?filenames={filename}")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["filename"] == filename
    assert data[0]["status"] == "success"
    assert "imported_at" in data[0]
    assert "file_id" in data[0]


def test_get_files_metadata_multiple(test_client):
    """Test fetching metadata for multiple filenames."""
    # Upload same file with different names
    file_path = os.path.join(os.path.dirname(__file__), "data", "sample_fec_standard.txt")
    
    filenames = ["file1.txt", "file2.txt"]
    for name in filenames:
        with open(file_path, "rb") as f:
            files = {"file": (name, f, "text/plain")}
            test_client.post("/api/upload", files=files)
    
    # Query for both
    query_params = "&".join([f"filenames={n}" for n in filenames])
    response = test_client.get(f"/api/files?{query_params}")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    returned_names = [f["filename"] for f in data]
    for name in filenames:
        assert name in returned_names


def test_get_files_metadata_not_found(test_client):
    """Test that requesting non-existent files returns an empty list (or filtered list)."""
    response = test_client.get("/api/files?filenames=non_existent.txt")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 0

