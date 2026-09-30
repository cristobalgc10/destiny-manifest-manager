import { test } from 'node:test';
import { deepStrictEqual, strictEqual } from 'node:assert';
import { socketOptions, socketGroups, initialSelections, selectedPlugs, investmentTotals, configuredStats, interpolate } from '../src/lib/item-perk-selection.js';

test('weapon groups follow Manifest categories without relying on item hashes', () => {
  const socket = (index, category_hash, role) => ({ index, category_hash,
    plug_category_identifiers: [role], initial: { hash: String(index + 10) } });
  const item = { hash: 'another-weapon', item_type_code: 3,
    socket_categories: [
      { hash: 'intrinsic', name: 'Rasgos intrínsecos', style: 6 },
      { hash: 'perks', name: 'Ventajas de arma', style: 1 },
      { hash: 'cosmetic', name: 'Cosméticos', style: 2 },
      { hash: 'mods', name: 'Modificadores', style: 2 }
    ],
    sockets: [socket(0, 'intrinsic', 'intrinsics'), socket(1, 'perks', 'barrels'),
      socket(2, 'perks', 'v400.plugs.weapons.masterworks.trackers'),
      socket(3, 'cosmetic', 'shaders'), socket(4, 'mods', 'v400.empty.exotic.masterwork'),
      socket(5, 'mods', 'v400.plugs.weapons.masterworks')] };
  const groups = socketGroups(item);
  deepStrictEqual(groups.primary.sockets.map((entry) => entry.index), [0, 1, 4]);
  deepStrictEqual(groups.secondary.flatMap((group) => group.sockets.map((entry) => entry.index)), [2, 3, 5]);
});

test('armor and Ghost default to largest real socket category; materials have none', () => {
  const make = (index, category_hash) => ({ index, category_hash, initial: { hash: String(index + 20) } });
  for (const item_type_code of [2, 24]) {
    const item = { item_type_code, socket_categories: [
      { hash: 'cosmetic', name: 'Cosméticos', style: 2 },
      { hash: 'mods', name: 'Modificadores', style: 2 }
    ], sockets: [make(0, 'cosmetic'), make(1, 'mods'), make(2, 'mods')] };
    strictEqual(socketGroups(item).primary.name, 'Modificadores');
  }
  strictEqual(socketGroups({ sockets: [] }).primary, null);
  deepStrictEqual(socketGroups({ sockets: [
    { index: 0, initial: { hash: 'a' } },
    { index: 1, default_visible: false, initial: { hash: 'b' } }
  ] }).primary.sockets.map((socket) => socket.index), [0]);
});

test('one option per socket remains selected while contributions from other sockets accumulate', () => {
  const sockets = [
    { index: 1, initial: { hash: 'a', investment_stats: [{ stat_hash: 'handling', value: -5 }] },
      reusable: [{ hash: 'b', investment_stats: [{ stat_hash: 'handling', value: 8 }] }] },
    { index: 4, initial: { hash: 'c', investment_stats: [{ stat_hash: 'handling', value: 15 }] },
      reusable: [{ hash: 'c', investment_stats: [] }] }
  ];
  deepStrictEqual(socketOptions(sockets[1]).map(({ hash }) => hash), ['c']);
  const initial = initialSelections(sockets);
  strictEqual(investmentTotals(selectedPlugs(sockets, initial).map(({ plug }) => plug)).get('handling'), 10);
  const changed = { ...initial, 1: 'b' };
  deepStrictEqual(selectedPlugs(sockets, changed).map(({ plug }) => plug.hash), ['b', 'c']);
  strictEqual(investmentTotals(selectedPlugs(sockets, changed).map(({ plug }) => plug)).get('handling'), 23);
});

test('conditional investment values are excluded from unconditional totals', () => {
  const totals = investmentTotals([{ investment_stats: [
    { stat_hash: 'magazine', value: 20, conditional: false },
    { stat_hash: 'magazine', value: 30, conditional: true }
  ] }]);
  strictEqual(totals.get('magazine'), 20);
});

test('random sockets start unselected and preserve one choice per socket', () => {
  const sockets = [
    { index: 0, initial: { hash: 'intrinsic' }, reusable: [{ hash: 'intrinsic' }] },
    { index: 1, initial: null, randomized: [{ hash: 'barrel-a' }, { hash: 'barrel-b' }] },
    { index: 2, initial: null, randomized: [{ hash: 'mag-a' }] }
  ];
  const initial = initialSelections(sockets);
  deepStrictEqual(initial, { 0: 'intrinsic', 1: null, 2: null });
  deepStrictEqual(selectedPlugs(sockets, initial).map(({ plug }) => plug.hash), ['intrinsic']);
  deepStrictEqual(selectedPlugs(sockets, { ...initial, 1: 'barrel-b', 2: 'mag-a' })
    .map(({ plug }) => plug.hash), ['intrinsic', 'barrel-b', 'mag-a']);
});

test('configurator sums selected plugs before applying Manifest display interpolation', () => {
  const item = {
    stats: [{ hash: 'handling', value: 55 }, { hash: 'magazine', value: 49 }],
    investment_stats: [{ stat_hash: 'handling', value: 55 }, { stat_hash: 'magazine', value: 29 }],
    stat_group: { scaled_stats: [
      { stat_hash: 'handling', maximum_value: 100, display_as_numeric: false,
        points: [{ value: 0, weight: 0 }, { value: 100, weight: 100 }] },
      { stat_hash: 'magazine', maximum_value: 100, display_as_numeric: true,
        points: [{ value: 20, weight: 46 }, { value: 29, weight: 49 }, { value: 39, weight: 52 }] }
    ] }
  };
  const sockets = [
    { index: 0, initial: { hash: 'fixed', investment_stats: [{ stat_hash: 'handling', value: 5 }] },
      reusable: [{ hash: 'alternate', investment_stats: [{ stat_hash: 'handling', value: 10 }] }] },
    { index: 1, initial: null, randomized: [{ hash: 'barrel', investment_stats: [{ stat_hash: 'handling', value: 10 }] }] },
    { index: 2, initial: null, randomized: [{ hash: 'mag', investment_stats: [{ stat_hash: 'magazine', value: 10 }] }] }
  ];
  deepStrictEqual(configuredStats(item, sockets, initialSelections(sockets)).map((stat) => stat.configured_value), [55, 49]);
  const values = configuredStats(item, sockets, { 0: 'alternate', 1: 'barrel', 2: 'mag' });
  deepStrictEqual(values.map((stat) => [stat.configured_value, stat.change]), [[70, 15], [52, 3]]);
  strictEqual(interpolate([{ value: 0, weight: 0 }, { value: 100, weight: 100 }], 120), 100);
});

test('configurator leaves unknown transformations unchanged', () => {
  const item = { stats: [{ hash: 'x', value: 17 }], investment_stats: [{ stat_hash: 'x', value: 17 }],
    stat_group: { scaled_stats: [{ stat_hash: 'other', points: [{ value: 0, weight: 0 }, { value: 100, weight: 100 }] }] } };
  const sockets = [{ index: 0, initial: null, randomized: [{ hash: 'plug', investment_stats: [{ stat_hash: 'x', value: 10 }] }] }];
  deepStrictEqual(configuredStats(item, sockets, { 0: 'plug' }).map((stat) => [stat.configured_value, stat.change]), [[17, null]]);
});
