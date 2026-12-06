"""Extract BSE Top Gainers from the rendered HTML table."""
import asyncio
import json
from playwright.async_api import async_playwright

URL = 'https://www.bseindia.com/markets/equity/EQReports/mktwatchR.html?filter=gainer*all$all$'
TIMEOUT = 30_000


# Assumed column order: Security Code, Security Name, LTP, Change, % Change.
# Adjust these positions to match the actual BSE table.
SECURITY_CODE_COL = 0
COMPANY_NAME_COL = 1
LTP_COL = 3
PERCENTAGE_CHANGE_COL = 5


def numeric(value):
    return float(value.replace(',', '').replace('%', '').replace('₹', '').strip().replace('−', '-'))


async def find_table(page):
    # Scope to the market table using its visible header text.
    table = page.locator('table:visible').filter(has_text='LTP').filter(has_text='%')
    await table.first.wait_for(state='visible', timeout=TIMEOUT)
    if await table.count() != 1:
        raise RuntimeError('Market table is ambiguous; use a more specific table selector.')
    return table


async def read_rows(table):
    rows = await table.locator('tbody tr').evaluate_all('rows => rows.map(r => Array.from(r.querySelectorAll("td"), c => c.innerText.trim()))')
    records = []
    for cells in rows:
        if len(cells) != 6:
            continue

        security_code, company_name, group, ltp, change, percentage_change = cells

        records.append({
            "security_code": security_code,
            "company_name": company_name,
            "ltp": numeric(ltp),
            "percentage_change": numeric(percentage_change)
        })
    return records


async def wait_for_records(table, previous=None):
    deadline = asyncio.get_running_loop().time() + TIMEOUT / 1000
    while asyncio.get_running_loop().time() < deadline:
        records = await read_rows(table)
        signature = tuple(r['security_code'] for r in records)
        if signature and signature != previous:
            return records, signature
        await asyncio.sleep(0.25)
    raise TimeoutError('Timed out waiting for a new page of market records.')


async def scrape_top_gainers(headless=False, max_pages=200):
    """Return unique records across every page; raise if extraction is incomplete."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        try:
            page = await browser.new_page()
            response = await page.goto(URL, wait_until='domcontentloaded', timeout=60_000)
            if response and response.status >= 400:
                raise RuntimeError(f'BSE returned HTTP {response.status}. Check site access.')
            table = await find_table(page)
            next_button = page.get_by_role('button', name='Go to next page', exact=True)
            seen_pages = set()
            records_by_code = {}
            previous = None
            for number in range(1, max_pages + 1):
                records, signature = await wait_for_records(table, previous)
                if signature in seen_pages:
                    raise RuntimeError('Pagination repeated a previously extracted page.')
                seen_pages.add(signature)
                for record in records:
                    records_by_code[record['security_code']] = record
                print(f'Page {number}: {len(records)} records')
                if not await next_button.count() or not await next_button.is_visible() or await next_button.is_disabled():
                    return list(records_by_code.values())
                if number == max_pages:
                    raise RuntimeError('Pagination safety limit reached before the last page.')
                previous = signature
                await next_button.click(timeout=TIMEOUT)
            raise RuntimeError('Pagination ended unexpectedly.')
        finally:
            await browser.close()


if __name__ == '__main__':
    data = asyncio.run(scrape_top_gainers())
