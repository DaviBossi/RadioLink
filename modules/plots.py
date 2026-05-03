"""
plots.py — Funções de visualização com Plotly.
Todas as funções retornam um objeto go.Figure pronto para st.plotly_chart().
"""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ── Paleta de cores ──────────────────────────────────────────────────────────
CLR_SIGNAL   = "#00C9FF"
CLR_CARRIER  = "#FF6B6B"
CLR_MOD      = "#A8FF78"
CLR_SPECTRUM = "#F7971E"
CLR_BG       = "#0E1117"
CLR_GRID     = "#2A2A3C"

_LAYOUT_BASE = dict(
    paper_bgcolor=CLR_BG,
    plot_bgcolor=CLR_BG,
    font=dict(color="#FAFAFA", size=12),
    xaxis=dict(gridcolor=CLR_GRID, zerolinecolor=CLR_GRID),
    yaxis=dict(gridcolor=CLR_GRID, zerolinecolor=CLR_GRID),
    margin=dict(l=50, r=20, t=40, b=50),
)


# ── Áudio ────────────────────────────────────────────────────────────────────

def plot_waveform(time: np.ndarray, signal: np.ndarray, title: str = "Forma de Onda") -> go.Figure:
    """Plota o sinal no domínio do tempo."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=time, y=signal,
        mode="lines",
        line=dict(color=CLR_SIGNAL, width=1),
        name="Amplitude"
    ))
    fig.update_layout(
        **_LAYOUT_BASE,
        title=title,
        xaxis_title="Tempo (s)",
        yaxis_title="Amplitude Normalizada",
        height=280,
    )
    return fig


def plot_spectrum(freqs: np.ndarray, magnitude_db: np.ndarray, title: str = "Espectro de Frequência") -> go.Figure:
    """Plota o espectro de magnitude em dB (FFT)."""
    # Limita a exibição a 20 kHz (faixa audível)
    mask = freqs <= 20_000
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=freqs[mask], y=magnitude_db[mask],
        mode="lines",
        line=dict(color=CLR_SPECTRUM, width=1),
        fill="tozeroy",
        fillcolor="rgba(247,151,30,0.15)",
        name="Magnitude (dB)"
    ))
    fig.update_layout(
        **_LAYOUT_BASE,
        title=title,
        xaxis_title="Frequência (Hz)",
        yaxis_title="Magnitude (dB)",
        height=280,
    )
    return fig


# ── Modulação ────────────────────────────────────────────────────────────────

def plot_modulation(time: np.ndarray,
                    message: np.ndarray,
                    carrier: np.ndarray,
                    modulated: np.ndarray,
                    mod_type: str) -> go.Figure:
    """
    Plota 3 subplots: sinal de mensagem, portadora e sinal modulado.
    Usa apenas as primeiras 2000 amostras para clareza visual.
    """
    N = min(2_000, len(time))
    t = time[:N]

    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        subplot_titles=("Sinal de Mensagem (Áudio)", "Portadora (Fc)", f"Sinal Modulado ({mod_type})"),
        vertical_spacing=0.08,
    )

    fig.add_trace(go.Scatter(x=t, y=message[:N], line=dict(color=CLR_SIGNAL, width=1), name="Mensagem"), row=1, col=1)
    fig.add_trace(go.Scatter(x=t, y=carrier[:N], line=dict(color=CLR_CARRIER, width=1), name="Portadora"), row=2, col=1)
    fig.add_trace(go.Scatter(x=t, y=modulated[:N], line=dict(color=CLR_MOD, width=1), name="Modulado"), row=3, col=1)

    fig.update_layout(
        **_LAYOUT_BASE,
        height=550,
        showlegend=False,
        title_text=f"Visualização da Modulação {mod_type}",
    )
    fig.update_xaxes(title_text="Tempo (s)", row=3, col=1, gridcolor=CLR_GRID)
    for row in range(1, 4):
        fig.update_yaxes(gridcolor=CLR_GRID, zerolinecolor=CLR_GRID, row=row, col=1)

    return fig


def plot_modulated_spectrum(signal: np.ndarray, sample_rate: int, fc: float, mod_type: str) -> go.Figure:
    """Espectro do sinal modulado com marcação da portadora."""
    from modules.audio import compute_fft
    freqs, mag_db = compute_fft(signal, sample_rate)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=freqs, y=mag_db,
        mode="lines",
        line=dict(color=CLR_MOD, width=1),
        fill="tozeroy",
        fillcolor="rgba(168,255,120,0.1)",
        name="Espectro Modulado"
    ))
    # Marca a frequência da portadora
    fig.add_vline(x=fc, line_dash="dash", line_color=CLR_CARRIER,
                  annotation_text=f"Fc={fc/1e6:.3f} MHz", annotation_font_color=CLR_CARRIER)

    fig.update_layout(
        **_LAYOUT_BASE,
        title=f"Espectro do Sinal {mod_type} Modulado",
        xaxis_title="Frequência (Hz)",
        yaxis_title="Magnitude (dB)",
        height=300,
        xaxis_range=[max(0, fc - fc * 0.01), fc + fc * 0.01],  # Zoom em torno de Fc
    )
    return fig


# ── Engenharia ───────────────────────────────────────────────────────────────

def plot_link_budget(components: dict) -> go.Figure:
    """
    Gráfico de cascata (waterfall) do orçamento de enlace.

    Parameters
    ----------
    components : dict — {'label': valor_em_dB, ...}
    """
    labels = list(components.keys())
    values = list(components.values())

    # Calcula posições para o waterfall
    cumulative = [0.0]
    for v in values[:-1]:
        cumulative.append(cumulative[-1] + v)

    colors = [CLR_MOD if v >= 0 else CLR_CARRIER for v in values]

    fig = go.Figure(go.Bar(
        x=labels,
        y=values,
        base=cumulative,
        marker_color=colors,
        text=[f"{v:+.1f} dB" for v in values],
        textposition="outside",
    ))
    fig.update_layout(
        **_LAYOUT_BASE,
        title="Orçamento de Enlace (Link Budget)",
        yaxis_title="Nível (dBm / dB)",
        height=360,
        bargap=0.3,
    )
    return fig
