import test from 'node:test';
import assert from 'node:assert/strict';
import { filterVendors, vendors } from '../src/lib/vendors.js';

test('vendor search uses the selected language and ignores accents', () => {
  assert.equal(filterVendors('es', 'ultima ciudad').length, 2);
  assert.deepEqual(filterVendors('en', 'zavala').map((vendor) => vendor.hash), [69482069]);
  assert.equal(filterVendors('en', 'comandante').length, 0);
});

test('vendor samples are explicitly static and never claim current stock or location', () => {
  assert.equal(vendors.length, 3);
  assert.ok(vendors.every((vendor) => vendor.possibleItems.length > 0));
  assert.ok(vendors.every((vendor) => !Object.hasOwn(vendor, 'currentItems') && !Object.hasOwn(vendor, 'currentLocation')));
});
