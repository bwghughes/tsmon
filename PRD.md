# TSMOM Portfolio Monitor - Product Requirements Document

## Product Overview

**Name**: TSMOM Portfolio Monitor
**Version**: 1.0
**Platform**: Terminal UI (TUI) Application
**Technology**: Python, Textual, SQLite, yfinance

A comprehensive portfolio monitoring and rebalancing tool implementing Time Series Momentum (TSMOM) strategy for UK-based investors tracking funds, stocks, and property investments.

---

## Core Features

### 1. Portfolio Tracking

#### 1.1 Multi-Asset Support
- **Funds**: Track ETFs and mutual funds (UK-listed with `.L` suffix)
- **Stocks**: Track individual stocks (US and international)
- **Property**: Track real estate holdings with manual valuation

#### 1.2 Grouped Display
- Assets organized by type in table view:
  - **═══ FUNDS ═══** section (cyan header)
  - **═══ STOCKS ═══** section (yellow header)
  - **═══ PROPERTY ═══** section (green header)

#### 1.3 Supported Assets (Default Portfolio)
| Ticker | Name | Type |
|--------|------|------|
| VUSA.L | US Stocks (S&P 500) | Fund |
| SGLN.L | Gold | Fund |
| VEVE.L | Global Stocks | Fund |
| IUKP.L | UK Property | Fund |
| VGOV.L | UK Gilts | Fund |
| CSH2.L | Cash (Overnight) | Fund |
| AAPL | Apple Inc. | Stock |

---

### 2. TSMOM Strategy Implementation

#### 2.1 Trend Detection
- **200-Day Moving Average**: Primary trend indicator
- **Price vs MA Comparison**: Determines trend direction
- **Trending Up**: Price > 200-day MA → BUY/HOLD signal (📈 🟢)
- **Trending Down**: Price < 200-day MA → SELL/CASH signal (📉 🔴)

#### 2.2 Metrics Display
For each asset:
- Current price (£)
- 200-day moving average (£)
- Percentage difference from MA
- Invested amount
- Current value
- Growth (£ and %)
- TSMOM signal

#### 2.3 Visual Indicators
- **📈 🟢**: Uptrend, BUY/HOLD recommendation
- **📉 🔴**: Downtrend, SELL/CASH recommendation
- **🟢**: Positive growth
- **🔴**: Negative growth
- **🏠**: Property holding

---

### 3. Investment Transaction Management

#### 3.1 Transaction Modal
- **Keybinding**: Press `t` on selected asset
- **Features**:
  - Buy transactions (🟢 BUY button)
  - Sell transactions (🔴 SELL button)
  - Date entry (defaults to today)
  - Amount entry in £
  - Transaction history display

#### 3.2 Share-Based Calculations
- Fetches historical price for transaction date
- Calculates shares bought/sold at actual price
- Tracks cumulative shares owned
- Computes current value: shares × current price

#### 3.3 Growth Tracking
- **Net Invested**: Total buys - Total sells
- **Current Value**: Shares owned × current price
- **Growth Amount**: Current value - Net invested
- **Growth Percentage**: (Growth / Net invested) × 100

---

### 4. Property Management

#### 4.1 Property Modal
- **Keybinding**: Press `p`
- **Fields**:
  - Property name (e.g., "Main Residence")
  - Purchase price (£)
  - Current value (£)
  - Purchase date (YYYY-MM-DD)

#### 4.2 Property Display
- Shows in PROPERTY section
- Purchase date in parentheses
- Growth calculation: Current value - Purchase price
- 🏠 HOLD indicator (properties always held)

#### 4.3 Database Storage
- Persistent storage in SQLite
- Update capability (same name overwrites)
- Last updated timestamp tracking

---

### 5. Portfolio Rebalancing

#### 5.1 Rebalancing View
- **Keybinding**: Press `b` to toggle
- **Strategy**: Equal weight among trending-up assets
- **Recommendation Types**:
  - 🟢 BUY: Add to underweight trending assets
  - 🔴 SELL: Reduce overweight or exit downtrending assets
  - ⚪ HOLD: Within tolerance

#### 5.2 Displayed Information
- Total portfolio value
- Number of assets trending up
- Target value per trending asset
- Current vs target allocation (%)
- Exact £ amounts to buy/sell
- Priority ordering (sells first, then buys)

#### 5.3 Rebalancing Warnings
- ⚡ "Rebalancing recommended" when actions needed
- ⚠️ "No assets trending up" when all downtrending
- ✓ "Portfolio balanced" when within tolerance

---

### 6. Price Charts

#### 6.1 Chart Display
- **Location**: Right panel (34% of screen width)
- **Toggle**: Automatically shows when row selected
- **Library**: textual-plotext integration

#### 6.2 Chart Contents
- Price line (last year of data)
- 200-day moving average line
- Asset name and ticker as title
- Date axis, Price (£) axis
- Legend showing both lines

#### 6.3 Chart Features
- Filters NaN values for clean rendering
- Custom tick marks for date display
- Automatic scaling to data range
- Theme matching (dark mode)

---

### 7. Currency Conversion

#### 7.1 USD to GBP
- **Detection**: Assets without `.L` suffix assumed USD
- **Source**: Live forex rates from Yahoo Finance (GBPUSD=X)
- **Fallback**: 0.79 if fetch fails
- **Conversion Applied To**:
  - Current price
  - 200-day MA
  - Historical prices (for charts)
  - Investment calculations

#### 7.2 Display
- All prices shown in £ regardless of original currency
- Consistent portfolio value calculations
- Unified growth tracking across currencies

---

### 8. Database & Persistence

#### 8.1 Database Location
- **Path**: `~/.tsmom_investments.db`
- **Type**: SQLite3
- **Auto-creation**: Creates on first run

#### 8.2 Schema

**investments table**:
```sql
CREATE TABLE investments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    amount REAL NOT NULL,
    transaction_type TEXT NOT NULL DEFAULT 'BUY',
    date_invested TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

**properties table**:
```sql
CREATE TABLE properties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    purchase_price REAL NOT NULL,
    current_value REAL NOT NULL,
    purchase_date TEXT NOT NULL,
    last_updated TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

**schema_migrations table**:
```sql
CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

#### 8.3 Migration System
- **Version tracking**: schema_migrations table
- **Sequential migrations**: v1 → v2 → v3
- **Auto-execution**: Runs pending migrations on startup
- **Error handling**: Detects duplicate columns, rolls back on failure
- **Status display**: ✓, ⚠, ✗ symbols for migration status

**Migration History**:
| Version | Name | Description |
|---------|------|-------------|
| 1 | initial_schema | Creates investments table |
| 2 | add_transaction_type | Adds BUY/SELL tracking |
| 3 | create_properties_table | Adds property tracking |

#### 8.4 Adding Migrations
```python
{
    "version": 4,
    "name": "migration_name",
    "sql": "SQL STATEMENT HERE"
}
```

---

### 9. User Interface

#### 9.1 Layout
- **Header**: App title bar
- **Title**: "TSMOM Portfolio Monitor"
- **Info**: "UK Ivy Portfolio - 200-Day Moving Average Trend Analysis"
- **Main Container** (Horizontal split):
  - Left (66%): Portfolio table
  - Right (34%): Chart/Rebalancing panel (toggleable)
- **Footer**: Keybinding hints

#### 9.2 Table Columns
1. Asset (name)
2. Ticker (or purchase date for property)
3. Price (£)
4. 200-Day MA (£)
5. % Diff
6. Invested (£)
7. Current Value (£)
8. Growth (£ and %)
9. Signal (TSMOM recommendation)

#### 9.3 Keybindings
| Key | Action | Description |
|-----|--------|-------------|
| `r` | Refresh | Fetch latest prices and update table |
| `t` | Transactions | Open buy/sell modal for selected asset |
| `p` | Property | Open property management modal |
| `b` | Rebalancing | Toggle between chart and rebalancing view |
| `q` | Quit | Exit application |
| `↑`/`↓` | Navigate | Move between table rows |
| `Enter` | Select | Select row (shows chart) |

#### 9.4 Visual Design
- **Theme**: Dark mode
- **Colors**:
  - Primary (borders): Blue
  - Accent (chart): Accent color
  - Success (growth/buy): Green
  - Error (loss/sell): Red
  - Muted text: Gray
- **Fonts**: Monospace for consistency
- **Borders**: Solid lines with themed colors

---

### 10. Data Sources

#### 10.1 Market Data Provider
- **Source**: Yahoo Finance (yfinance library)
- **Update Frequency**: On-demand (press `r`)
- **Historical Range**: 2 years for MA calculation
- **Fetched Data**:
  - Adjusted close prices
  - Historical price series
  - Forex rates (GBPUSD=X)

#### 10.2 Data Validation
- Empty data check before processing
- NaN filtering for calculations
- Date format validation (YYYY-MM-DD)
- Numeric input validation for amounts

---

## Technical Architecture

### Technology Stack
- **Language**: Python 3.13
- **UI Framework**: Textual 0.48.0+
- **Charts**: textual-plotext 1.0.0+
- **Data**: yfinance 1.0+, pandas 2.3.3+
- **Database**: SQLite3 (stdlib)
- **Deployment**: Local CLI application

### Dependencies
```toml
dependencies = [
    "pandas>=2.3.3",
    "yfinance>=1.0",
    "textual>=0.48.0",
    "plotext>=5.3.0",
    "textual-plotext>=1.0.0",
]
```

### File Structure
```
tsmom/
├── main.py              # Application code
├── pyproject.toml       # Project dependencies
├── PRD.md              # This document
├── MIGRATIONS.md       # Database migration guide
├── README.md           # User documentation
├── uv.lock            # Dependency lock file
└── ~/.tsmom_investments.db  # User data (home directory)
```

---

## User Workflows

### Workflow 1: Initial Setup
1. Install dependencies: `uv pip install`
2. Run app: `python main.py`
3. Database auto-created at `~/.tsmom_investments.db`
4. Migrations auto-applied (v1, v2, v3)
5. Table displays with default portfolio (no investments yet)

### Workflow 2: Adding First Investment
1. Press `↓` to select asset (e.g., VUSA.L)
2. Press `t` to open transaction modal
3. Click "🟢 BUY"
4. Enter amount: `1000`
5. Enter date: `2024-01-01` (or accept default)
6. Click "Save"
7. Table updates showing invested amount, current value, growth
8. Transaction appears in history

### Workflow 3: Recording Property
1. Press `p` to open property modal
2. Enter name: `Main Residence`
3. Enter purchase price: `250000`
4. Enter current value: `300000`
5. Enter purchase date: `2020-06-15`
6. Click "Save"
7. Property appears in PROPERTY section
8. Shows £50,000 growth (+20%)

### Workflow 4: Rebalancing Portfolio
1. Press `b` to view rebalancing recommendations
2. Review trending assets count
3. See target allocation percentages
4. Note SELL recommendations (🔴) for downtrending assets
5. Note BUY recommendations (🟢) for uptrending assets
6. For each action:
   - Navigate to asset
   - Press `t`
   - Execute BUY or SELL
   - Enter recommended amount
7. Press `r` to refresh
8. Press `b` to verify ✓ "Portfolio balanced"

### Workflow 5: Monitoring Trends
1. Press `r` to refresh latest prices
2. Review TSMOM signals (📈 🟢 or 📉 🔴)
3. Select asset to view chart
4. Observe price relative to 200-day MA
5. Check % Diff column for trend strength
6. Use chart to visualize trend over time

---

## Success Metrics

### Key Performance Indicators
1. **Data Accuracy**: 100% price fetches successful (or graceful degradation)
2. **Response Time**: < 5s for full portfolio refresh
3. **Database Integrity**: Zero data loss, all migrations successful
4. **User Actions**: All keybindings responsive < 100ms
5. **Chart Rendering**: Clean charts without NaN artifacts

### User Experience Goals
- Zero-config startup (auto-creates database)
- Intuitive keybindings (single key press for all actions)
- Clear visual hierarchy (emoji, colors, sections)
- Persistent data (survives app restarts)
- Accurate calculations (share-based accounting)

---

## Future Enhancements (Out of Scope for v1.0)

### Potential Features
1. **Multiple Portfolios**: Support for separate portfolio tracking
2. **Alerts**: Price/MA crossover notifications
3. **Performance Analytics**: Sharpe ratio, max drawdown, etc.
4. **Export**: CSV/JSON export of transactions and holdings
5. **Backtesting**: Historical TSMOM performance simulation
6. **Custom Assets**: User-defined ticker additions
7. **Goal Tracking**: Target amounts and timelines
8. **Tax Reports**: Capital gains calculations
9. **API Integration**: Direct broker connections
10. **Mobile Companion**: Web/mobile view of portfolio

---

## Risks & Mitigations

### Technical Risks
| Risk | Impact | Mitigation |
|------|--------|------------|
| Yahoo Finance API changes | HIGH | Fallback data sources, graceful degradation |
| Database corruption | HIGH | Regular backups reminder, migration rollback |
| Currency API failure | MEDIUM | Hardcoded fallback rate (0.79) |
| Chart rendering issues | LOW | Extensive NaN filtering, error handling |

### User Risks
| Risk | Impact | Mitigation |
|------|--------|------------|
| Data loss | HIGH | Clear backup instructions in docs |
| Migration failure | MEDIUM | Error messages, manual recovery steps |
| Incorrect calculations | HIGH | Extensive validation, historical price fetching |
| Unclear rebalancing | MEDIUM | Clear visual indicators, amount precision |

---

## Testing Strategy

### Unit Tests (Planned)
- Database operations (CRUD)
- Investment calculations (shares, growth)
- Currency conversion (USD→GBP)
- Migration system (version tracking)
- TSMOM signal generation (trending up/down)

### Integration Tests (Planned)
- Yahoo Finance data fetching
- Database initialization and migrations
- Transaction recording and retrieval
- Portfolio rebalancing calculations

### Manual Testing Checklist
- [ ] All keybindings work
- [ ] Transactions persist across restarts
- [ ] Charts render without errors
- [ ] Currency conversion accurate
- [ ] Rebalancing calculations correct
- [ ] Property tracking updates properly
- [ ] Migration system handles existing DB
- [ ] Error messages clear and actionable

---

## Documentation

### User Documentation
- `README.md`: Installation, usage, features
- `MIGRATIONS.md`: Database schema and migration guide
- Inline help: Footer keybinding hints
- Error messages: Context-specific guidance

### Developer Documentation
- Code comments: Function docstrings
- Type hints: All functions typed
- This PRD: Complete feature specification
- Migration examples: In MIGRATIONS.md

---

## Version History

### v1.0 (Current)
- ✅ Multi-asset tracking (funds, stocks, property)
- ✅ TSMOM strategy implementation
- ✅ Transaction management (buy/sell)
- ✅ Property tracking
- ✅ Portfolio rebalancing recommendations
- ✅ Interactive charts (textual-plotext)
- ✅ Currency conversion (USD→GBP)
- ✅ Database with migrations
- ✅ Grouped table display
- ✅ Transaction history

---

## Appendix

### A. Calculation Formulas

**200-Day Moving Average**:
```
MA_200 = mean(prices[-200:])
```

**Percentage Difference**:
```
pct_diff = ((current_price - MA_200) / MA_200) × 100
```

**TSMOM Signal**:
```
trending_up = current_price > MA_200
signal = "BUY/HOLD" if trending_up else "SELL/CASH"
```

**Investment Growth**:
```
shares_owned = Σ(buy_shares) - Σ(sell_shares)
current_value = shares_owned × current_price
net_invested = Σ(buys) - Σ(sells)
growth = current_value - net_invested
growth_pct = (growth / net_invested) × 100
```

**Rebalancing Target**:
```
trending_count = count(assets where trending_up)
target_per_asset = total_value / trending_count
allocation_pct = 100 / trending_count
action_amount = target_value - current_value
```

### B. Data Models

**Asset**:
```python
{
    "ticker": str,
    "name": str,
    "type": "Fund" | "Stock",
    "price": float,
    "ma_200": float,
    "pct_diff": float,
    "trending_up": bool
}
```

**Investment**:
```python
{
    "ticker": str,
    "amount": float,
    "transaction_type": "BUY" | "SELL",
    "date_invested": str,  # YYYY-MM-DD
}
```

**Property**:
```python
{
    "name": str,
    "purchase_price": float,
    "current_value": float,
    "purchase_date": str,  # YYYY-MM-DD
}
```

---

**Document Version**: 1.0
**Last Updated**: 2025-12-31
**Author**: TSMOM Development Team
