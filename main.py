import yfinance as yf
import pandas as pd
import sqlite3
from pathlib import Path
from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, Horizontal, Grid
from textual.widgets import Header, Footer, DataTable, Static, Button, Input, Label
from textual.screen import ModalScreen
from textual.reactive import reactive
from datetime import datetime
from textual_plotext import PlotextPlot

# Portfolio with asset types
portfolio = {
    "VUSA.L": {"name": "US Stocks (S&P 500)", "type": "Fund"},
    "SGLN.L": {"name": "Gold", "type": "Fund"},
    "VEVE.L": {"name": "Global Stocks", "type": "Fund"},
    "IUKP.L": {"name": "UK Property", "type": "Fund"},
    "VGOV.L": {"name": "UK Gilts", "type": "Fund"},
    "CSH2.L": {"name": "Cash (Overnight)", "type": "Fund"},
    "AAPL": {"name": "Apple Inc.", "type": "Stock"}
}

# Database setup
DB_PATH = Path.home() / ".tsmom_investments.db"

# Database migrations
MIGRATIONS = [
    {
        "version": 1,
        "name": "initial_schema",
        "sql": """
            CREATE TABLE IF NOT EXISTS investments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                amount REAL NOT NULL,
                date_invested TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """
    },
    {
        "version": 2,
        "name": "add_transaction_type",
        "sql": """
            ALTER TABLE investments ADD COLUMN transaction_type TEXT NOT NULL DEFAULT 'BUY'
        """
    },
    {
        "version": 3,
        "name": "create_properties_table",
        "sql": """
            CREATE TABLE IF NOT EXISTS properties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                purchase_price REAL NOT NULL,
                current_value REAL NOT NULL,
                purchase_date TEXT NOT NULL,
                last_updated TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """
    }
]

def init_database():
    """Initialize the SQLite database and run migrations."""
    # Create database file if it doesn't exist
    if not DB_PATH.exists():
        DB_PATH.touch()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create migrations table if it doesn't exist
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()

    # Get current schema version
    cursor.execute("SELECT MAX(version) FROM schema_migrations")
    result = cursor.fetchone()
    current_version = result[0] if result[0] is not None else 0

    # Run pending migrations
    for migration in MIGRATIONS:
        if migration["version"] > current_version:
            try:
                print(f"Running migration {migration['version']}: {migration['name']}")
                cursor.execute(migration["sql"])
                cursor.execute(
                    "INSERT INTO schema_migrations (version, name) VALUES (?, ?)",
                    (migration["version"], migration["name"])
                )
                conn.commit()
                print(f"✓ Migration {migration['version']} applied successfully")
            except sqlite3.OperationalError as e:
                # Handle case where column already exists
                if "duplicate column name" in str(e).lower():
                    print(f"⚠ Migration {migration['version']} already applied (column exists)")
                    cursor.execute(
                        "INSERT OR IGNORE INTO schema_migrations (version, name) VALUES (?, ?)",
                        (migration["version"], migration["name"])
                    )
                    conn.commit()
                else:
                    print(f"✗ Migration {migration['version']} failed: {e}")
                    conn.rollback()
                    raise

    conn.close()
    print(f"Database initialized at {DB_PATH}")

def add_property(name: str, purchase_price: float, current_value: float, purchase_date: str):
    """Add or update a property."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Check if property exists
    cursor.execute("SELECT id FROM properties WHERE name = ?", (name,))
    existing = cursor.fetchone()

    if existing:
        # Update existing property
        cursor.execute(
            "UPDATE properties SET purchase_price = ?, current_value = ?, purchase_date = ?, last_updated = ? WHERE name = ?",
            (purchase_price, current_value, purchase_date, datetime.now().strftime("%Y-%m-%d"), name)
        )
    else:
        # Insert new property
        cursor.execute(
            "INSERT INTO properties (name, purchase_price, current_value, purchase_date, last_updated) VALUES (?, ?, ?, ?, ?)",
            (name, purchase_price, current_value, purchase_date, datetime.now().strftime("%Y-%m-%d"))
        )

    conn.commit()
    conn.close()

def get_properties() -> list:
    """Get all properties."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name, purchase_price, current_value, purchase_date, last_updated FROM properties ORDER BY name"
    )
    results = cursor.fetchall()
    conn.close()
    return results

def get_database_version() -> int:
    """Get the current database schema version."""
    if not DB_PATH.exists():
        return 0

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT MAX(version) FROM schema_migrations")
        result = cursor.fetchone()
        version = result[0] if result[0] is not None else 0
    except sqlite3.OperationalError:
        # schema_migrations table doesn't exist yet
        version = 0

    conn.close()
    return version

def add_investment(ticker: str, amount: float, date_invested: str, transaction_type: str = "BUY"):
    """Add an investment or sale to the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO investments (ticker, amount, transaction_type, date_invested) VALUES (?, ?, ?, ?)",
        (ticker, amount, transaction_type, date_invested)
    )
    conn.commit()
    conn.close()

def get_investments(ticker: str) -> list:
    """Get all investments for a ticker."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT amount, date_invested, transaction_type FROM investments WHERE ticker = ? ORDER BY date_invested",
        (ticker,)
    )
    results = cursor.fetchall()
    conn.close()
    return results

def get_all_transactions(ticker: str) -> list:
    """Get all transactions for a ticker with details."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, amount, transaction_type, date_invested, created_at FROM investments WHERE ticker = ? ORDER BY date_invested DESC",
        (ticker,)
    )
    results = cursor.fetchall()
    conn.close()
    return results

def get_total_invested(ticker: str) -> float:
    """Get total amount invested in a ticker."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT SUM(amount) FROM investments WHERE ticker = ?",
        (ticker,)
    )
    result = cursor.fetchone()[0]
    conn.close()
    return result if result else 0.0

def calculate_portfolio_rebalancing() -> dict:
    """Calculate TSMOM-based portfolio rebalancing recommendations."""
    assets_data = []
    total_portfolio_value = 0.0
    trending_up_count = 0

    # Gather data for all assets
    for ticker, asset_info in portfolio.items():
        asset_data = fetch_asset_data(ticker)
        if asset_data is None:
            continue

        investment_data = calculate_investment_value(ticker, asset_data["price"])
        current_value = investment_data["current_value"]
        total_portfolio_value += current_value

        assets_data.append({
            "ticker": ticker,
            "name": asset_info["name"],
            "trending_up": asset_data["trending_up"],
            "current_value": current_value,
            "pct_diff": asset_data["pct_diff"]
        })

        if asset_data["trending_up"]:
            trending_up_count += 1

    if total_portfolio_value == 0 or not assets_data:
        return {
            "total_value": 0,
            "assets": [],
            "trending_count": 0,
            "target_per_asset": 0,
            "rebalancing_needed": False
        }

    # TSMOM Strategy: Equal weight among trending-up assets
    # Cash or sell assets trending down
    target_per_trending = total_portfolio_value / trending_up_count if trending_up_count > 0 else 0

    recommendations = []
    for asset in assets_data:
        current_allocation = (asset["current_value"] / total_portfolio_value * 100) if total_portfolio_value > 0 else 0

        if asset["trending_up"]:
            target_allocation = (100.0 / trending_up_count) if trending_up_count > 0 else 0
            target_value = target_per_trending
            action_amount = target_value - asset["current_value"]
            action = "BUY" if action_amount > 0 else "SELL" if action_amount < 0 else "HOLD"
        else:
            target_allocation = 0
            target_value = 0
            action_amount = -asset["current_value"]
            action = "SELL" if asset["current_value"] > 0 else "HOLD"

        recommendations.append({
            "ticker": asset["ticker"],
            "name": asset["name"],
            "trending_up": asset["trending_up"],
            "current_value": asset["current_value"],
            "current_allocation": current_allocation,
            "target_allocation": target_allocation,
            "target_value": target_value,
            "action": action,
            "action_amount": action_amount,
            "pct_diff": asset["pct_diff"]
        })

    # Sort by action priority: SELL first, then BUY with largest amounts
    recommendations.sort(key=lambda x: (
        0 if x["action"] == "SELL" else 1 if x["action"] == "BUY" else 2,
        -abs(x["action_amount"])
    ))

    return {
        "total_value": total_portfolio_value,
        "assets": recommendations,
        "trending_count": trending_up_count,
        "target_per_asset": target_per_trending,
        "rebalancing_needed": any(r["action"] != "HOLD" for r in recommendations)
    }

def calculate_investment_value(ticker: str, current_price: float) -> dict:
    """Calculate current value and growth for investments in a ticker."""
    transactions = get_investments(ticker)

    if not transactions:
        return {
            "total_invested": 0.0,
            "current_value": 0.0,
            "growth_amount": 0.0,
            "growth_percent": 0.0,
            "shares": 0.0
        }

    total_shares = 0.0
    total_invested = 0.0
    total_proceeds = 0.0

    # Calculate shares purchased/sold at each transaction
    for amount, date_invested, transaction_type in transactions:
        # Get historical price for that date
        try:
            hist_data = yf.download(ticker, start=date_invested, end=date_invested, progress=False, auto_adjust=False)
            if not hist_data.empty:
                price_on_date = hist_data['Adj Close'][ticker].iloc[0]
                shares = amount / price_on_date

                if transaction_type == "BUY":
                    total_shares += shares
                    total_invested += amount
                elif transaction_type == "SELL":
                    total_shares -= shares
                    total_proceeds += amount
            else:
                # If no data for exact date, just track the amount
                if transaction_type == "BUY":
                    total_invested += amount
                elif transaction_type == "SELL":
                    total_proceeds += amount
        except:
            if transaction_type == "BUY":
                total_invested += amount
            elif transaction_type == "SELL":
                total_proceeds += amount

    # Current value is shares owned * current price
    current_value = total_shares * current_price if total_shares > 0 else 0

    # Net invested is money in minus money out
    net_invested = total_invested - total_proceeds

    # Growth is current value minus net invested
    growth_amount = current_value - net_invested
    growth_percent = (growth_amount / net_invested * 100) if net_invested > 0 else 0.0

    return {
        "total_invested": net_invested,
        "current_value": current_value,
        "growth_amount": growth_amount,
        "growth_percent": growth_percent,
        "shares": total_shares
    }

class TransactionModal(ModalScreen):
    """Modal screen for managing investments (buy/sell) and viewing history."""

    CSS = """
    TransactionModal {
        align: center middle;
    }

    #transaction-dialog {
        width: 80;
        height: auto;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    #transaction-dialog > Vertical {
        width: 100%;
        height: auto;
    }

    #transaction-dialog Label {
        margin: 1 0 0 0;
    }

    #transaction-dialog Input {
        margin: 0 0 1 0;
    }

    #transaction-dialog Horizontal {
        width: 100%;
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    #transaction-dialog Button {
        margin: 0 1;
    }

    #transaction-history {
        height: 10;
        margin-top: 1;
        border: solid $primary;
        padding: 1;
        overflow-y: auto;
    }
    """

    def __init__(self, ticker: str, asset_name: str):
        super().__init__()
        self.ticker = ticker
        self.asset_name = asset_name

    def compose(self) -> ComposeResult:
        with Vertical(id="transaction-dialog"):
            yield Static(f"Manage Investment - {self.asset_name} ({self.ticker})", classes="dialog-title")

            # Transaction type selector
            yield Label("Transaction Type:")
            with Horizontal():
                yield Button("🟢 BUY", variant="success", id="buy-btn")
                yield Button("🔴 SELL", variant="error", id="sell-btn")

            yield Label("Amount (£):")
            yield Input(placeholder="e.g., 1000.00", id="amount-input")
            yield Label("Date (YYYY-MM-DD):")
            yield Input(
                placeholder=datetime.now().strftime("%Y-%m-%d"),
                value=datetime.now().strftime("%Y-%m-%d"),
                id="date-input"
            )

            # Transaction history
            yield Static("Transaction History:", id="history-title")
            yield Static(id="transaction-history")

            with Horizontal():
                yield Button("Cancel", variant="default", id="cancel-btn")

    def on_mount(self) -> None:
        """Load transaction history when modal opens."""
        self.update_history()

    def update_history(self) -> None:
        """Update the transaction history display."""
        transactions = get_all_transactions(self.ticker)
        history_widget = self.query_one("#transaction-history", Static)

        if not transactions:
            history_widget.update("[dim]No transactions yet[/dim]")
            return

        lines = []
        for trans_id, amount, trans_type, date, created_at in transactions:
            emoji = "🟢" if trans_type == "BUY" else "🔴"
            lines.append(f"{emoji} {trans_type}: £{amount:,.2f} on {date}")

        history_widget.update("\n".join(lines))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "cancel-btn":
            self.dismiss(None)
        elif event.button.id in ("buy-btn", "sell-btn"):
            amount_input = self.query_one("#amount-input", Input)
            date_input = self.query_one("#date-input", Input)

            try:
                amount = float(amount_input.value)
                date_str = date_input.value
                transaction_type = "BUY" if event.button.id == "buy-btn" else "SELL"

                # Validate date format
                datetime.strptime(date_str, "%Y-%m-%d")

                # Save to database
                add_investment(self.ticker, amount, date_str, transaction_type)

                # Update history and clear inputs
                self.update_history()
                amount_input.value = ""

                self.notify(f"{transaction_type}: £{amount:.2f} recorded")

            except ValueError as e:
                self.notify(f"Invalid input: {e}", severity="error")

class PropertyModal(ModalScreen):
    """Modal screen for managing property."""

    CSS = """
    PropertyModal {
        align: center middle;
    }

    #property-dialog {
        width: 70;
        height: auto;
        border: thick $background 80%;
        background: $surface;
        padding: 1 2;
    }

    #property-dialog > Vertical {
        width: 100%;
        height: auto;
    }

    #property-dialog Label {
        margin: 1 0 0 0;
    }

    #property-dialog Input {
        margin: 0 0 1 0;
    }

    #property-dialog Horizontal {
        width: 100%;
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    #property-dialog Button {
        margin: 0 1;
    }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="property-dialog"):
            yield Static("🏠 Manage Property", classes="dialog-title")

            yield Label("Property Name (e.g., 'Main Residence'):")
            yield Input(placeholder="Main Residence", id="prop-name-input")

            yield Label("Purchase Price (£):")
            yield Input(placeholder="e.g., 250000", id="purchase-price-input")

            yield Label("Current Value (£):")
            yield Input(placeholder="e.g., 300000", id="current-value-input")

            yield Label("Purchase Date (YYYY-MM-DD):")
            yield Input(
                placeholder=datetime.now().strftime("%Y-%m-%d"),
                value="2020-01-01",
                id="purchase-date-input"
            )

            with Horizontal():
                yield Button("Save", variant="success", id="save-btn")
                yield Button("Cancel", variant="default", id="cancel-btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "cancel-btn":
            self.dismiss(None)
        elif event.button.id == "save-btn":
            name_input = self.query_one("#prop-name-input", Input)
            purchase_price_input = self.query_one("#purchase-price-input", Input)
            current_value_input = self.query_one("#current-value-input", Input)
            purchase_date_input = self.query_one("#purchase-date-input", Input)

            try:
                prop_name = name_input.value.strip()
                purchase_price = float(purchase_price_input.value)
                current_value = float(current_value_input.value)
                purchase_date = purchase_date_input.value

                if not prop_name:
                    self.notify("Please enter a property name", severity="error")
                    return

                # Validate date format
                datetime.strptime(purchase_date, "%Y-%m-%d")

                # Save to database
                add_property(prop_name, purchase_price, current_value, purchase_date)
                self.dismiss({"name": prop_name})

            except ValueError as e:
                self.notify(f"Invalid input: {e}", severity="error")

class RebalancingPanel(Static):
    """A widget to display portfolio rebalancing recommendations."""

    rebalancing_data = reactive(None)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.border_title = "TSMOM Rebalancing Recommendations"

    def watch_rebalancing_data(self, data: dict | None) -> None:
        """Update the panel when rebalancing data changes."""
        if data is None or data["total_value"] == 0:
            self.update("[dim]Add investments to see rebalancing recommendations[/dim]")
            return

        lines = []
        lines.append(f"[bold]Total Portfolio Value: £{data['total_value']:,.2f}[/bold]\n")
        lines.append(f"[bold]Assets Trending Up: {data['trending_count']}/{len(data['assets'])}[/bold]\n")

        if data['trending_count'] > 0:
            lines.append(f"[bold]Target per Trending Asset: £{data['target_per_asset']:,.2f}[/bold]\n")
        else:
            lines.append("[bold yellow]⚠️  No assets trending up - Consider moving to cash[/bold yellow]\n")

        lines.append("\n[bold underline]Recommended Actions:[/bold underline]\n")

        for asset in data["assets"]:
            if asset["action"] == "HOLD" and abs(asset["action_amount"]) < 10:
                continue

            # Action emoji
            if asset["action"] == "BUY":
                action_emoji = "🟢 BUY"
                color = "green"
            elif asset["action"] == "SELL":
                action_emoji = "🔴 SELL"
                color = "red"
            else:
                action_emoji = "⚪ HOLD"
                color = "white"

            # Trend indicator
            trend = "📈" if asset["trending_up"] else "📉"

            lines.append(f"\n[bold]{asset['name']}[/bold] ({asset['ticker']}) {trend}")
            lines.append(f"  Current: £{asset['current_value']:,.2f} ({asset['current_allocation']:.1f}%)")
            lines.append(f"  Target:  £{asset['target_value']:,.2f} ({asset['target_allocation']:.1f}%)")

            if asset["action"] != "HOLD":
                lines.append(f"  [{color}]→ {action_emoji} £{abs(asset['action_amount']):,.2f}[/{color}]")

        # Summary
        if data["rebalancing_needed"]:
            lines.append("\n[bold yellow]⚡ Rebalancing recommended based on TSMOM signals[/bold yellow]")
        else:
            lines.append("\n[bold green]✓ Portfolio is balanced according to TSMOM strategy[/bold green]")

        self.update("\n".join(lines))

class ChartWidget(PlotextPlot):
    """A widget to display price charts using plotext."""

    chart_data = reactive(None)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.border_title = "Asset Chart"

    def watch_chart_data(self, data: dict | None) -> None:
        """Update the chart when data changes."""
        if data is None:
            return

        try:
            import math

            dates = data['dates']
            prices = data['prices']
            ma_200 = data['ma_200_values']
            ticker = data['ticker']
            name = data['name']

            # Filter out None and NaN values
            valid_data = []
            for i in range(len(prices)):
                if (prices[i] is not None and
                    ma_200[i] is not None and
                    not math.isnan(prices[i]) and
                    not math.isnan(ma_200[i])):
                    valid_data.append((i, prices[i], ma_200[i], dates[i]))

            if len(valid_data) < 10:
                return

            # Separate into clean lists
            indices, clean_prices, clean_ma, clean_dates = zip(*valid_data)

            # Clear and plot using numeric indices
            self.plt.clear_data()
            self.plt.plot(list(indices), list(clean_prices), label="Price")
            self.plt.plot(list(indices), list(clean_ma), label="200-Day MA")

            self.plt.title(f"{name} ({ticker})")
            self.plt.xlabel("Time Period")
            self.plt.ylabel("Price (£)")

            # Set x-axis ticks to show some dates
            num_ticks = 5
            tick_indices = [indices[i * len(indices) // num_ticks] for i in range(num_ticks)]
            tick_labels = [clean_dates[i * len(clean_dates) // num_ticks] for i in range(num_ticks)]
            self.plt.xticks(tick_indices, tick_labels)

            # Refresh the widget
            self.refresh()

        except Exception as e:
            pass

def get_usd_to_gbp_rate() -> float:
    """Fetch current USD to GBP exchange rate."""
    try:
        fx_data = yf.download("GBPUSD=X", period="1d", progress=False, auto_adjust=False)
        if fx_data is not None and len(fx_data) > 0:
            # GBPUSD=X gives GBP per USD, we need USD per GBP (inverse)
            gbp_per_usd = fx_data['Close']['GBPUSD=X'].iloc[-1]
            usd_to_gbp = 1 / gbp_per_usd
            return usd_to_gbp
    except Exception as e:
        pass
    # Fallback approximate rate if fetch fails
    return 0.79

def fetch_asset_data(ticker: str) -> dict | None:
    """Fetch current price and 200-day MA for a ticker."""
    try:
        data = yf.download(ticker, period="2y", interval="1d", progress=False, auto_adjust=False)

        if data.empty:
            return None

        adj_close_col = data['Adj Close'][ticker]
        current_price = adj_close_col.iloc[-1]
        ma_200_series = adj_close_col.rolling(window=200).mean()
        ma_200 = ma_200_series.iloc[-1]

        # Convert USD to GBP for non-.L tickers (assume US stocks are in USD)
        is_usd_stock = not ticker.endswith('.L')
        if is_usd_stock:
            usd_to_gbp = get_usd_to_gbp_rate()
            current_price = current_price * usd_to_gbp
            ma_200 = ma_200 * usd_to_gbp

        pct_diff = ((current_price - ma_200) / ma_200) * 100

        # Get the last year of data for charting
        last_year_data = data.tail(252)  # Approximately 1 year of trading days
        dates = [d.strftime("%Y-%m-%d") for d in last_year_data.index]

        # Convert prices to GBP if needed
        if is_usd_stock:
            prices = [p * usd_to_gbp for p in last_year_data['Adj Close'][ticker].tolist()]
            ma_200_values = [m * usd_to_gbp if m is not None else None
                           for m in adj_close_col.tail(252).rolling(window=200).mean().tolist()]
        else:
            prices = last_year_data['Adj Close'][ticker].tolist()
            ma_200_values = adj_close_col.tail(252).rolling(window=200).mean().tolist()

        return {
            "price": current_price,
            "ma_200": ma_200,
            "pct_diff": pct_diff,
            "trending_up": current_price > ma_200,
            "dates": dates,
            "prices": prices,
            "ma_200_values": ma_200_values
        }
    except Exception as e:
        return None

class PortfolioMonitor(App):
    """A TUI app to monitor TSMOM portfolio trends."""

    CSS = """
    Screen {
        background: $surface;
    }

    #title {
        width: 100%;
        height: 3;
        content-align: center middle;
        text-style: bold;
        background: $primary;
        color: $text;
        margin-bottom: 1;
    }

    #info {
        width: 100%;
        height: 3;
        content-align: center middle;
        color: $text-muted;
        margin-bottom: 1;
    }

    #main-container {
        width: 100%;
        height: 100%;
    }

    #portfolio-table {
        width: 66%;
        height: 100%;
        border: solid $primary;
    }

    #asset-chart {
        width: 34%;
        height: 100%;
        border: solid $accent;
        padding: 1;
    }

    #rebalancing-panel {
        width: 34%;
        height: 100%;
        border: solid $success;
        padding: 1;
        display: none;
    }

    #rebalancing-panel.show {
        display: block;
    }

    #asset-chart.hide {
        display: none;
    }

    .trending-up {
        color: $success;
    }

    .trending-down {
        color: $error;
    }
    """

    BINDINGS = [
        ("r", "refresh_data", "Refresh"),
        ("t", "manage_transactions", "Transactions"),
        ("p", "manage_property", "Property"),
        ("b", "toggle_rebalancing", "Rebalancing"),
        ("q", "quit", "Quit"),
    ]

    last_update = reactive("")
    asset_data_cache = {}
    show_rebalancing = reactive(False)

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header()
        yield Static("TSMOM Portfolio Monitor", id="title")
        yield Static("UK Ivy Portfolio - 200-Day Moving Average Trend Analysis", id="info")
        with Horizontal(id="main-container"):
            yield DataTable(id="portfolio-table")
            yield ChartWidget(id="asset-chart")
            yield RebalancingPanel(id="rebalancing-panel")
        yield Footer()

    def on_mount(self) -> None:
        """Set up the data table when app starts."""
        # Initialize database
        init_database()

        table = self.query_one("#portfolio-table", DataTable)
        table.cursor_type = "row"

        # Add columns
        table.add_columns(
            "Asset",
            "Ticker",
            "Price (£)",
            "200-Day MA (£)",
            "% Diff",
            "Invested",
            "Current Value",
            "Growth",
            "Signal"
        )

        # Load initial data
        self.action_refresh_data()

    def action_refresh_data(self) -> None:
        """Refresh the portfolio data."""
        table = self.query_one("#portfolio-table", DataTable)
        table.clear()
        self.asset_data_cache = {}

        # Group assets by type
        funds = {k: v for k, v in portfolio.items() if v["type"] == "Fund"}
        stocks = {k: v for k, v in portfolio.items() if v["type"] == "Stock"}

        # Add Funds section
        if funds:
            table.add_row(
                "[bold cyan]═══ FUNDS ═══[/bold cyan]",
                "", "", "", "", "", "", "", "",
                key="header_funds"
            )

            for ticker, asset_info in funds.items():
                self._add_asset_row(table, ticker, asset_info["name"])

        # Add Stocks section
        if stocks:
            table.add_row(
                "[bold yellow]═══ STOCKS ═══[/bold yellow]",
                "", "", "", "", "", "", "", "",
                key="header_stocks"
            )

            for ticker, asset_info in stocks.items():
                self._add_asset_row(table, ticker, asset_info["name"])

        # Add Property section
        properties = get_properties()
        if properties:
            table.add_row(
                "[bold green]═══ PROPERTY ═══[/bold green]",
                "", "", "", "", "", "", "", "",
                key="header_property"
            )

            for prop_name, purchase_price, current_value, purchase_date, last_updated in properties:
                growth_amount = current_value - purchase_price
                growth_percent = (growth_amount / purchase_price * 100) if purchase_price > 0 else 0
                growth_icon = "🟢" if growth_percent >= 0 else "🔴"
                growth_str = f"{growth_icon} £{growth_amount:+,.2f} ({growth_percent:+.1f}%)"

                table.add_row(
                    prop_name,
                    f"({purchase_date})",
                    "-",
                    "-",
                    "-",
                    f"£{purchase_price:,.2f}",
                    f"£{current_value:,.2f}",
                    growth_str,
                    "🏠 HOLD",
                    key=f"property_{prop_name}"
                )

        self.last_update = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.notify(f"Data refreshed at {self.last_update}")

        # Update rebalancing recommendations
        self.update_rebalancing_panel()

    def _add_asset_row(self, table: DataTable, ticker: str, name: str) -> None:
        """Helper to add an asset row to the table."""
        data = fetch_asset_data(ticker)

        if data is None:
            table.add_row(
                name,
                ticker,
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "ERROR",
                key=ticker
            )
            return

        # Cache the data for chart display
        self.asset_data_cache[ticker] = {
            "name": name,
            "ticker": ticker,
            "dates": data["dates"],
            "prices": data["prices"],
            "ma_200_values": data["ma_200_values"]
        }

        # Calculate investment value and growth
        investment_data = calculate_investment_value(ticker, data["price"])

        signal = "BUY/HOLD" if data["trending_up"] else "SELL/CASH"
        signal_icon = "📈 🟢" if data["trending_up"] else "📉 🔴"

        # Format investment columns
        invested_str = f"£{investment_data['total_invested']:.2f}" if investment_data['total_invested'] > 0 else "-"
        current_value_str = f"£{investment_data['current_value']:.2f}" if investment_data['current_value'] > 0 else "-"

        if investment_data['total_invested'] > 0:
            growth_icon = "🟢" if investment_data['growth_percent'] >= 0 else "🔴"
            growth_str = f"{growth_icon} £{investment_data['growth_amount']:+.2f} ({investment_data['growth_percent']:+.1f}%)"
        else:
            growth_str = "-"

        table.add_row(
            name,
            ticker,
            f"£{data['price']:.2f}",
            f"£{data['ma_200']:.2f}",
            f"{data['pct_diff']:+.2f}%",
            invested_str,
            current_value_str,
            growth_str,
            f"{signal_icon} {signal}",
            key=ticker
        )

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Handle row selection to update the chart."""
        table = self.query_one("#portfolio-table", DataTable)
        chart = self.query_one("#asset-chart", ChartWidget)

        # Get the ticker from the row key
        ticker = event.row_key.value

        if ticker in self.asset_data_cache:
            chart.chart_data = self.asset_data_cache[ticker]

    def action_manage_transactions(self) -> None:
        """Open modal to manage transactions (buy/sell) for selected row."""
        table = self.query_one("#portfolio-table", DataTable)

        # Get currently selected row
        if table.cursor_row is None:
            self.notify("Please select an asset first", severity="warning")
            return

        row_key = table.coordinate_to_cell_key(table.cursor_coordinate).row_key
        ticker = row_key.value

        # Get asset name from portfolio
        asset_info = portfolio.get(ticker)
        name = asset_info["name"] if asset_info else ticker

        # Show modal
        self.push_screen(TransactionModal(ticker, name), self.handle_transaction_complete)

    def handle_transaction_complete(self, result) -> None:
        """Handle when transaction modal is closed."""
        # Refresh data to show updated investments
        self.action_refresh_data()

    def action_manage_property(self) -> None:
        """Open modal to manage property."""
        self.push_screen(PropertyModal(), self.handle_property_saved)

    def handle_property_saved(self, result) -> None:
        """Handle when property is saved."""
        if result:
            self.notify(f"Property '{result['name']}' saved")
            self.action_refresh_data()

    def action_toggle_rebalancing(self) -> None:
        """Toggle between chart and rebalancing view."""
        self.show_rebalancing = not self.show_rebalancing

        chart = self.query_one("#asset-chart", ChartWidget)
        rebalancing = self.query_one("#rebalancing-panel", RebalancingPanel)

        if self.show_rebalancing:
            chart.add_class("hide")
            rebalancing.add_class("show")
            self.update_rebalancing_panel()
        else:
            chart.remove_class("hide")
            rebalancing.remove_class("show")

    def update_rebalancing_panel(self) -> None:
        """Update the rebalancing panel with latest data."""
        rebalancing = self.query_one("#rebalancing-panel", RebalancingPanel)
        rebalancing_data = calculate_portfolio_rebalancing()
        rebalancing.rebalancing_data = rebalancing_data

if __name__ == "__main__":
    app = PortfolioMonitor()
    app.run()