import { useEffect, useState } from 'react';

// useState that survives reloads: the value is kept in the browser's
// localStorage under "ufahouse.<key>". Wall finishes use the same prefix
// (materials/wallFinishes.ts).
export const usePersistentState = <T extends string>(
  key: string,
  initial: T,
  allowed: readonly T[]
) => {
  const storageKey = `ufahouse.${key}`;
  const [value, setValue] = useState<T>(() => {
    const saved = localStorage.getItem(storageKey) as T | null;
    return saved && allowed.includes(saved) ? saved : initial;
  });

  useEffect(() => {
    localStorage.setItem(storageKey, value);
  }, [storageKey, value]);

  return [value, setValue] as const;
};
