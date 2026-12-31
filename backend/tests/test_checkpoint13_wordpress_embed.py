"""Checkpoint 13's WordPress embed, pinned to the rules the checkpoint sets.

The embed cannot be activated on a real WordPress site from this repository, and its deployment half is
blocked on Sam's approval, so the parts that can be checked are checked here: the shortcode name the
roadmap specifies, a production-only address, escaping, and the frame attributes that keep a pasted embed
from being a bare iframe.

These are source checks, not a render. A green run says the plugin says what it should; it does not say
WordPress rendered it, which is why `docs/CHECKPOINT_13_DEPLOYMENT.md` keeps that step open.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN_DIR = ROOT / "wordpress" / "tires4today-tire-match"
PLUGIN = PLUGIN_DIR / "tires4today-tire-match.php"
README = PLUGIN_DIR / "readme.txt"
RUNBOOK = ROOT / "docs" / "CHECKPOINT_13_DEPLOYMENT.md"

# Hosts that must never appear in an embed a shop owner can paste on a public page.
NON_PRODUCTION_HOSTS = ("railway.app", "vercel.app", "localhost", "127.0.0.1")


def plugin_source():
    return PLUGIN.read_text(encoding="utf-8")


def test_the_plugin_registers_the_shortcode_the_roadmap_names():
    source = plugin_source()
    assert "add_shortcode( 'tires4today_tire_match', 't4t_tire_match_shortcode' )" in source
    # The roadmap's own example has to keep working; it is what a shop owner is told to paste.
    assert '[tires4today_tire_match city="ottawa"]' in README.read_text(encoding="utf-8")


def test_the_embed_points_at_production_only():
    source = plugin_source()
    assert "const T4T_DOMAIN = 'tires4today.com';" in source
    assert "const T4T_TIRE_MATCH_URL = 'https://' . T4T_DOMAIN . '/tire-match';" in source
    # A staging host in the source is how staging data reaches a public page.
    for host in NON_PRODUCTION_HOSTS:
        assert host not in source.lower(), f"{host} must not appear in the embed plugin"


def test_a_city_must_be_a_plain_slug_and_every_output_is_escaped():
    source = plugin_source()
    assert "preg_match( '/^[a-z0-9]+(?:-[a-z0-9]+)*$/', $city )" in source
    assert "return '';" in source  # an invalid slug renders nothing rather than a broken frame
    assert "esc_url( add_query_arg( 'city', $city, $url ) )" in source
    assert "esc_attr( $title )" in source


def test_the_frame_is_titled_lazy_and_referrer_limited():
    source = plugin_source()
    for attribute in ('title="%2$s"', 'loading="lazy"', 'referrerpolicy="no-referrer"', 'width="100%%"'):
        assert attribute in source, f"the frame markup lost {attribute}"


def test_the_plugin_stores_nothing_and_loads_no_script_of_its_own():
    source = plugin_source()
    for forbidden in ("wp_enqueue_script", "setcookie", "wp_remote_", "curl_", "analytics"):
        assert forbidden not in source, f"the embed plugin must not use {forbidden}"


def test_the_runbook_says_nothing_was_deployed():
    runbook = RUNBOOK.read_text(encoding="utf-8")
    assert "Nothing in this document has been executed." in runbook
    # The gate itself has to be readable from the document, not implied.
    assert "explicit approval" in runbook
    assert "Checkpoint 13 is not complete and is not approved." in runbook
