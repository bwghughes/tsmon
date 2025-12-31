"""Tests for database operations."""
import pytest
import sqlite3
from pathlib import Path
import tempfile
import sys
from datetime import datetime

# Add parent directory to path to import main
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import (
    init_database,
    add_investment,
    get_investments,
    get_total_invested,
    add_property,
    get_properties,
    get_database_version,
    DB_PATH,
    MIGRATIONS
)


@pytest.fixture
def temp_db(monkeypatch):
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        temp_path = Path(f.name)

    # Monkey patch the DB_PATH
    monkeypatch.setattr('main.DB_PATH', temp_path)

    yield temp_path

    # Cleanup
    if temp_path.exists():
        temp_path.unlink()


class TestDatabaseInitialization:
    """Tests for database initialization and migrations."""

    def test_init_database_creates_file(self, temp_db, monkeypatch):
        """Test that init_database creates the database file."""
        monkeypatch.setattr('main.DB_PATH', temp_db)
        init_database()
        assert temp_db.exists()

    def test_init_database_creates_migrations_table(self, temp_db, monkeypatch):
        """Test that schema_migrations table is created."""
        monkeypatch.setattr('main.DB_PATH', temp_db)
        init_database()

        conn = sqlite3.connect(temp_db)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='schema_migrations'")
        result = cursor.fetchone()
        conn.close()

        assert result is not None

    def test_migrations_are_applied(self, temp_db, monkeypatch):
        """Test that all migrations are applied."""
        monkeypatch.setattr('main.DB_PATH', temp_db)
        init_database()

        conn = sqlite3.connect(temp_db)
        cursor = conn.cursor()
        cursor.execute("SELECT version FROM schema_migrations ORDER BY version")
        versions = [row[0] for row in cursor.fetchall()]
        conn.close()

        expected_versions = [m["version"] for m in MIGRATIONS]
        assert versions == expected_versions

    def test_get_database_version_new_db(self, temp_db, monkeypatch):
        """Test getting version from non-existent database."""
        nonexistent = temp_db.parent / "nonexistent.db"
        monkeypatch.setattr('main.DB_PATH', nonexistent)

        version = get_database_version()
        assert version == 0

    def test_get_database_version_after_init(self, temp_db, monkeypatch):
        """Test getting version after initialization."""
        monkeypatch.setattr('main.DB_PATH', temp_db)
        init_database()

        version = get_database_version()
        assert version == max(m["version"] for m in MIGRATIONS)


class TestInvestmentOperations:
    """Tests for investment CRUD operations."""

    @pytest.fixture(autouse=True)
    def setup_db(self, temp_db, monkeypatch):
        """Initialize database before each test."""
        monkeypatch.setattr('main.DB_PATH', temp_db)
        init_database()

    def test_add_buy_investment(self, monkeypatch):
        """Test adding a BUY investment."""
        add_investment("VUSA.L", 1000.0, "2024-01-01", "BUY")

        investments = get_investments("VUSA.L")
        assert len(investments) == 1
        assert investments[0][0] == 1000.0  # amount
        assert investments[0][1] == "2024-01-01"  # date
        assert investments[0][2] == "BUY"  # type

    def test_add_sell_investment(self, monkeypatch):
        """Test adding a SELL investment."""
        add_investment("AAPL", 500.0, "2024-06-01", "SELL")

        investments = get_investments("AAPL")
        assert len(investments) == 1
        assert investments[0][2] == "SELL"

    def test_get_investments_multiple(self, monkeypatch):
        """Test retrieving multiple investments."""
        add_investment("VUSA.L", 1000.0, "2024-01-01", "BUY")
        add_investment("VUSA.L", 500.0, "2024-03-01", "BUY")
        add_investment("VUSA.L", 200.0, "2024-06-01", "SELL")

        investments = get_investments("VUSA.L")
        assert len(investments) == 3

    def test_get_investments_empty(self, monkeypatch):
        """Test retrieving investments for ticker with none."""
        investments = get_investments("NONEXISTENT")
        assert investments == []

    def test_get_total_invested(self, monkeypatch):
        """Test calculating total invested."""
        add_investment("VUSA.L", 1000.0, "2024-01-01", "BUY")
        add_investment("VUSA.L", 500.0, "2024-03-01", "BUY")

        total = get_total_invested("VUSA.L")
        assert total == 1500.0

    def test_get_total_invested_empty(self, monkeypatch):
        """Test total invested for ticker with no investments."""
        total = get_total_invested("NONEXISTENT")
        assert total == 0.0


class TestPropertyOperations:
    """Tests for property CRUD operations."""

    @pytest.fixture(autouse=True)
    def setup_db(self, temp_db, monkeypatch):
        """Initialize database before each test."""
        monkeypatch.setattr('main.DB_PATH', temp_db)
        init_database()

    def test_add_property(self, monkeypatch):
        """Test adding a property."""
        add_property("Main Residence", 250000.0, 300000.0, "2020-01-15")

        properties = get_properties()
        assert len(properties) == 1
        assert properties[0][0] == "Main Residence"
        assert properties[0][1] == 250000.0  # purchase_price
        assert properties[0][2] == 300000.0  # current_value
        assert properties[0][3] == "2020-01-15"  # purchase_date

    def test_update_property(self, monkeypatch):
        """Test updating an existing property."""
        add_property("Main Residence", 250000.0, 300000.0, "2020-01-15")
        add_property("Main Residence", 250000.0, 350000.0, "2020-01-15")

        properties = get_properties()
        assert len(properties) == 1
        assert properties[0][2] == 350000.0  # Updated value

    def test_add_multiple_properties(self, monkeypatch):
        """Test adding multiple properties."""
        add_property("Main Residence", 250000.0, 300000.0, "2020-01-15")
        add_property("Buy-to-Let", 180000.0, 200000.0, "2019-06-01")

        properties = get_properties()
        assert len(properties) == 2

    def test_get_properties_empty(self, monkeypatch):
        """Test retrieving properties when none exist."""
        properties = get_properties()
        assert properties == []


class TestDatabaseIntegrity:
    """Tests for database integrity and constraints."""

    @pytest.fixture(autouse=True)
    def setup_db(self, temp_db, monkeypatch):
        """Initialize database before each test."""
        monkeypatch.setattr('main.DB_PATH', temp_db)
        init_database()

    def test_transaction_ordering(self, temp_db, monkeypatch):
        """Test that transactions are returned in date order."""
        monkeypatch.setattr('main.DB_PATH', temp_db)

        add_investment("VUSA.L", 1000.0, "2024-03-01", "BUY")
        add_investment("VUSA.L", 500.0, "2024-01-01", "BUY")
        add_investment("VUSA.L", 200.0, "2024-06-01", "SELL")

        investments = get_investments("VUSA.L")

        # Should be ordered by date_invested
        assert investments[0][1] == "2024-01-01"
        assert investments[1][1] == "2024-03-01"
        assert investments[2][1] == "2024-06-01"

    def test_property_ordering(self, temp_db, monkeypatch):
        """Test that properties are returned in name order."""
        monkeypatch.setattr('main.DB_PATH', temp_db)

        add_property("Zebra House", 100000.0, 120000.0, "2020-01-01")
        add_property("Alpha Property", 200000.0, 250000.0, "2021-01-01")

        properties = get_properties()

        # Should be ordered by name
        assert properties[0][0] == "Alpha Property"
        assert properties[1][0] == "Zebra House"

    def test_concurrent_access(self, temp_db, monkeypatch):
        """Test that database handles multiple operations."""
        monkeypatch.setattr('main.DB_PATH', temp_db)

        # Simulate concurrent operations
        for i in range(10):
            add_investment("VUSA.L", 100.0 * i, f"2024-01-{i+1:02d}", "BUY")

        investments = get_investments("VUSA.L")
        assert len(investments) == 10
