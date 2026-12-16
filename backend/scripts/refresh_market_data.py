"""CLI script to refresh ECB exchange rates and Azure/AWS cloud pricing."""

from app.core.database import SessionLocal
from app.services.data_refresh import refresh_cloud_pricing, refresh_ecb_exchange_rates


def main() -> None:
    db = SessionLocal()
    try:
        fx = refresh_ecb_exchange_rates(db)
        cp = refresh_cloud_pricing(db)
        print("ECB refresh:", fx)
        print("Cloud refresh:", cp)
    finally:
        db.close()


if __name__ == "__main__":
    main()
