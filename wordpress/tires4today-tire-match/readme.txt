=== Tires4Today Tire Match ===
Contributors: tires4today
Tags: tires, embed, iframe
Requires at least: 6.0
Tested up to: 6.7
Requires PHP: 7.4
Stable tag: 1.0.1
License: GPL-2.0-or-later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

Embeds the Tires4Today tire match page in a page or post, optionally pinned to one city.

== Description ==

This plugin adds one shortcode:

`[tires4today_tire_match]`

It renders the public Tires4Today tire match page in a frame, so a driver can describe their vehicle and
see confirmed offers from partner shops without leaving the page they are reading. It stores no data,
sets no cookie, and loads no script of its own. Drivers never sign in, and the frame contains the same
public page anyone can open directly.

== Installation ==

1. Upload the `tires4today-tire-match` folder to `/wp-content/plugins/`, or install the zip through
   Plugins > Add New > Upload Plugin.
2. Activate the plugin.
3. Add the shortcode to any page or post.

== Shortcode ==

`[tires4today_tire_match]`
Embeds the match page with no city preselected.

`[tires4today_tire_match city="ottawa"]`
Pins the match page to one city. Use the city slug that appears in the site's own URL, for example
`ottawa`, `toronto` or `hamilton`. An invalid slug renders nothing rather than a broken frame.

`[tires4today_tire_match city="ottawa" height="1200" title="Find tires in Ottawa"]`
`height` is in pixels, defaults to 900, and is never rendered below 320. `title` is the frame's
accessible name; when omitted, the plugin writes one that names the city.

== Frequently Asked Questions ==

= Does this track visitors? =

No. The plugin loads no analytics, sets no cookie, and sends no data to Tires4Today beyond the ordinary
request the driver's browser makes for the embedded page.

= Can I point it at a staging site? =

No, by design. The address is fixed to `https://tires4today.com/tire-match` (the `T4T_DOMAIN` line in the plugin file), so staging data cannot be
embedded on a public page.

== Changelog ==

= 1.0.1 =
* The form now loads from tires4today.com.

= 1.0.0 =
First version: the `[tires4today_tire_match]` shortcode.
