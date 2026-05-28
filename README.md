# Bookly Support Agent

AI agent for Bookly, a fictional online bookstore. Built on Anthropic's Claude API with tool calling and an agentic loop.

## Files

- `bookly_agent.py` — Python script with agentic loop
- `bookly-support.html` — Web-based chat demo, opens directly in Chrome

## Setup

**API key**
Get key at [console.anthropic.com](https://console.anthropic.com)

**Python script**
```
pip3 install anthropic
```
Add API key to `bookly_agent.py`:
```python
client = anthropic.Anthropic(api_key="your-key-here")
```
Run:
```
python3 bookly_agent.py
```

**Web demo**
Open `bookly-support.html` in Chrome. Paste API key in the banner at the top.

## Test orders

| Order ID | Book | Status |
|----------|------|--------|
| BK-28471 | 1984 by George Orwell | Delivered May 24 |
| BK-19203 | Atomic Habits by James Clear | Shipped, arriving May 29 |

## Note
The Python script and HTML file are independent implementations of the same agent. In production, the HTML would be a UI talking to a single backend.
