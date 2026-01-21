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
    # Setup test database
    test_db_path = "test_upload_integration.duckdb"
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
            pass # Windows sometimes holds the file
    
    # Restore settings
    settings.DATABASE_PATH = original_db_path


def test_upload_standard_fec_success(test_client):
    """Test full upload -> parse -> store flow for a standard FEC file."""
    file_path = os.path.join(os.path.dirname(__file__), "data", "sample_fec_standard.txt")
    
    with open(file_path, "rb") as f:
        files = {"file": ("sample_fec_standard.txt", f, "text/plain")}
        data = {"mapping": "fec_standard"}
        response = test_client.post("/api/upload", files=files, data=data)
    
    assert response.status_code == 201
    res_data = response.json()
    assert res_data["filename"] == "sample_fec_standard.txt"
    assert res_data["status"] == "success"
    assert res_data["operations_count"] == 3
    assert "file_id" in res_data
    
    # Verify data in database
    conn = duckdb.connect(settings.DATABASE_PATH)
    count = conn.execute("SELECT COUNT(*) FROM operations WHERE source_file_id = ?", [res_data["file_id"]]).fetchone()[0]
    assert count == 3
    
    # Verify one record
    op = conn.execute("SELECT journal_code, debit, credit FROM operations WHERE source_file_id = ? LIMIT 1", [res_data["file_id"]]).fetchone()
    assert op[0] == "VEN"
    conn.close()


    def test_upload_invalid_file_type(test_client):
        """Verify that only .txt and .csv files are allowed."""
        files = {"file": ("test.pdf", b"pdf content", "application/pdf")}
        response = test_client.post("/api/upload", files=files)
        assert response.status_code == 400
        assert "Allowed: .txt, .csv" in response.json()["detail"]


def test_upload_missing_mapping(test_client):
    """Verify that it uses fec_standard default when mapping is not provided."""
    file_path = os.path.join(os.path.dirname(__file__), "data", "sample_fec_standard.txt")
    
    with open(file_path, "rb") as f:
        files = {"file": ("sample_fec_standard.txt", f, "text/plain")}
        # No mapping provided
        response = test_client.post("/api/upload", files=files)
    
    assert response.status_code == 201
    assert response.json()["status"] == "success"


def test_upload_duplicate_file_warning(test_client):
    """Verify duplicate file detection logs a warning (but allows import in MVP)."""
    file_path = os.path.join(os.path.dirname(__file__), "data", "sample_fec_standard.txt")
    
    # First upload
    with open(file_path, "rb") as f:
        files = {"file": ("sample_fec_standard.txt", f, "text/plain")}
        test_client.post("/api/upload", files=files)
    
    # Second upload with same name/period
    with open(file_path, "rb") as f:
        files = {"file": ("sample_fec_standard.txt", f, "text/plain")}
        response = test_client.post("/api/upload", files=files)
    
    assert response.status_code == 201
    # For now we allow it, but we could check for versioning if implemented.
    # In this MVP, we just check that the second upload also succeeded.
    assert response.json()["status"] == "success"


def test_upload_invalid_mapping_name(test_client):
    """Verify 400 error for non-existent mapping."""
    file_path = os.path.join(os.path.dirname(__file__), "data", "sample_fec_standard.txt")
    
    with open(file_path, "rb") as f:
        files = {"file": ("sample_fec_standard.txt", f, "text/plain")}
        data = {"mapping": "non_existent"}
        response = test_client.post("/api/upload", files=files, data=data)
    
    assert response.status_code == 400
    assert "not found" in response.json()["detail"]

