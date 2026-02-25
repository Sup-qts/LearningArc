"""
JuicySMS Interactive CLI
Rich, menu-driven interface for all JuicySMS operations.
"""

import os
import sys
import time

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.prompt import Prompt, IntPrompt, Confirm
    from rich import print as rprint
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

from juicysms.client import JuicySMSClient, JuicySMSError
from juicysms.constants import SERVICES, COUNTRIES, resolve_service, resolve_country


# ─── Fallback print helpers if rich is not installed ──────────────
if HAS_RICH:
    console = Console()
else:
    class _FallbackConsole:
        def print(self, *args, **kwargs):
            kwargs.pop("style", None)
            print(*args, **kwargs)
        def rule(self, title=""):
            print(f"\n{'─'*50}  {title}  {'─'*50}")
    console = _FallbackConsole()


def _ask(prompt_text: str, default: str = "") -> str:
    if HAS_RICH:
        return Prompt.ask(prompt_text, default=default or None) or default
    val = input(f"{prompt_text} [{default}]: " if default else f"{prompt_text}: ")
    return val.strip() or default


def _ask_int(prompt_text: str) -> int:
    if HAS_RICH:
        return IntPrompt.ask(prompt_text)
    while True:
        val = input(f"{prompt_text}: ")
        try:
            return int(val.strip())
        except ValueError:
            print("  ⚠ Please enter a number.")


def _confirm(prompt_text: str) -> bool:
    if HAS_RICH:
        return Confirm.ask(prompt_text)
    val = input(f"{prompt_text} [y/n]: ").strip().lower()
    return val in ("y", "yes")


# ─── Menu Actions ─────────────────────────────────────────────────

def action_balance(client: JuicySMSClient):
    """Check account balance."""
    balance = client.get_balance()
    console.print(f"\n  💰  Balance: [bold green]${balance:.2f}[/bold green]\n" if HAS_RICH
                  else f"\n  💰  Balance: ${balance:.2f}\n")


def action_order(client: JuicySMSClient):
    """Order a new phone number for OTP."""
    console.rule("📱 Order a Number")

    # Show available services
    if HAS_RICH:
        table = Table(title="Known Services (or enter your own numeric ID)")
        table.add_column("Service", style="cyan")
        table.add_column("ID", style="green")
        for name, sid in sorted(SERVICES.items(), key=lambda x: x[1]):
            table.add_row(name.title(), str(sid))
        console.print(table)
    else:
        print("\nKnown services (or enter your own numeric ID):")
        for name, sid in sorted(SERVICES.items(), key=lambda x: x[1]):
            print(f"  {name.title():20s} → {sid}")

    service_input = _ask("\nService name or ID")
    country_input = _ask("Country", default="USA")

    try:
        service_id = resolve_service(service_input)
        country = resolve_country(country_input)
    except ValueError as e:
        console.print(f"  ❌  {e}", style="bold red" if HAS_RICH else "")
        return

    console.print(f"\n  ⏳  Ordering service={service_id} country={country} ...")
    try:
        result = client.make_order(service_id, country)
        order_id = result["order_id"]
        phone = result["phone_number"]
        console.print(
            f"\n  ✅  [bold green]Order placed![/bold green]\n"
            f"      Order ID : [bold]{order_id}[/bold]\n"
            f"      Number   : [bold]{phone}[/bold]\n"
            if HAS_RICH else
            f"\n  ✅  Order placed!\n"
            f"      Order ID : {order_id}\n"
            f"      Number   : {phone}\n"
        )

        if _confirm("Wait for OTP now?"):
            action_wait_sms(client, order_id)

    except JuicySMSError as e:
        console.print(f"  ❌  {e}", style="bold red" if HAS_RICH else "")


def action_check_sms(client: JuicySMSClient):
    """Check SMS for an existing order."""
    order_id = _ask("Order ID")
    try:
        sms = client.get_sms(order_id)
        if sms:
            console.print(f"\n  📩  SMS received:\n      [bold green]{sms}[/bold green]\n"
                          if HAS_RICH else f"\n  📩  SMS received:\n      {sms}\n")
        else:
            console.print("  ⏳  Still waiting — no SMS yet.")
    except JuicySMSError as e:
        console.print(f"  ❌  {e}", style="bold red" if HAS_RICH else "")


def action_wait_sms(client: JuicySMSClient, order_id: str = None):
    """Poll for SMS with a live spinner/countdown."""
    if not order_id:
        order_id = _ask("Order ID")

    timeout = int(_ask("Timeout in seconds", default="120"))
    interval = 5

    console.print(f"\n  ⏳  Waiting up to {timeout}s for SMS on order {order_id} ...")
    console.print("      (Press Ctrl+C to stop)\n")

    start = time.time()
    try:
        while True:
            elapsed = int(time.time() - start)
            if elapsed >= timeout:
                console.print("  ⏰  Timed out. No SMS received.")
                if _confirm("Cancel this order?"):
                    action_cancel(client, order_id)
                return

            sms = client.get_sms(order_id)
            if sms is not None:
                console.print(
                    f"\n  🎉  [bold green]OTP RECEIVED![/bold green]\n"
                    f"      ┌──────────────────────────────────────┐\n"
                    f"      │  {sms}\n"
                    f"      └──────────────────────────────────────┘\n"
                    if HAS_RICH else
                    f"\n  🎉  OTP RECEIVED!\n      {sms}\n"
                )
                return

            remaining = timeout - elapsed
            sys.stdout.write(f"\r      ⏳ Polling... {elapsed}s elapsed, ~{remaining}s remaining  ")
            sys.stdout.flush()
            time.sleep(interval)

    except KeyboardInterrupt:
        console.print("\n  🛑  Stopped waiting.")


def action_cancel(client: JuicySMSClient, order_id: str = None):
    """Cancel an active order."""
    if not order_id:
        order_id = _ask("Order ID to cancel")
    try:
        client.cancel_order(order_id)
        console.print("  ✅  Order canceled.")
    except JuicySMSError as e:
        console.print(f"  ❌  {e}", style="bold red" if HAS_RICH else "")


def action_skip(client: JuicySMSClient):
    """Skip a number (blacklist it)."""
    order_id = _ask("Order ID to skip number on")
    try:
        client.skip_number(order_id)
        console.print("  ✅  Number skipped & order canceled. You can order a new one.")
    except JuicySMSError as e:
        console.print(f"  ❌  {e}", style="bold red" if HAS_RICH else "")


def action_reuse(client: JuicySMSClient):
    """Reuse a number from a completed order."""
    order_id = _ask("Completed Order ID to reuse")
    try:
        result = client.reuse_number(order_id)
        console.print(
            f"\n  ✅  Number reused!\n"
            f"      New Order ID : {result['order_id']}\n"
            f"      Number       : {result['phone_number']}\n"
        )
    except JuicySMSError as e:
        console.print(f"  ❌  {e}", style="bold red" if HAS_RICH else "")


# ─── Rental Sub-menu ──────────────────────────────────────────────

def action_rental_menu(client: JuicySMSClient):
    """Long-term rental management."""
    while True:
        console.rule("📋 Rental Management")
        console.print("""
  [1] New Rental
  [2] View Rental
  [3] Extend Rental
  [4] Toggle Auto-Renew
  [0] ← Back
""")
        choice = _ask("Choice", default="0")

        if choice == "1":
            country = _ask("Country (NL/UK)", default="NL")
            try:
                result = client.new_rental(country)
                console.print(f"  ✅  Rental created!\n"
                              f"      Contract ID : {result['contract_id']}\n"
                              f"      Number      : {result['phone_number']}\n"
                              f"      Country     : {result['country']}")
            except JuicySMSError as e:
                console.print(f"  ❌  {e}")

        elif choice == "2":
            cid = _ask_int("Contract ID")
            try:
                info = client.view_rental(cid)
                console.print(f"\n  📋  Rental #{info['contract_id']}")
                console.print(f"      Number     : {info['phone_number']}")
                console.print(f"      Country    : {info['country']}")
                console.print(f"      Auto-Renew : {info['auto_renew']}")
                console.print(f"      Expires    : {info['expire_on']}")
                sms_list = info.get("received_sms", [])
                if sms_list:
                    console.print(f"\n      📩 Received SMS ({len(sms_list)}):")
                    for msg in sms_list:
                        console.print(f"         [{msg['receive_date']}] {msg['sender']}: {msg['body']}")
                else:
                    console.print("      (No SMS received yet)")
            except JuicySMSError as e:
                console.print(f"  ❌  {e}")

        elif choice == "3":
            cid = _ask_int("Contract ID to extend")
            try:
                result = client.extend_rental(cid)
                console.print(f"  ✅  Extended! New expiry: {result.get('new_expire', 'N/A')}")
            except JuicySMSError as e:
                console.print(f"  ❌  {e}")

        elif choice == "4":
            cid = _ask_int("Contract ID")
            enable = _confirm("Enable auto-renew?")
            try:
                result = client.edit_rental(cid, enable)
                console.print(f"  ✅  Auto-renew set to: {result.get('auto_renew', 'N/A')}")
            except JuicySMSError as e:
                console.print(f"  ❌  {e}")

        elif choice == "0":
            return


# ─── Main Menu ────────────────────────────────────────────────────

MENU = """
  [bold cyan][1][/bold cyan]  💰 Check Balance
  [bold cyan][2][/bold cyan]  📱 Order Number (get OTP)
  [bold cyan][3][/bold cyan]  📩 Check SMS
  [bold cyan][4][/bold cyan]  ⏳ Wait for OTP (auto-poll)
  [bold cyan][5][/bold cyan]  ❌ Cancel Order
  [bold cyan][6][/bold cyan]  ⏭️  Skip Number
  [bold cyan][7][/bold cyan]  🔄 Reuse Number
  [bold cyan][8][/bold cyan]  📋 Rental Management
  [bold cyan][0][/bold cyan]  🚪 Exit
""" if HAS_RICH else """
  [1] 💰 Check Balance
  [2] 📱 Order Number (get OTP)
  [3] 📩 Check SMS
  [4] ⏳ Wait for OTP (auto-poll)
  [5] ❌ Cancel Order
  [6] ⏭️  Skip Number
  [7] 🔄 Reuse Number
  [8] 📋 Rental Management
  [0] 🚪 Exit
"""


def main():
    """Entry point for the interactive CLI."""
    from dotenv import load_dotenv
    load_dotenv()

    api_key = os.getenv("JUICYSMS_API_KEY", "")

    if not api_key or api_key == "your_api_key_here":
        api_key = _ask("🔑 Enter your JuicySMS API Key")
        if not api_key:
            console.print("  ❌  No API key provided. Exiting.")
            sys.exit(1)

    client = JuicySMSClient(api_key)

    if HAS_RICH:
        console.print(Panel.fit(
            "[bold magenta]JuicySMS OTP Tool[/bold magenta]\n"
            "[dim]All-in-one OTP & SMS verification[/dim]",
            border_style="bright_magenta",
        ))
    else:
        print("\n╔══════════════════════════════╗")
        print("║   JuicySMS OTP Tool          ║")
        print("║   All-in-one SMS verification ║")
        print("╚══════════════════════════════╝\n")

    # Quick balance check on startup
    try:
        balance = client.get_balance()
        console.print(f"  💰 Current balance: [bold green]${balance:.2f}[/bold green]"
                      if HAS_RICH else f"  💰 Current balance: ${balance:.2f}")
    except Exception:
        console.print("  ⚠️  Could not fetch balance (check API key)")

    while True:
        console.rule("Main Menu") if hasattr(console, 'rule') else print("\n" + "─"*50)
        console.print(MENU)
        choice = _ask("Choice", default="0")

        actions = {
            "1": action_balance,
            "2": action_order,
            "3": action_check_sms,
            "4": action_wait_sms,
            "5": action_cancel,
            "6": action_skip,
            "7": action_reuse,
            "8": action_rental_menu,
        }

        if choice == "0":
            console.print("\n  👋  Goodbye!\n")
            break
        elif choice in actions:
            try:
                actions[choice](client)
            except KeyboardInterrupt:
                console.print("\n  (interrupted)")
            except Exception as e:
                console.print(f"\n  ❌  Error: {e}")
        else:
            console.print("  ⚠️  Invalid choice, try again.")


if __name__ == "__main__":
    main()

