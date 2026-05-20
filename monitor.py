import requests
import time
import os
from datetime import datetime

# ─── CONFIG (Railway Environment Variables) ─────────────────
WALLET       = os.environ.get("WALLET", "0x9b1e0334569aa1768a07705a859686aad58e82c9")
TG_TOKEN     = os.environ.get("TG_TOKEN", "8833002694:AAF9I3CHWfRhWmKPG9NcP9wKwMhK1k-MLi0")
TG_CHAT_ID   = os.environ.get("TG_CHAT_ID", "1148043490")
POLL_SECONDS = int(os.environ.get("POLL_SECONDS", "30"))
# ─────────────────────────────────────────────────────────────

def get_activity():
    url = f"https://data-api.polymarket.com/activity?user={WALLET}&limit=50"
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(f"[ERRO API] {e}")
        return []

def send_telegram(text):
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    try:
        requests.post(url, json={
            "chat_id": TG_CHAT_ID,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        }, timeout=10)
    except Exception as e:
        print(f"[ERRO TELEGRAM] {e}")

def format_message(trade):
    side    = trade.get("side", "").upper()
    size    = float(trade.get("size", 0))
    price   = float(trade.get("price", 0))
    usd     = size * price
    title   = trade.get("title", "Mercado desconhecido")
    outcome = trade.get("outcome", "?")
    tx      = trade.get("transactionHash", "")
    ts      = trade.get("timestamp", "")

    emoji  = "🟢" if side == "BUY" else "🔴"
    action = "COMPROU" if side == "BUY" else "VENDEU"

    msg = (f"{emoji} <b>fullpicks1 {action}</b>\n\n"
           f"📋 <b>Mercado:</b> {title}\n"
           f"🎯 <b>Posição:</b> {outcome}\n"
           f"💵 <b>Valor:</b> ${usd:,.2f} ({size:.1f} shares @ ${price:.4f})\n")
    if tx:
        msg += f"\n🔗 <a href='https://polygonscan.com/tx/{tx}'>Ver transação</a>"
    if ts:
        dt = datetime.utcfromtimestamp(int(ts)).strftime("%d/%m/%Y %H:%M UTC")
        msg += f"\n🕐 {dt}"
    return msg

def main():
    print(f"🚀 Iniciando monitor | Wallet: {WALLET[:8]}...{WALLET[-6:]}")

    # Seed inicial — ignora trades antigos
    print("⏳ Carregando histórico existente...")
    seen = set()
    for t in get_activity():
        tx = t.get("transactionHash") or t.get("id")
        if tx:
            seen.add(tx)
    print(f"✅ {len(seen)} trades antigos ignorados. Monitorando novos!\n")

    send_telegram("✅ <b>Monitor Polymarket ativo!</b>\n🚨 Vou te avisar cada trade do fullpicks1.")

    ciclo = 0
    while True:
        ciclo += 1
        agora = datetime.utcnow().strftime("%H:%M:%S")
        trades = get_activity()
        novos = 0

        for trade in reversed(trades):
            tx = trade.get("transactionHash") or trade.get("id")
            if not tx or tx in seen:
                continue
            send_telegram(format_message(trade))
            seen.add(tx)
            novos += 1
            print(f"🚨 [{agora}] NOVO TRADE: {tx[:20]}...")

        print(f"[{agora}] Ciclo #{ciclo} | Trades conhecidos: {len(seen)} | Novos: {novos}")
        time.sleep(POLL_SECONDS)

if __name__ == "__main__":
    main()
