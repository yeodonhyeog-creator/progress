# -*- coding: utf-8 -*-
"""진행현황 게시판 내용(직접 등록 + 일정관리 자동 항목)을 구글이 읽을 수 있는 정적 페이지(list.html)와
sitemap-progress.xml 로 만든다. progress.html 과 같은 폴더에 두고 실행한다."""
import html, json, os, re, urllib.request
from datetime import datetime, timezone, timedelta, date

SB_URL = 'https://yzgmqbnrsylxrwokrjii.supabase.co'
SB_KEY = 'sb_publishable_s-xgGybt-6N5RLqn_8r6Bw_nRF5yIHG'
BASE = 'https://yeodonhyeog-creator.github.io/progress/'
OUT = os.path.dirname(os.path.abspath(__file__))
ST = {'quote': '견적완료', 'wait': '진행대기', 'doing': '진행중', 'test': '테스트중', 'ready': '출고대기', 'done': '완료'}
AS = ['접수완료', '처리대기', '처리중', '확인중', '마무리대기', '처리완료']
ORDER = list(ST)
KST = timezone(timedelta(hours=9))

# 일정관리 항목의 익명 표시 이름 (게시판과 같은 규칙)
GP = [['식당',['스텐 식깡','이동식 식깡','무용접 식깡','스텐 위생용기','스텐 거름망','스텐 물받이 트레이','스텐 운반 대차','스텐 사각 수조','육류 염지기']],
['공방',['스텐 판재 밴딩 가공','스텐 구조물','스텐 링','스텐 운반 대차','전기 콘트롤박스']],
['사무실',['스텐 구조물','스텐 운반 대차','스텐 물받이 트레이']],
['아파트',['스텐 거름망','스텐 거름망','스텐 물받이 트레이','스텐 사각 수조','스텐 판재 밴딩 가공']],
['주방',['스텐 식깡','이동식 식깡','무용접 식깡','스텐 위생용기','스텐 거름망','스텐 물받이 트레이','스텐 사각 수조','스텐 운반 대차','육류 염지기','반죽기']],
['푸드',['반죽기','분말 혼합기','통돌이 분말 혼합기','교반기','액상 혼합기','정량 충진기','캡핑기','라벨기','밴드실러','진공 포장기','컨베이어','스텐 위생용기']],
['식품',['분말 혼합기','통돌이 분말 혼합기','교반기','액상 혼합기','액상 충진기','분말 충진기','정량 충진기','분말 계량기','캡핑기','라벨기','밴드실러','진공 포장기','컨베이어','육류 염지기','반죽기']],
['마트',['스텐 운반 대차','스텐 물받이 트레이','스텐 위생용기','진공 포장기','밴드실러','스텐 거름망']],
['농장',['꿀 스텐 드럼통','꿀 소분용 스텐 식깡','액상 비료 충진 라인','액상 혼합기','액상 충진기','스텐 사각 수조','스텐 거름망']],
['산업',['자동화 기계','컨베이어','전기 콘트롤박스','스텐 구조물','분말 혼합기','액상 혼합기','정량 충진기','아이스팩 충진기','캡핑기','라벨기','스텐 운반 대차']],
['이 회사',['스텐 식깡','스텐 위생용기','스텐 거름망','교반기','분말 혼합기','액상 충진기','컨베이어','스텐 구조물','자동화 기계']]]

def rpc(name):
    req = urllib.request.Request(
        '%s/rest/v1/rpc/%s' % (SB_URL, name), data=b'{}', method='POST',
        headers={'apikey': SB_KEY, 'Authorization': 'Bearer ' + SB_KEY, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))

def rpc_try(name):
    try:
        return rpc(name)
    except Exception as ex:
        print('skip', name, ex)
        return None

def hs(s):
    h = 2166136261
    for c in str(s):
        h ^= ord(c)
        h = (h * 16777619) & 0xFFFFFFFF
    return h

def gen(sid):
    h = hs(sid)
    g = GP[(h >> 3) % len(GP)]
    return {'company': '###'[:2 + h % 2] + g[0], 'product': g[1][(h >> 7) % len(g[1])]}

def add_months(d, n):
    m = d.month - 1 + n
    y = d.year + m // 12
    m = m % 12 + 1
    last = [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return date(y, m, min(d.day, last))

def sched(rows):
    today = datetime.now(KST).date()
    out = []
    for x in rows:
        sid = x.get('sid')
        g = gen(sid)
        st = x.get('stage')
        lb = ''
        if not st:
            try:
                rd = date.fromisoformat(str(x.get('recv') or '')[:10])
            except ValueError:
                rd = None
            ex = '충진기' in ((x.get('product') or '') + ' ' + (x.get('items') or ''))
            lim = (add_months(rd, 5) if ex else rd + timedelta(days=21)) if rd else None
            if lim and today >= lim:
                st = 'done'
            elif x.get('kind') == 'quotecal':
                st = 'quote'
            elif x.get('ship') and str(x['ship'])[:10] < today.isoformat():
                st = 'done'
            else:
                st, lb = 'wait', '접수'
        out.append({'id': 's_%s' % sid, 'title': x.get('product') or g['product'],
                    'company_masked': x.get('company') or g['company'], 'stage': st, 'lbl': lb, 'percent': x.get('percent') or 0,
                    'updated_at': x.get('recv'), 'region': x.get('region') or '',
                    'items': x.get('items') or '', 'ship_at': x.get('ship') or ''})
    return out

def kind(title):
    m = re.match(r'^\[(A/S|불편사항)\]', title or '')
    return m.group(1) if m else '제작'

def label(it):
    st = it.get('stage') or 'wait'
    if it.get('xlbl'):
        return it['xlbl']
    if it.get('lbl'):
        return it['lbl']
    k = ORDER.index(st) if st in ORDER else 1
    return ST[st] if kind(it.get('title')) == '제작' and st in ST else AS[k]

def status(it):
    s = label(it)
    return s + (' %s%%' % (it.get('percent') or 0) if it.get('stage') == 'doing' else '')

def e(s):
    return html.escape(str(s if s is not None else ''))

def ship_day(v):
    v = str(v or '')
    return v.replace('T', ' ')[:16] if v else '-'

def main():
    items = (rpc('prog_list') or []) + sched(rpc_try('prog_schedule') or [])
    ov = rpc_try('prog_status_map2')
    if isinstance(ov, dict):
        for it in items:
            o = ov.get(str(it.get('id')))
            if o:
                it['stage'] = o.get('stage') or it.get('stage')
                it['lbl'] = ''
                it['percent'] = o.get('percent') or 0
                it['xlbl'] = o.get('lbl') or ''
    items.sort(key=lambda x: str(x.get('updated_at') or ''), reverse=True)
    items.sort(key=lambda x: x.get('stage') == 'done')
    rows = []
    total = len(items)
    for n, it in enumerate(items):
        lines = [l.strip() for l in str(it.get('items') or '').split('\n') if l.strip()][:6]
        sub = ('<br><small>' + e(' / '.join(lines)) + '</small>') if lines else ''
        rows.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            total - n, e(str(it.get('updated_at') or '')[:10]), e(kind(it.get('title'))), e(it.get('region') or '-'),
            e(it.get('company_masked') or ''), '<b>%s</b>%s' % (e(it.get('title')), sub),
            e(status(it)), e(ship_day(it.get('ship_at')))))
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
<table><thead><tr><th>번호</th><th>날짜</th><th>구분</th><th>지역</th><th>회사명</th><th>제목</th><th>작업 현황</th><th>예상 출고 일시</th></tr></thead><tbody>
%(rows)s
</tbody></table>
<p><small>총 %(n)d건 · 갱신 %(now)s</small></p>
</body></html>
''' % {'base': BASE, 'rows': '\n'.join(rows), 'now': now, 'n': len(items)}
    open(os.path.join(OUT, 'list.html'), 'w', encoding='utf-8').write(page)
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for p in ('progress.html', 'list.html'):
        sm += '<url><loc>%s%s</loc><lastmod>%s</lastmod></url>\n' % (BASE, p, now)
    open(os.path.join(OUT, 'sitemap-progress.xml'), 'w', encoding='utf-8').write(sm + '</urlset>\n')
    print('items', len(items))

if __name__ == '__main__':
    main()
