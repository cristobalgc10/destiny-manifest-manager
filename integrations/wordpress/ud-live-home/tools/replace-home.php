<?php
/** One-time edit for WordPress page 24875. Run with wp eval-file, first dry-run, then apply. */

function ud_live_replace_home_content(string $content): ?string {
    $markers = ['custom_title="Banshee-44"', 'custom_title="GUÍAS"', 'custom_title="Xûr"'];
    foreach ($markers as $marker) {
        if (substr_count($content, $marker) !== 1) return null;
    }
    $positions = array_map(static fn($marker) => strpos($content, $marker), $markers);
    if (!($positions[0] < $positions[1] && $positions[1] < $positions[2])) return null;

    $before = substr($content, 0, $positions[0]);
    $start = strrpos($before, '[vc_row ');
    if ($start === false) return null;
    $openEnd = strpos($content, ']', $start);
    $end = strpos($content, '[/vc_row]', $positions[2]);
    if ($openEnd === false || $end === false || $openEnd >= $positions[0]) return null;
    if (strpos($content, '[/vc_row]', $openEnd) !== $end) return null;
    if (preg_match('/\[vc_row(?:\s|\])/u', substr($content, $openEnd + 1, $end - $openEnd - 1))) return null;
    foreach ($positions as $position) {
        if ($position <= $openEnd || $position >= $end) return null;
    }
    $inner = substr($content, $openEnd + 1, $end - $openEnd - 1);
    if (preg_match_all('/\[vc_column(?:\s|\])/u', $inner) !== 3
        || substr_count($inner, '[/vc_column]') !== 3) return null;

    return substr($content, 0, $openEnd + 1)
        . '[vc_column][ud_live_home][/vc_column]'
        . substr($content, $end);
}

if (defined('WP_CLI') && WP_CLI && isset($args) && count($args)) {
    $mode = $args[0];
    $backup = '/var/www/vhosts/universodestiny.com/.db-public/home-24875-before-ud-live-20260928.txt';
    $post = get_post(24875);
    if (!$post) WP_CLI::error('Page 24875 missing');
    $original = $post->post_content;
    if ($mode === 'dry-run' || $mode === 'backup' || $mode === 'apply') {
        $next = ud_live_replace_home_content($original);
        if ($next === null) WP_CLI::error('Expected unique, balanced three-column row not found');
        WP_CLI::log('before_sha256=' . hash('sha256', $original));
        WP_CLI::log('after_sha256=' . hash('sha256', $next));
        if ($mode === 'backup') {
            if (file_exists($backup)) WP_CLI::error('Backup already exists; refusing overwrite');
            if (file_put_contents($backup, $original, LOCK_EX) !== strlen($original)) WP_CLI::error('Backup failed');
            WP_CLI::success('Exact page backup saved');
        }
        if ($mode === 'apply') {
            if (!is_file($backup) || file_get_contents($backup) !== $original) {
                WP_CLI::error('Exact backup of current page required');
            }
            $saved = wp_update_post(['ID' => 24875, 'post_content' => wp_slash($next)], true);
            if (is_wp_error($saved) || get_post(24875)->post_content !== $next) {
                wp_update_post(['ID' => 24875, 'post_content' => wp_slash($original)]);
                WP_CLI::error('Update mismatch; original restored');
            }
            WP_CLI::success('Page 24875 updated');
        }
    } elseif ($mode === 'restore') {
        if (!is_file($backup)) WP_CLI::error('Backup missing');
        $saved = file_get_contents($backup);
        if ($saved === false) WP_CLI::error('Backup unreadable');
        if ($original !== ud_live_replace_home_content($saved)) {
            WP_CLI::error('Page changed since release; refusing to overwrite later edits');
        }
        wp_update_post(['ID' => 24875, 'post_content' => wp_slash($saved)]);
        if (get_post(24875)->post_content !== $saved) WP_CLI::error('Restore mismatch');
        WP_CLI::success('Page 24875 restored sha256=' . hash('sha256', $saved));
    } else {
        WP_CLI::error('Use dry-run, backup, apply or restore');
    }
}
