import pandas as pd
import yfinance as yf
import exchange_calendars as xc
import time
from engine import metrics
CAL=xc.get_calendar('XNYS')
BASE={'15m':'60d','30m':'60d','60m':'730d','1d':'max'}

def universe():
    import requests
    from io import StringIO
    r=requests.get('https://en.wikipedia.org/wiki/List_of_S%26P_500_companies',headers={'User-Agent':'EMA Strategy research/1.0'},timeout=30); r.raise_for_status()
    return sorted(pd.read_html(StringIO(r.text))[0].Symbol.str.replace('.','-',regex=False).unique())

def completed(series,interval):
    now=pd.Timestamp.now(tz='UTC'); s=series.copy()
    if interval=='1d':
        dates=pd.DatetimeIndex(s.index).tz_localize(None).normalize()
        keep=[CAL.is_session(d) and CAL.session_close(d)<=now for d in dates]
        s.index=dates; return s.loc[keep]
    idx=pd.DatetimeIndex(s.index)
    if idx.tz is None: idx=idx.tz_localize('America/New_York')
    s.index=idx.tz_convert('UTC'); minutes=int(interval[:-1]); keep=[]
    for ts in s.index:
        day=ts.tz_convert('America/New_York').tz_localize(None).normalize()
        keep.append(CAL.is_session(day) and CAL.session_open(day)<=ts<CAL.session_close(day) and min(ts+pd.Timedelta(minutes=minutes),CAL.session_close(day))<=now)
    return s.loc[keep]

def derived(s,interval):
    if interval=='60m':
        # Session anchored 4h bars, including final shortened session bar.
        groups=[]; now=pd.Timestamp.now(tz='UTC')
        for day,g in s.groupby(s.index.tz_convert('America/New_York').date):
            d=pd.Timestamp(day); start=CAL.session_open(d); end=CAL.session_close(d)
            for k,h in g.groupby(((g.index-start)//pd.Timedelta(hours=4))):
                left=start+k*pd.Timedelta(hours=4); right=min(left+pd.Timedelta(hours=4),end)
                expected=pd.date_range(left,right,freq='1h',inclusive='left')
                if right<=now and expected.isin(h.index).all(): groups.append((left,h.iloc[-1]))
        return pd.Series(dict(groups),dtype=float).sort_index()
    w=s.resample('W-FRI').last().dropna(); now=pd.Timestamp.now(tz='UTC')
    return w.loc[[CAL.session_close(CAL.date_to_session(d,direction='previous'))<=now for d in w.index]]

def run(store,full=False,progress=lambda x:None):
    symbols=universe(); rows=[]; errors=[]
    for i,symbol in enumerate(symbols):
        progress(f'{i+1}/{len(symbols)} {symbol}')
        for interval,period in BASE.items():
            path=f'history/{symbol}/{interval}.parquet'
            try:
                old=store.read(path); start=None
                if old is not None and not old.empty and not full:
                    start=old.index.max()-pd.Timedelta(days=7 if interval=='1d' else 2)
                args={'start':start.to_pydatetime()} if start is not None else {'period':period}
                raw=yf.Ticker(symbol).history(interval=interval,auto_adjust=True,raise_errors=True,**args)
                if raw.empty: raise ValueError('No downloaded data')
                fresh=completed(raw.Close,interval).rename('Close').to_frame()
                merged=pd.concat([old,fresh]) if old is not None else fresh
                merged=merged[~merged.index.duplicated(keep='last')].sort_index().dropna()
                store.write(path,merged)
                pairs=[({'15m':'15M','30m':'30M','60m':'1H','1d':'1D'}[interval],merged.Close)]
                if interval in ('60m','1d'): pairs.append(('4H' if interval=='60m' else '1W',derived(merged.Close,interval)))
                for tf,series in pairs:
                    m=metrics(series)
                    if m: rows.append({'Stock':symbol,'Timeframe':tf,**m})
                    else: errors.append(f'{symbol} {tf}: insufficient history')
            except Exception as e: errors.append(f'{symbol} {interval}: {str(e)[:200]}')
            time.sleep(.2)
    result=pd.DataFrame(rows,columns=['Stock','Timeframe','spread','distance','converging'])
    if not result.empty:
        result['updated']=pd.Timestamp.now(tz='UTC').isoformat(); store.write('snapshot.parquet',result)
    return len(rows),errors
