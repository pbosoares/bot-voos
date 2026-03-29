import os
import json
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv
import time

load_dotenv()

SERPAPI_KEY      = os.getenv("KIWI_API_KEY")
TELEGRAM_TOKEN   = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
PRECO_MAXIMO_EUR = int(os.getenv("PRECO_MAXIMO_EUR", "600"))
MAX_ESCALAS      = 1  # só diretos e 1 escala

HISTORICO_FILE = "historico_precos.json"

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
    ("SDU", "Rio de Janeiro"),
]


# ─────────────────────────────────────────────
# HISTÓRICO DE PREÇOS
# ─────────────────────────────────────────────

def carregar_historico() -> dict:
    if os.path.exists(HISTORICO_FILE):
        with open(HISTORICO_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def salvar_historico(historico: dict):
    with open(HISTORICO_FILE, "w", encoding="utf-8") as f:
        json.dump(historico, f, ensure_ascii=False, indent=2)


def preco_melhorou(historico: dict, chave_rota: str, preco_atual: int) -> bool:
    """Retorna True se o preço atual é melhor (menor) que o registado, ou se é novidade."""
    if chave_rota not in historico:
        return True  # rota nova, sempre envia
    return preco_atual < historico[chave_rota]["melhor_preco"]


# ─────────────────────────────────────────────
# LINK GOOGLE FLIGHTS
# ─────────────────────────────────────────────

def gerar_link_google_flights(cod_origem: str, cod_destino: str, data_ida: str, data_volta: str) -> str:
    return (
        f"https://www.google.com/flights"
        f"#search;f={cod_origem};t={cod_destino}"
        f";d={data_ida};r={data_volta}"
        f";s=0;curr=EUR"
    )


# ─────────────────────────────────────────────
# BUSCA DE VOOS
# ─────────────────────────────────────────────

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

            voos = []
            todas_as_chaves = dados.get("best_flights", []) + dados.get("other_flights", [])

            if not todas_as_chaves:
                print(f"  ⚠️  Nenhum voo retornado pela API para {origem_nome} → {destino_nome}")

            for voo in todas_as_chaves:
                preco = voo.get("price", 9999)
                if preco > PRECO_MAXIMO_EUR:
                    continue

                legs = voo.get("flights", [])
                num_escalas = max(len(legs) - 1, 0)

                # Filtro de escalas
                if num_escalas > MAX_ESCALAS:
                    continue

                primeira_perna = legs[0] if legs else {}

                partida = "N/A"
                if "departure_airport" in primeira_perna:
                    partida = primeira_perna["departure_airport"].get("time", "N/A")[:10]

                link = gerar_link_google_flights(cod_origem, cod_destino, data_ida, data_volta)

                voos.append({
                    "nome_origem":  origem_nome,
                    "cod_origem":   cod_origem,
                    "nome_destino": destino_nome,
                    "cod_destino":  cod_destino,
                    "preco":        preco,
                    "partida":      partida,
                    "data_ida":     data_ida,
                    "data_volta":   data_volta,
                    "duracao":      voo.get("total_duration", 0),
                    "escalas":      num_escalas,
                    "cia":          primeira_perna.get("airline", "N/A"),
                    "link":         link,
                })

            return voos

        except requests.exceptions.ReadTimeout:
            print(f"  ⏱ Timeout na tentativa {tentativa}. Aguardando 5s...")
            time.sleep(5)
        except requests.RequestException as e:
            print(f"  ❌ Erro ao buscar {cod_origem}→{cod_destino}: {e}")
            if resp is not None:
                print("  Status code:", resp.status_code)
                print("  Conteúdo:", resp.text[:500])
            return []

    print(f"  ❌ Falha em {cod_origem}→{cod_destino} após {tentativas} tentativas.")
    return []


# ─────────────────────────────────────────────
# FORMATAÇÃO DA MENSAGEM
# ─────────────────────────────────────────────

def formatar_mensagem(voo: dict, preco_anterior: int = None) -> str:
    horas   = voo['duracao'] // 60
    minutos = voo['duracao'] % 60
    escalas = "✅ Direto" if voo['escalas'] == 0 else "1 escala"

    aviso_preco = ""
    if preco_anterior and voo['preco'] < preco_anterior:
        diferenca = preco_anterior - voo['preco']
        aviso_preco = f"📉 Baixou {diferenca}€ desde a última vez!\n"

    return (
        f"✈️ *VOO BARATO — {voo['nome_origem']} → {voo['nome_destino']}*\n\n"
        f"{aviso_preco}"
        f"💶 Preço: *{voo['preco']}€* (ida e volta)\n"
        f"📅 Partida: {voo['partida']}\n"
        f"🏢 Companhia: {voo['cia']}\n"
        f"⏱ Duração: {horas}h{minutos:02d}  |  {escalas}\n\n"
        f"🔗 [Ver no Google Flights]({voo['link']})\n\n"
        f"Reserva já! 🚀"
    )


# ─────────────────────────────────────────────
# TELEGRAM
# ─────────────────────────────────────────────

def enviar_telegram(mensagem: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id":    TELEGRAM_CHAT_ID,
        "text":       mensagem,
        "parse_mode": "Markdown",
        "disable_web_page_preview": False,
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        print(f"Erro ao enviar mensagem Telegram: {e}")
        return None


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    total_combinacoes = len(ORIGENS) * len(DESTINOS)
    print(f"Iniciando busca de voos... ({total_combinacoes} combinações)")
    print(f"Filtro: até {PRECO_MAXIMO_EUR}€ | máx. {MAX_ESCALAS} escala(s)\n")

    historico = carregar_historico()

    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    enviar_telegram(
        f"🔍 *Busca iniciada — {agora}*\n"
        f"Porto e Lisboa → Brasil\n"
        f"Limite: até {PRECO_MAXIMO_EUR}€  |  máx. {MAX_ESCALAS} escala(s)"
    )

    todos_voos = []
    falhas = []

    for cod_origem, nome_origem in ORIGENS:
        for cod_destino, nome_destino in DESTINOS:
            print(f"\n🔎 {nome_origem} ({cod_origem}) → {nome_destino} ({cod_destino})")
            voos = buscar_voos(nome_origem, cod_origem, nome_destino, cod_destino)

            if voos:
                print(f"  ✅ {len(voos)} voo(s) encontrado(s)")
                todos_voos.extend(voos)
            else:
                print(f"  ⚠️  Sem voos dentro do limite para esta rota")
                falhas.append(f"{nome_origem} → {nome_destino}")

            time.sleep(2)

    # Remove duplicatas
    vistos = set()
    voos_unicos = []
    for voo in todos_voos:
        chave = (voo["nome_origem"], voo["nome_destino"], voo["preco"], voo["partida"])
        if chave not in vistos:
            vistos.add(chave)
            voos_unicos.append(voo)

    voos_unicos.sort(key=lambda v: v["preco"])

    print(f"\n{'='*50}")
    print(f"Total único: {len(voos_unicos)} voo(s) abaixo de {PRECO_MAXIMO_EUR}€")
    if falhas:
        print(f"Rotas sem resultado: {', '.join(falhas)}")

    if not voos_unicos:
        enviar_telegram(
            "😔 Nenhum voo abaixo do limite encontrado.\n"
            "Vou verificar novamente amanhã!"
        )
        return

    # Pega o melhor voo por rota
    rotas_enviadas = {}
    for voo in voos_unicos:
        rota = (voo["nome_origem"], voo["nome_destino"])
        if rota not in rotas_enviadas:
            rotas_enviadas[rota] = voo  # já ordenado por preço

    melhores = sorted(rotas_enviadas.values(), key=lambda v: v["preco"])

    enviados = 0
    historico_atualizado = dict(historico)

    for voo in melhores:
        chave_rota = f"{voo['cod_origem']}-{voo['cod_destino']}"
        preco_atual = voo["preco"]

        preco_anterior = None
        if chave_rota in historico:
            preco_anterior = historico[chave_rota]["melhor_preco"]

        if preco_melhorou(historico, chave_rota, preco_atual):
            mensagem = formatar_mensagem(voo, preco_anterior)
            enviar_telegram(mensagem)
            print(f"📨 Enviado: {voo['nome_origem']} → {voo['nome_destino']}: {preco_atual}€"
                  + (f" (era {preco_anterior}€)" if preco_anterior else " (novo)"))
            enviados += 1
            time.sleep(0.5)

            # Atualiza histórico
            historico_atualizado[chave_rota] = {
                "melhor_preco":       preco_atual,
                "ultima_atualizacao": agora,
                "nome_origem":        voo["nome_origem"],
                "nome_destino":       voo["nome_destino"],
            }
        else:
            print(f"⏭  Sem novidade: {voo['nome_origem']} → {voo['nome_destino']}: {preco_atual}€ (histórico: {preco_anterior}€)")

    salvar_historico(historico_atualizado)

    if enviados == 0:
        enviar_telegram("ℹ️ Busca concluída — nenhum preço melhorou desde ontem.")

    print(f"\n✅ Concluído! {enviados} alerta(s) enviado(s).")


if __name__ == "__main__":
    main()