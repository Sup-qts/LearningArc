# 📱 JuicySMS OTP Tool

All-in-one Python wrapper & interactive CLI for the [JuicySMS](https://juicysms.com) API.  
Order phone numbers, receive OTPs, manage rentals — all from your terminal.

---

## ⚡ Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your API key
cp .env.example .env
# Edit .env and paste your API key

# 3. Run
python run.py
```

> Get your API key from your [JuicySMS Account page](https://juicysms.com/account).

---

## 🎯 Features

| Feature | Description |
|---------|-------------|
| **Order Numbers** | Get a temp phone number for any service |
| **Auto-Poll OTP** | Automatically waits & grabs the OTP for you |
| **Check SMS** | Manually check if SMS arrived |
| **Cancel / Skip** | Cancel orders or blacklist bad numbers |
| **Reuse Numbers** | Reuse a number from a recent completed order |
| **Balance Check** | See your USD balance |
| **Rental Management** | Long-term number rentals (NL/UK) |
| **Rich UI** | Colored, emoji-rich terminal interface |

---

## 🔧 Usage

### Interactive Mode (recommended)

```bash
python run.py
# or
python -m juicysms
```

You'll get a menu like:

```
  [1] 💰 Check Balance
  [2] 📱 Order Number (get OTP)
  [3] 📩 Check SMS
  [4] ⏳ Wait for OTP (auto-poll)
  [5] ❌ Cancel Order
  [6] ⏭️  Skip Number
  [7] 🔄 Reuse Number
  [8] 📋 Rental Management
  [0] 🚪 Exit
```

### Programmatic Usage (in your own scripts)

```python
from juicysms import JuicySMSClient

client = JuicySMSClient(api_key="YOUR_KEY")

# Check balance
print(client.get_balance())

# Order a number for WhatsApp in USA
order = client.make_order(service_id=1, country="USA")
print(f"Use this number: {order['phone_number']}")

# Wait for OTP (polls every 5s, times out after 120s)
sms = client.wait_for_sms(order["order_id"], timeout=120)
print(f"OTP received: {sms}")
```

---

## 🔑 Finding Service IDs

Service IDs are specific to JuicySMS. To find the right ID:

1. Log into [juicysms.com](https://juicysms.com)
2. Go to your **Account** page
3. Click **"Show API ID's On Service Page"**
4. Browse the services list — the ID appears next to each service name

The script includes common service name → ID mappings (WhatsApp, Telegram, Google, etc.)  
but **always verify on your dashboard** since IDs can change.

---

## 📁 Project Structure

```
├── run.py                  # Quick launcher
├── requirements.txt        # Dependencies
├── .env.example            # API key template
├── .gitignore
└── juicysms/
    ├── __init__.py
    ├── __main__.py         # python -m juicysms support
    ├── client.py           # Core API client (all endpoints)
    ├── constants.py        # Service IDs & country mappings
    └── cli.py              # Interactive CLI
```

---

## 📡 API Endpoints Covered

### Regular Verification
| Method | Endpoint | Description |
|--------|----------|-------------|
| `make_order()` | `/api/makeorder` | Order a phone number |
| `get_sms()` | `/api/getsms` | Check for received SMS |
| `wait_for_sms()` | — | Auto-poll helper (built-in) |
| `cancel_order()` | `/api/cancelorder` | Cancel an order |
| `skip_number()` | `/api/skipnumber` | Skip & blacklist number |
| `get_balance()` | `/api/getbalance` | Check balance |
| `reuse_number()` | `/api/reuse` | Reuse a completed number |

### Long-Term Rentals
| Method | Endpoint | Description |
|--------|----------|-------------|
| `new_rental()` | `/api/rental/new` | Purchase a rental number |
| `extend_rental()` | `/api/rental/extend` | Extend by 1 month |
| `edit_rental()` | `/api/rental/edit` | Toggle auto-renew |
| `view_rental()` | `/api/rental/view` | View info & SMS history |

