"""
eBay data source: the official eBay Browse API (no scraping). Requires a free
eBay Developer account; the App ID (Client ID) and Cert ID (Client Secret)
are read from the .env file - see README.

Pricing: the eBay Browse API is free to use (no per-call billing like an
AI API). The default rate limit is around 5,000 calls/day, far more than
this bot needs even running hourly. You do need to register a free eBay
Developer account and create an application to get an App ID (Client ID)
and Cert ID (Client Secret) - see:
https://developer.ebay.com/api-docs/static/oauth-client-credentials-grant.html
"""

import os
import base64
import requests


class EbayApiError(Exception):
    """Raised when the eBay API cannot be reached or returns an error."""


ScraperError = EbayApiError  # name used in the original version


def _credentials():
    return os.environ.get("EBAY_APP_ID", ""), os.environ.get("EBAY_CERT_ID", "")

TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"
SEARCH_URL = "https://api.ebay.com/buy/browse/v1/item_summary/search"

_cached_token = {"value": None}


def is_configured():
    app_id, cert_id = _credentials()
    return bool(app_id and cert_id)


def _get_access_token():
    """
    Gets an OAuth2 application access token using the client credentials
    grant (no user login needed - this is for public browsing scope only).
    Cached for the process lifetime to avoid requesting a new token on
    every scrape cycle (tokens are valid for a couple of hours).
    """
    if _cached_token["value"]:
        return _cached_token["value"]

    app_id, cert_id = _credentials()
    credentials = f"{app_id}:{cert_id}"
    encoded = base64.b64encode(credentials.encode()).decode()

    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Authorization": f"Basic {encoded}",
    }
    data = {
        "grant_type": "client_credentials",
        "scope": "https://api.ebay.com/oauth/api_scope",
    }

    try:
        response = requests.post(TOKEN_URL, headers=headers, data=data, timeout=15)
    except requests.exceptions.RequestException as e:
        raise ScraperError(f"eBay API auth request failed: {e}")

    if response.status_code != 200:
        raise ScraperError(
            f"eBay API auth failed (status {response.status_code}): {response.text[:200]}"
        )

    token = response.json().get("access_token")
    if not token:
        raise ScraperError("eBay API auth response had no access_token")

    _cached_token["value"] = token
    return token


def search_ebay_api(query, condition_new_only=True, min_price=None, max_price=None, max_results=10):
    """
    Searches eBay via the official Browse API.
    Returns a list of dicts: {product_name, price, url} - same shape as
    the scraper functions, so it's a drop-in replacement in main.py.
    """
    token = _get_access_token()

    headers = {
        "Authorization": f"Bearer {token}",
        "X-EBAY-C-MARKETPLACE-ID": "EBAY_US",
    }

    filters = []
    if condition_new_only:
        filters.append("conditions:{NEW}")
    if min_price is not None or max_price is not None:
        lo = min_price if min_price is not None else ""
        hi = max_price if max_price is not None else ""
        filters.append(f"price:[{lo}..{hi}]")
        filters.append("priceCurrency:USD")

    params = {
        "q": query,
        "limit": str(max_results),
    }
    if filters:
        params["filter"] = ",".join(filters)

    try:
        response = requests.get(SEARCH_URL, headers=headers, params=params, timeout=15)
    except requests.exceptions.RequestException as e:
        raise ScraperError(f"eBay API search request failed: {e}")

    if response.status_code != 200:
        raise ScraperError(
            f"eBay API search failed (status {response.status_code}): {response.text[:300]}"
        )

    data = response.json()
    items = data.get("itemSummaries", [])

    results = []
    for item in items:
        title = item.get("title", "")
        url = item.get("itemWebUrl", "")
        price_info = item.get("price", {})
        price_value = price_info.get("value")

        if not title or price_value is None:
            continue

        try:
            price = float(price_value)
        except (TypeError, ValueError):
            continue

        results.append({
            "product_name": title,
            "price": price,
            "url": url,
        })

    return results
