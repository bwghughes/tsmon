# Database Migrations Guide

## Overview

The TSMOM Portfolio Monitor uses a simple migration system to manage database schema changes. The database is automatically created and migrations are applied on application startup.

## Database Location

- **Path**: `~/.tsmom_investments.db`
- **Type**: SQLite3

## How Migrations Work

1. Migrations are defined in the `MIGRATIONS` list in `main.py`
2. Each migration has a version number, name, and SQL statement
3. A `schema_migrations` table tracks which migrations have been applied
4. On startup, the app automatically runs any pending migrations

## Current Schema

### `investments` Table
```sql
CREATE TABLE investments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    amount REAL NOT NULL,
    transaction_type TEXT NOT NULL DEFAULT 'BUY',  -- 'BUY' or 'SELL'
    date_invested TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

### `schema_migrations` Table
```sql
CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

## Migration History

| Version | Name | Description |
|---------|------|-------------|
| 1 | initial_schema | Creates the investments table |
| 2 | add_transaction_type | Adds transaction_type column for BUY/SELL tracking |

## Adding a New Migration

To add a new migration, follow these steps:

### 1. Add Migration to MIGRATIONS List

In `main.py`, add a new entry to the `MIGRATIONS` list:

```python
MIGRATIONS = [
    # ... existing migrations ...
    {
        "version": 3,  # Increment version number
        "name": "add_shares_column",
        "sql": """
            ALTER TABLE investments ADD COLUMN shares REAL
        """
    }
]
```

### 2. Migration Guidelines

- **Version numbers must be sequential** (1, 2, 3, ...)
- **Never modify existing migrations** - always add new ones
- **Use descriptive names** (snake_case)
- **Test SQL carefully** - errors will prevent app startup
- **Use idempotent operations when possible** (`IF NOT EXISTS`, `IF EXISTS`, etc.)

### 3. Example Migrations

#### Adding a Column
```python
{
    "version": 3,
    "name": "add_notes_column",
    "sql": """
        ALTER TABLE investments ADD COLUMN notes TEXT
    """
}
```

#### Creating a New Table
```python
{
    "version": 4,
    "name": "create_alerts_table",
    "sql": """
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            threshold REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """
}
```

#### Creating an Index
```python
{
    "version": 5,
    "name": "add_ticker_index",
    "sql": """
        CREATE INDEX IF NOT EXISTS idx_investments_ticker
        ON investments(ticker)
    """
}
```

## Migration Recovery

If a migration fails:

1. **Check the error message** - displayed on app startup
2. **Fix the SQL** in the migration
3. **Manual recovery** (if needed):
   ```sql
   -- Connect to database
   sqlite3 ~/.tsmom_investments.db

   -- Check current version
   SELECT * FROM schema_migrations;

   -- If migration partially applied, you may need to:
   -- 1. Manually fix the schema
   -- 2. Update schema_migrations to mark it complete
   INSERT INTO schema_migrations (version, name) VALUES (X, 'migration_name');
   ```

## Best Practices

1. **Backup before testing migrations**:
   ```bash
   cp ~/.tsmom_investments.db ~/.tsmom_investments.db.backup
   ```

2. **Test migrations on a copy first**:
   ```bash
   # Copy prod database
   cp ~/.tsmom_investments.db test.db

   # Update DB_PATH in main.py temporarily
   DB_PATH = Path("test.db")

   # Run app to test migration
   python main.py
   ```

3. **Keep migrations small and focused** - one logical change per migration

4. **Document breaking changes** - update this file with any important notes

## Checking Database Status

To check the current database version:

```python
from main import get_database_version
print(f"Current schema version: {get_database_version()}")
```

Or via command line:
```bash
sqlite3 ~/.tsmom_investments.db "SELECT * FROM schema_migrations ORDER BY version"
```

## Resetting the Database

If you need to start fresh:

```bash
# Backup existing data
cp ~/.tsmom_investments.db ~/.tsmom_investments.db.old

# Delete database
rm ~/.tsmom_investments.db

# Next app startup will create fresh database with all migrations applied
```
