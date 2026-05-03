"""
engineering.py — Cálculos de engenharia de rádio.

Módulos:
  - Antena: comprimento λ/4
  - FSPL: perda de percurso em espaço livre
  - Cabo Coaxial: atenuação LMR-400 por frequência
  - Orçamento de Enlace: potência recebida + lógica de repetidor
"""

import numpy as np


# ── Constantes físicas ───────────────────────────────────────────────────────
SPEED_OF_LIGHT = 3e8   # m/s (velocidade da luz no vácuo)


# ── LMR-400: tabela de atenuação (dB/m) por frequência ──────────────────────
# Fonte: Times Microwave LMR-400 datasheet (valores em dB/100ft convertidos)
# 1 dB/100ft = 0.03281 dB/m
_LMR400_TABLE = {
      50e6:  0.023,   # 50 MHz
     150e6:  0.041,   # 150 MHz
     450e6:  0.073,   # 450 MHz
     900e6:  0.105,   # 900 MHz  ← referência (~0.128 dB/m em versões mais antigas; usamos 0.105 do datasheet atual)
    1500e6:  0.138,   # 1.5 GHz
    2400e6:  0.178,   # 2.4 GHz
    5800e6:  0.290,   # 5.8 GHz
}
_LMR400_FREQS = np.array(sorted(_LMR400_TABLE.keys()))
_LMR400_ATTS  = np.array([_LMR400_TABLE[f] for f in _LMR400_FREQS])


# ── Antena ───────────────────────────────────────────────────────────────────

def quarter_wave_antenna(fc_hz: float) -> dict:
    """
    Calcula comprimento de antena λ/4 no ar.

    Retorna dict com comprimento em metros e centímetros.
    """
    wavelength = SPEED_OF_LIGHT / fc_hz
    length_m   = wavelength / 4
    return {
        "wavelength_m": wavelength,
        "length_m":     length_m,
        "length_cm":    length_m * 100,
        "length_mm":    length_m * 1000,
    }


# ── Perda de Percurso (FSPL) ─────────────────────────────────────────────────

def fspl_db(fc_hz: float, distance_m: float) -> float:
    """
    Free-Space Path Loss (Friis, modelo de espaço livre).

    FSPL(dB) = 20·log10(d) + 20·log10(f) + 20·log10(4π/c)
             = 20·log10(d) + 20·log10(f) − 147.55  [d em m, f em Hz]
    """
    if distance_m <= 0:
        return 0.0
    return 20 * np.log10(distance_m) + 20 * np.log10(fc_hz) - 147.55


# ── Cabo Coaxial LMR-400 ─────────────────────────────────────────────────────

def lmr400_attenuation(fc_hz: float, length_m: float) -> dict:
    """
    Calcula atenuação total do cabo coaxial LMR-400.
    Interpola linearmente na tabela do datasheet.

    Retorna dict com atenuação por metro e total.
    """
    # Clipa para os limites da tabela
    fc_clipped = np.clip(fc_hz, _LMR400_FREQS[0], _LMR400_FREQS[-1])
    att_per_m  = float(np.interp(fc_clipped, _LMR400_FREQS, _LMR400_ATTS))
    total_att  = att_per_m * length_m

    return {
        "att_per_m_db": att_per_m,
        "total_att_db": total_att,
        "length_m":     length_m,
        "freq_ref_note": _freq_range_note(fc_hz),
    }


# ── Orçamento de Enlace ──────────────────────────────────────────────────────

def link_budget(
    tx_power_dbm: float,
    tx_gain_dbi: float,
    rx_gain_dbi: float,
    fspl: float,
    cable_loss_db: float,
    extra_losses_db: float = 0.0,
) -> dict:
    """
    Calcula potência recebida (Prx) e componentes do orçamento de enlace.

    Prx = Ptx + Gtx + Grx − FSPL − Cable_Loss − Extra_Losses

    Retorna dict com todos os componentes e Prx em dBm.
    """
    prx = tx_power_dbm + tx_gain_dbi + rx_gain_dbi - fspl - cable_loss_db - extra_losses_db

    components = {
        "Ptx (Transmissor)":  tx_power_dbm,
        "Gtx (Antena TX)":    tx_gain_dbi,
        "Grx (Antena RX)":    rx_gain_dbi,
        "FSPL (Espaço Livre)": -fspl,
        "Cabo Coaxial":       -cable_loss_db,
    }
    if extra_losses_db > 0:
        components["Perdas Extras"] = -extra_losses_db

    return {
        "prx_dbm":    prx,
        "components": components,
    }


def check_repeater(prx_dbm: float, threshold_dbm: float = -100.0) -> dict:
    """
    Verifica se a potência recebida está acima do limiar mínimo.

    Retorna dict com status e margem em dB.
    """
    margin = prx_dbm - threshold_dbm
    needs_repeater = prx_dbm < threshold_dbm

    return {
        "needs_repeater": needs_repeater,
        "margin_db":      margin,
        "prx_dbm":        prx_dbm,
        "threshold_dbm":  threshold_dbm,
        "status":         "⚠️ REPETIDOR NECESSÁRIO" if needs_repeater else "✅ ENLACE VIÁVEL",
    }


# ── Utilitário interno ───────────────────────────────────────────────────────

def _freq_range_note(fc_hz: float) -> str:
    """Retorna nota sobre o limite da interpolação se fora da tabela."""
    if fc_hz < _LMR400_FREQS[0]:
        return f"⚠️ Frequência abaixo da tabela ({_LMR400_FREQS[0]/1e6:.0f} MHz) — extrapolado"
    if fc_hz > _LMR400_FREQS[-1]:
        return f"⚠️ Frequência acima da tabela ({_LMR400_FREQS[-1]/1e6:.0f} MHz) — extrapolado"
    return "✅ Interpolado da tabela LMR-400"
