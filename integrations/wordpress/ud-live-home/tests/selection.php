<?php
require_once __DIR__ . '/../includes/selection.php';

function check($condition, $message) {
    if (!$condition) {
        fwrite(STDERR, "FAIL: $message\n");
        exit(1);
    }
}

$now = new DateTimeImmutable('2026-09-28T18:00:00Z');
$reward = ['item_hash' => '88', 'name' => 'Recompensa', 'scope' => 'account',
    'icon' => 'https://www.bungie.net/common/reward.png'];
$activity = static function ($hash, $end, $current = true) use ($reward) {
    return ['hash' => $hash, 'name' => "Actividad $hash", 'source' => 'milestones',
        'scope' => 'public', 'current_cycle' => $current, 'reset_day' => '2026-09-28',
        'observed_at' => '2026-09-28T17:01:00Z', 'freshness' => 'observed_unconfirmed',
        'end_date' => $end, 'image' => 'https://www.bungie.net/img/activity.jpg',
        'visible_rewards' => [$reward]];
};
$sale = static function ($hash, $account = false) {
    return ['item_hash' => $hash, 'name' => "Objeto $hash", 'icon' => 'https://www.bungie.net/common/item.png',
        'account_observed' => $account, 'current_cycle' => true, 'reset_day' => '2026-09-28',
        'costs' => [['name' => 'Moneda extraña', 'quantity' => 23]]];
};
$vendor = static function ($hash, $sales, $current = true) {
    return ['hash' => $hash, 'name' => "Vendedor $hash", 'enabled' => true,
        'current_cycle' => $current, 'reset_day' => '2026-09-28',
        'observed_at' => '2026-09-28T17:01:05Z', 'freshness' => 'observed_unconfirmed',
        'image' => 'https://www.bungie.net/img/vendor.jpg', 'location' => 'La Última Ciudad',
        'sale_count' => count($sales), 'sales' => $sales];
};
$home = ['schema_version' => 2, 'reset_day' => '2026-09-28', 'sources' => [[
    'source' => 'profile', 'scope' => 'account', 'reset_day' => '2026-09-28',
    'observed_at' => '2026-09-28T17:01:10Z', 'current_cycle' => true,
]],
    'activities' => [$activity('late', '2026-10-02T17:00:00Z'), $activity('soon', '2026-09-29T17:00:00Z')],
    'vendors' => [$vendor('2190858386', [$sale('11', false)]),
        $vendor('307884248', [$sale('22', false)]), $vendor('69482069', [$sale('33', true)])]];

$cards = ud_live_select_cards($home, $now);
check(array_keys($cards) === ['rotation', 'vendor', 'loot'], 'exactly three cards');
check($cards['rotation']['hash'] === 'soon', 'nearest future activity wins');
check($cards['vendor']['hash'] === '307884248', 'public-only Xur is not featured');
check($cards['loot']['title'] === 'Recompensa', 'visible activity reward wins');
check($cards['rotation']['status'] === 'observed', 'current cycle is observed');

$home['vendors'][0]['sales'][0]['account_observed'] = true;
$home['vendors'][0]['background'] = 'https://www.bungie.net/img/destiny_content/factions/vendors/tower_xur.jpg';
$cards = ud_live_select_cards($home, $now);
check($cards['vendor']['hash'] === '2190858386', 'authenticated Xur inventory wins');
check(str_ends_with($cards['vendor']['image'], '/tower_xur.jpg'), 'vendor background preferred over small icon');
check($cards['vendor']['title'] !== 'Xûr está aquí', 'presence is not inferred');

$home['activities'] = [];
$cards = ud_live_select_cards($home, $now);
check($cards['loot']['title'] === 'Objeto 22', 'loot comes from a different vendor');

$home['activities'] = [$activity('old', '2026-09-29T17:00:00Z', false)];
$home['vendors'] = [$vendor('2190858386', [$sale('11', true)], false)];
$cards = ud_live_select_cards($home, new DateTimeImmutable('2026-09-29T18:00:00Z'));
check($cards['rotation']['status'] === 'stale', 'previous-cycle activity is stale');
check($cards['vendor']['status'] === 'stale', 'previous-cycle vendor is stale');

$home['schema_version'] = 99;
check(ud_live_select_cards($home, $now)['rotation']['status'] === 'unavailable', 'schema mismatch is neutral');

$home['schema_version'] = 2;
$home['activities'][0]['image'] = 'https://evil.example/image.jpg';
check(ud_live_select_cards($home, $now)['rotation']['image'] === '', 'untrusted image is removed');

$older = $activity('a', '2026-09-20T17:00:00Z', false);
$older['observed_at'] = '2026-09-20T17:01:00Z';
$newer = $activity('z', '2026-09-27T17:00:00Z', false);
$newer['observed_at'] = '2026-09-27T17:01:00Z';
$home['activities'] = [$older, $newer];
check(ud_live_select_cards($home, $now)['rotation']['hash'] === 'z', 'latest stale activity wins');

$pictured = $activity('pictured', '2026-10-02T17:00:00Z');
$blank = $activity('blank', '2026-09-29T17:00:00Z');
$blank['image'] = '';
$preciseHome = ['schema_version' => 2, 'sources' => [], 'activities' => [$blank, $pictured], 'vendors' => []];
check(ud_live_select_cards($preciseHome, $now)['rotation']['hash'] === 'pictured',
    'current activity with art wins over earlier one without art');
$newBlank = $activity('new-blank', '2026-10-02T17:00:00Z');
$newBlank['image'] = '';
$newBlank['observed_at'] = '2026-09-28T17:02:00Z';
$blank['observed_at'] = '2026-09-28T17:01:00Z';
$preciseHome['activities'] = [$blank, $newBlank];
check(ud_live_select_cards($preciseHome, $now)['rotation']['hash'] === 'new-blank',
    'latest observation wins when all activities lack art');

$missingIcon = $reward;
$missingIcon['icon'] = '';
check(count(ud_live_items([$missingIcon, $missingIcon, $missingIcon, $reward])) === 1,
    'iconless rows do not consume the icon limit');

$pictured['visible_rewards'] = [$missingIcon, $reward];
$preciseHome['activities'] = [$pictured];
$preciseHome['sources'] = [[
    'source' => 'profile', 'scope' => 'account', 'reset_day' => '2026-09-28',
    'observed_at' => '2026-09-28T17:01:10Z', 'current_cycle' => true,
]];
$cards = ud_live_select_cards($preciseHome, $now);
check($cards['loot']['hash'] === '88' && $cards['loot']['image'] !== '', 'loot skips missing icon');
check($cards['loot']['observed_at'] === '2026-09-28T17:01:10Z',
    'profile observation dates account reward');
check(str_contains($cards['loot']['subtitle'], 'cuenta vinculada'), 'reward origin is explicit');

$publicSale = $sale('22');
$publicSale['scope'] = 'public';
$publicSale['observed_at'] = '2026-09-28T17:01:05Z';
$accountSale = $sale('11', true);
$accountSale['scope'] = 'account';
$accountSale['observed_at'] = '2026-09-28T17:01:16Z';
$xur = $vendor('2190858386', [$publicSale, $accountSale]);
$xur['scope'] = 'public';
$preciseHome['vendors'] = [$xur];
$cards = ud_live_select_cards($preciseHome, $now);
check($cards['vendor']['origin'] === 'mixed', 'mixed public and account sales labelled');
check($cards['vendor']['observed_at'] === '2026-09-28T17:01:16Z',
    'vendor uses latest sale observation rather than aggregate timestamp');

echo "selection: 21 checks passed\n";
