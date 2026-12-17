import json
import logging
import time
from sqlalchemy.exc import OperationalError
from app.workflow import Workflow


def main():
    logging.basicConfig(level=logging.INFO)
    flow = Workflow()
    while True:
        try:
            if not flow.tick():
                time.sleep(0.5)
        except OperationalError:
            logging.error(
                json.dumps({"event": "crm_unavailable", "recovery": "lease_retry"})
            )
            time.sleep(2)


if __name__ == "__main__":
    main()
