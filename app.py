"""NEXUS — API Reliability & Performance Observatory. Synthetic demo and CSV analysis."""
import io
import json
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="NEXUS | API Observatory", page_icon="◈", layout="wide", initial_sidebar_state="expanded")
CYAN="#51E5D1"; PURPLE="#A18AFF"; AMBER="#F8BD6D"; RED="#FF768A"; BG="#0B1120"; GRID="#26334A"
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');
html,body,[class*="css"],.stApp{font-family:'DM Sans',sans-serif;color:#E9F2FF!important}
.stApp,[data-testid="stAppViewContainer"]{background:#0B1120!important}
[data-testid="stSidebar"]{background:#101A2B!important;border-right:1px solid #283750!important}
[data-testid="stSidebar"] *{color:#E9F2FF!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:8px 10px;border-radius:9px}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:#223249}
[data-testid="stHeader"]{background:#0B1120!important}
.block-container{padding-top:1.7rem!important;max-width:1500px!important;padding-bottom:3rem!important}
h1,h2,h3{font-family:'Space Grotesk',sans-serif!important;letter-spacing:-.03em}
h1{font-size:2.45rem!important} h3{font-size:1.24rem!important}
[data-testid="stMetric"]{background:#141F31;border:1px solid #2A3951;padding:18px 20px;border-radius:15px;min-height:135px}
[data-testid="stMetricLabel"] *{color:#9FB2CB!important;font-weight:700!important;font-size:.78rem!important;letter-spacing:.05em}
[data-testid="stMetricValue"] *{color:#F4F8FF!important;font-family:'Space Grotesk',sans-serif!important}
[data-testid="stMetricDelta"] *{font-size:.76rem!important}
[data-testid="stVerticalBlockBorderWrapper"]>div{border-color:#2A3951!important;border-radius:16px!important;background:#111C2E!important}
.stButton>button,.stDownloadButton>button{background:#1B3443!important;color:#D9FFF8!important;border:1px solid #33796F!important;border-radius:9px!important;font-weight:700!important}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:#51E5D1!important;background:#225148!important}
.stSelectbox [data-baseweb="select"]>div,.stNumberInput input,.stTextInput input,.stFileUploader section{background:#172438!important;color:#E9F2FF!important;border-color:#35455F!important}
[data-baseweb="popover"] *{color:#E9F2FF!important}
[data-baseweb="popover"]{background:#172438!important}
.stSlider label,.stSelectbox label,.stNumberInput label,.stFileUploader label{color:#C4D4E8!important}
[data-testid="stDataFrame"]{border:1px solid #34445A;border-radius:12px}
hr{border-color:#2A3951!important}
.hero{padding:24px 28px;background:linear-gradient(115deg,#17263B 0%,#123C43 75%,#193044 100%);border:1px solid #345566;border-radius:18px;margin-bottom:19px}
.eyebrow{color:#51E5D1;font-size:11px;font-weight:800;letter-spacing:2px;text-transform:uppercase;margin-bottom:8px}
.hero h1{margin:0;color:#F4FBFF;font-size:36px!important}.hero p{margin:8px 0 0;color:#B5CBDC;font-size:14px}
.brand{font-family:'Space Grotesk';font-size:27px;font-weight:800;letter-spacing:-1px;color:#fff}.brand span{color:#51E5D1}
.kicker{color:#7E98B6;font-size:11px;font-weight:800;letter-spacing:1.5px;text-transform:uppercase}
.section{margin-top:17px;margin-bottom:10px;color:#DDE9F8;font-size:17px;font-weight:800}
.note{background:#142D34;border:1px solid #275C5E;border-radius:12px;padding:13px 17px;color:#B6ECE5;font-size:13px}
.tag{display:inline-block;background:#193D3D;border:1px solid #316E6C;color:#7EF6DF;border-radius:50px;padding:5px 12px;font-size:11px;font-weight:800;letter-spacing:.7px}
</style>''',unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def generate(n=4200,seed=42,stress=25):
    rng=np.random.default_rng(seed)
    endpoints=np.array(['/api/users','/api/orders','/api/search','/api/auth','/api/catalog','/api/recommend'])
    ep=rng.choice(endpoints,n,p=[.19,.18,.24,.12,.16,.11]); hours=rng.uniform(0,24,n)
    timestamps=pd.Timestamp('2026-11-18 00:00:00')+pd.to_timedelta(hours,unit='h')
    base={'/api/users':95,'/api/orders':190,'/api/search':260,'/api/auth':80,'/api/catalog':140,'/api/recommend':310}
    slow=np.array([base[e] for e in ep]); incident=(hours>16)&(hours<19)&np.isin(ep,['/api/search','/api/recommend'])
    latency=np.maximum(5,rng.lognormal(np.log(slow),.45)* (1+stress/38*incident))
    error_p=.012+(.04+stress/800)*incident+np.isin(ep,['/api/recommend'])*.009
    error=rng.random(n)<error_p
    status=np.where(error,rng.choice([429,500,502,503],n,p=[.12,.50,.22,.16]),200)
    return pd.DataFrame({'timestamp':timestamps,'endpoint':ep,'method':rng.choice(['GET','POST','PUT'],n,p=[.75,.20,.05]),'status_code':status.astype(int),'latency_ms':np.round(latency,1),'region':rng.choice(['ap-south','eu-west','us-east'],n,p=[.55,.20,.25])}).sort_values('timestamp').reset_index(drop=True)

def validate(df):
    required=['timestamp','endpoint','status_code','latency_ms']
    missing=[c for c in required if c not in df]
    if missing: raise ValueError('Missing columns: '+', '.join(missing))
    df=df.copy();df['timestamp']=pd.to_datetime(df['timestamp'],errors='coerce');df['latency_ms']=pd.to_numeric(df['latency_ms'],errors='coerce');df['status_code']=pd.to_numeric(df['status_code'],errors='coerce')
    df=df.dropna(subset=required);df=df[(df.latency_ms>=0)&(df.status_code.between(100,599))];df['status_code']=df.status_code.astype(int);df['endpoint']=df.endpoint.astype(str)
    if df.empty: raise ValueError('No valid requests after validation.')
    if 'region' not in df:df['region']='unknown'
    if 'method' not in df:df['method']='GET'
    df['error']=df.status_code>=400
    return df.sort_values('timestamp').reset_index(drop=True)

def chart_style(fig,height=330):
    fig.update_layout(template='plotly_dark',paper_bgcolor='#111C2E',plot_bgcolor='#111C2E',font=dict(color='#C5D4E8',size=12),margin=dict(l=12,r=12,t=28,b=15),height=height,legend=dict(orientation='h',y=1.12,x=0),hoverlabel=dict(bgcolor='#223047',font_color='white'))
    fig.update_xaxes(gridcolor=GRID,zeroline=False);fig.update_yaxes(gridcolor=GRID,zeroline=False)
    return fig

def fmt(x):return f'{x:,.0f}'

st.sidebar.markdown('<div class="brand">◈ NEX<span>US</span></div><div class="kicker" style="margin:4px 0 25px">API RELIABILITY LAB / DAY 19</div>',unsafe_allow_html=True)
page=st.sidebar.radio('Workspace',['◉  Command Center','◷  Latency Explorer','▦  Endpoint Health','⚑  Incident Analysis','⇩  Data & Export'],label_visibility='collapsed')
st.sidebar.divider();st.sidebar.markdown('<div class="kicker">DATA SOURCE</div>',unsafe_allow_html=True)
source=st.sidebar.radio('Source',['Synthetic demo','Upload CSV'],label_visibility='collapsed')
if source=='Synthetic demo':
    stress=st.sidebar.slider('Incident intensity',0,70,28,5)
    n=st.sidebar.slider('Request volume',1000,12000,5000,500)
    seed=st.sidebar.number_input('Random seed',0,999999,42)
    raw=generate(n,int(seed),stress)
else:
    file=st.sidebar.file_uploader('Request log CSV',type='csv')
    if file is None:
        st.info('Upload a CSV with timestamp, endpoint, status_code and latency_ms, or switch to Synthetic demo.');st.stop()
    try:raw=pd.read_csv(file)
    except Exception as exc:st.error(f'Unable to read CSV: {exc}');st.stop()
try:df=validate(raw)
except ValueError as exc:st.error(str(exc));st.stop()

st.sidebar.divider();st.sidebar.markdown('<div class="kicker">SLO TARGETS</div>',unsafe_allow_html=True)
availability_target=st.sidebar.slider('Successful requests target (%)',90.0,99.99,99.0,.01)
latency_target=st.sidebar.slider('P95 latency target (ms)',100,1500,600,25)
endpoint_options=sorted(df.endpoint.unique());chosen=st.sidebar.multiselect('Endpoints',endpoint_options,default=endpoint_options)
if not chosen:st.warning('Select at least one endpoint.');st.stop()
d=df[df.endpoint.isin(chosen)].copy();success=(~d.error).mean()*100;p95=float(d.latency_ms.quantile(.95));p50=float(d.latency_ms.median());error_rate=100-success
status='WITHIN TARGET' if success>=availability_target and p95<=latency_target else 'ATTENTION REQUIRED'

names={'◉  Command Center':('01 / SERVICE COMMAND CENTER','Know your APIs. Protect your users.','Live-style telemetry for reliability, latency and endpoint health.'),'◷  Latency Explorer':('02 / PERFORMANCE LAB','Find the slow path.','Latency distributions, percentiles and response-time behaviour.'),'▦  Endpoint Health':('03 / SERVICE CATALOG','Every endpoint. One view.','Rank routes by traffic, failures and tail latency.'),'⚑  Incident Analysis':('04 / INCIDENT INVESTIGATION','Investigate the spikes.','Time-window analysis to surface elevated errors and slow requests.'),'⇩  Data & Export':('05 / DATA OPERATIONS','Your telemetry, your data.','Inspect, filter and export request logs and performance reports.')}
eyebrow,title,subtitle=names[page]
st.markdown(f'<div class="hero"><div class="eyebrow">{eyebrow} &nbsp; • &nbsp; {"SIMULATED DATA" if source=="Synthetic demo" else "UPLOADED DATA"}</div><h1>{title}</h1><p>{subtitle}</p></div>',unsafe_allow_html=True)

c1,c2,c3,c4=st.columns(4)
with c1:st.metric('TOTAL REQUESTS',fmt(len(d)),help='Number of analysed request records')
with c2:st.metric('SUCCESS RATE',f'{success:.2f}%',delta=f'{success-availability_target:+.2f} pp vs SLO')
with c3:st.metric('P95 LATENCY',f'{p95:,.0f} ms',delta=f'{latency_target-p95:+.0f} ms headroom',delta_color='normal')
with c4:st.metric('ERROR RATE',f'{error_rate:.2f}%',delta=f'{d.error.sum():,} failed requests',delta_color='off')
st.markdown(f'<div style="margin:14px 0 8px"><span class="tag">● {status}</span> &nbsp; <span style="color:#91A9C4;font-size:12px">SLO: {availability_target:.2f}% successful requests · P95 ≤ {latency_target} ms · {len(chosen)} endpoint(s)</span></div>',unsafe_allow_html=True)

x=d.set_index('timestamp').resample('30min').agg(requests=('status_code','size'),errors=('error','sum'),p95=('latency_ms',lambda s:s.quantile(.95) if len(s) else np.nan),median=('latency_ms','median')).reset_index()
x['error_pct']=np.where(x.requests>0,x.errors/x.requests*100,0)
health=d.groupby('endpoint').agg(requests=('status_code','size'),errors=('error','sum'),p50=('latency_ms','median'),p95=('latency_ms',lambda s:s.quantile(.95)),mean=('latency_ms','mean')).reset_index();health['success_pct']=(1-health.errors/health.requests)*100;health['error_pct']=100-health.success_pct;health=health.sort_values('p95',ascending=False)

if page=='◉  Command Center':
    st.markdown('<div class="section">Traffic & performance telemetry</div>',unsafe_allow_html=True)
    left,right=st.columns([1.55,1],gap='large')
    with left:
        with st.container(border=True):
            st.markdown('**Request throughput & errors**')
            fig=go.Figure();fig.add_trace(go.Scatter(x=x.timestamp,y=x.requests,mode='lines',name='Requests / 30m',line=dict(color=CYAN,width=3),fill='tozeroy',fillcolor='rgba(81,229,209,.08)'))
            fig.add_trace(go.Scatter(x=x.timestamp,y=x.errors,mode='lines',name='Errors / 30m',line=dict(color=RED,width=2)))
            st.plotly_chart(chart_style(fig,360),use_container_width=True)
    with right:
        with st.container(border=True):
            st.markdown('**Tail latency over time**')
            fig=go.Figure();fig.add_trace(go.Scatter(x=x.timestamp,y=x.p95,mode='lines+markers',name='P95',line=dict(color=PURPLE,width=3),marker=dict(size=4)))
            fig.add_hline(y=latency_target,line_dash='dash',line_color=AMBER,annotation_text='P95 target')
            st.plotly_chart(chart_style(fig,360),use_container_width=True)
    st.markdown('<div class="section">Endpoint performance radar</div>',unsafe_allow_html=True)
    a,b=st.columns([1.1,1],gap='large')
    with a:
        with st.container(border=True):
            fig=px.bar(health.sort_values('p95'),x='p95',y='endpoint',orientation='h',color='error_pct',color_continuous_scale=[[0,CYAN],[.5,AMBER],[1,RED]],labels={'p95':'P95 latency (ms)','endpoint':'','error_pct':'Error %'})
            st.plotly_chart(chart_style(fig,330),use_container_width=True)
    with b:
        with st.container(border=True):
            st.markdown('**Endpoints requiring attention**')
            flagged=health[(health.success_pct<availability_target)|(health.p95>latency_target)]
            if flagged.empty:st.success('All selected endpoints meet both configured thresholds.')
            else:st.dataframe(flagged[['endpoint','requests','success_pct','p95']].rename(columns={'success_pct':'Success %','p95':'P95 ms'}).round(2),hide_index=True,use_container_width=True,height=250)
            st.caption('Flags use configured thresholds. They do not establish root cause.')
elif page=='◷  Latency Explorer':
    a,b=st.columns([1.5,1],gap='large')
    with a:
        with st.container(border=True):
            st.markdown('**Response-time distribution**')
            fig=px.histogram(d,x='latency_ms',color='endpoint',nbins=65,opacity=.68,color_discrete_sequence=[CYAN,PURPLE,AMBER,RED,'#7EA9FF','#84D99B'],labels={'latency_ms':'Latency (ms)'})
            fig.update_layout(barmode='overlay');st.plotly_chart(chart_style(fig,430),use_container_width=True)
    with b:
        with st.container(border=True):
            st.markdown('**Latency percentiles**')
            percentiles=pd.DataFrame({'Percentile':['P50','P75','P90','P95','P99'],'Latency (ms)':[d.latency_ms.quantile(q) for q in [.5,.75,.9,.95,.99]]})
            fig=px.bar(percentiles,x='Percentile',y='Latency (ms)',text='Latency (ms)',color='Percentile',color_discrete_sequence=[CYAN,PURPLE,'#7EA9FF',AMBER,RED]);fig.update_traces(texttemplate='%{text:.0f}',textposition='outside');fig.update_layout(showlegend=False)
            st.plotly_chart(chart_style(fig,430),use_container_width=True)
    with st.container(border=True):
        st.markdown('**Latency by endpoint**')
        fig=px.box(d,x='endpoint',y='latency_ms',color='endpoint',points=False,color_discrete_sequence=[CYAN,PURPLE,AMBER,RED,'#7EA9FF','#84D99B']);fig.update_layout(showlegend=False);st.plotly_chart(chart_style(fig,350),use_container_width=True)
elif page=='▦  Endpoint Health':
    st.markdown('<div class="section">Service health matrix</div>',unsafe_allow_html=True)
    st.dataframe(health.rename(columns={'endpoint':'Endpoint','requests':'Requests','errors':'Errors','p50':'P50 (ms)','p95':'P95 (ms)','mean':'Mean (ms)','success_pct':'Success %','error_pct':'Error %'}).round(2),hide_index=True,use_container_width=True)
    a,b=st.columns(2,gap='large')
    with a:
        with st.container(border=True):
            fig=px.bar(health.sort_values('requests'),x='requests',y='endpoint',orientation='h',color_discrete_sequence=[CYAN],labels={'requests':'Request count','endpoint':''});st.plotly_chart(chart_style(fig,340),use_container_width=True)
    with b:
        with st.container(border=True):
            fig=px.bar(health.sort_values('error_pct'),x='error_pct',y='endpoint',orientation='h',color_discrete_sequence=[RED],labels={'error_pct':'Error rate (%)','endpoint':''});st.plotly_chart(chart_style(fig,340),use_container_width=True)
elif page=='⚑  Incident Analysis':
    threshold=st.slider('Alert when 30-minute error rate exceeds (%)',0.5,30.0,3.0,.5)
    incident=x[(x.requests>=10)&(x.error_pct>=threshold)].copy()
    st.markdown('<div class="section">Error-rate timeline</div>',unsafe_allow_html=True)
    with st.container(border=True):
        fig=go.Figure();fig.add_trace(go.Scatter(x=x.timestamp,y=x.error_pct,mode='lines+markers',name='Error rate',line=dict(color=RED,width=3)));fig.add_hline(y=threshold,line_color=AMBER,line_dash='dash',annotation_text='Alert threshold');st.plotly_chart(chart_style(fig,390),use_container_width=True)
    st.markdown('<div class="section">Candidate incident windows</div>',unsafe_allow_html=True)
    if incident.empty:st.success('No windows crossed the configured alert threshold.')
    else:st.dataframe(incident[['timestamp','requests','errors','error_pct','p95']].rename(columns={'timestamp':'Window start','requests':'Requests','errors':'Errors','error_pct':'Error %','p95':'P95 (ms)'}).round(2),hide_index=True,use_container_width=True)
    st.markdown('<div class="note">These are statistical alert candidates based on request aggregates, not confirmed incidents. Investigate deployments, infrastructure and traces before assigning a cause.</div>',unsafe_allow_html=True)
else:
    st.markdown('<div class="section">Request log explorer</div>',unsafe_allow_html=True)
    only_errors=st.checkbox('Show failed requests only',value=False)
    view=d[d.error] if only_errors else d
    st.dataframe(view.drop(columns=['error']),hide_index=True,use_container_width=True,height=340)
    st.markdown('<div class="section">Export centre</div>',unsafe_allow_html=True)
    a,b,c=st.columns(3)
    a.download_button('↓ Request logs CSV',d.drop(columns=['error']).to_csv(index=False).encode(),'nexus_request_logs.csv','text/csv',use_container_width=True)
    b.download_button('↓ Endpoint health CSV',health.to_csv(index=False).encode(),'nexus_endpoint_health.csv','text/csv',use_container_width=True)
    summary={'source':source,'requests':int(len(d)),'success_rate_pct':round(float(success),3),'p95_latency_ms':round(p95,2),'availability_target_pct':availability_target,'p95_target_ms':latency_target,'status':status,'note':'Synthetic demonstration unless uploaded data supplied.'}
    c.download_button('↓ SLO report JSON',json.dumps(summary,indent=2).encode(),'nexus_slo_report.json','application/json',use_container_width=True)
    with st.expander('CSV schema & data methodology'):
        st.code('timestamp,endpoint,status_code,latency_ms,method,region\n2026-11-18 09:15:00,/api/search,200,245.2,GET,ap-south',language='csv')
        st.write('Required: timestamp, endpoint, status_code, latency_ms. Optional: method, region. A request is classified as failed when HTTP status is 400 or higher. P95 is the 95th percentile of observed latency. This is request-level monitoring, not distributed tracing.')

st.divider();st.caption('NEXUS / DAY 19 • Synthetic demo by default • SLO results depend on selected filters and configured thresholds • Built with Python + Streamlit')
