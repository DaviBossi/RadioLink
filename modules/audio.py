"""
audio.py — Carregamento e análise de sinais de áudio.
Suporta .wav (scipy) e .mp3 (pydub → numpy).
"""

import numpy as np
import scipy.io.wavfile as wav
import io
import tempfile
import os


# ── Constantes ──────────────────────────────────────────────────────────────
MAX_SAMPLES = 220_500   # Limita a 5 s @ 44100 Hz para performance no plot
SYNTHETIC_FREQ_HZ = 1_000
SYNTHETIC_DURATION_S = 1.0
SYNTHETIC_SAMPLE_RATE = 44_100


# ── Funções públicas ─────────────────────────────────────────────────────────

def load_audio(uploaded_file) -> tuple[np.ndarray, int]:
    """
    Carrega arquivo de áudio de um UploadedFile do Streamlit.

    Retorna
    -------
    signal : np.ndarray  — amostras normalizadas em [-1, 1] (mono, float64)
    sample_rate : int    — taxa de amostragem em Hz
    """
    name = uploaded_file.name.lower()

    if name.endswith(".wav"):
        return _load_wav(uploaded_file)
    elif name.endswith(".mp3"):
        return _load_mp3(uploaded_file)
    else:
        raise ValueError(f"Formato não suportado: {name}. Use .wav ou .mp3")


def generate_synthetic_signal() -> tuple[np.ndarray, int]:
    """Gera tom senoidal de 1 kHz para uso quando nenhum arquivo é carregado."""
    t = np.linspace(0, SYNTHETIC_DURATION_S, int(SYNTHETIC_SAMPLE_RATE * SYNTHETIC_DURATION_S))
    signal = np.sin(2 * np.pi * SYNTHETIC_FREQ_HZ * t)
    return signal, SYNTHETIC_SAMPLE_RATE


def compute_fft(signal: np.ndarray, sample_rate: int) -> tuple[np.ndarray, np.ndarray]:
    """
    Calcula a FFT de magnitude (metade positiva do espectro).

    Retorna
    -------
    freqs : np.ndarray  — vetor de frequências em Hz
    magnitude : np.ndarray — magnitude normalizada (dB)
    """
    n = len(signal)
    fft_vals = np.fft.rfft(signal)
    magnitude = np.abs(fft_vals) / n        # Normaliza pela quantidade de amostras
    magnitude_db = 20 * np.log10(magnitude + 1e-12)  # Converte para dB (evita log(0))
    freqs = np.fft.rfftfreq(n, d=1.0 / sample_rate)
    return freqs, magnitude_db


def get_time_axis(signal: np.ndarray, sample_rate: int) -> np.ndarray:
    """Retorna o eixo de tempo em segundos correspondente ao sinal."""
    return np.arange(len(signal)) / sample_rate


# ── Funções privadas ─────────────────────────────────────────────────────────

def _load_wav(uploaded_file) -> tuple[np.ndarray, int]:
    """Lê .wav via scipy; converte para mono float64 normalizado."""
    data = uploaded_file.read()
    sample_rate, samples = wav.read(io.BytesIO(data))

    # Converte para float64 normalizado
    samples = samples.astype(np.float64)
    if samples.max() != 0:
        samples /= np.iinfo(np.int16).max if samples.max() > 1 else 1.0

    # Stereo → Mono (média dos canais)
    if samples.ndim == 2:
        samples = samples.mean(axis=1)

    return _truncate(samples), sample_rate


def _load_mp3(uploaded_file) -> tuple[np.ndarray, int]:
    """Lê .mp3 via pydub; exporta internamente para WAV e usa scipy."""
    from pydub import AudioSegment

    # Salva em arquivo temporário (pydub precisa de path ou file-like)
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name

    try:
        audio = AudioSegment.from_mp3(tmp_path)
        audio = audio.set_channels(1)           # Força mono
        sample_rate = audio.frame_rate

        # Exporta para buffer WAV em memória
        buf = io.BytesIO()
        audio.export(buf, format="wav")
        buf.seek(0)

        _, samples = wav.read(buf)
        samples = samples.astype(np.float64)
        if samples.max() != 0:
            samples /= np.iinfo(np.int16).max
    finally:
        os.unlink(tmp_path)

    return _truncate(samples), sample_rate


def _truncate(signal: np.ndarray) -> np.ndarray:
    """Limita o sinal a MAX_SAMPLES para manter performance."""
    if len(signal) > MAX_SAMPLES:
        return signal[:MAX_SAMPLES]
    return signal
