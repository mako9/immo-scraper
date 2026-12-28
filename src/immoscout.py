from typing import Optional
import re
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
import src.browser as browser
from src.url import get_url_without_page, get_url_with_page
from src.immo_data import ImmoData, ReportType
from src.immo_platform import ImmoPlatform

BASE_URL = "https://www.immobilienscout24.de"
URL = "https://www.immobilienscout24.de/Suche/radius/+++?centerofsearchaddress=Fulda%20(Kreis);;;1276007005017;;***&geocoordinates=50.54398;9.7184;§§§.0&enteredFrom=one_step_search&pagenumber=$$$&price=-###"

LISTINGS_PER_PAGE = 20
# class of the key-fact values (price, areas); IS24 renamed font-bold -> font-body-medium-bold
_FACT_CLASSES = ("font-body-medium-bold", "font-bold")
# data-testid of the address line; IS24 renamed result-list-entry-address -> hybridViewAddress
_ADDRESS_TEST_IDS = ("hybridViewAddress", "result-list-entry-address")

_PICTURE_COUNTER_PATTERN = re.compile(r"^\(\d+\s*/\s*\d+\)\s*")

driver = None
was_blocked = False


class _BlockedException(Exception):
    pass


def get_immoscout_results():
    global driver, was_blocked
    was_blocked = False
    listings = {ReportType.HOUSE: [], ReportType.LAND: []}
    try:
        for type, label in ((ReportType.HOUSE, "houses"), (ReportType.LAND, "lands")):
            try:
                listings[type] = _get_results_of_type(type)
            except _BlockedException:
                # Nothing could be loaded at all: the session is spent, retrying with the
                # other estate type would just hit the same wall.
                was_blocked = True
                print(
                    f"IS24 blocked while loading {label} — run "
                    "'python main.py --setup immoscout' to refresh session"
                )
                break
        if driver is not None:
            browser.save_cookies(driver, "immoscout")
        return listings[ReportType.HOUSE], listings[ReportType.LAND]
    except RuntimeError as e:
        print(f"IS24 scraper failed: {e}")
        return listings[ReportType.HOUSE], listings[ReportType.LAND]
    finally:
        if driver is not None:
            browser.close_driver(driver)
            driver = None


def get_setup_url() -> str:
    url = _get_url_without_page(ReportType.HOUSE)
    return get_url_with_page(url, 1)


def _get_url_without_page(type: ReportType):
    return get_url_without_page(URL, ImmoPlatform.IMMOSCOUT, type)


def _get_results_of_type(type: ReportType) -> list[ImmoData]:
    listings = []
    url_without_page = _get_url_without_page(type)
    index = 1
    while True:
        url = get_url_with_page(url_without_page, index)
        print(url)
        try:
            soup = _get_soup(url, By.ID, "result-list-content")
        except _BlockedException:
            if listings:
                break
            raise
        new_listings = [
            card for card in soup.find_all("div", {"class": "listing-card"}) if _get_headline(card)
        ]
        listings += new_listings
        if len(new_listings) < LISTINGS_PER_PAGE:
            break
        index += 1
    return list(filter(lambda x: x is not None, map(lambda x: _get_immo_data(type, x), listings)))


def _get_soup(url, by, name):
    global driver
    try:
        if driver is None:
            driver = browser.get_driver(headless=False)
            browser.load_cookies(driver, "immoscout", BASE_URL)
        driver.get(url)
    except Exception:
        raise _BlockedException()
    if not browser.wait_for_element(driver, by, name, timeout=30):
        raise _BlockedException()
    return BeautifulSoup(driver.page_source, "html.parser")


def _get_headline(listing):
    return listing.find("h2", {"data-testid": "headline"})


def _get_facts(listing) -> list[str]:
    """Key facts of a card (price, areas, rooms) in display order."""
    for css_class in _FACT_CLASSES:
        facts = listing.find_all("dd", class_=css_class)
        if facts:
            return [fact.get_text(" ", strip=True) for fact in facts]
    return []


def _is_price(fact: str) -> bool:
    return "€" in fact


def _is_area(fact: str) -> bool:
    return "m²" in fact or "m2" in fact


def _clean_title(headline) -> str:
    """IS24 headlines are prefixed with the picture counter, e.g. "(1/3)..."."""
    text = re.sub(r"\s+", " ", headline.get_text(" ", strip=True)).strip()
    return _PICTURE_COUNTER_PATTERN.sub("", text).strip()


def _get_immo_data(type, listing):
    headline = _get_headline(listing)
    facts = _get_facts(listing)
    href = _get_href(listing)
    if headline is None or not facts or href is None:
        return None
    price = next((fact for fact in facts if _is_price(fact)), None)
    areas = [fact for fact in facts if _is_area(fact) and not _is_price(fact)]
    living_area = None
    land_area = None
    if type == ReportType.HOUSE:
        # IS24 lists the living area before the plot area
        living_area = areas[0] if areas else None
        land_area = areas[1] if len(areas) > 1 else None
    else:
        land_area = areas[0] if areas else None
    return ImmoData(
        link=BASE_URL + href,
        title=_clean_title(headline),
        price=price,
        living_area=living_area,
        land_area=land_area,
        type=type,
        distance=None,
        location=_get_location(listing),
    )


def _get_location(listing) -> str | None:
    for test_id in _ADDRESS_TEST_IDS:
        elem = listing.find(attrs={"data-testid": test_id})
        if elem:
            text = elem.text.strip()
            if text:
                return text
    return None


def _get_href(listing) -> Optional[str]:
    for element in listing.find_all("a"):
        href = element.get("href")
        if href:
            return href
    return None
