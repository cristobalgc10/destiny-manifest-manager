<?php
define('DAY_IN_SECONDS', 86400);
class WP_Error {
    public function __construct(public string $code) {}
}
class WP_REST_Response {
    public function __construct(public array $data, public int $status = 200) {}
}
$transients = [];
$httpResult = null;
$httpCalls = [];
$routes = [];
$shortcodes = [];
function add_action($hook, $callback) { $GLOBALS['actions'][$hook][] = $callback; }
function add_shortcode($tag, $callback) { $GLOBALS['shortcodes'][$tag] = $callback; }
function register_rest_route($namespace, $route, $args) { $GLOBALS['routes'][] = [$namespace, $route, $args]; }
function get_transient($key) { return $GLOBALS['transients'][$key] ?? false; }
function set_transient($key, $value, $seconds) { $GLOBALS['transients'][$key] = $value; return true; }
function wp_remote_get($url, $args) {
    $GLOBALS['httpCalls'][] = [$url, $args];
    return $GLOBALS['httpResult'];
}
function is_wp_error($value) { return $value instanceof WP_Error; }
function wp_remote_retrieve_response_code($value) { return $value['code'] ?? 0; }
function wp_remote_retrieve_body($value) { return $value['body'] ?? ''; }
function wp_enqueue_style() { $GLOBALS['asset_calls'] = ($GLOBALS['asset_calls'] ?? 0) + 1; }
function wp_enqueue_script() { $GLOBALS['asset_calls'] = ($GLOBALS['asset_calls'] ?? 0) + 1; }
function is_front_page() { return $GLOBALS['front_page'] ?? false; }
function plugins_url($path, $file) { return '/wp-content/plugins/ud-live-home/' . $path; }
function esc_attr($text) { return htmlspecialchars($text, ENT_QUOTES, 'UTF-8'); }
function rest_url($path) { return 'https://www.universodestiny.com/wp-json/' . $path; }
function check($condition, $message) {
    if (!$condition) { fwrite(STDERR, "FAIL: $message\n"); exit(1); }
}
require_once __DIR__ . '/../ud-live-home.php';

check(isset($shortcodes['ud_live_home']), 'shortcode registered');
check(isset($GLOBALS['actions']['rest_api_init'][0]), 'REST hook registered');
($GLOBALS['actions']['rest_api_init'][0])();
check($routes[0][0] === 'ud-live/v1' && $routes[0][1] === '/cards', 'same-origin route');
check(isset($routes[0][2]['permission_callback']), 'public permission explicit');
check(!str_contains(ud_live_home_shortcode(), 'db.universodestiny.com'), 'shortcode has no DB link');
check(isset($GLOBALS['actions']['wp_enqueue_scripts'][0]), 'assets registered before head');
$GLOBALS['front_page'] = false;
($GLOBALS['actions']['wp_enqueue_scripts'][0])();
check(($GLOBALS['asset_calls'] ?? 0) === 0, 'assets skipped on unrelated page');
$GLOBALS['front_page'] = true;
($GLOBALS['actions']['wp_enqueue_scripts'][0])();
check(($GLOBALS['asset_calls'] ?? 0) === 2, 'assets loaded on front page');

$home = ['schema_version' => 2, 'sources' => [], 'activities' => [[
    'hash' => '123', 'name' => 'Hito', 'source' => 'milestones', 'current_cycle' => false,
    'reset_day' => '2026-09-27', 'observed_at' => '2026-09-27T17:01:00Z',
    'end_date' => '2026-09-30T17:00:00Z', 'visible_rewards' => [],
]], 'vendors' => []];
$httpResult = ['code' => 200, 'body' => json_encode($home)];
$result = ud_live_fetch_home();
check(is_array($result) && $result['schema_version'] === 2, 'valid response accepted');
check($httpCalls[0][0] === 'http://127.0.0.1:18097/api/public/home/?lang=es', 'loopback URL fixed');
check($httpCalls[0][1]['timeout'] === 4, 'timeout is four seconds');
check($httpCalls[0][1]['headers']['X-Forwarded-Proto'] === 'https', 'forwarded protocol set');

$httpResult = new WP_Error('timeout');
check(is_wp_error(ud_live_fetch_home()), 'timeout rejected');
$httpResult = ['code' => 503, 'body' => '{}'];
check(is_wp_error(ud_live_fetch_home()), 'non-200 rejected');
$httpResult = ['code' => 200, 'body' => '{broken'];
check(is_wp_error(ud_live_fetch_home()), 'malformed JSON rejected');
$httpResult = ['code' => 200, 'body' => json_encode(['schema_version' => 1, 'sources' => [], 'activities' => [], 'vendors' => []])];
check(is_wp_error(ud_live_fetch_home()), 'schema mismatch rejected');

$GLOBALS['transients'] = [];
$httpResult = ['code' => 200, 'body' => json_encode($home)];
$response = ud_live_cards_response();
check($response->status === 200 && count($response->data['cards']) === 3, 'compact cards returned');
check(isset($transients['ud_live_cards_current'], $transients['ud_live_cards_last_good']), 'two caches written');
check($response->data['state'] === 'stale', 'old cycle is stale even if fetch succeeded');
$calls = count($httpCalls);
ud_live_cards_response();
check(count($httpCalls) === $calls, 'fresh cache avoids HTTP');

unset($transients['ud_live_cards_current']);
$httpResult = new WP_Error('timeout');
$response = ud_live_cards_response();
check($response->data['state'] === 'stale', 'last-good marked stale');
check($response->data['cards']['rotation']['status'] === 'stale', 'fallback card marked stale');

$GLOBALS['transients'] = [];
$response = ud_live_cards_response();
check($response->data['state'] === 'unavailable', 'no last-good yields neutral state');

echo "adapter: 23 checks passed\n";
