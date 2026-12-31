<?php
/**
 * Plugin Name:       Tires4Today Tire Match
 * Plugin URI:        https://tires4today.com/
 * Description:       Embeds the Tires4Today tire match page in a WordPress page or post with the [tires4today_tire_match] shortcode, optionally pinned to one city.
 * Version:           1.0.1
 * Requires at least: 6.0
 * Requires PHP:      7.4
 * Author:            Tires4Today
 * License:           GPL-2.0-or-later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       tires4today-tire-match
 *
 * Why this is a plugin and not a snippet: a shop owner pastes one shortcode and gets an embed that is
 * escaped, titled, lazily loaded and pointed at production. A hand-pasted iframe is where a staging URL
 * or an unescaped attribute usually comes from.
 *
 * This plugin renders a frame and nothing else. It stores no data, sets no cookie, loads no script of
 * its own and sends nothing to Tires4Today. The frame contains the same public page any driver can open,
 * and the driver never signs in.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit; // Loaded directly, not by WordPress.
}

/**
 * The production tire match page.
 *
 * Deliberately a constant, not a setting and not a filter. A configurable base URL is how a staging host
 * ends up embedded on a live site, and the checkpoint's rule is that staging data must never reach
 * public production results.
 */
const T4T_DOMAIN = 'tires4today.com'; // The one line to change when the site moves to tires4today.ca.
const T4T_TIRE_MATCH_URL = 'https://' . T4T_DOMAIN . '/tire-match';

/** Height in pixels used when the shortcode names none, matching the checkpoint's example embed. */
const T4T_TIRE_MATCH_DEFAULT_HEIGHT = 900;

/** Smallest height accepted, so a typo cannot render a frame too short to answer. */
const T4T_TIRE_MATCH_MIN_HEIGHT = 320;

/**
 * Build the embed URL for one city, or for every city when none is named.
 *
 * @param string $city City slug such as "ottawa". Empty string means no city.
 * @return string Escaped URL, or an empty string when the slug is not a plain slug.
 */
function t4t_tire_match_url( $city ) {
	$url = T4T_TIRE_MATCH_URL;
	$city = trim( (string) $city );

	if ( '' === $city ) {
		return esc_url( $url );
	}

	// Slugs only. Anything else is a mistake in the page, not a city, and is dropped rather than passed on.
	if ( ! preg_match( '/^[a-z0-9]+(?:-[a-z0-9]+)*$/', $city ) ) {
		return '';
	}

	return esc_url( add_query_arg( 'city', $city, $url ) );
}

/**
 * Render the [tires4today_tire_match] shortcode.
 *
 * Attributes:
 *   city   - city slug to pin the match page to, for example "ottawa". Optional.
 *   height - frame height in pixels. Optional, defaults to 900, never below 320.
 *   title  - accessible frame title. Optional.
 *
 * @param array|string $atts Shortcode attributes.
 * @return string Frame markup, or an empty string when the city slug is invalid.
 */
function t4t_tire_match_shortcode( $atts ) {
	$atts = shortcode_atts(
		array(
			'city'   => '',
			'height' => T4T_TIRE_MATCH_DEFAULT_HEIGHT,
			'title'  => '',
		),
		$atts,
		'tires4today_tire_match'
	);

	$url = t4t_tire_match_url( $atts['city'] );
	if ( '' === $url ) {
		return '';
	}

	$height = (int) $atts['height'];
	if ( $height < T4T_TIRE_MATCH_MIN_HEIGHT ) {
		$height = T4T_TIRE_MATCH_MIN_HEIGHT;
	}

	$title = trim( (string) $atts['title'] );
	if ( '' === $title ) {
		$city  = trim( (string) $atts['city'] );
		$title = '' === $city
			? __( 'Find tires that fit your vehicle', 'tires4today-tire-match' )
			: sprintf(
				/* translators: %s: city slug, for example "ottawa". */
				__( 'Find tires that fit your vehicle in %s', 'tires4today-tire-match' ),
				$city
			);
	}

	return sprintf(
		'<iframe src="%1$s" title="%2$s" width="100%%" height="%3$d" style="border:0;max-width:100%%;display:block" loading="lazy" referrerpolicy="no-referrer"></iframe>',
		$url,
		esc_attr( $title ),
		$height
	);
}
add_shortcode( 'tires4today_tire_match', 't4t_tire_match_shortcode' );
