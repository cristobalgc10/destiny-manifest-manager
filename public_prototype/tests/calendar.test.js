import test from 'node:test';
import assert from 'node:assert/strict';
import { monthCells, shiftMonth } from '../src/lib/calendar-data.js';

test('month grid starts on Monday and includes all September days', () => {
  const cells = monthCells('2026-09');
  assert.equal(cells[0], null);
  assert.equal(cells[1], '2026-09-01');
  assert.equal(cells.filter(Boolean).length, 30);
});

test('month navigation crosses year without changing UTC dates', () => {
  assert.equal(shiftMonth('2026-12', 1), '2027-01');
  assert.equal(shiftMonth('2026-01', -1), '2025-12');
});
