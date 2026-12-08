// Unsaved work kept in this browser tab only (sessionStorage): it survives leaving the page and
// reloading, and is gone when the tab is closed or the user signs out (req_004, req_005).
const PREFIX = "draft:";

export function readDraft(key) {
  try {
    const raw = sessionStorage.getItem(PREFIX + key);
    return raw === null ? null : JSON.parse(raw);
  } catch {
    return null; // storage blocked or a broken value: behave as if nothing was saved
  }
}

export function saveDraft(key, value) {
  try {
    sessionStorage.setItem(PREFIX + key, JSON.stringify(value));
  } catch {
    // storage full or blocked: the "Leave site?" warning still protects the work
  }
}

export function clearDraft(key) {
  try {
    sessionStorage.removeItem(PREFIX + key);
  } catch {
    // nothing to clear
  }
}

/** On sign-out: nothing typed by this user stays in the tab. */
export function clearAllDrafts() {
  try {
    Object.keys(sessionStorage).filter((key) => key.startsWith(PREFIX)).forEach((key) => sessionStorage.removeItem(key));
  } catch {
    // nothing to clear
  }
}
