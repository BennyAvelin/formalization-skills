#!/usr/bin/env python3
"""Optional Playwright smoke test for a generated local anchor-review example."""
import argparse
import base64
import io
import json
from pathlib import Path
import zipfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--html',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as runtime:
        browser=runtime.chromium.launch(headless=True,args=['--no-sandbox'],timeout=20000)
        page=browser.new_page(viewport={'width':1360,'height':950},device_scale_factor=1)
        page.set_default_timeout(10000)
        errors=[];network=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('request',lambda request:network.append(request.url) if request.url.startswith(('https:','http:')) else None)
        page.goto(args.html.resolve().as_uri())
        packet=json.loads(page.locator('#packet-data').text_content())
        first=packet['items'][0]
        assert page.locator('.review-card').count()==len(packet['items'])
        with page.expect_download() as result:page.locator('#download-sources').click()
        archive_path=args.out/'sources.zip';result.value.save_as(archive_path)
        with zipfile.ZipFile(archive_path) as archive:
            for item in packet['items']:
                assert archive.read('source/'+item['file'])==base64.b64decode(item['bytes_b64'])
        first_card=page.locator('[id="item-'+first['id']+'"]')
        with page.expect_download() as result:first_card.locator('.download-code').click()
        code_path=args.out/'exact-source.txt';result.value.save_as(code_path)
        assert code_path.read_bytes()==base64.b64decode(first['bytes_b64'])
        first_card.locator('.decision-input').select_option('approve')
        first_card.locator('.comment-input').fill('Keep the definition; check <all> boundary cases.')
        with page.expect_download() as result:page.locator('#download-decisions').click()
        decisions_path=args.out/'decisions.json';result.value.save_as(decisions_path)
        decisions=json.loads(decisions_path.read_text())
        assert decisions['snapshot_id']==packet['snapshot_id']
        assert decisions['items'][0]['decision']=='approve'
        assert decisions['items'][0]['code_sha256']==first['code_sha256']
        page.reload()
        assert first_card.locator('.decision-input').input_value()=='pending'
        page.locator('#decisions-file').set_input_files(decisions_path)
        page.wait_for_function("document.getElementById('notice').textContent.includes('Saved decisions loaded')")
        assert first_card.locator('.decision-input').input_value()=='approve'
        assert first_card.locator('.comment-input').input_value()==decisions['items'][0]['comment']
        stale=dict(decisions);stale['snapshot_id']='0'*64
        stale_path=args.out/'stale.json';stale_path.write_text(json.dumps(stale))
        page.locator('#decisions-file').set_input_files(stale_path)
        page.wait_for_function("document.getElementById('notice').textContent.includes('different code snapshot')")
        assert first_card.locator('.decision-input').input_value()=='approve'
        bad=json.loads(json.dumps(decisions));bad['items'][0]['code_sha256']='0'*64
        bad_path=args.out/'bad-binding.json';bad_path.write_text(json.dumps(bad))
        page.locator('#decisions-file').set_input_files(bad_path)
        page.wait_for_function("document.getElementById('notice').textContent.includes('do not match')")
        page.locator('#search').fill('no-such-declaration-918273')
        assert page.locator('#no-results').is_visible()
        assert page.locator('.review-card:visible').count()==0
        page.locator('#search').fill('')
        assert page.locator('.review-card:visible').count()==len(packet['items'])
        for item in packet['items']:
            if item['uses']:
                page.locator('[id="item-'+item['id']+'"] .dependency').first.click()
                assert page.evaluate('document.activeElement.parentElement.id')=='item-'+item['uses'][0]
                break
        page.reload();page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(100);page.screenshot(path=str(args.out/'desktop.png'))
        page.set_viewport_size({'width':390,'height':844})
        page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(100)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1')
        page.screenshot(path=str(args.out/'mobile.png'))
        assert not errors,errors
        assert not network,network
        browser.close()
    print('PASS: exact downloads, snapshot-bound decisions, stale/tampered import rejection, search, definition links, desktop/mobile layout and no network requests.')


if __name__=='__main__':main()
