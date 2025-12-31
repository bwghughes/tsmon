# TSMOM Portfolio Monitor - Test Suite

## Overview

Comprehensive test suite for the TSMOM Portfolio Monitor application using pytest.

## Installation

Install test dependencies:

```bash
# Using uv
uv pip install -e ".[dev]"

# Or using pip
pip install -e ".[dev]"
```

This installs:
- `pytest` - Testing framework
- `pytest-cov` - Code coverage reporting
- `pytest-mock` - Enhanced mocking support

## Running Tests

### Run All Tests
```bash
pytest
```

### Run Specific Test File
```bash
pytest tests/test_database.py
pytest tests/test_calculations.py
```

### Run Specific Test Class
```bash
pytest tests/test_database.py::TestDatabaseInitialization
```

### Run Specific Test
```bash
pytest tests/test_database.py::TestDatabaseInitialization::test_init_database_creates_file
```

### Run with Verbose Output
```bash
pytest -v
```

### Run with Coverage Report
```bash
pytest --cov=main --cov-report=term-missing
```

### Generate HTML Coverage Report
```bash
pytest --cov=main --cov-report=html
# Open htmlcov/index.html in browser
```

### Run Tests in Parallel (with pytest-xdist)
```bash
pip install pytest-xdist
pytest -n auto
```

## Test Structure

```
tests/
├── __init__.py          # Test package marker
├── conftest.py          # Shared fixtures
├── test_database.py     # Database operations tests
├── test_calculations.py # Calculation logic tests
└── README.md           # This file
```

## Test Coverage

### test_database.py
Tests for database operations and persistence:

**TestDatabaseInitialization**
- ✓ Database file creation
- ✓ Migration table creation
- ✓ Migration application
- ✓ Version tracking

**TestInvestmentOperations**
- ✓ Adding BUY transactions
- ✓ Adding SELL transactions
- ✓ Retrieving multiple transactions
- ✓ Calculating total invested
- ✓ Handling empty data

**TestPropertyOperations**
- ✓ Adding properties
- ✓ Updating properties
- ✓ Multiple properties
- ✓ Empty property list

**TestDatabaseIntegrity**
- ✓ Transaction ordering by date
- ✓ Property ordering by name
- ✓ Concurrent access handling

### test_calculations.py
Tests for financial calculations and TSMOM logic:

**TestCurrencyConversion**
- ✓ USD to GBP conversion
- ✓ Fallback on error
- ✓ Empty data handling

**TestInvestmentCalculations**
- ✓ Single BUY calculation
- ✓ BUY and SELL combination
- ✓ Share-based accounting
- ✓ No investments edge case

**TestTSMOMCalculations**
- ✓ Trending up signal (price > MA)
- ✓ Trending down signal (price < MA)
- ✓ Percentage difference calculation
- ✓ Negative percentage handling

**TestRebalancingCalculations**
- ✓ Equal weight allocation
- ✓ BUY recommendations
- ✓ SELL recommendations
- ✓ No trending assets scenario

**TestGrowthCalculations**
- ✓ Positive growth
- ✓ Negative growth
- ✓ Zero growth
- ✓ Zero invested edge case

## Fixtures

### temp_db (in conftest.py)
Provides a temporary database for isolated testing:
```python
def test_something(temp_db_path, monkeypatch):
    monkeypatch.setattr('main.DB_PATH', temp_db_path)
    # Test code here
```

## Mocking

Tests use `unittest.mock` and `pytest-mock` for:
- Yahoo Finance API calls (`yf.download`)
- Database operations (for unit tests)
- Portfolio configuration
- Asset data fetching

Example:
```python
@patch('main.yf.download')
def test_with_mock(self, mock_download):
    mock_download.return_value = mock_data
    # Test code
```

## Test Data

### Sample Transactions
```python
# BUY transaction
add_investment("VUSA.L", 1000.0, "2024-01-01", "BUY")

# SELL transaction
add_investment("VUSA.L", 500.0, "2024-06-01", "SELL")
```

### Sample Properties
```python
add_property("Main Residence", 250000.0, 300000.0, "2020-01-15")
```

## Best Practices

### Isolation
- Each test uses a temporary database
- No shared state between tests
- `autouse=True` fixtures for setup

### Mocking External Services
- Mock all Yahoo Finance calls
- Don't hit real APIs in tests
- Use deterministic test data

### Assertions
- Use `pytest.approx()` for float comparisons
- Clear assertion messages
- Test both success and error paths

### Test Naming
- Descriptive names: `test_calculate_buy_and_sell`
- Group related tests in classes
- Use `Test*` prefix for classes

## Continuous Integration

### GitHub Actions (Example)
```yaml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.13'
      - run: pip install -e ".[dev]"
      - run: pytest --cov=main --cov-report=xml
      - uses: codecov/codecov-action@v2
```

## Adding New Tests

### 1. Create Test File
```python
# tests/test_myfeature.py
import pytest

class TestMyFeature:
    def test_something(self):
        assert True
```

### 2. Use Fixtures
```python
def test_with_db(self, temp_db_path, monkeypatch):
    monkeypatch.setattr('main.DB_PATH', temp_db_path)
    # Test code
```

### 3. Mock External Calls
```python
@patch('main.external_api_call')
def test_api(self, mock_api):
    mock_api.return_value = expected_data
    # Test code
```

### 4. Run and Verify
```bash
pytest tests/test_myfeature.py -v
```

## Troubleshooting

### Import Errors
Ensure the parent directory is in the path:
```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
```

### Database Locked
Tests create temporary databases - ensure cleanup:
```python
yield temp_path
if temp_path.exists():
    temp_path.unlink()
```

### Mock Not Working
Check the correct import path:
```python
# Patch where it's used, not where it's defined
@patch('main.yf.download')  # ✓ Correct
@patch('yfinance.download')  # ✗ Wrong
```

## Code Coverage Goals

Target coverage: **>80%**

Current coverage areas:
- ✓ Database operations: ~95%
- ✓ Calculations: ~90%
- ⚠ UI components: Not covered (Textual apps)
- ⚠ Integration tests: Limited

## Future Test Additions

Potential areas for expansion:
- Integration tests with real (mocked) data flow
- Property calculations
- Rebalancing edge cases
- Currency conversion with various rates
- Migration rollback scenarios
- Concurrent transaction handling
- Error recovery tests

## Running Tests Before Commit

Recommended pre-commit checks:
```bash
# Run all tests
pytest

# Check coverage
pytest --cov=main --cov-report=term-missing

# Ensure >80% coverage
pytest --cov=main --cov-fail-under=80
```

## Resources

- [pytest documentation](https://docs.pytest.org/)
- [pytest-cov documentation](https://pytest-cov.readthedocs.io/)
- [pytest-mock documentation](https://pytest-mock.readthedocs.io/)
