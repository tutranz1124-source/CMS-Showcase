"""Small server-rendered public pages; no external fetching or proxying."""
from html import escape
import re
from urllib.parse import urlencode

from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse

from .content_models import SiteSettings
from .content_routes import read_settings
from .db import connection, project_record
from .models import Project
from .media import is_upload

UTM_KEYS = ("utm_source", "utm_medium", "utm_campaign")


def campaign_query(request: Request, sample=False):
    labels = {}
    for key in UTM_KEYS:
        value = request.query_params.get(key, "")
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value):
            labels[key] = value
    if sample and not labels:
        labels = {"utm_source": "sample", "utm_medium": "landing-page", "utm_campaign": "sample-property"}
    return "?" + urlencode(labels) if labels else ""


def page_response(brand, title, description, content, query=""):
    # All dynamic text/attributes are escaped before insertion into trusted markup.
    home = escape("/" + query + "#projects", quote=True)
    admin = "/#admin"
    body = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description, quote=True)}">
<link rel="stylesheet" href="/styles.css?v=photos-18">
</head>
<body>
<a class="skip-link button" href="#main-content">Skip to content</a>
<header class="topbar"><a class="brand" href="{home}">{escape(brand)}</a>
<nav aria-label="Navigation"><a href="{home}">Properties</a><a href="{admin}">CMS workspace</a></nav></header>
<aside class="notice">Local full-stack edition · Fictional properties only.</aside>
<main class="public-detail" id="main-content" tabindex="-1"><section class="section"><a class="back-link" href="{home}">← All properties</a>{content}</section></main>
<footer>{escape(brand)} · Independent fictional CMS portfolio project</footer>
</body></html>"""
    return HTMLResponse(body, headers={
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
        "Content-Security-Policy": "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
    })


def load_published(path, slug):
    with connection(path) as db:
        db.execute("BEGIN")
        row = db.execute("SELECT * FROM projects WHERE slug = ? AND status = 'published'", (slug,)).fetchone()
        if row is None:
            raise HTTPException(404, "Project not found")
        return Project.model_validate(project_record(row)), read_settings(db, "site", SiteSettings)


def art_class(project):
    if project.coverImage != "auto" and not is_upload(project.coverImage):
        return "art-" + project.coverImage
    return {"p2": "art-meridian", "p3": "art-studio"}.get(project.id, "art-canopy")


def art_accessibility(project):
    if project.coverAlt:
        return 'role="img" aria-label="' + escape(project.coverAlt, quote=True) + '"'
    return 'aria-hidden="true"'


def art_markup(project):
    image = ""
    if is_upload(project.coverImage):
        image = f'<img class="uploaded-image" decoding="async" src="/api/media/{escape(project.coverImage, quote=True)}" alt="">'
    return f'<div class="property-art detail-art {art_class(project)}" {art_accessibility(project)}>{image}</div>'


def property_content(project):
    facts = "".join(f'<span>{escape(value)}</span>' for value in
                    (project.propertyType, project.developmentStage) if value)
    result = f'<div class="detail-facts">{facts}</div>' if facts else ""
    if project.extendedDescription:
        result += f'<section class="detail-section"><h2>About the property</h2><p class="detail-long-copy">{escape(project.extendedDescription)}</p></section>'
    if project.highlights:
        points = "".join(f"<li>{escape(value)}</li>" for value in project.highlights)
        result += f'<section class="detail-section"><h2>Highlights</h2><ul class="detail-highlights">{points}</ul></section>'
    if project.gallery:
        images = []
        for index, key in enumerate(project.gallery, 1):
            art = "art-canopy" if is_upload(key) else "art-" + key
            image = f'<img class="uploaded-image" loading="lazy" decoding="async" src="/api/media/{escape(key, quote=True)}" alt="">' if is_upload(key) else ""
            images.append(f'<figure><div class="property-art {art}" aria-hidden="true">{image}</div><figcaption>Illustrative view {index}</figcaption></figure>')
        result += '<section class="detail-section"><h2>Gallery</h2><div class="detail-gallery">' + "".join(images) + "</div></section>"
    return result


def project_page(path, slug, request):
    project, site = load_published(path, slug)
    query = campaign_query(request)
    consult = escape("/" + query + "#consultation/" + project.slug, quote=True)
    campaign = ""
    if project.landingUrl:
        href = escape("/campaigns/" + project.slug + query, quote=True)
        campaign = f'<a class="button secondary" href="{href}">Explore campaign</a>'
    content = f"""<article><p class="eyebrow">The collection</p>
<h1 class="admin-title">{escape(project.title)}</h1>
<p class="detail-location">{escape(project.location)}</p>
{art_markup(project)}
<p class="detail-description">{escape(project.description)}</p>
{property_content(project)}
<div class="actions"><a class="button" href="{consult}">Request sample consultation</a>{campaign}</div>
</article>"""
    return page_response(site.brand, project.seoTitle or project.title + " — " + site.brand,
                         project.seoDescription or project.description[:160], content, query)


def campaign_page(path, slug, request):
    project, site = load_published(path, slug)
    if not project.landingUrl:
        raise HTTPException(404, "Campaign not found")
    sample = project.landingUrl == "./landing-demo.html"
    query = campaign_query(request, sample=sample)
    project_href = escape("/projects/" + project.slug + query, quote=True)
    source = "?source=sample-campaign" if sample else ""
    consult = escape("/" + query + "#consultation/" + project.slug + source, quote=True)
    if sample:
        campaign = f"""{art_markup(project)}
<p>Imagine contemporary homes arranged around landscaped gardens and shared spaces.</p>
<p class="muted">Fictional campaign hosted on this CMS. No external provider is contacted.</p>"""
    else:
        href = escape(project.landingUrl, quote=True)
        campaign = f"""<p>This project's campaign is hosted by an external website. The next link opens that website directly; no proxy or domain masking is used.</p>
<p><a class="button secondary" href="{href}" target="_blank" rel="noopener noreferrer">Open external campaign</a></p>"""
    content = f"""<article><p class="eyebrow">Property campaign</p>
<h1 class="admin-title">{escape(project.title)}</h1>
<p>{escape(project.description)}</p>{campaign}
<div class="actions"><a class="button" href="{consult}">Request sample consultation</a><a href="{project_href}">Back to project</a></div></article>"""
    return page_response(site.brand, project.title + " campaign — " + site.brand,
                         project.description[:160], content, query)
