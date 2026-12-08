#!/usr/bin/env python3
"""Generate the static GitHub Pages site from the repository's Markdown guides.

Requires Python-Markdown 3.10.2. Generated HTML is checked in so GitHub Pages
can serve the site directly without a build service or JavaScript rendering.
"""
from __future__ import annotations
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit

import markdown

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
GUIDE = DOCS / 'guide'
REPO = 'https://github.com/LoganDoesThings/open-game-library'
GROUPS = [
 ('Start here', [
  ('Getting started', 'getting-started.md', 'Install Savepoint, add a game and choose a core.'),
  ('Console support', 'console-support.md', 'See what has been tested and what remains experimental.'),
  ('Compatibility evidence', 'compatibility-matrix.md', 'Review dated, title-specific test results.'),
  ('Troubleshooting', 'troubleshooting.md', 'Diagnose common launch, audio, input and save issues.'),
  ('Package validation', 'package-validation.md', 'Understand available builds, checks and release status.'),
 ]),
 ('Set up your computer', [
  ('Linux distributions', 'linux-distributions.md', 'Install dependencies and review the Linux test matrix.'),
  ('Windows validation', 'windows-validation.md', 'Understand Windows setup and validation boundaries.'),
  ('macOS preview', 'macos.md', 'Set up the macOS source preview.'),
  ('Console setup', 'console-setup.md', 'Prepare system folders and import selected files.'),
 ]),
 ('Using Savepoint', [
  ('Controllers', 'controller-support.md', 'Connect devices and configure input.'),
  ('Brawl keyboard guide', 'brawl-keyboard.md', 'Learn movement, attacks, charging and defense.'),
  ('Performance', 'performance.md', 'Adjust display and supported core settings.'),
  ('Nintendo 3DS', 'nintendo-3ds-testing.md', 'Dual screens, 3DS tests and encrypted content.'),
  ('Nintendo DS testing', 'ds-test.md', 'Read the DeSmuME test notes.'),
  ('Wii testing', 'wii-test.md', 'Read the Dolphin test notes.'),
 ]),
 ('Modern systems', [
  ('Modern console status', 'modern-consoles.md', 'Understand experimental and library-only systems.'),
  ('Xbox engineering', 'xbox-engine-path.md', 'Follow the Xbox integration work.'),
  ('Xbox One bridge', 'xvalkyrie-bridge.md', 'Review the experimental Windows bridge and its limits.'),
  ('Windows laptop test', 'xbox-one-windows-laptop-test.md', 'Run the Xbox One bridge preflight.'),
  ('Modern file inspection', 'modern-console-inspection.md', 'Inspect supported files without running a game.'),
  ('Modern console tests', 'modern-console-smoke-test.md', 'Read the smoke-test notes.'),
  ('PS5 and Xbox One research', 'ps5-xbox-one-research.md', 'Explore early backend research.'),
 ]),
 ('Project', [
  ('Roadmap', '../ROADMAP.md', 'See the next priorities and known limits.'),
  ('Open test content', 'open-console-test-content.md', 'Review test candidates and their outcomes.'),
  ('Windows package history', 'windows-package-validation.md', 'Review the earlier Windows package test.'),
  ('RetroArch comparison', 'retroarch-comparison.md', 'Compare approaches and libretro host features.'),
 ]),
]
ITEMS = [item for _, group in GROUPS for item in group]
PATHS = {(DOCS / source).resolve(): Path(source).stem + '.html' for _, source, _ in ITEMS}


def nav(active='', prefix=''):
    out = []
    for group, items in GROUPS:
        out.append(f'<div class="nav-group"><p>{html.escape(group)}</p>')
        for title, source, _ in items:
            target = PATHS[(DOCS / source).resolve()]
            current = ' class="active" aria-current="page"' if target == active else ''
            out.append(f'<a href="{prefix}guide/{target}"{current}>{html.escape(title)}</a>')
        out.append('</div>')
    return ''.join(out)


def rewrite_links(content, source):
    def change(match):
        raw = html.unescape(match.group(1))
        split = urlsplit(raw)
        if split.scheme or raw.startswith(('#', '//', 'mailto:')):
            return match.group(0)
        path = (source.parent / split.path).resolve()
        if path in PATHS:
            destination = PATHS[path]
        else:
            try:
                relative = path.relative_to(ROOT).as_posix()
            except ValueError:
                return match.group(0)
            destination = f'{REPO}/blob/main/{relative}'
        if split.query:
            destination += '?' + split.query
        if split.fragment:
            destination += '#' + split.fragment
        return 'href="' + html.escape(destination, quote=True) + '"'
    return re.sub(r'href="([^"]+)"', change, content)


def render_toc(tokens):
    """Render only headings below the page title, preserving their nesting."""
    def entries(items):
        if not items:
            return ''
        return '<ul>' + ''.join(
            '<li><a href="#' + html.escape(item['id'], quote=True) + '">'
            + html.escape(item['name']) + '</a>' + entries(item['children']) + '</li>'
            for item in items
        ) + '</ul>'
    return entries([child for token in tokens for child in (token['children'] if token['level'] == 1 else [token])])


def shell(title, main, sidebar, toc='', prefix='', home=False):
    page_title = 'Savepoint Docs' if home else title + ' | Savepoint Docs'
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0b0b0e"><meta name="description" content="Project Savepoint documentation and compatibility guides.">
<title>{html.escape(page_title)}</title><link rel="stylesheet" href="{prefix}site.css"><script src="{prefix}site.js" defer></script></head>
<body data-base="{prefix}"><a class="skip" href="#main">Skip to content</a>
<header class="topbar"><div class="topbar-inner"><a class="brand" href="{prefix}index.html"><span class="brand-icon" aria-hidden="true">✳</span><span>SAVEPOINT <b>DOCS</b></span></a>
<div class="search-wrap"><label class="sr-only" for="doc-search">Search documentation</label><span class="search-icon" aria-hidden="true">⌕</span><input id="doc-search" type="search" autocomplete="off" placeholder="Search documentation" aria-controls="search-results" aria-expanded="false"><kbd>/</kbd><div id="search-results" class="search-results" hidden></div></div>
<a class="top-link" href="{REPO}">GitHub <span aria-hidden="true">↗</span></a></div></header>
<details class="mobile-nav"><summary>Browse documentation <span aria-hidden="true">⌄</span></summary><nav aria-label="Mobile documentation navigation"><a class="overview-link{' active' if home else ''}" href="{prefix}index.html"{' aria-current="page"' if home else ''}>Overview</a>{sidebar}</nav></details>
<div class="layout"><aside class="sidebar"><div class="sidebar-inner"><div class="sidebar-label">DOCUMENTATION <span>01 / 01</span></div><nav aria-label="Documentation navigation"><a class="overview-link{' active' if home else ''}" href="{prefix}index.html"{' aria-current="page"' if home else ''}>Overview</a>{sidebar}</nav><div class="sidebar-bottom"><span class="status-dot"></span> EARLY DEVELOPMENT</div></div></aside>
<main id="main" class="main-content"><details class="mobile-outline"><summary>On this page</summary>{toc}</details>{main}<footer class="doc-footer"><span>PROJECT SAVEPOINT <span class="footer-slash">/</span> DOCUMENTATION</span><a href="{REPO}/blob/main/README.md">View on GitHub ↗</a></footer></main>
<aside class="page-outline" aria-label="On this page">{toc}</aside></div></body></html>'''


def home_page():
    side = nav()
    main = f'''<div class="breadcrumb"><span>DOCUMENTATION</span><span>/</span> OVERVIEW</div>
<div class="intro" id="top"><p class="eyebrow"><span class="status-dot"></span> PROJECT SAVEPOINT <span class="eyebrow-sep">/</span> EARLY DEVELOPMENT</p>
<h1>Your library.<br><span>One place.</span></h1><p class="intro-copy">A Linux-first game library with its own experimental core host. Start with the basics, explore a system, or follow the work in progress.</p>
<div class="actions"><a class="button primary" href="guide/getting-started.html">Get started <span>→</span></a><a class="button secondary" href="guide/console-support.html">Explore compatibility <span>↗</span></a></div></div>
<div class="notice"><span class="notice-mark">i</span><div><strong>A prototype in active development</strong><p>Cores, games and firmware are supplied separately. A successful startup is not a gameplay certification. Switch, PS5 and Xbox One are library-only.</p></div></div>
<section class="home-section" id="find-your-way"><span id="start" class="anchor-alias"></span><span id="features" class="anchor-alias"></span><div class="section-label"><span>01 / DOCUMENTATION</span><span>THE ESSENTIALS</span></div><h2>Find your way around.</h2><p class="section-copy">Everything you need to set up your library and understand what works today.</p>
<div class="cards"><a class="card" href="guide/getting-started.html"><span class="card-icon">↗</span><span class="card-arrow">↗</span><h3>Get started</h3><p>Install Savepoint, add your games and choose a compatible core.</p><span class="card-meta">START HERE / 01</span></a>
<a class="card" href="guide/console-support.html"><span class="card-icon">▦</span><span class="card-arrow">↗</span><h3>Console support</h3><p>See tested systems, experimental paths and current limitations.</p><span class="card-meta">COMPATIBILITY / 02</span></a>
<a class="card" href="guide/controller-support.html"><span class="card-icon">⌘</span><span class="card-arrow">↗</span><h3>Controls &amp; input</h3><p>Configure keyboard and controller bindings and review device support.</p><span class="card-meta">INPUT / 03</span></a>
<a class="card" href="guide/nintendo-3ds-testing.html"><span class="card-icon">▤</span><span class="card-arrow">↗</span><h3>DS &amp; 3DS screens</h3><p>Explore dual-screen layouts, touch input and 3DS test results.</p><span class="card-meta">HANDHELDS / 04</span></a></div></section>
<section class="home-section" id="current-status"><span id="systems" class="anchor-alias"></span><span id="platforms" class="anchor-alias"></span><div class="section-label"><span>02 / STATUS</span><span>WHAT WE KNOW</span></div><h2>Built in the open.</h2><p class="section-copy">Savepoint is early software. Follow the evidence for each platform as it evolves.</p>
<div class="status-list"><a href="guide/linux-distributions.html"><span class="status-num">01</span><span><strong>Linux</strong><small>Primary development target · selected distro source CI</small></span><span class="status-badge">PRIMARY</span><span class="list-arrow">↗</span></a>
<a href="guide/windows-validation.html"><span class="status-num">02</span><span><strong>Windows</strong><small>Experimental ZIP · host startup checked</small></span><span class="status-badge subtle">EXPERIMENTAL</span><span class="list-arrow">↗</span></a>
<a href="guide/macos.html"><span class="status-num">03</span><span><strong>macOS</strong><small>Source preview · selected source CI</small></span><span class="status-badge subtle">PREVIEW</span><span class="list-arrow">↗</span></a></div>
<div class="release-note"><span>RECENT TESTS /</span> A Wii game entered a short match; 3DS homebrew saved and restored a score. Both used simulated input. <a href="guide/console-support.html">See console status →</a></div>
<div class="release-note"><span>RELEASES /</span> The newer alpha.4 builds are a draft pending redistribution review; a later Linux build is local only. <a href="guide/package-validation.html">See package validation →</a></div></section>
<section class="home-section architecture" id="architecture"><div class="section-label"><span>03 / ARCHITECTURE</span><span>HOW IT FITS</span></div><h2>One app, interchangeable cores.</h2><p class="section-copy">Savepoint connects your library to compatible third-party libretro cores through its own host. It does not require RetroArch.</p><img src="site-assets/savepoint-architecture.svg" alt="Architecture diagram connecting the Savepoint library, host, third-party cores, SDL and local data"><p class="caption">A separate host process is not a security sandbox. Cores, games and firmware are not included.</p></section>
<section class="next-panel" id="roadmap"><div><p class="eyebrow">THE ROAD AHEAD</p><h2>There’s more to build.</h2><p>Interactive testing, reliable saves, platform support and more.</p></div><a class="button secondary" href="guide/ROADMAP.html">View the roadmap →</a></section>'''
    toc='<div class="outline-title">ON THIS PAGE</div><a href="#find-your-way">Find your way</a><a href="#current-status">Current status</a><a href="#architecture">Architecture</a><a href="#roadmap">Roadmap</a>'
    return shell('Overview', main, side, toc, home=True)


def main():
    GUIDE.mkdir(parents=True, exist_ok=True)
    (DOCS / 'site-assets').mkdir(exist_ok=True)
    shutil.copyfile(ROOT / 'assets/savepoint-architecture.svg', DOCS / 'site-assets/savepoint-architecture.svg')
    search = []
    for title, src, description in ITEMS:
        source = (DOCS / src).resolve()
        text = source.read_text(encoding='utf-8')
        converter = markdown.Markdown(extensions=['fenced_code', 'tables', 'sane_lists', 'toc'], extension_configs={'toc': {'permalink': False}})
        content = converter.convert(text)
        content = rewrite_links(content, source)
        # The site template supplies the page H1 and breadcrumb.
        heading = re.match(r'^\s*<h1 id="([^"]+)">.*?</h1>\s*', content, flags=re.S)
        heading_id = heading.group(1) if heading else 'overview'
        if heading:
            content = content[heading.end():]
        name = PATHS[source]
        body = f'<div class="breadcrumb"><a href="../index.html">DOCUMENTATION</a><span>/</span>{html.escape(title.upper())}</div><article class="article"><h1 id="{html.escape(heading_id, quote=True)}">{html.escape(title)}</h1><p class="page-summary">{html.escape(description)}</p>{content}</article>'
        toc = render_toc(converter.toc_tokens)
        toc = '<div class="outline-title">ON THIS PAGE</div><div class="toc">' + (toc or f'<a href="#{html.escape(heading_id, quote=True)}">Overview</a>') + '</div>'
        (GUIDE / name).write_text(shell(title, body, nav(name, '../'), toc, '../'), encoding='utf-8')
        plain = re.sub(r'<[^>]+>', ' ', content)
        search.append({'title': title, 'description': description, 'url': 'guide/' + name, 'text': html.unescape(plain)[:20000]})
    (DOCS / 'index.html').write_text(home_page(), encoding='utf-8')
    (DOCS / 'search-index.json').write_text(json.dumps(search, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f'Generated overview and {len(ITEMS)} documentation pages.')

if __name__ == '__main__':
    main()
