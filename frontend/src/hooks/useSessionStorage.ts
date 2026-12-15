import { useEffect, useState } from "react";

// ==========================================
// SESSION STORAGE HOOK
// ==========================================

export function useSessionStorage<T>(
  key: string,
  defaultValue: T
) {
  const [value, setValue] = useState<T>(() => {
    try {
      const storedValue = sessionStorage.getItem(key);

      return storedValue !== null
        ? (JSON.parse(storedValue) as T)
        : defaultValue;
    } catch {
      return defaultValue;
    }
  });

  useEffect(() => {
    try {
      sessionStorage.setItem(
        key,
        JSON.stringify(value)
      );
    } catch {
      // Storage may be unavailable.
      // Continue using React state.
    }
  }, [key, value]);

  return [value, setValue] as const;
}

// ==========================================
// CONFIGURATION CLEANUP
// ==========================================

export function clearTokenOpsConfiguration(): void {
  const prefixes = [
    "tokenops:playground:",
    "tokenops:knowledge-assistant:",
    "tokenops:agents:",
  ];

  try {
    const keysToRemove: string[] = [];

    for (let i = 0; i < sessionStorage.length; i++) {
      const key = sessionStorage.key(i);

      if (
        key &&
        prefixes.some((prefix) => key.startsWith(prefix))
      ) {
        keysToRemove.push(key);
      }
    }

    for (const key of keysToRemove) {
      sessionStorage.removeItem(key);
    }
  } catch {
    // Storage may be unavailable.
    // Allow logout to continue.
  }
}