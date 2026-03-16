"""
ChatGPT Conversation Cleaner
=============================
Queries all conversations in a ChatGPT account, inspects the first user message
of each, and deletes any conversation whose opening message contains:
  - "fix any grammatical errors in the text"
  - "make the text clearer to the reader"

Requirements:
  pip install requests

Usage:
  1. Get your cookies and Bearer token from Chrome DevTools (see below).
  2. Save cookies to a file:
       - Create cookies.txt in the same folder as this script
       - Paste the full cookie string into it and save
  3. Run:
       python chatgpt_conversation_cleaner.py --cookies-file cookies.txt --token "Bearer eyJ..."
     Or pass cookies inline (not recommended on Windows CMD):
       python chatgpt_conversation_cleaner.py --cookies "COOKIE_STRING" --token "Bearer eyJ..."
  4. Add --dry-run to preview without deleting.

How to get your cookies and token:
  COOKIES:
    1. Open https://chatgpt.com in Chrome, logged in.
    2. DevTools (F12) -> Network tab -> Refresh (F5).
    3. Click the first request to chatgpt.com.
    4. Under "Request Headers", copy the full value of the "cookie:" header.
    5. Paste into cookies.txt and save.

  TOKEN:
    1. In the Network tab filter box, type: conversations
    2. Click the request to backend-api/conversations
    3. Under "Request Headers", copy the value of the "authorization:" header.
       It starts with: Bearer eyJ...
"""

import argparse
import json
import os
import sys
import time
import requests

# ── Configuration ─────────────────────────────────────────────────────────────

BASE_URL  = "https://chatgpt.com/backend-api"
PAGE_SIZE = 100
DRY_RUN   = False



# ── Helpers ───────────────────────────────────────────────────────────────────

def parse_cookie_string(cookie_str: str) -> dict:
    """Parse a raw cookie header string into a dict."""
    cookies = {}
    for part in cookie_str.split(";"):
        part = part.strip()
        if "=" in part:
            k, v = part.split("=", 1)
            cookies[k.strip()] = v.strip()
    return cookies


def build_session(cookie_str: str) -> requests.Session:
    """Build a requests Session with all browser cookies and headers."""
    cookies = parse_cookie_string(cookie_str)
    session = requests.Session()
    session.cookies.update(cookies)
    session.headers.update({
        "accept": "application/json",
        "accept-language": "en-US,en;q=0.9",
        "content-type": "application/json",
        "referer": "https://chatgpt.com/",
        "origin": "https://chatgpt.com",
        "sec-ch-ua": '"Not:A-Brand";v="99", "Google Chrome";v="145", "Chromium";v="145"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/145.0.0.0 Safari/537.36"
        ),
    })
    return session


def get_access_token(session: requests.Session, token_override: str = None) -> str:
    """
    Return the Bearer access token.
    If token_override is provided (copied from DevTools), use it directly.
    """
    if token_override:
        # Strip "Bearer " prefix if the user included it
        token = token_override.strip()
        if token.lower().startswith("bearer "):
            token = token[7:].strip()
        return token

    sys.exit(
        "ERROR: Could not obtain access token.\n\n"
        "Please provide it via --token:\n"
        "  1. Open chatgpt.com in Chrome -> DevTools (F12) -> Network tab.\n"
        "  2. Filter by: conversations\n"
        "  3. Click the request -> Request Headers -> copy the 'authorization:' value.\n"
        "  4. Run: python chatgpt_conversation_cleaner.py --cookies \"...\" --token \"Bearer eyJ...\"\n"
    )


# ── API calls ─────────────────────────────────────────────────────────────────

def fetch_all_conversations(session: requests.Session) -> list:
    conversations = []
    offset = 0

    print("Fetching conversation list...")
    while True:
        resp = session.get(
            f"{BASE_URL}/conversations",
            params={"offset": offset, "limit": PAGE_SIZE, "order": "updated"},
            timeout=30,
        )
        resp.raise_for_status()
        data  = resp.json()
        items = data.get("items", [])
        conversations.extend(items)
        total = data.get("total", 0)
        print(f"  Fetched {len(conversations)}/{total} conversations...", end="\r")

        if len(conversations) >= total or not items:
            break
        offset += PAGE_SIZE
        time.sleep(0.3)

    print(f"\nTotal conversations found: {len(conversations)}")
    return conversations


def get_first_user_message(session: requests.Session, conv_id: str):
    for attempt in range(3):
        try:
            resp = session.get(f"{BASE_URL}/conversation/{conv_id}", timeout=60)
            break
        except requests.exceptions.ReadTimeout:
            if attempt < 2:
                wait = (attempt + 1) * 10
                print(f"\n  [TIMEOUT] Retrying in {wait}s...", end="\r")
                time.sleep(wait)
            else:
                return None
    if resp.status_code != 200:
        return None
    mapping = resp.json().get("mapping", {})

    user_messages = []
    for node in mapping.values():
        msg = node.get("message")
        if not msg:
            continue
        if msg.get("author", {}).get("role") != "user":
            continue
        parts = msg.get("content", {}).get("parts", [])
        text  = " ".join(p for p in parts if isinstance(p, str)).strip()
        if text:
            user_messages.append((msg.get("create_time") or 0, text))

    if not user_messages:
        return None
    user_messages.sort(key=lambda x: x[0])
    return user_messages[0][1]


def should_delete(first_message: str, phrases: list) -> bool:
    lower = first_message.lower()
    return any(phrase in lower for phrase in phrases)


def delete_conversation(session: requests.Session, conv_id: str) -> bool:
    resp = session.patch(
        f"{BASE_URL}/conversation/{conv_id}",
        json={"is_visible": False},
        timeout=30,
    )
    return resp.status_code == 200


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Delete ChatGPT conversations whose first message matches trigger phrases."
    )
    parser.add_argument(
        "--cookies",
        default=os.environ.get("CHATGPT_COOKIES"),
        help="Full cookie header string copied from DevTools (or set CHATGPT_COOKIES env var).",
    )
    parser.add_argument(
        "--cookies-file",
        default=None,
        help="Path to a text file containing the full cookie string (recommended on Windows).",
    )
    parser.add_argument(
        "--token",
        default=os.environ.get("CHATGPT_TOKEN"),
        help="Bearer token from DevTools authorization header (or set CHATGPT_TOKEN env var).",
    )
    parser.add_argument(
        "--token-file",
        default=None,
        help="Path to a text file containing the Bearer token (e.g. token.txt from receiver.py).",
    )
    parser.add_argument(
        "--phrase",
        action="append",
        dest="phrases",
        metavar="PHRASE",
        help=(
            "Trigger phrase to match against the first message (case-insensitive). "
            "Can be specified multiple times. "
            "Defaults to the two built-in phrases if not provided."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview which conversations would be deleted without actually deleting.",
    )
    parser.add_argument(
        "--matches-file",
        default="matches.json",
        help="File to save/resume matches from (default: matches.json).",
    )
    parser.add_argument(
        "--delete-from-file",
        action="store_true",
        help="Skip inspection and delete conversations listed in --matches-file.",
    )
    args = parser.parse_args()

    # delete-from-file mode: skip inspection entirely, just delete from saved matches
    if args.delete_from_file:
        matches_file = args.matches_file
        if not os.path.exists(matches_file):
            sys.exit(f"ERROR: Matches file not found: {matches_file}\nRun without --delete-from-file first to generate it.")
        with open(matches_file, "r", encoding="utf-8") as f:
            to_delete = json.load(f)
        print(f"Loaded {len(to_delete)} matches from {matches_file}.")

        if not to_delete:
            print("Nothing to delete.")
            return

        # Need session for deletion
        cookie_str = None
        if args.cookies_file:
            with open(args.cookies_file, "r", encoding="utf-8") as f:
                cookie_str = f.read().strip()
        elif args.cookies:
            cookie_str = args.cookies
        else:
            sys.exit("ERROR: --cookies or --cookies-file required for deletion.")

        session = build_session(cookie_str)
        token_val = args.token
        if args.token_file:
            with open(args.token_file, "r", encoding="utf-8") as tf:
                token_val = tf.read().strip()
        access_token = get_access_token(session, token_val)
        session.headers.update({"Authorization": f"Bearer {access_token}"})

        answer = input(f"\nProceed with deleting {len(to_delete)} conversation(s)? [yes/no]: ").strip().lower()
        if answer not in ("yes", "y"):
            print("Aborted.")
            return

        deleted = 0
        errors = []
        for item in to_delete:
            conv_id    = item["id"]
            conv_title = item["title"]
            success = delete_conversation(session, conv_id)
            if success:
                print(f"  [DELETED] \"{conv_title[:70]}\"")
                deleted += 1
            else:
                print(f"  [FAILED]  \"{conv_title[:70]}\"  (id={conv_id})")
                errors.append(conv_id)
            time.sleep(0.3)

        print(f"\n{'-'*60}")
        print(f"Done. {deleted} deleted, {len(errors)} failed.")
        if errors:
            print("Failed IDs:", errors)
        return

    # Load cookies from file if provided (recommended on Windows to avoid shell escaping issues)
    cookie_str = None
    if args.cookies_file:
        try:
            with open(args.cookies_file, "r", encoding="utf-8") as f:
                cookie_str = f.read().strip()
            print(f"Loaded cookies from {args.cookies_file} ({len(cookie_str)} chars).")
        except FileNotFoundError:
            sys.exit(f"ERROR: Cookie file not found: {args.cookies_file}")
    elif args.cookies:
        cookie_str = args.cookies
    else:
        sys.exit(
            "ERROR: No cookies provided.\n\n"
            "Recommended on Windows:\n"
            "  1. Paste your cookie string into a file called cookies.txt\n"
            "  2. Run: python chatgpt_conversation_cleaner.py --cookies-file cookies.txt --token \"Bearer eyJ...\"\n\n"
            "To get your cookies:\n"
            "  DevTools (F12) -> Network -> Refresh -> first request -> copy the 'cookie:' header value.\n"
        )

    if not args.phrases:
        sys.exit("ERROR: No phrases provided. Use --phrase \"your phrase\" to specify at least one.")
    phrases = args.phrases
    print(f"Trigger phrases ({len(phrases)}):")
    for p in phrases:
        print(f"  - \"{p}\"")
    print()

    dry_run = args.dry_run or DRY_RUN
    if dry_run:
        print("WARNING: DRY-RUN mode -- no conversations will actually be deleted.\n")

    # 1. Build session with all browser cookies
    print("Building session...")
    session = build_session(cookie_str)

    # 2. Get access token
    print("Getting access token...")
    access_token = get_access_token(session, args.token)
    session.headers.update({"Authorization": f"Bearer {access_token}"})
    print(f"Access token obtained ({len(access_token)} chars).\n")

    # 3. Fetch all conversations
    conversations = fetch_all_conversations(session)

    # 4. Inspect first message of each conversation
    to_delete = []
    errors    = []

    print("\nInspecting conversations...")
    for i, conv in enumerate(conversations, 1):
        conv_id    = conv["id"]
        conv_title = conv.get("title", "(no title)")

        first_msg = get_first_user_message(session, conv_id)
        if first_msg is None:
            continue

        if should_delete(first_msg, phrases):
            match = {"id": conv_id, "title": conv_title, "first_msg": first_msg}
            to_delete.append(match)
            with open(args.matches_file, "w", encoding="utf-8") as mf:
                json.dump(to_delete, mf, indent=2, ensure_ascii=False)
            print(f"  [MATCH] \"{conv_title[:60]}\"")
            print(f"          First msg: \"{first_msg[:100]}\"")

        if i % 10 == 0:
            time.sleep(3)
        else:
            time.sleep(0.5)

    print(f"\n{'-'*60}")
    print(f"Conversations matched for deletion: {len(to_delete)}")

    if not to_delete:
        print("Nothing to delete. Done.")
        return

    # 5. Confirm (unless dry-run)
    if not dry_run:
        answer = input(
            f"\nProceed with deleting {len(to_delete)} conversation(s)? [yes/no]: "
        ).strip().lower()
        if answer not in ("yes", "y"):
            print("Aborted.")
            return

    # 6. Delete
    deleted = 0
    for item in to_delete:
        conv_id    = item["id"]
        conv_title = item["title"]
        if dry_run:
            print(f"  [DRY-RUN] Would delete: \"{conv_title[:70]}\"")
            deleted += 1
        else:
            success = delete_conversation(session, conv_id)
            if success:
                print(f"  [DELETED] \"{conv_title[:70]}\"")
                deleted += 1
            else:
                print(f"  [FAILED]  \"{conv_title[:70]}\"  (id={conv_id})")
                errors.append(conv_id)
            time.sleep(0.3)

    print(f"\n{'-'*60}")
    if dry_run:
        print(f"Dry-run complete. {deleted} conversation(s) would be deleted.")
    else:
        print(f"Done. {deleted} deleted, {len(errors)} failed.")
        if errors:
            print("Failed IDs:", errors)


if __name__ == "__main__":
    main()
