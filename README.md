# mini-zerodha-paper-trading-platform-

An educational stock paper-trading platform designed to simulate the core workflow of an online trading system using virtual money.

The platform allows users to place simulated buy and sell orders, manage portfolios, track profit and loss, and understand how an order-matching engine works internally.

> **Disclaimer:** This is an educational paper-trading simulator. It uses virtual money, does not place real stock-market orders, and does not provide investment advice.

---

## 📌 Project Overview

Mini Zerodha is a team-based software project designed to demonstrate how a trading platform can be built using backend engineering, databases, frontend development, algorithms, testing, and external integrations.

Each user receives virtual starting capital and can use the platform to simulate stock trading without risking real money.

The core trading engine uses a **two-heap order book** and **price-time priority** to match compatible buy and sell orders.

The planned platform consists of:

- Backend REST APIs
- Trading/order-matching engine
- Portfolio management
- PostgreSQL database
- Market-price integration
- Trading dashboard
- Analytics
- News and sentiment features
- Automated testing
- Docker-based deployment

---

## 🎯 Objectives

The main objectives of the project are:

- Build a realistic educational paper-trading simulator
- Implement a price-time-priority order book
- Support simulated buy and sell orders
- Implement portfolio and P&L calculations
- Provide technical indicators
- Design a production-style REST API
- Store trading data using a relational database
- Build automated tests for core trading logic
- Understand real-world backend architecture and data structures

---

## 💰 Paper Trading

The platform uses **virtual money** instead of real money.

Users can:

- Buy stocks
- Sell stocks
- Place limit orders
- Track open orders
- Track completed trades
- View holdings
- Calculate profit and loss
- Monitor portfolio valuation

No real broker or stock exchange is connected to the system.

---

# ⚙️ Current Backend Engine

The current implementation focuses on the core backend trading engine.

### Order Models

The order model supports:

- BUY and SELL sides
- MARKET orders
- LIMIT orders
- STOP orders
- STOP-LIMIT orders
- Order quantities
- Limit prices
- Trigger prices
- Filled quantities
- Order status

Supported order statuses include:

- PENDING_TRIGGER
- OPEN
- PARTIAL
- FILLED
- CANCELLED

---

## 📖 Order Book

The order book is the core component responsible for maintaining buy and sell orders.

It uses **heaps** to efficiently maintain the best available prices.

### Features

- Best bid
- Best ask
- Price priority
- Time priority
- Partial fills
- Order cancellation
- Trade execution
- Simulated exchange liquidity
- Market depth
- User-to-user order matching

### Matching Logic

For compatible buy and sell orders, the engine:

1. Finds the best bid
2. Finds the best ask
3. Checks whether prices cross
4. Determines the executable quantity
5. Creates a trade execution
6. Updates filled quantities
7. Removes completely filled orders
8. Continues matching remaining orders

The implementation uses Python heap data structures for the order book.

---

# 💼 Portfolio Management

The portfolio module manages the user's trading account and holdings.

It supports:

- Cash balance
- Available cash
- Reserved cash
- Share positions
- Reserved shares
- Average purchase price
- Buy transactions
- Sell transactions
- Realized profit/loss
- Portfolio valuation

The portfolio calculates position values using current market prices.

---

# 📊 Technical Indicators

The backend engine includes basic technical-analysis utilities.

Currently implemented:

### Simple Moving Average (SMA)

Calculates the average price over a specified window.

### Exponential Moving Average (EMA)

Calculates a moving average that gives more weight to recent values.

### Sliding Window Maximum

Finds the maximum value within a moving window.

### Sliding Window Minimum

Finds the minimum value within a moving window.

### Trend Signal

Provides a basic trend indication based on moving-average values.

---

# 🧪 Testing

The project uses Python's built-in `unittest` framework.

The current test suite covers:

### Order Book Tests

- Price-time priority
- Ask price priority
- Trade execution price
- Partial fills
- Order cancellation
- Exchange liquidity
- Peer-order priority
- Market depth
- Invalid market-order handling

### Portfolio Tests

- Initial cash
- Cash reservation and release
- Buying shares
- Weighted average price
- Realized profit
- Realized loss
- Overselling protection

### Indicator Tests

- Sliding SMA
- Streaming SMA
- EMA
- Sliding maximum
- Sliding minimum
- Uptrend detection
- Insufficient-data handling

### Current Test Result

```text
23 tests passed
OK
