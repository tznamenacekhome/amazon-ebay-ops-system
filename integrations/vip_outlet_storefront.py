"""Export captured VIP storefront DOM evidence; no network or database calls."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urljoin

from system_detection import detect_system_from_title
from video_game_identity import general_product_fields, REGION_PATTERNS


def export(root):
    root = Path(root)
    source = root / 'raw.json'
    data = json.loads(source.read_text(encoding='utf-8'))
    prefixes = sorted(json.loads((root / 'publisher-prefixes.json').read_text(encoding='utf-8')), key=len, reverse=True)
    pages = sorted(data['pages'], key=lambda p: int(parse_qs(urlsplit(p['url']).query).get('page', ['1'])[0]))
    errors, rows, seen = [], [], set()
    expected = int(re.search(r'\d+', pages[0]['total'])[0])
    for n, page in enumerate(pages, 1):
        query = parse_qs(urlsplit(page['url']).query)
        if int(query.get('page', ['1'])[0]) != n or query.get('gf_118045') != ['New']:
            errors.append(f'page_or_filter_gap:{n}')
        if page['total'] != f'{expected} Products': errors.append(f'total_changed:{n}')
        if n < len(pages):
            if not page.get('next') or int(parse_qs(urlsplit(page['next']).query).get('page', ['0'])[0]) != n + 1:
                errors.append(f'next_page_gap:{n}')
        elif page.get('next'): errors.append('missing_last_page')
        if len(page['cards']) != (48 if n < len(pages) else expected - 48 * (n - 1)):
            errors.append(f'page_size_mismatch:{n}')
        for card in page['cards']:
            product_id = re.search(r'^ProductSelect-(\d+)-', card['productSelectId'])[1]
            if product_id in seen: errors.append(f'duplicate_product:{product_id}')
            seen.add(product_id)
            variants = [v for v in card['variants'] if v['label'] == 'New' and not v['disabled']]
            flags = ['upc_unknown', 'region_not_verified', 'physical_format_not_verified', 'quantity_unknown']
            if len(variants) != 1:
                errors.append(f'new_variant_ambiguous:{product_id}')
                continue
            variant = variants[0]
            condition = [c for c in card['conditionEvidence'] if c['condition'] == 'New']
            in_stock = len(condition) == 1 and condition[0]['available'] and not condition[0]['soldout']
            if not in_stock: flags.append('new_stock_unverified')
            title = card['title']
            publisher = next((p for p in prefixes if re.match(re.escape(p) + r'(?:\s|[:\-])', title, re.I)), '')
            game_title = title[len(publisher):].lstrip(' :-') if publisher else title
            if not publisher: flags.append('publisher_prefix_unknown')
            system = detect_system_from_title(game_title) or ''
            if not system: flags.append('platform_unknown')
            if re.search(r'xbox\s*one|\bxb1\b', game_title, re.I) and re.search(r'series\s*x|seriesx', game_title, re.I):
                flags.append('multiple_platforms')
            identity = general_product_fields(game_title)
            edition = identity.get('edition') or ''
            if not edition:
                match = re.search(r'\b(?:Launch|Standard|Deluxe|Ultimate|Limited|Special|Collector[’\x27]?s?|\d{4})\s+Edition\b', game_title, re.I)
                edition = match[0] if match else ''
            if isinstance(edition, list): edition = ' / '.join(edition)
            region = next((label for label, pattern in REGION_PATTERNS if pattern.search(game_title.casefold())), '')
            if not edition: flags.append('edition_unknown')
            price_matches = re.findall(r'\$\s*\n(\d+)\s*\n(\d{2})\b', card['text'])
            price = '.'.join(price_matches[-1]) if price_matches else ''
            url = urljoin('https://vipoutlet.com', card['url'])
            if parse_qs(urlsplit(url).query).get('variant') != [variant['id']]:
                flags.append('price_variant_not_verified')
                price = ''
            excluded = bool(re.search(r'code\s*in\s*box|download\s*code|digital\s*(?:only|download)|no\s*(?:disc|cartridge)', game_title, re.I))
            if excluded: flags.append('digital_code_in_box_excluded')
            if re.search(r'\b(?:fortnite|just dance)\b', game_title, re.I): flags.append('digital_or_contents_review')
            rows.append(dict(product_id=product_id, variant_id=variant['id'], raw_title=title,
                publisher=publisher, publisher_source='storefront_brand_known_prefix' if publisher else 'unknown',
                game_title=game_title, system=system, edition=edition, region=region,
                condition='New', in_stock=in_stock, stock_quantity='', price=price, currency='USD',
                upc='', url=url, source_page=page['url'], page=n, observed_at=page['observed_at'],
                status='excluded_digital' if excluded else 'research_candidate_needs_detail_verification',
                flags=';'.join(flags), asin='', profitability='not_evaluated'))
    if len(seen) != expected: errors.append('unique_product_total_mismatch')
    report = dict(collection_enumeration_complete=not errors, expected_products=expected,
        pages=len(pages), page_counts=[len(p['cards']) for p in pages], captured_products=len(rows),
        unique_product_ids=len(seen), unique_variant_ids=len({r['variant_id'] for r in rows}),
        new_in_stock=sum(r['in_stock'] for r in rows), digital_excluded=sum(r['status']=='excluded_digital' for r in rows),
        research_candidates=sum(r['status']!='excluded_digital' for r in rows),
        physical_game_qualification_complete=False, upcs_verified=0, errors=errors,
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        notes=['All storefront New-category pages enumerated. Physical format, contents, UPC and region still require product-detail verification.',
               'Card prices are observed USD storefront prices, not landed costs. No ASIN matching or profitability research performed.',
               'Original in-memory capture was lost after a save-tool timeout; all ten pages were recaptured and saved in this raw file.'])
    with (root / 'normalized.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for r in rows:
            writer.writerow({k: "'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v for k,v in r.items()})
    (root / 'normalized.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    (root / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    args = parser.parse_args()
    report = export(args.directory)
    raise SystemExit(0 if report['collection_enumeration_complete'] else 2)
