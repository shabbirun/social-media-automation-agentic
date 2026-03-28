import html as _html


def _e(text: str) -> str:
    """HTML-escape user-sourced text."""
    return _html.escape(str(text), quote=True)


def render_html(claude_json: dict, meta: dict) -> str:
    timeframe = meta.get("timeframe", "")
    run_date = meta.get("run_date", "")
    platforms = meta.get("platforms", {})
    top_posts = meta.get("top_posts", {})

    analysis = claude_json.get("analysis", {})
    tweets = claude_json.get("tweets", [])
    linkedin_posts = claude_json.get("linkedin_posts", [])
    youtube_shorts = claude_json.get("youtube_shorts", [])

    # Compute stats
    active_count = sum(1 for p in platforms.values() if p.get("status") == "ok")
    total_posts = sum(p.get("post_count", 0) for p in platforms.values())
    failed_platforms = [name for name, p in platforms.items() if p.get("status") != "ok"]

    # --- Platform badges ---
    def platform_badge(name, pdata):
        status = pdata.get("status", "unknown")
        count = pdata.get("post_count", 0)
        color = "#22c55e" if status == "ok" else "#ef4444"
        label = _e(name.capitalize())
        return (
            f'<span style="background:{color};color:#fff;padding:3px 10px;'
            f'border-radius:12px;font-size:0.78rem;font-family:monospace;margin-right:6px;">'
            f'{label} {count} posts</span>'
        )

    badges_html = "".join(platform_badge(n, p) for n, p in platforms.items())

    # --- Failure bar ---
    failure_bar = ""
    if failed_platforms:
        names = ", ".join(_e(n.capitalize()) for n in failed_platforms)
        failure_bar = (
            f'<div style="background:#ef4444;color:#fff;padding:10px 24px;'
            f'font-size:0.85rem;font-family:monospace;margin-bottom:16px;border-radius:6px;">'
            f'Failed platforms (no data): {names}</div>'
        )

    # --- Analysis tabs ---
    tab_names = [("twitter", "Twitter / X"), ("youtube", "YouTube"), ("linkedin", "LinkedIn")]
    tab_buttons = []
    tab_panels = []

    for i, (key, label) in enumerate(tab_names):
        active_btn = "border-bottom:2px solid #7c6af7;color:#7c6af7;" if i == 0 else "border-bottom:2px solid transparent;color:#888;"
        tab_buttons.append(
            f'<button onclick="showTab(\'{key}\')" id="tab-btn-{key}" '
            f'style="background:none;border:none;{active_btn}padding:8px 18px;'
            f'cursor:pointer;font-size:0.92rem;font-family:sans-serif;transition:color 0.2s;">'
            f'{_e(label)}</button>'
        )

        analysis_text = _e(analysis.get(key, "No analysis available."))
        # Top posts for this platform
        posts = top_posts.get(key, [])
        posts_html = ""
        if posts:
            for post in posts:
                text = _e(post.get("text", "")[:280])
                date = _e(post.get("publish_date", "")[:10])
                url = _e(post.get("url", ""))
                creator = _e(post.get("creator_handle", ""))
                likes = post.get("likes", 0)
                comments = post.get("comments", 0)
                views = post.get("views", 0)
                retweets = post.get("retweets", 0)
                shares = post.get("shares", 0)

                stat_parts = []
                if views:   stat_parts.append(f'👁 {views:,}')
                if likes:   stat_parts.append(f'♥ {likes:,}')
                if retweets: stat_parts.append(f'🔁 {retweets:,}')
                if comments: stat_parts.append(f'💬 {comments:,}')
                if shares:  stat_parts.append(f'↗ {shares:,}')
                stats = "  ".join(stat_parts)

                link_html = (f'<a href="{url}" target="_blank" style="color:#7c6af7;'
                             f'font-size:0.78rem;font-family:monospace;text-decoration:none;">↗ view post</a>'
                             if url else "")

                posts_html += (
                    f'<div style="background:#1e1e1e;border:1px solid #2a2a2a;border-radius:8px;'
                    f'padding:14px;margin-top:10px;">'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;'
                    f'margin-bottom:8px;flex-wrap:wrap;gap:6px;">'
                    f'<span style="font-family:monospace;font-size:0.75rem;color:#7c6af7;">@{creator}</span>'
                    f'<span style="font-family:monospace;font-size:0.75rem;color:#555;">{date}</span>'
                    f'</div>'
                    f'<p style="color:#e8e8e8;font-size:0.88rem;line-height:1.55;margin:0 0 10px 0;">{text}</p>'
                    f'<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">'
                    f'<span style="font-size:0.78rem;color:#888;">{stats}</span>'
                    f'{link_html}'
                    f'</div>'
                    f'</div>'
                )
        else:
            posts_html = '<p style="color:#888;font-size:0.85rem;margin-top:8px;">No top posts available.</p>'

        display = "block" if i == 0 else "none"
        tab_panels.append(
            f'<div id="tab-{key}" style="display:{display};padding:20px 0;">'
            f'<p style="color:#e8e8e8;line-height:1.6;margin-bottom:16px;">{analysis_text}</p>'
            f'<div style="font-size:0.78rem;color:#888;font-family:monospace;margin-bottom:8px;">TOP POSTS</div>'
            f'{posts_html}'
            f'</div>'
        )

    tabs_html = (
        f'<div style="border-bottom:1px solid #2a2a2a;margin-bottom:0;">'
        f'{"".join(tab_buttons)}</div>'
        f'{"".join(tab_panels)}'
    )

    # --- Tweet cards ---
    def tweet_card(tweet_text):
        escaped = _e(tweet_text)
        js_text = tweet_text.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$")
        return (
            f'<div style="background:#161616;border:1px solid #2a2a2a;border-radius:10px;'
            f'padding:18px;margin-bottom:14px;position:relative;">'
            f'<div style="color:#1d9bf0;font-size:0.75rem;font-family:monospace;margin-bottom:8px;">TWEET</div>'
            f'<p style="color:#e8e8e8;margin:0 0 14px 0;line-height:1.6;font-size:0.93rem;">{escaped}</p>'
            f'<button onclick="copyText(this, `{js_text}`)" '
            f'style="background:#7c6af7;color:#fff;border:none;border-radius:6px;'
            f'padding:6px 16px;cursor:pointer;font-size:0.82rem;font-family:monospace;">Copy</button>'
            f'</div>'
        )

    tweets_html = "".join(tweet_card(t) for t in tweets)

    # --- LinkedIn post cards ---
    def linkedin_card(post_text):
        escaped = _e(post_text)
        js_text = post_text.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$")
        return (
            f'<div style="background:#161616;border:1px solid #2a2a2a;border-radius:10px;'
            f'padding:18px;margin-bottom:14px;position:relative;">'
            f'<div style="color:#0a66c2;font-size:0.75rem;font-family:monospace;margin-bottom:8px;">LINKEDIN</div>'
            f'<p style="color:#e8e8e8;margin:0 0 14px 0;line-height:1.6;font-size:0.93rem;white-space:pre-wrap;">{escaped}</p>'
            f'<button onclick="copyText(this, `{js_text}`)" '
            f'style="background:#7c6af7;color:#fff;border:none;border-radius:6px;'
            f'padding:6px 16px;cursor:pointer;font-size:0.82rem;font-family:monospace;">Copy</button>'
            f'</div>'
        )

    linkedin_html = "".join(linkedin_card(p) for p in linkedin_posts)

    # --- YouTube Short cards ---
    def youtube_card(short):
        hook = short.get("hook", "")
        concept = short.get("concept", "")
        copy_text_val = f"HOOK: {hook}\n\nCONCEPT: {concept}"
        escaped_hook = _e(hook)
        escaped_concept = _e(concept)
        js_text = copy_text_val.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$")
        return (
            f'<div style="background:#161616;border:1px solid #2a2a2a;border-radius:10px;'
            f'padding:18px;margin-bottom:14px;position:relative;">'
            f'<div style="color:#ff6060;font-size:0.75rem;font-family:monospace;margin-bottom:8px;">YOUTUBE SHORT</div>'
            f'<div style="color:#e8e8e8;font-weight:600;margin-bottom:8px;font-size:0.95rem;">{escaped_hook}</div>'
            f'<p style="color:#888;margin:0 0 14px 0;line-height:1.6;font-size:0.88rem;">{escaped_concept}</p>'
            f'<pre class="content-text hidden" style="display:none;">HOOK: {escaped_hook}\n\nCONCEPT: {escaped_concept}</pre>'
            f'<button onclick="copyText(this, `{js_text}`)" '
            f'style="background:#7c6af7;color:#fff;border:none;border-radius:6px;'
            f'padding:6px 16px;cursor:pointer;font-size:0.82rem;font-family:monospace;">Copy</button>'
            f'</div>'
        )

    youtube_html = "".join(youtube_card(s) for s in youtube_shorts)

    # --- Footer: scrapers per platform ---
    footer_rows = []
    for name, pdata in platforms.items():
        actor = _e(pdata.get("actor", "unknown"))
        status = pdata.get("status", "unknown")
        status_color = "#22c55e" if status == "ok" else "#ef4444"
        fallback = pdata.get("fallback", "")
        fallback_html = ""
        if fallback:
            fallback_html = f' &rarr; fallback: <span style="color:#f59e0b;">{_e(fallback)}</span>'
        footer_rows.append(
            f'<div style="margin-bottom:6px;">'
            f'<span style="color:{status_color};font-family:monospace;font-size:0.8rem;">{_e(name.upper())}</span> '
            f'<span style="color:#888;font-size:0.82rem;">{actor}{fallback_html}</span>'
            f'</div>'
        )
    footer_scrapers = "".join(footer_rows)

    # --- JavaScript ---
    js = """
function copyText(btn, text) {
    function doFallback(t) {
        var ta = document.createElement('textarea');
        ta.value = t;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.focus();
        ta.select();
        try { document.execCommand('copy'); } catch(e) {}
        document.body.removeChild(ta);
    }
    function markCopied(b) {
        var orig = b.textContent;
        b.textContent = 'Copied!';
        b.style.background = '#22c55e';
        setTimeout(function() {
            b.textContent = orig;
            b.style.background = '#7c6af7';
        }, 1800);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function() {
            markCopied(btn);
        }).catch(function() {
            doFallback(text);
            markCopied(btn);
        });
    } else {
        doFallback(text);
        markCopied(btn);
    }
}

function showTab(name) {
    var tabs = ['twitter', 'youtube', 'linkedin'];
    tabs.forEach(function(t) {
        var panel = document.getElementById('tab-' + t);
        var btn = document.getElementById('tab-btn-' + t);
        if (panel) panel.style.display = (t === name) ? 'block' : 'none';
        if (btn) {
            btn.style.borderBottom = (t === name) ? '2px solid #7c6af7' : '2px solid transparent';
            btn.style.color = (t === name) ? '#7c6af7' : '#888';
        }
    });
}
"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Content Intelligence Report</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: #0d0d0d;
    color: #e8e8e8;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    min-height: 100vh;
    padding: 0 0 60px 0;
  }}
  .container {{ max-width: 960px; margin: 0 auto; padding: 0 24px; }}
  h1 {{ font-size: 1.6rem; font-weight: 700; color: #e8e8e8; }}
  h2 {{ font-size: 1.15rem; font-weight: 600; color: #e8e8e8; margin-bottom: 16px; }}
  .label {{ font-family: monospace; font-size: 0.72rem; color: #7c6af7; letter-spacing: 0.08em; text-transform: uppercase; }}
  .muted {{ color: #888; font-size: 0.85rem; }}
  .section {{ background: #161616; border: 1px solid #2a2a2a; border-radius: 12px; padding: 24px; margin-bottom: 24px; }}
  .summary-bar {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-bottom: 10px; }}
</style>
</head>
<body>

<!-- HEADER -->
<div style="background:#161616;border-bottom:1px solid #2a2a2a;padding:20px 0;margin-bottom:28px;">
  <div class="container">
    <div class="label" style="margin-bottom:6px;">Content Intelligence Report</div>
    <h1>{_e(timeframe)}</h1>
    <div style="margin-top:8px;display:flex;gap:20px;flex-wrap:wrap;align-items:center;">
      <span class="muted" style="font-family:monospace;">Generated: {_e(run_date)}</span>
      <span class="muted" style="font-family:monospace;">Active platforms: {active_count}</span>
    </div>
  </div>
</div>

<div class="container">

<!-- SUMMARY BAR -->
<div class="section" style="margin-bottom:20px;">
  <div class="summary-bar">
    <span style="font-family:monospace;font-size:0.85rem;color:#888;margin-right:8px;">Total posts scraped: <strong style="color:#e8e8e8;">{total_posts}</strong></span>
    {badges_html}
  </div>
</div>

<!-- FAILURE BAR -->
{failure_bar}

<!-- ANALYSIS SECTION -->
<div class="section">
  <h2>Platform Analysis</h2>
  {tabs_html}
</div>

<!-- GENERATED CONTENT -->
<div class="section">
  <h2>Generated Tweets</h2>
  {tweets_html}
</div>

<div class="section">
  <h2>Generated LinkedIn Posts</h2>
  {linkedin_html}
</div>

<div class="section">
  <h2>Generated YouTube Shorts</h2>
  {youtube_html}
</div>

<!-- FOOTER -->
<div style="border-top:1px solid #2a2a2a;padding-top:24px;margin-top:8px;">
  <div class="label" style="margin-bottom:14px;">Scrapers Used</div>
  {footer_scrapers}
</div>

</div><!-- /container -->

<script>
{js}
</script>
</body>
</html>"""

    return html
