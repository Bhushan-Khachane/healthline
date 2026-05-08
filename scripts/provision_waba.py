#!/usr/bin/env python3
"""
WABA Provisioning Script for HealthLine

Usage:
    python scripts/provision_waba.py --name "Clinic Name" --phone "+919876543210"

This script provisions a new WhatsApp Business Account (WABA) for a clinic
via the Meta Business Graph API. It creates:
  1. Business Account (if needed)
  2. WhatsApp Business Account
  3. Phone Number registration
  4. Webhook subscription

Requires:
  - META_APP_ID
  - META_APP_SECRET
  - META_ACCESS_TOKEN (with business_management, whatsapp_business_messaging permissions)

For production, you need Meta BSP (Business Solution Provider) status for fully automated provisioning.
Until then, this script automates as much as possible and generates a manual-setup checklist.
"""

import argparse
import json
import sys

import httpx


def get_argparser():
    parser = argparse.ArgumentParser(description="Provision a WABA for a HealthLine provider")
    parser.add_argument("--name", required=True, help="Business / Clinic name")
    parser.add_argument("--phone", required=True, help="Phone number with country code (e.g. +919876543210)")
    parser.add_argument("--app-id", help="Meta App ID (or set META_APP_ID env)")
    parser.add_argument("--app-secret", help="Meta App Secret (or set META_APP_SECRET env)")
    parser.add_argument("--access-token", help="Meta Access Token (or set META_ACCESS_TOKEN env)")
    parser.add_argument("--webhook-url", default="https://api.healthline.in/webhook/whatsapp", help="Webhook URL")
    parser.add_argument("--verify-token", default="healthline_webhook_verify_token", help="Webhook verify token")
    parser.add_argument("--dry-run", action="store_true", help="Print steps without executing API calls")
    return parser


def get_credentials(args):
    import os
    app_id = args.app_id or os.environ.get("META_APP_ID")
    app_secret = args.app_secret or os.environ.get("META_APP_SECRET")
    access_token = args.access_token or os.environ.get("META_ACCESS_TOKEN")
    return app_id, app_secret, access_token


def print_manual_checklist(name, phone, webhook_url, verify_token):
    print("\n" + "=" * 60)
    print("MANUAL WABA SETUP CHECKLIST")
    print("=" * 60)
    print(f"""
Since you are not a Meta BSP (Business Solution Provider), the remaining
steps must be completed manually via the Meta Developer Portal:

1. Go to https://developers.facebook.com/apps/
2. Create or open your HealthLine app
3. Add 'WhatsApp' product to the app
4. In WhatsApp > Getting Started:
   a. Create a Business Account (or select existing)
   b. Add phone number: {phone}
   c. Verify via OTP
5. Copy the Phone Number ID and paste it into the provider record
6. In WhatsApp > Configuration:
   a. Set webhook URL: {webhook_url}
   b. Set verify token: {verify_token}
   c. Subscribe to 'messages' webhook field
7. Generate a Permanent Access Token:
   a. Go to System Users in Business Settings
   b. Generate token with permissions:
      - whatsapp_business_messaging
      - whatsapp_business_management
      - business_management
   c. Copy the token into the provider record
8. In the HealthLine dashboard:
   a. Create / edit provider: {name}
   b. Paste Phone Number ID, Access Token, and App Secret
   c. Save — WABAManager will start routing messages to this provider

Provider Name: {name}
Phone Number:  {phone}
Webhook URL:   {webhook_url}
""")
    print("=" * 60)


def automated_provision(args, app_id, app_secret, access_token):
    """Attempt automated provisioning via Graph API v19.0."""
    BASE = "https://graph.facebook.com/v19.0"
    headers = {"Authorization": f"Bearer {access_token}"}

    print("\n[1] Creating Business Account...")
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(
            f"{BASE}/{app_id}/businesses",
            headers=headers,
            json={"name": args.name, "vertical": "HEALTHCARE"},
        )
        print(f"    Status: {resp.status_code}")
        if resp.status_code == 200:
            biz = resp.json()
            business_account_id = biz.get("id")
            print(f"    Business Account ID: {business_account_id}")
        else:
            print(f"    Response: {resp.text}")
            business_account_id = None

    print("\n[2] Creating WhatsApp Business Account...")
    if business_account_id:
        resp = client.post(
            f"{BASE}/{business_account_id}/whatsapp_business_accounts",
            headers=headers,
            json={"name": args.name, "timezone_id": "Asia/Kolkata"},
        )
        print(f"    Status: {resp.status_code}")
        if resp.status_code == 200:
            waba = resp.json()
            waba_id = waba.get("id")
            print(f"    WABA ID: {waba_id}")
        else:
            print(f"    Response: {resp.text}")
            waba_id = None
    else:
        waba_id = None

    print("\n[3] Registering Phone Number...")
    if waba_id:
        resp = client.post(
            f"{BASE}/{waba_id}/phone_numbers",
            headers=headers,
            json={"cc": args.phone[:3], "phone_number": args.phone[3:]},
        )
        print(f"    Status: {resp.status_code}")
        if resp.status_code == 200:
            phone = resp.json()
            phone_number_id = phone.get("id")
            print(f"    Phone Number ID: {phone_number_id}")
        else:
            print(f"    Response: {resp.text}")
            phone_number_id = None
    else:
        phone_number_id = None

    print("\n[4] Configuring Webhook...")
    if waba_id:
        resp = client.post(
            f"{BASE}/{waba_id}/subscribed_apps",
            headers=headers,
            json={
                "override_callback_uri": args.webhook_url,
                "verify_token": args.verify_token,
            },
        )
        print(f"    Status: {resp.status_code}")
        print(f"    Response: {resp.text}")

    result = {
        "business_account_id": business_account_id,
        "waba_id": waba_id,
        "phone_number_id": phone_number_id,
        "webhook_url": args.webhook_url,
        "verify_token": args.verify_token,
    }

    print("\n[5] Saving provider record...")
    print(json.dumps(result, indent=2))

    return result


def main():
    parser = get_argparser()
    args = parser.parse_args()

    app_id, app_secret, access_token = get_credentials(args)

    if not all([app_id, app_secret, access_token]):
        print("Error: Missing credentials. Provide --app-id, --app-secret, --access-token or set env vars.")
        sys.exit(1)

    if args.dry_run:
        print("DRY RUN: The following steps would be executed:")
        print_manual_checklist(args.name, args.phone, args.webhook_url, args.verify_token)
        sys.exit(0)

    result = automated_provision(args, app_id, app_secret, access_token)

    if not result.get("phone_number_id"):
        print("\nAutomated provisioning incomplete. Please complete manually:")
        print_manual_checklist(args.name, args.phone, args.webhook_url, args.verify_token)
    else:
        print("\nAutomated provisioning completed successfully!")
        print("Update the provider record in the HealthLine dashboard with:")
        print(f"  Phone Number ID: {result['phone_number_id']}")
        print(f"  WABA ID: {result['waba_id']}")
        print(f"  Access Token: (use the token you provided)")


if __name__ == "__main__":
    main()
