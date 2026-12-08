import { useEffect, useState } from "react";

/**
 * True while the page is being scrolled down (past `offset` px); false again as soon as it is scrolled up
 * by more than `threshold` px or is back near the top. Always false while `active` is false.
 * Used by the site header on the reader page (req_006).
 */
export function useHideOnScroll(active, { offset = 64, threshold = 8 } = {}) {
  const [hidden, setHidden] = useState(false);

  useEffect(() => {
    if (!active) return undefined;
    let lastY = window.scrollY;
    const onScroll = () => {
      const y = window.scrollY;
      if (y <= offset) setHidden(false);
      else if (y > lastY + threshold) setHidden(true);
      else if (y < lastY - threshold) setHidden(false);
      else return; // small moves add up until they pass the threshold
      lastY = y;
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [active, offset, threshold]);

  return active && hidden;
}
