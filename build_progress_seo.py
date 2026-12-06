# -*- coding: utf-8 -*-
"""진행현황 게시판 내용을 구글이 읽을 수 있는 정적 페이지(list.html)와 sitemap.xml 로 만든다.
progress.html 과 같은 폴더에 두고 실행하면 같은 폴더에 list.html, sitemap.xml 이 생성된다."""
import html, json, os, re, urllib.request
from datetime import datetime, timezone

SB_URL = 'https://yzgmqbnrsylxrwokrjii.supabase.co'
SB_KEY = 'sb_publishable_s-xgGybt-6N5RLqn_8r6Bw_nRF5yIHG'
BASE = 'https://yeodonhyeog-creator.github.io/progress/'
OUT = os.path.dirname(os.path.abspath(__file__))
ST = {'quote': '견적완료', 'wait': '진행대기', 'doing': '진행중', 'test': '테스트중', 'ready': '출고대기', 'done': '완료'}
AS = ['접수완료', '처리대기', '처리중', '확인중', '마무리대기', '처리완료']
ORDER = list(ST)

def rpc(name):
    req = urllib.request.Request(
        '%s/rest/v1/rpc/%s' % (SB_URL, name), data=b'{}', method='POST',
        headers={'apikey': SB_KEY, 'Authorization': 'Bearer ' + SB_KEY, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))

def kind(title):
    m = re.match(r'^\[(A/S|불편사항)\]', title or '')
    return m.group(1) if m else '제작'

def label(it):
    st = it.get('stage') or 'wait'
    if it.get('lbl'):
        return it['lbl']
    k = ORDER.index(st) if st in ORDER else 1
    return ST[st] if kind(it.get('title')) == '제작' and st in ST else AS[k]

def e(s):
    return html.escape(str(s if s is not None else ''))

def main():
    items = rpc('prog_list') or []
    items.sort(key=lambda x: str(x.get('updated_at') or ''), reverse=True)
    rows = []
    for it in items:
        lines = [l.strip() for l in str(it.get('items') or '').split('\n') if l.strip()][:6]
        rows.append(
            '<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                e(str(it.get('updated_at') or '')[:10]), e(kind(it.get('title'))), e(it.get('region') or '-'),
                e(it.get('company_masked') or ''), '<b>%s</b>%s' % (e(it.get('title')), ('<br><small>' + e(' / '.join(lines)) + '</small>') if lines else ''),
                e(label(it))))
    now = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    page = '''<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>이진주방산업 제작·A/S 진행 목록 | 주방설비·산업기계 제작 사례</title>
<meta name="description" content="이진주방산업이 제작·납품한 주방설비, 산업기계, 충진기, 캡핑기 등의 제작 진행과 A/S 처리 내역입니다. 제작 문의 010-2662-3322.">
<link rel="canonical" href="%(base)slist.html">
<style>body{font-family:'Malgun Gothic',sans-serif;max-width:980px;margin:0 auto;padding:16px;color:#111;line-height:1.6}table{border-collapse:collapse;width:100%%;font-size:14px}th,td{border:1px solid #ccc;padding:6px 8px;text-align:left;vertical-align:top}th{background:#eef3f8}small{color:#555}</style>
</head><body>
<h1>이진주방산업 제작·A/S 진행 목록</h1>
<p>이진주방산업은 주방설비와 산업기계를 설계·제작하고 A/S를 진행합니다. 아래는 최근 제작 진행과 A/S 처리 내역입니다. 실시간 진행 상황은 <a href="%(base)sprogress.html">제작 진행현황 게시판</a>에서 확인하세요.</p>
<p>문의 <a href="tel:01026623322">010-2662-3322</a> · <a href="https://blog.naver.com/2jineng">회사 블로그</a> · 공장: 경북 고령군 다산면 상곡길 33번지</p>
<table><thead><tr><th>날짜</th><th>구분</th><th>지역</th><th>업체</th><th>제품</th><th>상태</th></tr></thead><tbody>
%(rows)s
</tbody></table>
<p><small>갱신 %(now)s</small></p>
</body></html>
''' % {'base': BASE, 'rows': '\n'.join(rows), 'now': now}
    open(os.path.join(OUT, 'list.html'), 'w', encoding='utf-8').write(page)
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for p in ('progress.html', 'list.html'):
        sm += '<url><loc>%s%s</loc><lastmod>%s</lastmod></url>\n' % (BASE, p, now)
    open(os.path.join(OUT, 'sitemap-progress.xml'), 'w', encoding='utf-8').write(sm + '</urlset>\n')
    print('items', len(items))

if __name__ == '__main__':
    main()
