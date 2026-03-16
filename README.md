# chatgpt-conversation-cleaner

> Bulk-delete ChatGPT conversations whose opening message matches phrases you define.

---

## Why

ChatGPT saves every conversation to your account. Over time, low-value chats like one-off grammar fixes, quick text rewrites, and throwaway translations accumulate into thousands of entries you never need again. This tool lets you define the phrases you used to kick off those conversations and delete all of them in one run.

### A note on data privacy

Before running this tool, consider turning off **Improve the model for everyone** in ChatGPT's settings:

> Settings → Data Controls → toggle off **"Improve the model for everyone"**

> *Allow your content to be used to train our models, which makes ChatGPT better for you and everyone who uses it. We take steps to protect your privacy.*

Disabling this prevents your past and future conversations from being used in model training. It is independent of this tool but worth doing first.

---

## Project structure

```
chatgpt-conversation-cleaner/
├── chatgpt_conversation_cleaner.py   # Main script
├── chatgpt-credential-grabber/
│   ├── receiver.py                   # Local HTTP server that saves credentials to files
│   ├── README.txt
│   └── extension/                    # Chrome extension (load unpacked)
│       ├── manifest.json
│       ├── background.js
│       ├── popup.html
│       └── popup.js
```

---

## Requirements

```
pip install requests
```

Python 3.10+ required.

---

## Getting credentials

Authenticating with ChatGPT's internal API requires two things from your browser session: a **cookie string** and a **Bearer token**. Both expire after a few hours.

### Option A — Chrome extension (recommended)

The included extension captures credentials automatically so you never have to touch DevTools.

1. Open `chrome://extensions`, enable **Developer mode**, click **Load unpacked**, and select the `extension/` folder.
2. Pin the extension to your toolbar.
3. In your terminal, `cd` to the project folder and run:
   ```
   python chatgpt-credential-grabber/receiver.py
   ```
4. Visit [chatgpt.com](https://chatgpt.com) while logged in and let the page load.
5. Click the extension icon. Both status dots should be green.
6. Click **Save to files**. `cookies.txt` and `token.txt` are written to the current directory.
7. Press `Ctrl+C` to stop the receiver.

### Option B — DevTools manually

**Cookies:**
1. Open [chatgpt.com](https://chatgpt.com), open DevTools (F12), go to the Network tab, and refresh.
2. Click the first request, go to Request Headers, and copy the full `cookie:` value.
3. Paste it into `cookies.txt` as a single line with no quotes.

**Token:**
1. In the Network filter box type `conversations`.
2. Click that request, go to Request Headers, and copy the `authorization:` value.
3. Paste it into `token.txt` as a single line with no quotes, including the `Bearer ` prefix.

> **Windows users:** save both values to `.txt` files rather than passing them on the command line. CMD and PowerShell both mangle long strings containing `%`, `$`, and other special characters.

---

## Usage

```
python chatgpt_conversation_cleaner.py \
  --cookies-file cookies.txt \
  --token-file token.txt \
  --phrase "your trigger phrase" \
  [--phrase "another phrase"] \
  [--dry-run]
```

| Flag | Description |
|---|---|
| `--cookies-file` | Path to cookies.txt |
| `--token-file` | Path to token.txt |
| `--cookies` | Cookie string inline (not recommended on Windows) |
| `--token` | Bearer token inline |
| `--phrase` | Phrase to match against the first message. Repeatable. |
| `--dry-run` | Preview matches without deleting anything |
| `--matches-file` | Path for the match list (default: `matches.json`) |
| `--delete-from-file` | Skip inspection and delete from a saved `matches.json` |

### Crash recovery

Matches are written to `matches.json` immediately as they are found. If the script crashes partway through a large account, resume deletion without re-inspecting everything:

```
python chatgpt_conversation_cleaner.py \
  --cookies-file cookies.txt \
  --token-file token.txt \
  --delete-from-file
```

---

## Example run

```
$ python chatgpt_conversation_cleaner.py \
    --cookies-file cookies.txt \
    --token-file token.txt \
    --phrase "fix any grammatical errors in the text" \
    --phrase "make the text clearer to the reader"

Trigger phrases (2):
  - "fix any grammatical errors in the text"
  - "make the text clearer to the reader"

Loaded cookies from cookies.txt (4721 chars).
Building session...
Getting access token...
Access token obtained (1971 chars).

Fetching conversation list...
  Fetched 3813/3813 conversations...
Total conversations found: 3813

Inspecting conversations...
  [MATCH] "Lorem Ipsum Dolor"
          First msg: "Fix any grammatical errors in the text:

"Lorem ipsum dolor sit amet, consectetur adipiscing elit.""
  [MATCH] "Consectetur Adipiscing"
          First msg: "Fix any grammatical errors in the text:

Lorem ipsum dolor sit amet, consectetur adipiscing elit, se"
  [MATCH] "Sed Do Eiusmod"
          First msg: "Fix any grammatical errors in the text:

"Ut enim ad minim veniam, quis nostrud exercitation ullamco"

------------------------------------------------------------
Conversations matched for deletion: 3

Proceed with deleting 3 conversation(s)? [yes/no]: yes
  [DELETED] "Lorem Ipsum Dolor"
  [DELETED] "Consectetur Adipiscing"
  [DELETED] "Sed Do Eiusmod"
  ...

------------------------------------------------------------
Done. 3 deleted, 0 failed.
```

---

## Notes

- Credentials expire after a few hours. Cloudflare cookies (`cf_clearance`, `__cf_bm`) are the shortest-lived. Re-capture if you get 401 errors.
- Phrase matching is case-insensitive substring matching. The phrase `"fix any grammatical"` will match `"Fix any grammatical errors in the text: ..."`.
- Deletion is a soft-delete (`is_visible: false`), the same operation ChatGPT performs when you delete a conversation from the UI.
- This tool uses ChatGPT's internal backend API which is not publicly documented and may change without notice.

---

## License

MIT
