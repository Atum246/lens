"""
💻 CLI — Command-line interface for Lens
"""

import sys
import os
import json
import click


def get_lens(**kwargs):
    """Get a Lens instance with CLI-provided options"""
    from lens.core.engine import Lens
    return Lens(**kwargs)


@click.group()
@click.version_option(version="1.0.0", prog_name="🔭 Lens")
@click.option("--no-cache", is_flag=True, help="Disable caching 💾")
@click.option("--no-rate-limit", is_flag=True, help="Disable rate limiting 📊")
@click.option("--no-privacy", is_flag=True, help="Disable privacy mode 🔒")
@click.option("--timeout", default=30, help="Request timeout in seconds ⏱️")
@click.option("--proxy", default=None, help="Proxy URL (socks5://, http://) 🧅")
@click.option("--dry-run", is_flag=True, help="Dry run — show what would happen 🧪")
@click.pass_context
def cli(ctx, no_cache, no_rate_limit, no_privacy, timeout, proxy, dry_run):
    """
    🔭 Lens — The Web God for AI Agents

    Universal web search & research engine. Free. Open Source. No API keys.

    Give every AI agent eyes on the web. 🌐
    """
    ctx.ensure_object(dict)
    ctx.obj["dry_run"] = dry_run
    ctx.obj["lens_kwargs"] = {
        "cache_enabled": not no_cache,
        "rate_limit": not no_rate_limit,
        "privacy_mode": not no_privacy,
        "timeout": timeout,
        "proxy": proxy,
    }


@cli.command()
@click.argument("query")
@click.option("-n", "--num", default=10, help="Number of results")
@click.option("-e", "--engine", default=None, help="Search engine (duckduckgo, wikipedia, hackernews, reddit, stackoverflow, academic, google_news)")
@click.option("-t", "--type", "search_type", default="web", help="Search type (web, images, news, videos, academic)")
@click.option("--time-range", default=None, help="Time filter (d, w, m, y)")
@click.option("-f", "--format", "output_format", default="text", help="Output format (text, json, markdown)")
@click.pass_context
def search(ctx, query, num, engine, search_type, time_range, output_format):
    """🔍 Search the web"""
    if ctx.obj["dry_run"]:
        click.echo(f"🧪 [DRY RUN] Would search: '{query}' (engine={engine}, type={search_type}, n={num})")
        return

    lens = get_lens(**ctx.obj["lens_kwargs"])
    results = lens.search(
        query=query,
        num_results=num,
        engine=engine,
        search_type=search_type,
        time_range=time_range,
    )

    if output_format == "json":
        click.echo(json.dumps([r.to_dict() for r in results], indent=2))
    elif output_format == "markdown":
        click.echo(f"# 🔍 Search Results for: {query}\n")
        for r in results:
            click.echo(f"### {r.position}. {r.title}")
            click.echo(f"🔗 {r.url}")
            if r.snippet:
                click.echo(f"📝 {r.snippet}")
            click.echo(f"🏷️ Source: {r.source_engine}")
            click.echo()
    else:
        click.echo(f"\n🔍 Search results for: '{query}' ({len(results)} results)\n{'─' * 60}")
        for r in results:
            click.echo(f"\n  {r.position}. 📌 {click.style(r.title, bold=True)}")
            click.echo(f"     🔗 {click.style(r.url, fg='cyan')}")
            if r.snippet:
                click.echo(f"     📝 {r.snippet[:120]}{'...' if len(r.snippet) > 120 else ''}")
            click.echo(f"     🏷️ {r.source_engine}")
        click.echo(f"\n{'─' * 60}")


@cli.command()
@click.argument("url")
@click.option("--html", is_flag=True, help="Include HTML in output")
@click.option("--no-images", is_flag=True, help="Skip image extraction")
@click.option("-f", "--format", "output_format", default="text", help="Output format (text, json)")
@click.pass_context
def extract(ctx, url, html, no_images, output_format):
    """📄 Extract content from a URL"""
    if ctx.obj["dry_run"]:
        click.echo(f"🧪 [DRY RUN] Would extract: {url}")
        return

    lens = get_lens(**ctx.obj["lens_kwargs"])
    result = lens.extract(url=url, include_html=html, include_images=not no_images)

    if output_format == "json":
        click.echo(json.dumps(result.to_dict(), indent=2))
    else:
        click.echo(f"\n📄 Content extracted from: {click.style(url, fg='cyan')}\n{'─' * 60}")
        if result.title:
            click.echo(f"  📌 Title: {click.style(result.title, bold=True)}")
        if result.author:
            click.echo(f"  👤 Author: {result.author}")
        if result.publish_date:
            click.echo(f"  📅 Date: {result.publish_date}")
        click.echo(f"  📊 Words: {result.word_count}")
        click.echo(f"  🏷️ Type: {result.content_type}")
        click.echo(f"  ⏱️ Extraction time: {result.extraction_time}s")
        click.echo(f"\n{'─' * 60}")
        click.echo(result.text[:5000])
        if len(result.text) > 5000:
            click.echo(f"\n... [{len(result.text) - 5000} more characters]")
        click.echo(f"{'─' * 60}")


@cli.command()
@click.argument("query")
@click.option("-d", "--depth", default="medium", type=click.Choice(["shallow", "medium", "deep"]), help="Research depth")
@click.option("--max-sources", default=None, type=int, help="Max sources to read")
@click.option("--academic", is_flag=True, help="Include academic papers")
@click.option("-f", "--format", "output_format", default="text", help="Output format (text, json, markdown)")
@click.pass_context
def research(ctx, query, depth, max_sources, academic, output_format):
    """🧠 Deep research on a topic"""
    if ctx.obj["dry_run"]:
        click.echo(f"🧪 [DRY RUN] Would research: '{query}' (depth={depth}, academic={academic})")
        return

    lens = get_lens(**ctx.obj["lens_kwargs"])

    with click.spinner(f"🧠 Researching '{query}' (depth: {depth})..."):
        report = lens.research(
            query=query,
            depth=depth,
            max_sources=max_sources,
            include_academic=academic,
        )

    if output_format == "json":
        click.echo(json.dumps(report.to_dict(), indent=2))
    elif output_format == "markdown":
        click.echo(f"# 🧠 Research Report: {query}\n")
        click.echo(f"**Depth:** {report.depth} | **Time:** {report.research_time}s | **Sources:** {len(report.sources)}\n")
        if report.summary:
            click.echo(f"## 📝 Summary\n\n{report.summary}\n")
        if report.key_points:
            click.echo("## 🎯 Key Points\n")
            for pt in report.key_points:
                click.echo(f"- {pt}")
            click.echo()
        if report.sources:
            click.echo("## 📎 Sources\n")
            for s in report.sources:
                click.echo(f"- [{s.title}]({s.url}) (relevance: {s.relevance_score})")
    else:
        click.echo(f"\n🧠 Research Report: '{query}'\n{'═' * 60}")
        click.echo(f"  📊 Depth: {report.depth} | ⏱️ Time: {report.research_time}s")
        click.echo(f"  🔍 Searches: {report.total_searches} | 📄 Pages read: {report.total_pages_read}")
        click.echo(f"{'═' * 60}")

        if report.summary:
            click.echo(f"\n📝 SUMMARY:\n")
            click.echo(report.summary)

        if report.key_points:
            click.echo(f"\n🎯 KEY POINTS:\n")
            for i, pt in enumerate(report.key_points, 1):
                click.echo(f"  {i}. {pt}")

        if report.sources:
            click.echo(f"\n📎 SOURCES ({len(report.sources)}):\n")
            for s in report.sources:
                click.echo(f"  • {click.style(s.title, bold=True)}")
                click.echo(f"    🔗 {click.style(s.url, fg='cyan')}")
                click.echo(f"    📊 Relevance: {s.relevance_score} | 📄 Words: {s.word_count}")

        click.echo(f"\n{'═' * 60}")


@cli.command()
@click.argument("urls", nargs=-1, required=True)
@click.option("-f", "--format", "output_format", default="text", help="Output format (text, json)")
@click.pass_context
def check(ctx, urls, output_format):
    """🔗 Check if URLs are alive"""
    if ctx.obj["dry_run"]:
        click.echo(f"🧪 [DRY RUN] Would check {len(urls)} URLs")
        return

    lens = get_lens(**ctx.obj["lens_kwargs"])
    statuses = lens.check_links(list(urls))

    if output_format == "json":
        click.echo(json.dumps([s.to_dict() for s in statuses], indent=2))
    else:
        click.echo(f"\n🔗 Link Check Results ({len(statuses)} URLs)\n{'─' * 60}")
        for s in statuses:
            icon = "✅" if s.alive else "💀"
            click.echo(f"  {icon} {click.style(s.url, bold=True)}")
            click.echo(f"     Status: {s.status_code} | Time: {s.response_time}s")
            if s.redirect_url:
                click.echo(f"     → Redirects to: {s.redirect_url}")
            if s.error:
                click.echo(f"     ⚠️ Error: {s.error}")
        click.echo(f"\n{'─' * 60}")
        alive = sum(1 for s in statuses if s.alive)
        click.echo(f"  📊 Alive: {alive} | Dead: {len(statuses) - alive}")


@cli.command()
@click.argument("url")
@click.option("-f", "--format", "output_format", default="text", help="Output format (text, json)")
@click.pass_context
def metadata(ctx, url, output_format):
    """🏷️ Extract metadata from a URL"""
    if ctx.obj["dry_run"]:
        click.echo(f"🧪 [DRY RUN] Would extract metadata from: {url}")
        return

    lens = get_lens(**ctx.obj["lens_kwargs"])
    meta = lens.metadata(url)

    if output_format == "json":
        click.echo(json.dumps(meta.to_dict(), indent=2))
    else:
        click.echo(f"\n🏷️ Metadata for: {click.style(url, fg='cyan')}\n{'─' * 60}")
        if meta.title:
            click.echo(f"  📌 Title: {click.style(meta.title, bold=True)}")
        if meta.description:
            click.echo(f"  📝 Description: {meta.description[:200]}")
        if meta.author:
            click.echo(f"  👤 Author: {meta.author}")
        if meta.language:
            click.echo(f"  🌍 Language: {meta.language}")
        if meta.keywords:
            click.echo(f"  🏷️ Keywords: {', '.join(meta.keywords[:10])}")
        if meta.og_title:
            click.echo(f"\n  📱 Open Graph:")
            click.echo(f"     Title: {meta.og_title}")
            if meta.og_description:
                click.echo(f"     Description: {meta.og_description[:150]}")
            if meta.og_image:
                click.echo(f"     Image: {meta.og_image}")
        click.echo(f"\n  📊 Content Type: {meta.content_type} | Words: {meta.word_count}")
        click.echo(f"  🖼️ Has Images: {'Yes' if meta.has_images else 'No'} | 🎥 Video: {'Yes' if meta.has_video else 'No'}")
        click.echo(f"{'─' * 60}")


@cli.command()
@click.argument("text_file", type=click.Path(exists=True))
@click.option("-l", "--length", default="standard", type=click.Choice(["brief", "standard", "detailed"]), help="Summary length")
@click.option("--max-sentences", default=None, type=int, help="Max sentences")
@click.pass_context
def summarize(ctx, text_file, length, max_sentences):
    """📝 Summarize a text file"""
    if ctx.obj["dry_run"]:
        click.echo(f"🧪 [DRY RUN] Would summarize: {text_file} (length={length})")
        return

    lens = get_lens(**ctx.obj["lens_kwargs"])

    with open(text_file, "r") as f:
        text = f.read()

    result = lens.summarize(text=text, length=length, max_sentences=max_sentences)

    click.echo(f"\n📝 Summary ({length}):\n{'─' * 60}")
    click.echo(result.summary)
    click.echo(f"\n{'─' * 60}")
    click.echo(f"📊 Original: {result.original_length} chars | Summary: {result.summary_length} chars")
    click.echo(f"📊 Compression: {result.compression_ratio}x")

    if result.top_keywords:
        click.echo(f"\n🏷️ Top Keywords:")
        for word, count in result.top_keywords[:10]:
            click.echo(f"   {word}: {count}")


@cli.command()
@click.option("-p", "--port", default=8080, help="Port to listen on")
@click.option("-h", "--host", default="0.0.0.0", help="Host to bind to")
@click.pass_context
def serve(ctx, port, host):
    """🚀 Start the REST API + MCP server"""
    kwargs = ctx.obj["lens_kwargs"]

    click.echo(f"""
🔭 ════════════════════════════════════════════════════════
   LENS — The Web God for AI Agents
   ════════════════════════════════════════════════════════

   🚀 Server starting on {host}:{port}
   📖 API Docs: http://localhost:{port}/docs
   📖 ReDoc:    http://localhost:{port}/redoc
   🔭 Root:     http://localhost:{port}/

   🔍 Search:    GET /api/v1/search?q=your+query
   📄 Extract:   POST /api/v1/extract
   🧠 Research:  POST /api/v1/research
   🔗 Check:     GET /api/v1/check?url=https://example.com
   🏷️ Metadata:  GET /api/v1/metadata?url=https://example.com
   📝 Summarize: POST /api/v1/summarize

   Press Ctrl+C to stop 🔴
══════════════════════════════════════════════════════════
    """)

    import uvicorn
    from lens.api.server import create_app

    app = create_app(
        cache_enabled=kwargs["cache_enabled"],
        rate_limit=kwargs["rate_limit"],
        privacy_mode=kwargs["privacy_mode"],
        timeout=kwargs["timeout"],
        proxy=kwargs["proxy"],
    )

    uvicorn.run(app, host=host, port=port)


def main():
    """Entry point for the CLI"""
    cli()


if __name__ == "__main__":
    main()
