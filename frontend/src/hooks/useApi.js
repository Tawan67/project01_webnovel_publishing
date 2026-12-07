import { useEffect, useEffectEvent, useState } from "react";

/**
 * Runs `load()` (a function returning a promise) whenever `key` changes, e.g. `novel:12`.
 * Returns { data, error, loading, reload }.
 */
export function useApi(load, key) {
  const [version, setVersion] = useState(0);
  const [result, setResult] = useState({ request: null, data: null, error: null });
  const request = `${key}#${version}`;
  const fetchData = useEffectEvent(() => load());

  useEffect(() => {
    let cancelled = false;
    fetchData()
      .then((data) => !cancelled && setResult({ request, data, error: null }))
      .catch((error) => !cancelled && setResult({ request, data: null, error }));
    return () => {
      cancelled = true;
    };
  }, [request]);

  const current = result.request === request;
  return {
    data: current ? result.data : null,
    error: current ? result.error : null,
    loading: !current,
    reload: () => setVersion((v) => v + 1),
  };
}
