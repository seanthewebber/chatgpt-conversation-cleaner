// Intercept requests to the conversations endpoint to capture the Bearer token
chrome.webRequest.onBeforeSendHeaders.addListener(
  (details) => {
    const authHeader = details.requestHeaders?.find(
      (h) => h.name.toLowerCase() === "authorization"
    );
    const cookieHeader = details.requestHeaders?.find(
      (h) => h.name.toLowerCase() === "cookie"
    );

    if (authHeader) {
      chrome.storage.local.set({ bearerToken: authHeader.value });
    }
    if (cookieHeader) {
      chrome.storage.local.set({ cookieString: cookieHeader.value });
    }
  },
  { urls: ["https://chatgpt.com/backend-api/conversations*"] },
  ["requestHeaders"]
);
