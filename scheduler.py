"""
Agendador — roda o bot automaticamente a cada X horas.

Uso:
  python scheduler.py

Deixe este processo rodando no seu computador.
Para parar: Ctrl + C
"""

import schedule
import time
from bot import main as executar_bot

INTERVALO_HORAS = 6   # ← mude aqui se quiser mais ou menos frequência


def tarefa():
    print(f"\n{'='*50}")
    print("Executando busca agendada...")
    try:
        executar_bot()
    except Exception as e:
        print(f"Erro na execução: {e}")


# Agenda para rodar a cada X horas
schedule.every(INTERVALO_HORAS).hours.do(tarefa)

# Roda imediatamente na primeira vez ao iniciar
print(f"Agendador iniciado. Buscando voos a cada {INTERVALO_HORAS}h.")
print("Pressione Ctrl+C para parar.\n")
tarefa()

while True:
    schedule.run_pending()
    time.sleep(60)