import { useCallback, useState } from "react";

/**
 * State for a button / form action that calls the API: `run(fn)` sets `busy`, clears and catches `error`,
 * and resolves to true when `fn` succeeded, false when it threw. `setError` is for errors found before calling.
 */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const run = useCallback(async (fn) => {
    setBusy(true);
    setError(null);
    try {
      await fn();
      return true;
    } catch (err) {
      setError(err);
      return false;
    } finally {
      setBusy(false);
    }
  }, []);

  return { run, busy, error, setError };
}
