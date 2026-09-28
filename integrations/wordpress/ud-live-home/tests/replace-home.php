<?php
require_once __DIR__ . '/../tools/replace-home.php';

function check_replace(bool $value, string $message): void {
    if (!$value) { fwrite(STDERR, "FAIL: $message\n"); exit(1); }
}

$opening = '[vc_row full_width="stretch_row_1200"]';
$old = '[vc_column width="1/3"][td_block custom_title="Banshee-44"][/vc_column]'
    . '[vc_column width="1/3"][td_block custom_title="GUÍAS"][/vc_column]'
    . '[vc_column width="1/3"][td_block custom_title="Xûr"][/vc_column]';
$before = '[vc_row]Untouched[/vc_row]';
$after = '[vc_row]Also untouched[/vc_row]';
$content = $before . $opening . $old . '[/vc_row]' . $after;
$replaced = ud_live_replace_home_content($content);
check_replace(is_string($replaced), 'valid row replaced');
check_replace($replaced === $before . $opening . '[vc_column][ud_live_home][/vc_column][/vc_row]' . $after,
    'outside bytes and outer row preserved');
check_replace(ud_live_replace_home_content($replaced) === null, 'repeat replacement refused');
check_replace(ud_live_replace_home_content(str_replace('custom_title="Xûr"', 'custom_title="Other"', $content)) === null,
    'missing marker refused');
check_replace(ud_live_replace_home_content($content . $content) === null, 'duplicate row refused');
check_replace(ud_live_replace_home_content(str_replace('[/vc_column]', '', $content)) === null,
    'unbalanced columns refused');
echo "replace-home: 6 checks passed\n";
