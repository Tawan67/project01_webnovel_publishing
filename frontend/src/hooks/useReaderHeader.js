import { useEffect } from "react";
import { useOutletContext } from "react-router";

/**
 * Called by the reader page: while it is open, the site header (Layout) shows a "Novel info" button for
 * this novel and hides itself while the reader scrolls down (req_006).
 */
export function useReaderHeader(novelId) {
  const { setReaderNovelId } = useOutletContext() ?? {};

  useEffect(() => {
    if (setReaderNovelId && novelId != null) setReaderNovelId(novelId);
  }, [setReaderNovelId, novelId]);

  // Cleared only when the reader page closes, not while the next chapter loads (no header flicker).
  useEffect(() => () => setReaderNovelId?.(null), [setReaderNovelId]);
}
