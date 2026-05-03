"""
app.py — Dashboard de Simulação de Modulação e Análise de Enlace de Rádio.

Execução: streamlit run app.py
"""

import streamlit as st
import numpy as np

from modules.audio       import load_audio, generate_synthetic_signal, compute_fft, get_time_axis
from modules.modulation  import modulate_am, modulate_fm, get_bandwidth, MODULATION_INFO
from modules.engineering import (quarter_wave_antenna, fspl_db, lmr400_attenuation,
                                  link_budget, check_repeater)
from modules.plots       import (plot_waveform, plot_spectrum, plot_modulation,
                                  plot_modulated_spectrum, plot_link_budget)

# ── Configuração da Página ───────────────────────────────────────────────────
st.set_page_config(
    page_title="Radio Link Dashboard",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# CSS mínimo para polimento visual
st.markdown("""
<style>
    .metric-box { background:#1a1a2e; border-radius:8px; padding:12px 16px; margin:4px 0; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; }
    div[data-testid="stMetricValue"] { font-size: 1.4rem; }
</style>
""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════════
# SIDEBAR — Parâmetros Globais
# ════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.title("📡 Parâmetros")
    st.divider()

    # -- Áudio
    st.subheader("🎵 Sinal de Áudio")
    uploaded = st.file_uploader("Upload (.wav / .mp3)", type=["wav", "mp3"])
    use_synthetic = st.checkbox("Usar tom sintético (1 kHz)", value=True if not uploaded else False)

    st.divider()

    # -- Modulação
    st.subheader("📻 Modulação")
    mod_type = st.radio("Tipo", ["AM (DSB)", "FM"], horizontal=True)

    fc_mhz = st.number_input(
        "Frequência da Portadora Fc (MHz)",
        min_value=0.1, max_value=1000.0, value=100.0, step=0.1,
        help="AM comercial: 0.53–1.7 MHz | FM comercial: 87.5–108 MHz"
    )
    fc_hz = fc_mhz * 1e6

    if mod_type == "AM (DSB)":
        m_index = st.slider("Índice de Modulação (m)", 0.1, 1.0, 0.8, 0.05)
    else:
        delta_f_khz = st.slider("Desvio de Frequência Δf (kHz)", 10.0, 200.0, 75.0, 5.0)
        delta_f = delta_f_khz * 1e3

    st.divider()

    # -- Engenharia
    st.subheader("🔧 Parâmetros de Enlace")
    distance_km = st.number_input("Distância (km)", min_value=0.1, max_value=1000.0, value=10.0, step=0.5)
    cable_len_m = st.number_input("Comprimento do Cabo LMR-400 (m)", min_value=0.0, max_value=500.0, value=10.0, step=1.0)
    tx_power_dbm = st.number_input("Potência TX (dBm)", min_value=-10, max_value=60, value=30)
    tx_gain = st.number_input("Ganho Antena TX (dBi)", min_value=0.0, max_value=30.0, value=3.0, step=0.5)
    rx_gain = st.number_input("Ganho Antena RX (dBi)", min_value=0.0, max_value=30.0, value=3.0, step=0.5)
    threshold_dbm = st.number_input("Limiar Mínimo (dBm)", min_value=-140, max_value=-40, value=-100)


# ════════════════════════════════════════════════════════════════════════════
# CARREGAMENTO DO ÁUDIO
# ════════════════════════════════════════════════════════════════════════════
@st.cache_data(show_spinner=False)
def load_signal(file_bytes, file_name):
    """Cache do carregamento de áudio para evitar reprocessamento."""
    import io
    class FakeFile:
        def __init__(self, data, name): self.name = name; self._data = data
        def read(self): return self._data
    return load_audio(FakeFile(file_bytes, file_name))


if uploaded:
    with st.spinner("Carregando áudio..."):
        try:
            signal, sample_rate = load_signal(uploaded.getvalue(), uploaded.name)
            audio_source = f"📂 {uploaded.name}"
        except Exception as e:
            st.error(f"Erro ao carregar áudio: {e}")
            st.stop()
elif use_synthetic:
    signal, sample_rate = generate_synthetic_signal()
    audio_source = "🔊 Tom Sintético (1 kHz)"
else:
    st.info("📤 Faça upload de um arquivo de áudio ou ative o tom sintético na sidebar.")
    st.stop()

time_axis = get_time_axis(signal, sample_rate)
freqs_orig, mag_db_orig = compute_fft(signal, sample_rate)

# Largura de banda estimada do áudio (frequência do pico de energia acima de -40 dB)
mask_active = mag_db_orig > (mag_db_orig.max() - 40)
audio_bw = freqs_orig[mask_active].max() if mask_active.any() else 5000.0


# ════════════════════════════════════════════════════════════════════════════
# HEADER
# ════════════════════════════════════════════════════════════════════════════
st.title("📡 Radio Link Dashboard")
st.caption(f"Fonte de áudio: **{audio_source}** | Taxa de amostragem: **{sample_rate:,} Hz** | Duração: **{len(signal)/sample_rate:.2f} s**")
st.divider()


# ════════════════════════════════════════════════════════════════════════════
# ABAS PRINCIPAIS
# ════════════════════════════════════════════════════════════════════════════
tab_audio, tab_mod, tab_eng = st.tabs(["🎵 Análise de Áudio", "📻 Modulação", "🔧 Engenharia de Enlace"])


# ────────────────────────────────────────────────────────────────────────────
# ABA 1 — Análise de Áudio
# ────────────────────────────────────────────────────────────────────────────
with tab_audio:
    col1, col2, col3 = st.columns(3)
    col1.metric("Taxa de Amostragem", f"{sample_rate:,} Hz")
    col2.metric("Nº de Amostras", f"{len(signal):,}")
    col3.metric("BW Estimada", f"{audio_bw/1e3:.1f} kHz")

    st.plotly_chart(plot_waveform(time_axis, signal), use_container_width=True)
    st.plotly_chart(plot_spectrum(freqs_orig, mag_db_orig), use_container_width=True)


# ────────────────────────────────────────────────────────────────────────────
# ABA 2 — Modulação
# ────────────────────────────────────────────────────────────────────────────
with tab_mod:

    # Info comparativa da modulação selecionada
    info = MODULATION_INFO[mod_type]
    with st.expander(f"{info['icon']} Sobre a modulação **{mod_type}** — clique para expandir", expanded=True):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**✅ Vantagens**")
            for v in info["vantagens"]:
                st.markdown(f"- {v}")
        with c2:
            st.markdown("**❌ Desvantagens**")
            for d in info["desvantagens"]:
                st.markdown(f"- {d}")
        st.info(f"📡 **Aplicações:** {info['aplicacoes']}")

    st.divider()

    # Gera sinal modulado
    with st.spinner("Gerando sinal modulado..."):
        if mod_type == "AM (DSB)":
            t_mod, carrier, modulated = modulate_am(signal, sample_rate, fc_hz, m_index)
            bw = get_bandwidth("AM (DSB)", audio_bw)
        else:
            t_mod, carrier, modulated = modulate_fm(signal, sample_rate, fc_hz, delta_f)
            bw = get_bandwidth("FM", audio_bw, delta_f)

    # Métricas
    col1, col2, col3 = st.columns(3)
    col1.metric("Portadora Fc", f"{fc_mhz:.3f} MHz")
    col2.metric("Largura de Banda (Carson)", f"{bw/1e3:.1f} kHz")
    if mod_type == "AM (DSB)":
        col3.metric("Índice de Modulação", f"{m_index:.2f}")
    else:
        col3.metric("Desvio de Frequência", f"{delta_f/1e3:.1f} kHz")

    # Gráficos
    st.plotly_chart(plot_modulation(t_mod, signal, carrier, modulated, mod_type), use_container_width=True)
    st.plotly_chart(plot_modulated_spectrum(modulated, sample_rate, fc_hz, mod_type), use_container_width=True)


# ────────────────────────────────────────────────────────────────────────────
# ABA 3 — Engenharia de Enlace
# ────────────────────────────────────────────────────────────────────────────
with tab_eng:

    distance_m = distance_km * 1e3

    # Cálculos
    ant     = quarter_wave_antenna(fc_hz)
    fspl    = fspl_db(fc_hz, distance_m)
    cable   = lmr400_attenuation(fc_hz, cable_len_m)
    budget  = link_budget(tx_power_dbm, tx_gain, rx_gain, fspl, cable["total_att_db"])
    repeater = check_repeater(budget["prx_dbm"], threshold_dbm)

    # ── Seção 1: Antena ──────────────────────────────────────────────────────
    st.subheader("🔭 Antena λ/4")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Comprimento de Onda λ", f"{ant['wavelength_m']*100:.2f} cm")
    col2.metric("Comprimento λ/4", f"{ant['length_cm']:.2f} cm")
    col3.metric("Em milímetros", f"{ant['length_mm']:.1f} mm")
    col4.metric("Frequência", f"{fc_mhz:.3f} MHz")

    st.divider()

    # ── Seção 2: Perdas ──────────────────────────────────────────────────────
    st.subheader("📉 Análise de Perdas")
    col1, col2, col3 = st.columns(3)
    col1.metric("FSPL (Espaço Livre)", f"{fspl:.2f} dB",
                delta=f"{distance_km:.1f} km", delta_color="off")
    col2.metric("Atenuação LMR-400", f"{cable['total_att_db']:.2f} dB",
                delta=f"{cable['att_per_m_db']:.4f} dB/m @ {fc_mhz:.0f} MHz", delta_color="off")
    col3.metric("Perda Total", f"{fspl + cable['total_att_db']:.2f} dB")

    st.caption(cable["freq_ref_note"])

    st.divider()

    # ── Seção 3: Orçamento de Enlace ─────────────────────────────────────────
    st.subheader("📊 Orçamento de Enlace (Link Budget)")

    # Status do repetidor — destaque visual
    if repeater["needs_repeater"]:
        st.error(f"⚠️ **REPETIDOR NECESSÁRIO** — Prx = {budget['prx_dbm']:.2f} dBm "
                 f"(limiar: {threshold_dbm} dBm | déficit: {abs(repeater['margin_db']):.1f} dB)")
    else:
        st.success(f"✅ **ENLACE VIÁVEL** — Prx = {budget['prx_dbm']:.2f} dBm "
                   f"(margem: +{repeater['margin_db']:.1f} dB acima do limiar de {threshold_dbm} dBm)")

    col1, col2, col3 = st.columns(3)
    col1.metric("Potência TX", f"{tx_power_dbm} dBm")
    col2.metric("Potência RX Estimada", f"{budget['prx_dbm']:.2f} dBm",
                delta=f"{repeater['margin_db']:+.1f} dB de margem",
                delta_color="normal" if not repeater["needs_repeater"] else "inverse")
    col3.metric("Limiar Mínimo", f"{threshold_dbm} dBm")

    st.plotly_chart(plot_link_budget(budget["components"]), use_container_width=True)

    # ── Seção 4: Resumo Técnico ──────────────────────────────────────────────
    with st.expander("📋 Resumo Técnico Completo"):
        st.markdown(f"""
| Parâmetro | Valor |
|-----------|-------|
| Frequência da Portadora | {fc_mhz:.3f} MHz |
| Comprimento λ/4 | {ant['length_cm']:.2f} cm |
| Distância do Enlace | {distance_km:.1f} km |
| FSPL | {fspl:.2f} dB |
| Cabo LMR-400 ({cable_len_m:.0f} m) | {cable['total_att_db']:.2f} dB ({cable['att_per_m_db']:.4f} dB/m) |
| Ganho TX | {tx_gain:.1f} dBi |
| Ganho RX | {rx_gain:.1f} dBi |
| Potência TX | {tx_power_dbm} dBm |
| **Potência RX** | **{budget['prx_dbm']:.2f} dBm** |
| Limiar Mínimo | {threshold_dbm} dBm |
| Margem de Enlace | {repeater['margin_db']:+.1f} dB |
| **Status** | **{repeater['status']}** |
        """)
