"""Entry point: python main.py  (owner #6 wires this up last)."""
from bfl.core.events import events
from bfl.system.audit import AuditLog
from bfl.system.cli import run
from bfl.system.company import Company
from bfl.system.seed import load_demo_data


def main() -> None:
    audit = AuditLog()
    audit.attach(events)
    company = Company("BFL")
    load_demo_data(company)
    run(company)


if __name__ == "__main__":
    main()
