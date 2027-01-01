# -*- coding: utf-8 -*-
"""預算提醒：列出本月超過（或快超過）每月預算的類別，以及年度預算的進度。

  .venv/bin/python budget_alert.py            本月（到今天）
  .venv/bin/python budget_alert.py 2027-01    指定月份（整月）

預算讀雲端設定 set_catbudget（每月）與 set_ybudget（年度群組，from 年起算），
支出的算法與網站相同：只算個人帳、排除代墊／代買／轉帳。沒有超出時只印一行「都在預算內」。
"""
import calendar, datetime as dt, sys

from review import load

WARN = 0.8  # 用到八成就提醒


def main():
    today = dt.date.today()
    ym = sys.argv[1] if len(sys.argv) > 1 else today.strftime('%Y-%m')
    y, m = map(int, ym.split('-'))
    last = calendar.monthrange(y, m)[1]
    end = min(dt.date(y, m, last), today)
    db = load()
    cat_b = (db.get('set_catbudget') or {}).get('data', {}).get('v') or {}
    y_b = (db.get('set_ybudget') or {}).get('data', {}).get('v') or []
    tx = [r['data'] for r in db.values() if r['type'] == 'txn']
    tx = [x for x in tx if x.get('type') == 'out' and not x.get('exported')
          and (x.get('ledger') or 'personal') == 'personal'
          and not any(k in (x.get('cat') or '') for k in ('代墊', '代買', '轉帳'))]
    mon = {}
    for x in tx:
        if (x.get('date') or '')[:7] == ym:
            mon[x['cat']] = mon.get(x['cat'], 0) + x['amount']
    over, near = [], []
    for c, b in cat_b.items():
        s = mon.get(c, 0)
        if b and s > b:
            over.append(f'・{c}：{s:,.0f} ／ 預算 {b:,.0f}（超出 {s - b:,.0f}）')
        elif b and s >= b * WARN:
            near.append(f'・{c}：{s:,.0f} ／ 預算 {b:,.0f}（剩 {b - s:,.0f}）')
    yr = []
    frac = (end - dt.date(y, 1, 1)).days / (dt.date(y, 12, 31) - dt.date(y, 1, 1)).days
    for g in y_b:
        if str(g.get('from', '0')) > str(y):
            continue
        s = sum(x['amount'] for x in tx if (x.get('date') or '')[:4] == str(y) and x.get('cat') in g.get('cats', []))
        a = g.get('amount') or 0
        if a and s > a:
            yr.append(f'・{g["name"]}：今年已花 {s:,.0f} ／ 年度 {a:,.0f}（超出 {s - a:,.0f}）')
        elif a and s / a > frac + 0.15 and s / a >= 0.3:
            yr.append(f'・{g["name"]}：今年已花 {s:,.0f} ／ 年度 {a:,.0f}（{s / a:.0%}，花得比時間快）')
    print(f'{ym} 預算檢查（算到 {end.isoformat()}）')
    if not (over or near or yr):
        print('都在預算內。')
        return
    if over:
        print('超出每月預算：\n' + '\n'.join(over))
    if near:
        print(f'快用完（已用 {WARN:.0%} 以上）：\n' + '\n'.join(near))
    if yr:
        print('年度預算：\n' + '\n'.join(yr))


if __name__ == '__main__':
    main()
