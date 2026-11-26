# Playwright Booking Bot (Automação Web & Agendador Resiliente)

![Portal Demo Playwright Booking Bot](docs/preview.png)

Robô de automação web em Python + Playwright para reserva automatizada de horários em portais web (domínio de demonstração: **Coworking / Salas de Reunião**), com motor de regras de prioridade, retentativas automáticas, captura de screenshot em erro e alertas via Telegram/Console.

> **100% demonstrável sem depender de sites externos:** inclui um **portal web local de demonstração** (`demo_portal/server.py`) com login e grade de horários interativa para testar o fluxo ponta a ponta na sua máquina.

## Recursos

- **Motor de Regras de Prioridade:** escolhe automaticamente a melhor sala/horário disponível respeitando preferências por dia da semana e fallback quando o horário principal está ocupado.
- **Execução Resiliente:** política de retentativas com backoff, validação de estado pós-reserva e captura de screenshot em caso de falha.
- **Notificações Estruturadas:** envio de resumo (sucesso, fallback utilizado ou falha) para Telegram Bot API ou saída de console.
- **Portal Demo Embutido:** sobe localmente em segundos para testes automatizados e demonstrações em vídeo/portfólio.

## Como Executar

```bash
pip install -r requirements.txt
playwright install chromium

# Executa a demonstração completa (sobe o portal demo local e roda o bot)
python -m src.cli --demo

# Executa os testes automatizados
pytest -v
```

## Estrutura do Projeto

```text
playwright-booking-bot/
├── demo_portal/
│   └── server.py       # Mini portal web de reservas de coworking (100% local)
├── src/
│   ├── __init__.py
│   ├── cli.py          # Execução via CLI e modo --demo
│   ├── notifier.py     # Alertas Telegram e Console
│   ├── rules.py        # Motor de seleção de horários por prioridade e fallback
│   └── runner.py       # Automação Playwright headless com retry e screenshot
├── tests/
│   └── test_booking_bot.py
├── .env.example
├── .gitignore
├── schedule.example.json
└── requirements.txt
```
