<?php
/**
 * Plugin Name: Universo Destiny — Ahora en juego
 * Description: Tres tarjetas observadas para la portada editorial.
 * Version: 1.0.3
 */

require_once __DIR__ . '/includes/selection.php';

function ud_live_fetch_home() {
    $response = wp_remote_get('http://127.0.0.1:18097/api/public/home/?lang=es', [
        'timeout' => 4,
        'headers' => ['X-Forwarded-Proto' => 'https'],
    ]);
    if (is_wp_error($response)) return $response;
    if (wp_remote_retrieve_response_code($response) !== 200) return new WP_Error('ud_live_http');
    $body = wp_remote_retrieve_body($response);
    if (!is_string($body) || strlen($body) > 1048576) return new WP_Error('ud_live_size');
    try {
        $home = json_decode($body, true, 512, JSON_THROW_ON_ERROR);
    } catch (JsonException $error) {
        return new WP_Error('ud_live_json');
    }
    if (!is_array($home) || ($home['schema_version'] ?? null) !== 2
        || !is_array($home['activities'] ?? null) || !is_array($home['vendors'] ?? null)
        || !is_array($home['sources'] ?? null)) return new WP_Error('ud_live_schema');
    return $home;
}

function ud_live_cards_response(): WP_REST_Response {
    $now = new DateTimeImmutable('now', new DateTimeZone('UTC'));
    $home = get_transient('ud_live_cards_current');
    $stale = false;
    if (!is_array($home)) {
        $home = ud_live_fetch_home();
        if (is_wp_error($home)) {
            $home = get_transient('ud_live_cards_last_good');
            $stale = true;
        } else {
            set_transient('ud_live_cards_current', $home, 60);
            set_transient('ud_live_cards_last_good', $home, 7 * DAY_IN_SECONDS);
        }
    }
    $cards = is_array($home) ? ud_live_select_cards($home, $now) : [
        'rotation' => ud_live_empty('rotation'),
        'vendor' => ud_live_empty('vendor'),
        'loot' => ud_live_empty('loot'),
    ];
    if ($stale) {
        foreach ($cards as &$card) {
            if ($card['status'] !== 'unavailable') $card['status'] = 'stale';
        }
        unset($card);
    }
    $available = array_filter($cards, static fn($card) => $card['status'] !== 'unavailable');
    $observed = array_filter($cards, static fn($card) => $card['status'] === 'observed');
    $state = !$available ? 'unavailable' : ($stale || !$observed ? 'stale' : 'observed');
    $response = new WP_REST_Response(['state' => $state, 'cards' => $cards], 200);
    if (method_exists($response, 'header')) $response->header('Cache-Control', 'no-store');
    return $response;
}

function ud_live_home_shortcode(): string {
    return '<section class="ud-live-home" data-endpoint="' . esc_attr(rest_url('ud-live/v1/cards'))
        . '" aria-label="Ahora en Destiny 2"><p class="ud-live-loading">Cargando datos observados…</p></section>';
}

add_shortcode('ud_live_home', 'ud_live_home_shortcode');
add_action('wp_enqueue_scripts', static function (): void {
    if (!is_front_page()) return;
    wp_enqueue_style('ud-live-home', plugins_url('assets/cards.css', __FILE__), [], '1.0.3');
    wp_enqueue_script('ud-live-home', plugins_url('assets/cards.js', __FILE__), [], '1.0.3', true);
});
add_action('rest_api_init', static function (): void {
    register_rest_route('ud-live/v1', '/cards', [
        'methods' => 'GET',
        'callback' => 'ud_live_cards_response',
        'permission_callback' => '__return_true',
    ]);
});
