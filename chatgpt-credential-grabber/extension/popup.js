const tokenDot     = document.getElementById("tokenDot");
const cookieDot    = document.getElementById("cookieDot");
const tokenPreview = document.getElementById("tokenPreview");
const cookiePreview= document.getElementById("cookiePreview");
const saveBtn      = document.getElementById("saveBtn");
const clearBtn     = document.getElementById("clearBtn");
const message      = document.getElementById("message");

function updateUI(data) {
  const { bearerToken, cookieString } = data;

  if (bearerToken) {
    tokenDot.className = "dot ready";
    tokenPreview.textContent = bearerToken.slice(0, 24) + "...";
  } else {
    tokenDot.className = "dot waiting";
    tokenPreview.textContent = "not captured";
  }

  if (cookieString) {
    cookieDot.className = "dot ready";
    cookiePreview.textContent = cookieString.slice(0, 24) + "...";
  } else {
    cookieDot.className = "dot waiting";
    cookiePreview.textContent = "not captured";
  }

  saveBtn.disabled = !(bearerToken && cookieString);
}

// Load current state on popup open
chrome.storage.local.get(["bearerToken", "cookieString"], updateUI);

// Save button — POST to local Python receiver
saveBtn.addEventListener("click", async () => {
  message.textContent = "";
  message.className = "message";

  const data = await chrome.storage.local.get(["bearerToken", "cookieString"]);

  try {
    const resp = await fetch("http://localhost:7842/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        token:   data.bearerToken,
        cookies: data.cookieString,
      }),
    });

    if (resp.ok) {
      message.textContent = "✓ Saved to token.txt and cookies.txt";
      message.className = "message success";
    } else {
      throw new Error(`Server returned ${resp.status}`);
    }
  } catch (e) {
    message.textContent = "✗ Could not reach receiver. Is it running?";
    message.className = "message error";
  }
});

// Clear button
clearBtn.addEventListener("click", () => {
  chrome.storage.local.remove(["bearerToken", "cookieString"], () => {
    updateUI({});
    message.textContent = "Cleared.";
    message.className = "message";
  });
});
