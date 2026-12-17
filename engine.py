import pandas as pd
import numpy as np

def metrics(close):
    close=close.dropna().astype(float)
    if len(close)<200 or (close<=0).any(): return None
    ema=pd.concat([close.ewm(span=n,adjust=False,min_periods=n).mean() for n in (21,55,100,200)],axis=1).dropna()
    mean=ema.mean(axis=1)
    spread=100*(ema.max(axis=1)-ema.min(axis=1))/mean
    distance=100*(close.reindex(mean.index)-mean).abs()/mean
    # Confirmed local peaks, with five candles on either side and 10% subsequent contraction.
    peaks=spread[(spread==spread.rolling(11,center=True).max()) & (spread>spread.shift(1))]
    peaks=peaks[peaks>=spread.iloc[-1]/0.9]
    peak=peaks.index[-1] if len(peaks) else None
    converging=False
    if peak is not None and len(spread.loc[peak:])>=6:
        s=spread.loc[peak:]; d=distance.loc[peak:]
        x=np.arange(len(s))
        converging=bool(np.polyfit(x,s,1)[0]<0 and np.polyfit(x,d,1)[0]<0 and d.iloc[-1]<d.iloc[0])
    return dict(spread=float(spread.iloc[-1]),distance=float(distance.iloc[-1]),converging=converging)

def screen(frame,t):
    s=frame.spread; d=frame.distance
    masks=[(s>t)&(s<=2*t)&(d<=2*t)&frame.converging,(s<=t)&(d<=t)]
    return [frame.loc[m,['Stock','Timeframe','spread']].sort_values('spread').rename(columns={'spread':'EMA spread %'}) for m in masks]
