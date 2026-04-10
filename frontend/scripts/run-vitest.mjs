import { webcrypto } from 'node:crypto';

if (!globalThis.crypto) {
  Object.defineProperty(globalThis, 'crypto', {
    value: webcrypto,
    configurable: true,
  });
}

process.argv = ['node', 'vitest', ...process.argv.slice(2)];
await import('../node_modules/vitest/vitest.mjs');
