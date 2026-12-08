import { useEffect } from "react";

/**
 * While `active`, closing or reloading the tab asks the browser's own "Leave site?" question.
 * In-app links are not blocked (BrowserRouter has no blocker); unsaved work is kept with sessionDrafts instead.
 */
export function useUnsavedWarning(active) {
  useEffect(() => {
    if (!active) return undefined;
    const warn = (event) => {
      event.preventDefault();
      event.returnValue = ""; // older browsers need this to show the dialog
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [active]);
}
