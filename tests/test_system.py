"""System-layer acceptance tests (owner #6 rubric)."""
from dataclasses import FrozenInstanceError
from datetime import date
import pytest

from bfl.core.enums import Action, AuditAction, Role
from bfl.core.events import events
from bfl.core.exceptions import IllegalStateError, PermissionDenied, ValidationError
from bfl.system.audit import AuditEntry, AuditLog
from bfl.system.access_control import AccessControl
from bfl.system.company import Company
from bfl.system.reports import Report, RevenueReport, FuelCostReport, TripProfitabilityReport, MaintenanceDueReport
from bfl.system.repository import JsonRepository
from bfl.system.seed import load_demo_data


def test_audit_entries_are_immutable():
    entry=AuditEntry(1,AuditAction.INSERT,"trip",7,None,date.today())
    with pytest.raises((FrozenInstanceError, AttributeError)):
        entry.record_id=8


def test_audit_log_cannot_be_updated_or_deleted():
    log=AuditLog()
    with pytest.raises(IllegalStateError): log.update(1)
    with pytest.raises(IllegalStateError): log.delete(1)


def test_audit_records_events_from_other_modules():
    log=AuditLog(); log.attach(events)
    events.publish(AuditAction.INSERT,"trip",12,user_id=4)
    assert len(log.entries())==1
    assert log.entries()[0].record_id==12
    assert log.by_table("trip")[0].user_id==4


def test_access_control_matrix():
    acl=AccessControl()
    assert acl.can(Role.DRIVER,Action.READ,"trip")
    assert not acl.can(Role.DRIVER,Action.READ,"payment")
    assert acl.can(Role.MECHANIC,Action.CREATE,"maintenance")
    assert acl.can(Role.FINANCE,Action.READ,"payment")
    assert acl.can(Role.AUDITOR,Action.READ,"audit_log")
    assert not acl.can(Role.AUDITOR,Action.READ,"payment")
    assert acl.can(Role.CUSTOMER,Action.READ,"trip")
    assert acl.can(Role.ADMIN,Action.DELETE,"anything")
    with pytest.raises(PermissionDenied): acl.require(Role.DRIVER,Action.READ,"payment")


def test_company_enforces_uniqueness():
    from bfl.customers import Customer
    c=Company()
    first=Customer(name="One",location="Kampala, Central",phone="256700000001",
        email="one@example.ug",nature_of_company="Retail")
    second=Customer(name="Two",location="Entebbe, Wakiso",phone="256700000001",
        email="two@example.ug",nature_of_company="Retail")
    c.add_customer(first)
    with pytest.raises(ValidationError): c.add_customer(second)
    assert isinstance(c.customers,tuple)


def test_json_round_trip_keeps_ids_and_revalidates(tmp_path):
    c=Company(); load_demo_data(c)
    path=tmp_path/"bfl.json"
    repo=JsonRepository(str(path)); repo.save(c); loaded=repo.load()
    assert [x.id for x in loaded.customers]==[x.id for x in c.customers]
    assert [x.id for x in loaded.vehicles]==[x.id for x in c.vehicles]
    assert [x.id for x in loaded.staff]==[x.id for x in c.staff]
    assert loaded.customers[0].email==c.customers[0].email


def test_polymorphic_reports_all_generate():
    c=Company(); load_demo_data(c)
    reports=[RevenueReport(),FuelCostReport(),TripProfitabilityReport(),MaintenanceDueReport()]
    assert all(isinstance(r,Report) for r in reports)
    for report in reports:
        result=report.generate(c)
        assert isinstance(result,dict)
        assert report.render(c).startswith(report.title)
