import { cleanupTestData } from "./session.js";

// Remove the @e2e.test users / novels the tests created, so a local database stays clean.
export default function globalTeardown() {
  if (process.env.E2E_KEEP_DATA) return;
  console.log(cleanupTestData());
}
