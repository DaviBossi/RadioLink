# 📡 Radio Link Dashboard

Dashboard interativo desenvolvido em **Python + Streamlit** para simulação de modulação de sinais (AM/FM) e análise completa de enlace de rádio. Voltado para estudantes, engenheiros e entusiastas de telecomunicações.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red?logo=streamlit)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 📋 Índice

- [Visão Geral](#visão-geral)
- [Funcionalidades](#funcionalidades)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Instalação e Execução](#instalação-e-execução)
- [Fundamentos Matemáticos](#fundamentos-matemáticos)
  - [Transformada de Fourier (FFT)](#1-transformada-de-fourier-fft)
  - [Modulação AM (DSB-LC)](#2-modulação-am-dsb-lc)
  - [Modulação FM](#3-modulação-fm)
  - [Largura de Banda](#4-largura-de-banda)
  - [Antena de Quarto de Onda (λ/4)](#5-antena-de-quarto-de-onda-λ4)
  - [Perda de Percurso em Espaço Livre (FSPL)](#6-perda-de-percurso-em-espaço-livre-fspl)
  - [Cabo Coaxial LMR-400](#7-cabo-coaxial-lmr-400)
  - [Orçamento de Enlace (Link Budget)](#8-orçamento-de-enlace-link-budget)
- [Módulos](#módulos)
- [Tecnologias Utilizadas](#tecnologias-utilizadas)

---

## Visão Geral

O dashboard é organizado em **três abas principais**:

| Aba | Conteúdo |
|-----|----------|
| 🎵 Análise de Áudio | Forma de onda no tempo + espectro de frequência via FFT |
| 📻 Modulação | Simulação AM ou FM com visualização dos sinais e espectro modulado |
| 🔧 Engenharia de Enlace | Antena λ/4, FSPL, atenuação de cabo, link budget e alerta de repetidor |

O usuário pode fazer upload de arquivos `.wav` ou `.mp3`, ou usar um **tom sintético de 1 kHz** gerado internamente para testes imediatos.

---

## Funcionalidades

- Upload de áudio `.wav` e `.mp3` com conversão automática para mono normalizado
- Sinal de teste sintético (senoide de 1 kHz) para uso sem arquivo externo
- Visualização da forma de onda no domínio do tempo
- Espectro de magnitude em dB via FFT (limitado a 20 kHz — faixa audível)
- Modulação **AM Double Sideband (DSB-LC)** com índice de modulação configurável
- Modulação **FM** com desvio de frequência configurável e integração numérica da fase
- Comparativo técnico de vantagens/desvantagens de cada tipo de modulação
- Cálculo do comprimento de antena λ/4 para qualquer frequência de portadora
- Cálculo de FSPL (Free-Space Path Loss) para distâncias configuráveis
- Atenuação do cabo coaxial **LMR-400** com interpolação por frequência (50 MHz a 5,8 GHz)
- Orçamento de enlace completo com gráfico de cascata (waterfall)
- Alerta automático de necessidade de repetidor com margem em dB

---

## Estrutura do Projeto

```
radio_dashboard/
│
├── app.py                  # Entry point — orquestração Streamlit e layout
│
└── modules/
    ├── __init__.py
    ├── audio.py            # Carregamento de áudio (.wav/.mp3) e análise via FFT
    ├── modulation.py       # Algoritmos de modulação AM e FM
    ├── engineering.py      # Cálculos de antena, FSPL, LMR-400 e link budget
    └── plots.py            # Todas as figuras Plotly (tema escuro unificado)
```

**Padrão de projeto:** módulos funcionais puros — cada módulo expõe funções sem estado. Toda a orquestração e gerenciamento de estado do Streamlit fica centralizado em `app.py`.

---

## Instalação e Execução

**Pré-requisitos:** Python 3.10 ou superior.

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/radio-link-dashboard.git
cd radio-link-dashboard

# 2. (Recomendado) Crie um ambiente virtual
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Execute o dashboard
streamlit run app.py
```

O Streamlit abrirá automaticamente em `http://localhost:8501`.

### Dependências

```
streamlit>=1.35.0
numpy>=1.26.0
scipy>=1.13.0
pydub>=0.25.1
plotly>=5.22.0
```

> **Nota para MP3:** o `pydub` utiliza o `ffmpeg` internamente para decodificação de `.mp3`. Instale-o caso ainda não tenha:
> - **Ubuntu/Debian:** `sudo apt install ffmpeg`
> - **macOS:** `brew install ffmpeg`
> - **Windows:** baixe em [ffmpeg.org](https://ffmpeg.org/download.html) e adicione ao PATH.

---

## Fundamentos Matemáticos

Esta seção documenta toda a matemática implementada no projeto.

---

### 1. Transformada de Fourier (FFT)

**Arquivo:** `modules/audio.py` → `compute_fft()`

A **Transformada Discreta de Fourier (DFT)** decompõe um sinal no domínio do tempo em suas componentes de frequência. Para um sinal discreto $x[n]$ com $N$ amostras:

$$X[k] = \sum_{n=0}^{N-1} x[n] \cdot e^{-j2\pi kn/N}, \quad k = 0, 1, \ldots, N-1$$

O algoritmo **FFT (Fast Fourier Transform)** calcula a DFT em $O(N \log N)$ ao invés de $O(N^2)$.

Como o sinal de áudio é real, usamos a **FFT half-spectrum** (`numpy.fft.rfft`), que retorna apenas as frequências positivas ($k = 0$ a $N/2$), economizando memória e processamento.

**Magnitude normalizada:**

$$|X[k]|_{\text{norm}} = \frac{|X[k]|}{N}$$

**Conversão para decibéis:**

$$M_{dB}[k] = 20 \cdot \log_{10}\left(|X[k]|_{\text{norm}} + \epsilon\right)$$

onde $\epsilon = 10^{-12}$ evita $\log(0)$.

**Vetor de frequências** em Hz para cada bin $k$:

$$f[k] = \frac{k \cdot f_s}{N}, \quad k = 0, 1, \ldots, \frac{N}{2}$$

onde $f_s$ é a taxa de amostragem.

---

### 2. Modulação AM (DSB-LC)

**Arquivo:** `modules/modulation.py` → `modulate_am()`

A modulação **AM Double Sideband with Large Carrier (DSB-LC)** é o padrão do rádio AM comercial. O sinal transmitido é:

$$s_{AM}(t) = A_c \left[1 + m \cdot x(t)\right] \cos(2\pi f_c t)$$

onde:

| Símbolo | Descrição | Valor padrão |
|---------|-----------|-------------|
| $A_c$ | Amplitude da portadora | 1 (normalizado) |
| $m$ | Índice de modulação | 0,8 |
| $x(t)$ | Sinal de mensagem normalizado em $[-1, 1]$ | sinal de áudio |
| $f_c$ | Frequência da portadora | configurável (Hz) |

**Índice de modulação:** $0 < m \leq 1$. Para $m > 1$ ocorre **sobremodulação**, gerando distorção e dificultando a demodulação por envelope detector.

**Expansão espectral:** expandindo o produto, o sinal AM possui três componentes:

$$s_{AM}(t) = \underbrace{A_c \cos(2\pi f_c t)}_{\text{portadora}} + \underbrace{\frac{m A_c}{2} X(f - f_c)}_{\text{USB}} + \underbrace{\frac{m A_c}{2} X(f + f_c)}_{\text{LSB}}$$

onde USB = Upper Sideband e LSB = Lower Sideband.

---

### 3. Modulação FM

**Arquivo:** `modules/modulation.py` → `modulate_fm()`

Na **Modulação em Frequência (FM)**, a frequência instantânea varia proporcionalmente ao sinal de mensagem:

$$f_i(t) = f_c + \Delta f \cdot x(t)$$

O sinal FM é obtido integrando a fase instantânea:

$$s_{FM}(t) = A_c \cos\!\left(2\pi f_c t + 2\pi \Delta f \int_0^t x(\tau)\, d\tau\right)$$

**Implementação numérica da integral:** a integral contínua é aproximada pela **soma cumulativa de Euler**:

$$\int_0^t x(\tau)\, d\tau \approx \sum_{n=0}^{N} x[n] \cdot \Delta t, \quad \Delta t = \frac{1}{f_s}$$

Em código:

```python
integral = np.cumsum(message) * (1.0 / sample_rate)
modulated = np.cos(2 * np.pi * fc * t + 2 * np.pi * delta_f * integral)
```

| Símbolo | Descrição | Valor padrão |
|---------|-----------|-------------|
| $\Delta f$ | Desvio de frequência | 75 kHz (padrão broadcast FM) |
| $\beta = \Delta f / B$ | Índice de modulação FM | depende do áudio |

Para o padrão FM broadcast, $\Delta f = 75\,\text{kHz}$ e $B = 15\,\text{kHz}$ (áudio), resultando em $\beta = 5$.

---

### 4. Largura de Banda

**Arquivo:** `modules/modulation.py` → `get_bandwidth()`

**AM (DSB):** a largura de banda é exatamente o dobro da banda do sinal de áudio $B$:

$$BW_{AM} = 2B$$

**FM — Regra de Carson:** aproximação amplamente usada em engenharia que estima a banda que contém 98% da potência do sinal FM:

$$BW_{FM} = 2(\Delta f + B)$$

Exemplo com $\Delta f = 75\,\text{kHz}$ e $B = 15\,\text{kHz}$:

$$BW_{FM} = 2(75 + 15) = 180\,\text{kHz}$$

Isso explica por que canais FM são separados por 200 kHz na banda comercial.

---

### 5. Antena de Quarto de Onda (λ/4)

**Arquivo:** `modules/engineering.py` → `quarter_wave_antenna()`

O comprimento de onda no espaço livre é dado por:

$$\lambda = \frac{c}{f_c}$$

onde $c = 3 \times 10^8\,\text{m/s}$ é a velocidade da luz no vácuo.

O comprimento físico da antena monopolo λ/4 — a antena mais simples e eficiente para transmissão omnidirecional — é:

$$L_{\lambda/4} = \frac{\lambda}{4} = \frac{c}{4 f_c}$$

**Exemplos práticos:**

| Frequência | Aplicação | Comprimento λ/4 |
|-----------|-----------|----------------|
| 100 MHz | FM Broadcast | 75,0 cm |
| 433 MHz | IoT / ISM | 17,3 cm |
| 900 MHz | GSM / LoRa | 8,3 cm |
| 2,4 GHz | Wi-Fi / Bluetooth | 3,1 cm |

> Na prática, aplica-se um **fator de encurtamento** (~0,95) para compensar o diâmetro do condutor, mas o valor teórico é suficiente para projeto inicial.

---

### 6. Perda de Percurso em Espaço Livre (FSPL)

**Arquivo:** `modules/engineering.py` → `fspl_db()`

A **Free-Space Path Loss** modela a dispersão esférica da onda eletromagnética no espaço livre (sem obstáculos, reflexões ou absorção atmosférica). É derivada da **Equação de Transmissão de Friis**:

$$\text{FSPL} = \left(\frac{4\pi d}{\lambda}\right)^2 = \left(\frac{4\pi d f_c}{c}\right)^2$$

Em decibéis:

$$\text{FSPL}_{dB} = 20 \log_{10}(d) + 20 \log_{10}(f_c) + 20 \log_{10}\!\left(\frac{4\pi}{c}\right)$$

Simplificando a constante ($20\log_{10}(4\pi / 3 \times 10^8) \approx -147{,}55$):

$$\boxed{\text{FSPL}_{dB} = 20 \log_{10}(d) + 20 \log_{10}(f_c) - 147{,}55}$$

onde $d$ está em **metros** e $f_c$ em **Hertz**.

**Exemplo:** para $f_c = 900\,\text{MHz}$ e $d = 10\,\text{km}$:

$$\text{FSPL} = 20\log_{10}(10^4) + 20\log_{10}(9 \times 10^8) - 147{,}55 = 80 + 179{,}08 - 147{,}55 \approx 111{,}5\,\text{dB}$$

> O FSPL cresce com o **quadrado da distância** e o **quadrado da frequência** — dobrar a distância adiciona 6 dB; dobrar a frequência também adiciona 6 dB.

---

### 7. Cabo Coaxial LMR-400

**Arquivo:** `modules/engineering.py` → `lmr400_attenuation()`

O cabo **LMR-400** (Times Microwave) é o padrão industrial para instalações de rádio base, antenas externas e sistemas de telemetria. Sua atenuação cresce com a raiz quadrada da frequência (dominada pela resistência AC por efeito pelicular).

**Tabela de referência** (datasheet LMR-400):

| Frequência | Atenuação (dB/m) |
|-----------|-----------------|
| 50 MHz | 0,023 |
| 150 MHz | 0,041 |
| 450 MHz | 0,073 |
| 900 MHz | 0,105 |
| 1.500 MHz | 0,138 |
| 2.400 MHz | 0,178 |
| 5.800 MHz | 0,290 |

Para frequências intermediárias, o valor é **interpolado linearmente** entre os pontos da tabela:

$$\alpha(f) = \alpha_{i} + (\alpha_{i+1} - \alpha_{i}) \cdot \frac{f - f_i}{f_{i+1} - f_i}$$

A atenuação total para um cabo de comprimento $L$ metros é:

$$A_{cabo}(dB) = \alpha(f_c) \cdot L$$

---

### 8. Orçamento de Enlace (Link Budget)

**Arquivo:** `modules/engineering.py` → `link_budget()` e `check_repeater()`

O **Link Budget** contabiliza todos os ganhos e perdas do sistema para estimar a potência recebida $P_{rx}$.

**Equação de Friis completa:**

$$P_{rx}(dBm) = P_{tx} + G_{tx} + G_{rx} - \text{FSPL} - A_{cabo} - L_{extras}$$

| Parâmetro | Símbolo | Unidade | Descrição |
|-----------|---------|---------|-----------|
| Potência transmitida | $P_{tx}$ | dBm | Saída do transmissor |
| Ganho antena TX | $G_{tx}$ | dBi | Ganho isotrópico da antena transmissora |
| Ganho antena RX | $G_{rx}$ | dBi | Ganho isotrópico da antena receptora |
| Perda de percurso | FSPL | dB | Perda em espaço livre (seção 6) |
| Atenuação do cabo | $A_{cabo}$ | dB | LMR-400 (seção 7) |
| Perdas extras | $L_{extras}$ | dB | Conectores, splitters, margens de fade |

**Lógica do repetidor:**

$$\text{Margem} = P_{rx} - P_{rx,\min}$$

- Se $\text{Margem} \geq 0$: enlace viável ✅
- Se $\text{Margem} < 0$: repetidor necessário ⚠️

O limiar padrão é $P_{rx,\min} = -100\,\text{dBm}$, ajustável pelo usuário. Esse valor é típico para receptores de rádio digital modernos (sensibilidade de -100 a -120 dBm).

---

## Módulos

### `modules/audio.py`

| Função | Descrição |
|--------|-----------|
| `load_audio(file)` | Carrega `.wav` (scipy) ou `.mp3` (pydub), retorna sinal mono float64 normalizado |
| `generate_synthetic_signal()` | Tom senoidal 1 kHz, 1 s, 44100 Hz |
| `compute_fft(signal, sr)` | Retorna `(freqs, magnitude_db)` via `numpy.fft.rfft` |
| `get_time_axis(signal, sr)` | Vetor de tempo em segundos |

### `modules/modulation.py`

| Função | Descrição |
|--------|-----------|
| `modulate_am(message, sr, fc, m)` | AM DSB-LC → retorna `(time, carrier, modulated)` |
| `modulate_fm(message, sr, fc, Δf)` | FM com integração numérica → retorna `(time, carrier, modulated)` |
| `get_bandwidth(mod_type, B, Δf)` | Regra de Carson para FM; $2B$ para AM |
| `MODULATION_INFO` | Dict com vantagens, desvantagens e aplicações de cada modulação |

### `modules/engineering.py`

| Função | Descrição |
|--------|-----------|
| `quarter_wave_antenna(fc)` | Retorna $\lambda$, $L_{\lambda/4}$ em m/cm/mm |
| `fspl_db(fc, distance)` | FSPL em dB — modelo de espaço livre de Friis |
| `lmr400_attenuation(fc, length)` | Atenuação interpolada do LMR-400 em dB/m e total |
| `link_budget(Ptx, Gtx, Grx, fspl, cable, extras)` | Calcula $P_{rx}$ e retorna todos os componentes |
| `check_repeater(Prx, threshold)` | Retorna status, margem em dB e flag `needs_repeater` |

### `modules/plots.py`

| Função | Descrição |
|--------|-----------|
| `plot_waveform(t, signal)` | Forma de onda no tempo |
| `plot_spectrum(freqs, mag_db)` | Espectro de magnitude em dB |
| `plot_modulation(t, msg, carrier, mod, type)` | 3 subplots: mensagem, portadora, modulado |
| `plot_modulated_spectrum(signal, sr, fc, type)` | Espectro do sinal modulado com marcação de Fc |
| `plot_link_budget(components)` | Gráfico de cascata (waterfall) do link budget |

---

## Tecnologias Utilizadas

| Biblioteca | Versão mínima | Uso |
|-----------|--------------|-----|
| [Streamlit](https://streamlit.io/) | 1.35 | Interface web interativa |
| [NumPy](https://numpy.org/) | 1.26 | Vetorização, FFT, matemática geral |
| [SciPy](https://scipy.org/) | 1.13 | Leitura de arquivos `.wav` |
| [pydub](https://github.com/jiaaro/pydub) | 0.25 | Decodificação e conversão de `.mp3` |
| [Plotly](https://plotly.com/) | 5.22 | Gráficos interativos com zoom e hover |

---

## Licença

Distribuído sob a licença MIT. Veja `LICENSE` para mais informações.

---

> Desenvolvido com Python 🐍 + Streamlit 🎈 | Telecomunicações & DSP
