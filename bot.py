import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv
import time

load_dotenv()

SERPAPI_KEY      = os.getenv("KIWI_API_KEY")
TELEGRAM_TOKEN   = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
PRECO_MAXIMO_EUR = int(os.getenv("PRECO_MAXIMO_EUR", "600"))

ORIGENS = [
    ("OPO", "Porto"),
    ("LIS", "Lisboa"),
]

DESTINOS = [
    ("GIG", "Rio de Janeiro"),
    ("GRU", "São Paulo"),
    ("REC", "Recife"),
    ("VIX", "Vitória"),
    ("FLN", "Florianópolis"),
    ("NVT", "Navegantes"),
    ("CNF", "Belo Horizonte"),
]


def buscar_voos(origem_nome, cod_origem, destino_nome, cod_destino, tentativas=2):
    data_ida   = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
    data_volta = (datetime.now() + timedelta(days=44)).strftime("%Y-%m-%d")

    url = "https://serpapi.com/search"
    params = {
        "engine":        "google_flights",
        "departure_id":  cod_origem,
        "arrival_id":    cod_destino,
        "outbound_date": data_ida,
        "return_date":   data_volta,
        "currency":      "EUR",
        "hl":            "pt",
        "api_key":       SERPAPI_KEY,
    }

    for tentativa in range(1, tentativas + 1):
        resp = None
        try:
            print(f"  Tentativa {tentativa} — {origem_nome} → {destino_nome}")
            resp = requests.get(url, params=params, timeout=30)
            resp.raise_for_status()
            dados = resp.json()

            # DEBUG: mostra a resposta completa
            print(f"DEBUG: resposta da API {cod_origem}→{cod_destino}")
            # print(dados)  # descomente se quiser ver tudo

            voos = []
            todas_as_chaves = dados.get("best_flights", []) + dados.get("other_flights", [])
            for voo in todas_as_chaves:
                preco = voo.get("price", 9999)
                if preco > PRECO_MAXIMO_EUR:
                    continue

                legs = voo.get("flights", [])
                primeira_perna = legs[0] if legs else {}

                partida = "N/A"
                if "departure_airport" in primeira_perna:
                    partida = primeira_perna["departure_airport"].get("time", "N/A")[:10]

                voos.append({
                    "nome_origem":  origem_nome,
                    "nome_destino": destino_nome,
                    "preco":        preco,
                    "partida":      partida,
                    "duracao":      voo.get("total_duration", 0),
                    "escalas":      max(len(legs) - 1, 0),
                    "cia":          primeira_perna.get("airline", "N/A"),
                })

            return voos

        except requests.exceptions.ReadTimeout:
            print(f"  Timeout na tentativa {tentativa}. Tentando novamente...")
            time.sleep(5)  # espera 5s antes da próxima tentativa
        except requests.RequestException as e:
            print(f"Erro ao buscar {cod_origem}→{cod_destino}: {e}")
            if resp is not None:
                print("Status code:", resp.status_code)
                print("Conteúdo:", resp.text)
            return []

    print(f"Falha ao buscar {cod_origem}→{cod_destino} após {tentativas} tentativas.")
    return []


def formatar_mensagem(voo: dict) -> str:
    horas   = voo['duracao'] // 60
    minutos = voo['duracao'] % 60
    escalas = "direto" if voo['escalas'] == 0 else f"{voo['escalas']} escala(s)"

    return (
        f"✈️ VOO BARATO — {voo['nome_origem']} → {voo['nome_destino']}\n\n"
        f"💶 Preço: {voo['preco']}€ (ida e volta)\n"
        f"📅 Partida: {voo['partida']}\n"
        f"🏢 Companhia: {voo['cia']}\n"
        f"⏱ Duração: {horas}h{minutos:02d}  |  {escalas}\n\n"
        f"Verifica e reserva já! 🚀"
    )


def enviar_telegram(mensagem: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id":    TELEGRAM_CHAT_ID,
        "text":       mensagem,
        "parse_mode": "Markdown",
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        print(f"Erro ao enviar mensagem Telegram: {e}")
        return None


def main():
    print("Iniciando busca de voos...")

    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    enviar_telegram(
        f"🔍 Busca iniciada — {agora}\n"
        f"Porto e Lisboa → Brasil\n"
        f"Limite: até {PRECO_MAXIMO_EUR}€"
    )

    todos_voos = []

    for cod_origem, nome_origem in ORIGENS:
        for cod_destino, nome_destino in DESTINOS:
            voos = buscar_voos(nome_origem, cod_origem, nome_destino, cod_destino)
            todos_voos.extend(voos)

    todos_voos.sort(key=lambda v: v["preco"])
    print(f"{len(todos_voos)} voo(s) encontrado(s) abaixo de {PRECO_MAXIMO_EUR}€.")

    if not todos_voos:
        enviar_telegram(
            "😔 Nenhum voo abaixo do limite encontrado.\n"
            "Vou verificar novamente em breve!"
        )
        return

    for voo in todos_voos[:8]:
        mensagem = formatar_mensagem(voo)
        enviar_telegram(mensagem)
        print(f"{voo['nome_origem']} → {voo['nome_destino']}: {voo['preco']}€")

    print("Concluído!")


if __name__ == "__main__":
    main()