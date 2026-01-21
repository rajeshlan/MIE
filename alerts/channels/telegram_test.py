#alerts/channels/telegram_test python -m alerts.channels.telegram_test

from alerts.channels.telegram import TelegramChannel

def main():
    tg = TelegramChannel()
    tg.send({
        "type": "TEST",
        "message": "✅ Telegram test successful.\nMarket Intelligence Engine is connected."
    })
    print("✅ Telegram test message sent.")

if __name__ == "__main__":
    main()
