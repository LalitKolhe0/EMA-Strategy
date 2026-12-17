import streamlit as st
import hmac
from storage import Storage
from engine import screen
st.set_page_config(page_title='EMA Strategy',layout='wide')
st.title('EMA Strategy')
try:
    store=Storage(st.secrets['SUPABASE_URL'],st.secrets['SUPABASE_KEY'],st.secrets['SUPABASE_BUCKET'])
except Exception:
    st.error('Configure Supabase secrets before running.'); st.stop()
@st.cache_data(ttl=300)
def snapshot(): return store.read('snapshot.parquet')
with st.sidebar:
    tf=st.selectbox('Timeframe',['All','15M','30M','1H','4H','1D','1W'])
    threshold=st.number_input('EMA threshold (%)',min_value=.05,max_value=20.,value=1.,step=.05)
    scan=st.button('Scan stocks')
    with st.expander('Admin'):
        password=st.text_input('Admin password',type='password')
        expected=st.secrets.get('ADMIN_PASSWORD','')
        if expected and hmac.compare_digest(password,expected):
            if not st.secrets.get('ALLOW_DATA_UPDATES',False): st.warning('Data updates disabled pending data-use permission.')
            else:
                full=st.checkbox('Full refresh')
                if st.button('Update historical data'):
                    from update import run
                    status=st.empty()
                    n,errors=run(store,full,status.write)
                    st.write(f'{n} valid stock/timeframe pairs; {len(errors)} issues')
                    if errors: st.text('\n'.join(errors))
                    snapshot.clear()
if scan: snapshot.clear()
try: data=snapshot()
except Exception: st.error('Storage unavailable.'); st.stop()
if data is None or data.empty: st.info('No scan snapshot yet. An administrator must initialize data.'); st.stop()
st.caption(f"Snapshot: {data.updated.iloc[0]} · {len(data)} valid stock/timeframe pairs")
if tf!='All': data=data[data.Timeframe==tf]
for title,table in zip(['Converging stocks','Compressed stocks'],screen(data,threshold)):
    st.subheader(title); st.dataframe(table,hide_index=True,use_container_width=True,column_config={'EMA spread %':st.column_config.NumberColumn(format='%.2f%%')})
