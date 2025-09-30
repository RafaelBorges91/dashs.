# streamlit_dashboard_gas.py
# Dashboard profissional em Streamlit com Plotly

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="Dashboard DataGasBR - Preços de Combustíveis", layout="wide", page_icon="💰")

# ----- Helpers -----
@st.cache_data
def load_data(path_candidates=["data_gas.csv", "/mnt/data/data_gas.csv"]):
    for p in path_candidates:
        try:
            df = pd.read_csv(p)
            df.columns = [c.strip() for c in df.columns]
            # parse dates
            for col in ["DATA INICIAL", "DATA FINAL"]:
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors="coerce")
            # numeric conversion
            num_cols = [c for c in df.columns if any(word in c for word in ["PREÇO", "DESVIO", "MARGEM", "COEF", "NÚMERO"]) ]
            for c in num_cols:
                df[c] = pd.to_numeric(df[c].astype(str).str.replace(',','.'), errors="coerce")

            # Correção de regiões
            if 'REGIÃO' in df.columns:
                df['REGIÃO'] = df['REGIÃO'].replace({"Norte-Americana": "Norte"})

            return df
        except FileNotFoundError:
            continue
    raise FileNotFoundError("Arquivo data_gas.csv não encontrado. Coloque o CSV no mesmo diretório ou informe o caminho.")

# load
try:
    df = load_data()
except Exception as e:
    st.error(str(e))
    st.stop()

# ----- Sidebar: filtros -----
st.sidebar.header("Filtros")
produtos = sorted(df['PRODUTO'].dropna().unique()) if 'PRODUTO' in df.columns else []
prod = st.sidebar.selectbox('Produto', options=['Todos'] + produtos)
regioes = sorted(df['REGIÃO'].dropna().unique()) if 'REGIÃO' in df.columns else []
reg_sel = st.sidebar.multiselect('Região', options=regioes, default=regioes)
estados = sorted(df['ESTADO'].dropna().unique()) if 'ESTADO' in df.columns else []
est_sel = st.sidebar.multiselect('Estado (opcional)', options=estados, default=[]) 

# date range
min_date = df['DATA INICIAL'].min() if 'DATA INICIAL' in df.columns else None
max_date = df['DATA INICIAL'].max() if 'DATA INICIAL' in df.columns else None
if min_date is not pd.NaT and max_date is not pd.NaT:
    dr = st.sidebar.date_input('Intervalo de datas (DATA INICIAL)', value=(min_date.date(), max_date.date()), min_value=min_date.date(), max_value=max_date.date())
else:
    dr = None

# apply filters
df_f = df.copy()
if prod != 'Todos':
    df_f = df_f[df_f['PRODUTO'] == prod]
if reg_sel:
    df_f = df_f[df_f['REGIÃO'].isin(reg_sel)]
if est_sel:
    df_f = df_f[df_f['ESTADO'].isin(est_sel)]
if dr:
    start, end = pd.to_datetime(dr[0]), pd.to_datetime(dr[1])
    df_f = df_f[(df_f['DATA INICIAL'] >= start) & (df_f['DATA INICIAL'] <= end)]

# ----- Top metrics / cards -----
st.title("📊 Dashboard DataGasBR — Preços de Combustíveis 📊")
st.markdown("Painel interativo com filtros, cartões de insights e gráficos Plotly.")

col1, col2, col3, col4 = st.columns(4)

with col1:
    total_periods = len(df_f)
    st.metric(label="Linhas (registros)", value=f"{total_periods:,}")
with col2:
    unique_products = df_f['PRODUTO'].nunique() if 'PRODUTO' in df_f.columns else 0
    st.metric(label="Produtos distintos", value=unique_products)
with col3:
    avg_retail = df_f['PREÇO MÉDIO REVENDA'].mean()
    st.metric(label="Preço médio (revenda)", value=f"R$ {avg_retail:,.3f}" if not np.isnan(avg_retail) else "N/A")
with col4:
    max_price = df_f[['PREÇO MÁXIMO REVENDA','PREÇO MÁXIMO DISTRIBUIÇÃO']].max(axis=1).max()
    st.metric(label="Maior preço registrado", value=f"R$ {max_price:,.3f}" if not np.isnan(max_price) else "N/A")

# Additional insights area
with st.expander("Mais insights rápidos"):
    c1, c2 = st.columns(2)
    with c1:
        st.write("**Estado com maior preço médio (revenda)**")
        top_state = df_f.groupby('ESTADO')['PREÇO MÉDIO REVENDA'].mean().idxmax()
        top_state_val = df_f.groupby('ESTADO')['PREÇO MÉDIO REVENDA'].mean().max()
        st.write(f"{top_state} — R$ {top_state_val:,.3f}")
    with c2:
        st.write("**Produto mais pesquisado (nº de registros)**")
        top_prod = df_f['PRODUTO'].value_counts().idxmax()
        top_prod_count = df_f['PRODUTO'].value_counts().max()
        st.write(f"{top_prod} — {top_prod_count} registros")

# ----- Gráficos Plotly -----
st.markdown("---")
st.header("Gráficos interativos")

# 1) Bar chart: Preço médio por Região (Plotly)
if 'PREÇO MÉDIO REVENDA' in df_f.columns and 'REGIÃO' in df_f.columns:
    fig_bar1 = px.bar(df_f.groupby('REGIÃO', as_index=False)['PREÇO MÉDIO REVENDA'].mean().sort_values('PREÇO MÉDIO REVENDA', ascending=False),
                      x='REGIÃO', y='PREÇO MÉDIO REVENDA',
                      title='Preço médio de revenda por Região',
                      labels={'PREÇO MÉDIO REVENDA':'Preço médio (R$)'} )
    st.plotly_chart(fig_bar1, use_container_width=True)

# 2) Bar chart: Top 10 Estados por Preço médio (Plotly)
if 'PREÇO MÉDIO REVENDA' in df_f.columns and 'ESTADO' in df_f.columns:
    estado_mean = df_f.groupby('ESTADO', as_index=False)['PREÇO MÉDIO REVENDA'].mean().sort_values('PREÇO MÉDIO REVENDA', ascending=False).head(10)
    fig_bar2 = px.bar(estado_mean, x='ESTADO', y='PREÇO MÉDIO REVENDA', title='Top 10 estados por preço médio (revenda)', labels={'PREÇO MÉDIO REVENDA':'Preço médio (R$)'})
    st.plotly_chart(fig_bar2, use_container_width=True)

# 3) Scatter: PREÇO MÉDIO REVENDA vs PREÇO MÉDIO DISTRIBUIÇÃO (Plotly)
if 'PREÇO MÉDIO REVENDA' in df_f.columns and 'PREÇO MÉDIO DISTRIBUIÇÃO' in df_f.columns:
    scatter_df = df_f.dropna(subset=['PREÇO MÉDIO REVENDA', 'PREÇO MÉDIO DISTRIBUIÇÃO'])
    fig_scatter = px.scatter(scatter_df, x='PREÇO MÉDIO DISTRIBUIÇÃO', y='PREÇO MÉDIO REVENDA',
                             color='PRODUTO' if 'PRODUTO' in scatter_df.columns else None,
                             size='NÚMERO DE POSTOS PESQUISADOS' if 'NÚMERO DE POSTOS PESQUISADOS' in scatter_df.columns else None,
                             hover_data=['ESTADO','REGIÃO','DATA INICIAL'],
                             title='Revenda x Distribuição (médio)')
    st.plotly_chart(fig_scatter, use_container_width=True)

# 4) Line chart: evolução temporal do preço médio (Plotly)
if 'DATA INICIAL' in df_f.columns and 'PREÇO MÉDIO REVENDA' in df_f.columns:
    ts = df_f.groupby('DATA INICIAL', as_index=False)['PREÇO MÉDIO REVENDA'].mean().sort_values('DATA INICIAL')
    fig_line = px.line(ts, x='DATA INICIAL', y='PREÇO MÉDIO REVENDA', title='Evolução do preço médio de revenda ao longo do tempo', labels={'PREÇO MÉDIO REVENDA':'Preço médio (R$)'})
    st.plotly_chart(fig_line, use_container_width=True)

# ----- Footer / Notes -----
st.markdown("---")
st.caption("Dashboard gerado com Streamlit e Plotly — personalize os filtros no painel lateral. Arquivo base: data_gas.csv")

# End