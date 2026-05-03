"""
modulation.py — Modulação AM (DSB) e FM.

Ambas as funções recebem o sinal de mensagem normalizado e retornam
(carrier, modulated_signal) em arrays numpy de mesmo tamanho que `message`.
"""

import numpy as np


# ── Informações comparativas (usadas no st.info do app.py) ──────────────────
MODULATION_INFO = {
    "AM (DSB)": {
        "icon": "📻",
        "vantagens": [
            "Receptor simples e barato",
            "Boa cobertura em baixas frequências (HF/MF)",
            "Largo alcance geográfico (reflexão ionosférica)",
        ],
        "desvantagens": [
            "Altamente suscetível a ruído e interferência",
            "Eficiência de potência baixa (~33% com portadora)",
            "Largura de banda 2× maior que o sinal de áudio",
        ],
        "aplicacoes": "Rádio AM comercial (530–1700 kHz), comunicação aeronáutica (VHF AM)",
    },
    "FM": {
        "icon": "🎵",
        "vantagens": [
            "Alta fidelidade de áudio (SNR superior ao AM)",
            "Imunidade natural a ruído de amplitude (limitador)",
            "Estéreo nativo no padrão broadcast",
        ],
        "desvantagens": [
            "Alcance limitado (propagação linha-de-visada em VHF/UHF)",
            "Receptor mais complexo (PLL, discriminador)",
            "Largura de banda 10–15× maior que o sinal de áudio",
        ],
        "aplicacoes": "Rádio FM comercial (87.5–108 MHz), comunicação de dois sentidos (land-mobile)",
    },
}


# ── Parâmetros padrão ────────────────────────────────────────────────────────
DEFAULT_AM_INDEX = 0.8      # Índice de modulação AM (0–1)
DEFAULT_FM_DEVIATION = 75e3  # Desvio de frequência FM em Hz (padrão broadcast)


# ── Funções públicas ─────────────────────────────────────────────────────────

def modulate_am(message: np.ndarray,
                sample_rate: int,
                fc: float,
                m_index: float = DEFAULT_AM_INDEX) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Modulação AM Double Sideband (DSB-LC).

    s_am(t) = [1 + m·x(t)] · cos(2π·Fc·t)

    Parameters
    ----------
    message    : sinal normalizado em [-1, 1]
    sample_rate: taxa de amostragem em Hz
    fc         : frequência da portadora em Hz
    m_index    : índice de modulação (0 < m ≤ 1, padrão 0.8)

    Retorna (time, carrier, modulated)
    """
    t = _time_axis(message, sample_rate)
    carrier = np.cos(2 * np.pi * fc * t)
    modulated = (1 + m_index * message) * carrier
    return t, carrier, modulated


def modulate_fm(message: np.ndarray,
                sample_rate: int,
                fc: float,
                delta_f: float = DEFAULT_FM_DEVIATION) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Modulação FM (Frequency Modulation).

    s_fm(t) = cos(2π·Fc·t + 2π·Δf · ∫x(τ)dτ)

    A integral é aproximada via cumsum (integração numérica de Euler).

    Parameters
    ----------
    message    : sinal normalizado em [-1, 1]
    sample_rate: taxa de amostragem em Hz
    fc         : frequência da portadora em Hz
    delta_f    : desvio de frequência em Hz (padrão 75 kHz)

    Retorna (time, carrier, modulated)
    """
    t = _time_axis(message, sample_rate)
    carrier = np.cos(2 * np.pi * fc * t)

    # Integração numérica do sinal de mensagem
    dt = 1.0 / sample_rate
    integral = np.cumsum(message) * dt

    modulated = np.cos(2 * np.pi * fc * t + 2 * np.pi * delta_f * integral)
    return t, carrier, modulated


def get_bandwidth(mod_type: str, audio_bw: float, delta_f: float = DEFAULT_FM_DEVIATION) -> float:
    """
    Calcula a largura de banda do sinal modulado.

    AM DSB : BW = 2 · B_audio
    FM     : BW = 2 · (Δf + B_audio)  [Regra de Carson]
    """
    if mod_type == "AM (DSB)":
        return 2 * audio_bw
    else:  # FM
        return 2 * (delta_f + audio_bw)


# ── Funções privadas ─────────────────────────────────────────────────────────

def _time_axis(signal: np.ndarray, sample_rate: int) -> np.ndarray:
    return np.arange(len(signal)) / sample_rate
