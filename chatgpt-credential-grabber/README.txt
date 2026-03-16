ChatGPT Credential Grabber
==========================

Automatically captures cookies and Bearer token from chatgpt.com and saves
them to cookies.txt and token.txt — no manual DevTools fumbling required.


SETUP (one time)
----------------

1. Load the Chrome extension:
   a. Open Chrome -> go to chrome://extensions
   b. Enable "Developer mode" (top right toggle)
   c. Click "Load unpacked"
   d. Select the "extension" folder inside this directory

2. Pin the extension to your toolbar for easy access
   (click the puzzle piece icon -> pin "ChatGPT Credential Grabber")


USAGE (each time you need fresh credentials)
--------------------------------------------

1. Open a terminal in the same folder as this README and run:

     python receiver.py

2. Visit https://chatgpt.com (stay logged in, let the page fully load)

3. Click the extension icon in your toolbar
   - You should see green dots next to "Bearer Token" and "Cookies"
   - If dots are yellow, scroll the ChatGPT sidebar to trigger a request

4. Click "Save to files"
   - token.txt and cookies.txt are saved to the folder where receiver.py is running

5. Press Ctrl+C in the terminal to stop the receiver

6. Run the cleaner script:

     python chatgpt_conversation_cleaner.py --cookies-file cookies.txt --token-file token.txt --dry-run


NOTES
-----
- Credentials expire after a few hours (Cloudflare cookies expire fastest)
- Re-run the capture process if you get 401 errors
- The receiver only accepts connections from localhost — it is not exposed
  to the network
