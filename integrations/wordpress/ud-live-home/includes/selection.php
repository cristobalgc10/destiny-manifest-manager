<?php

function ud_live_image($value): string {
    if (!is_string($value)) return '';
    $parts = parse_url($value);
    return is_array($parts) && ($parts['scheme'] ?? '') === 'https'
        && ($parts['host'] ?? '') === 'www.bungie.net' && isset($parts['path'])
        ? $value : '';
}

function ud_live_text($value): string {
    return is_string($value) ? trim(strip_tags($value)) : '';
}

function ud_live_day(DateTimeImmutable $now): string {
    $utc = $now->setTimezone(new DateTimeZone('UTC'));
    return ($utc->format('G') < 17 ? $utc->modify('-1 day') : $utc)->format('Y-m-d');
}

function ud_live_current(array $row, DateTimeImmutable $now): bool {
    return ($row['current_cycle'] ?? false) === true
        && ($row['reset_day'] ?? '') === ud_live_day($now);
}

function ud_live_empty(string $kind): array {
    return ['kind' => $kind, 'hash' => '', 'title' => '', 'subtitle' => '', 'image' => '',
        'items' => [], 'observed_at' => '', 'status' => 'unavailable', 'origin' => ''];
}

function ud_live_items($rows, int $limit = 3): array {
    if (!is_array($rows)) return [];
    $items = [];
    foreach ($rows as $row) {
        if (!is_array($row)) continue;
        $hash = $row['item_hash'] ?? '';
        $name = ud_live_text($row['name'] ?? null);
        $icon = ud_live_image($row['icon'] ?? null);
        if ((!is_string($hash) && !is_int($hash)) || $name === '' || $icon === '') continue;
        $costs = [];
        foreach (is_array($row['costs'] ?? null) ? $row['costs'] : [] as $cost) {
            if (!is_array($cost)) continue;
            $costName = ud_live_text($cost['name'] ?? null);
            $quantity = $cost['quantity'] ?? null;
            if ($costName !== '' && is_int($quantity) && $quantity >= 0) {
                $costs[] = ['name' => $costName, 'quantity' => $quantity];
            }
        }
        $items[] = ['item_hash' => (string)$hash, 'name' => $name,
            'icon' => $icon, 'costs' => array_slice($costs, 0, 2),
            'scope' => ($row['scope'] ?? '') === 'account' ? 'account' : 'public',
            'observed_at' => (string)($row['observed_at'] ?? '')];
        if (count($items) >= $limit) break;
    }
    return $items;
}

function ud_live_select_cards(array $home, DateTimeImmutable $now): array {
    $empty = ['rotation' => ud_live_empty('rotation'), 'vendor' => ud_live_empty('vendor'),
        'loot' => ud_live_empty('loot')];
    if (($home['schema_version'] ?? null) !== 2 || !is_array($home['activities'] ?? null)
        || !is_array($home['vendors'] ?? null) || !is_array($home['sources'] ?? null)) return $empty;

    $activities = array_values(array_filter($home['activities'], static fn($row) =>
        is_array($row) && ($row['source'] ?? '') === 'milestones' && ud_live_text($row['name'] ?? null) !== ''));
    usort($activities, static function ($a, $b) use ($now) {
        $active = static function ($row) use ($now) {
            $end = strtotime((string)($row['end_date'] ?? ''));
            return ud_live_current($row, $now) && $end !== false && $end > $now->getTimestamp();
        };
        if ($active($a) !== $active($b)) return $active($a) ? -1 : 1;
        if ($active($a)) {
            $aImage = ud_live_image($a['image'] ?? null) !== '';
            $bImage = ud_live_image($b['image'] ?? null) !== '';
            if ($aImage !== $bImage) return $aImage ? -1 : 1;
        }
        $date = static function ($row) use ($now) {
            $end = strtotime((string)($row['end_date'] ?? ''));
            return ud_live_current($row, $now) && $end !== false && $end > $now->getTimestamp()
                ? $end : PHP_INT_MAX;
        };
        $aEnd = $date($a);
        $bEnd = $date($b);
        if ($aEnd !== $bEnd) return $aEnd <=> $bEnd;
        if ($aEnd === PHP_INT_MAX) {
            $aObserved = strtotime((string)($a['observed_at'] ?? '')) ?: 0;
            $bObserved = strtotime((string)($b['observed_at'] ?? '')) ?: 0;
            if ($aObserved !== $bObserved) return $bObserved <=> $aObserved;
        }
        return strcmp((string)($a['hash'] ?? ''), (string)($b['hash'] ?? ''));
    });
    $activity = $activities[0] ?? null;
    if ($activity !== null) {
        $current = ud_live_current($activity, $now);
        $end = strtotime((string)($activity['end_date'] ?? ''));
        $active = $current && $end !== false && $end > $now->getTimestamp();
        $empty['rotation'] = ['kind' => 'rotation', 'hash' => (string)($activity['hash'] ?? ''),
            'title' => ud_live_text($activity['name']), 'subtitle' => 'Actividad observada',
            'image' => ud_live_image($activity['image'] ?? null),
            'items' => ud_live_items($activity['visible_rewards'] ?? []),
            'observed_at' => (string)($activity['observed_at'] ?? ''),
            'status' => $active ? 'observed' : 'stale', 'origin' => 'public',
            'end_date' => (string)($activity['end_date'] ?? '')];
    }

    $vendors = array_values(array_filter($home['vendors'], static fn($row) =>
        is_array($row) && ($row['enabled'] ?? false) === true && is_array($row['sales'] ?? null)
        && count($row['sales']) > 0 && ud_live_text($row['name'] ?? null) !== ''));
    $priority = ['307884248', '69482069', '1990023985'];
    usort($vendors, static function ($a, $b) use ($now, $priority) {
        $rank = static function ($row) use ($now, $priority) {
            if (!ud_live_current($row, $now)) return 100;
            if ((string)($row['hash'] ?? '') === '2190858386') {
                foreach ($row['sales'] as $sale) {
                    if (is_array($sale) && ($sale['account_observed'] ?? false) === true
                        && ud_live_current($sale, $now)) return 0;
                }
            }
            $position = array_search((string)($row['hash'] ?? ''), $priority, true);
            return $position === false ? 10 : $position + 1;
        };
        return $rank($a) <=> $rank($b)
            ?: strcmp((string)($a['hash'] ?? ''), (string)($b['hash'] ?? ''));
    });
    $vendor = $vendors[0] ?? null;
    if ($vendor !== null) {
        $current = ud_live_current($vendor, $now);
        $scopes = [];
        $observedAt = (string)($vendor['observed_at'] ?? '');
        $latest = strtotime($observedAt) ?: 0;
        foreach ($vendor['sales'] as $sale) {
            if (!is_array($sale)) continue;
            $scopes[($sale['scope'] ?? $vendor['scope'] ?? '') === 'account' ? 'account' : 'public'] = true;
            $saleTime = (string)($sale['observed_at'] ?? '');
            $stamp = strtotime($saleTime) ?: 0;
            if ($stamp > $latest) { $latest = $stamp; $observedAt = $saleTime; }
        }
        $origin = count($scopes) > 1 ? 'mixed' : (isset($scopes['account']) ? 'account' : 'public');
        $empty['vendor'] = ['kind' => 'vendor', 'hash' => (string)($vendor['hash'] ?? ''),
            'title' => ud_live_text($vendor['name']), 'subtitle' => ud_live_text($vendor['subtitle'] ?? ''),
            'image' => ud_live_image($vendor['background'] ?? null)
                ?: ud_live_image($vendor['image'] ?? null),
            'items' => ud_live_items($vendor['sales']),
            'observed_at' => $observedAt,
            'status' => $current ? 'observed' : 'stale',
            'origin' => $origin,
            'location' => ud_live_text($vendor['location'] ?? ''),
            'sale_count' => is_int($vendor['sale_count'] ?? null) ? $vendor['sale_count'] : count($vendor['sales'])];
    }

    $loot = null;
    $lootSource = null;
    $lootKind = '';
    foreach ($empty['rotation']['items'] as $candidate) {
        if ($candidate['scope'] !== 'account') continue;
        foreach ($home['sources'] as $source) {
            if (!is_array($source) || ($source['source'] ?? '') !== 'profile'
                || ($source['scope'] ?? '') !== 'account'
                || ($source['reset_day'] ?? '') !== ($activity['reset_day'] ?? '')) continue;
            $sourceTime = (string)($source['observed_at'] ?? '');
            if (strtotime($sourceTime) === false) continue;
            $loot = $candidate;
            $lootSource = ['observed_at' => $sourceTime,
                'status' => ud_live_current($source, $now) ? 'observed' : 'stale'];
            $lootKind = 'activity';
            break 2;
        }
    }
    if ($loot === null) {
        $shown = array_column($empty['vendor']['items'], 'item_hash');
        foreach ($vendors as $other) {
            if ((string)($other['hash'] ?? '') === ($empty['vendor']['hash'] ?? '')) continue;
            foreach (ud_live_items($other['sales']) as $candidate) {
                if (in_array($candidate['item_hash'], $shown, true)) continue;
                $loot = $candidate;
                $lootSource = ['observed_at' => $candidate['observed_at'] ?: (string)($other['observed_at'] ?? ''),
                    'status' => ud_live_current($other, $now) ? 'observed' : 'stale'];
                $lootKind = 'vendor';
                break 2;
            }
        }
    }
    if ($loot !== null) {
        $empty['loot'] = ['kind' => 'loot', 'hash' => $loot['item_hash'], 'title' => $loot['name'],
            'subtitle' => $lootKind === 'activity' ? 'Recompensa visible con cuenta vinculada' : 'Oferta observada',
            'image' => $loot['icon'], 'items' => [], 'costs' => $loot['costs'],
            'observed_at' => $lootSource['observed_at'], 'status' => $lootSource['status'],
            'origin' => $lootKind];
    }
    return $empty;
}
