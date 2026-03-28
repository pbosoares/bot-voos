# ✈️ Bot de Voos Baratos — Portugal → Brasil

![Python](https://img.shields.io/badge/python-3.14+-blue?logo=python) ![Telegram](https://img.shields.io/badge/telegram-bot-blue?logo=telegram) ![License](https://img.shields.io/badge/license-MIT-green)

Este é um **bot de monitoramento de voos baratos** de Portugal (Porto e Lisboa) para várias cidades do Brasil, construído em **Python**.  
Ele envia alertas diretamente para o **Telegram** quando encontra voos abaixo do preço definido. Ideal para viajantes e pessoas que querem economizar em passagens.

---

## 💡 Funcionalidades

- Busca voos de **Porto e Lisboa** para várias cidades do Brasil.  
- Filtra voos abaixo de um **preço máximo configurável**.  
- Envia alertas automaticamente via **Telegram**.  
- Retry automático em caso de timeout.  
- Mensagens formatadas com informações: preço, companhia, duração e escalas.

---

## 🛠️ Tecnologias usadas

- Python 3.14+  
- `requests` — requisições HTTP  
- `python-dotenv` — gerenciamento de variáveis de ambiente  
- Telegram Bot API  
- SerpApi (Google Flights)  

---

## ⚡ Setup rápido

1. Clone o repositório:

```bash
git clone https://github.com/seu-usuario/bot-voos.git
cd bot-voos