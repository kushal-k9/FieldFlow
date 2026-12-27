"""Load demo data: users, equipment, troubleshooting guides and a few weeks of tickets.

Usage (from the backend folder):   python -m scripts.seed
Safe to run more than once: it does nothing if equipment already exists.

Demo logins (password for all: FieldFlow123)
    admin@fieldflow.dev       admin
    sam@fieldflow.dev         supervisor
    priya@fieldflow.dev       technician
"""

import random
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

import app.db.models  # noqa: F401
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.modules.equipment.models import Equipment, EquipmentStatus
from app.modules.knowledge.models import KnowledgeDocument
from app.modules.tickets.models import IssueCategory, MaintenanceTicket, TicketPriority, TicketStatus
from app.modules.users.models import User, UserRole

PASSWORD = "FieldFlow123"

USERS = [
    ("Alex Morgan", "admin@fieldflow.dev", UserRole.ADMIN),
    ("Sam Okafor", "sam@fieldflow.dev", UserRole.SUPERVISOR),
    ("Priya Raman", "priya@fieldflow.dev", UserRole.TECHNICIAN),
    ("Diego Alvarez", "diego@fieldflow.dev", UserRole.TECHNICIAN),
]

EQUIPMENT = [
    ("PUMP-301", "Chilled water pump #1", "Floor 3, plant room B", "pump", "15 kW end-suction centrifugal pump feeding the AHUs."),
    ("PUMP-302", "Chilled water pump #2", "Floor 3, plant room B", "pump", "Standby duty pump, alternates weekly with PUMP-301."),
    ("HVAC-12", "Rooftop air handling unit", "Roof, east side", "hvac", "Supplies floors 4-6. Belt-driven supply fan, VFD controlled."),
    ("HVAC-14", "Server room CRAC unit", "Floor 2, server room", "hvac", "Precision cooling for the comms room. 24/7 critical load."),
    ("GEN-02", "Standby diesel generator", "Ground floor, generator yard", "electrical", "500 kVA standby set with auto transfer switch."),
    ("BLR-01", "Gas-fired boiler", "Basement plant room", "boiler", "Primary heating boiler, 400 kW condensing."),
    ("ELEV-A", "Passenger lift A", "Main lobby core", "elevator", "13-person traction lift serving floors G-8."),
    ("COMP-07", "Air compressor", "Workshop, bay 2", "compressor", "Rotary screw compressor for workshop tools."),
    ("FIRE-P1", "Fire sprinkler pump", "Basement, sprinkler room", "fire_safety", "Electric fire pump with jockey pump."),
    ("DOOR-L3", "Loading dock roller door", "Loading dock 3", "mechanical", "Motorised roller shutter with safety edge."),
]

GUIDES = [
    ("Centrifugal pump: noise and vibration", "pump", "PUMP-301",
     "1. Isolate and lock out the pump before any hands-on inspection.\n"
     "2. Listen for a gravel-like rattle at the suction side: this usually means cavitation. Check the suction strainer "
     "for blockage and confirm the suction valve is fully open.\n"
     "3. Measure bearing housing temperature. Above 80 C, or rising more than 10 C in a week, points to bearing wear.\n"
     "4. Check coupling alignment and the condition of the coupling insert. Misalignment causes vibration that rises with speed.\n"
     "5. Check the base bolts and anti-vibration mounts for looseness.\n"
     "6. If vibration keeps rising, switch duty to the standby pump and raise a high priority ticket."),
    ("Pump mechanical seal leaks", "pump", None,
     "A few drops per minute can be normal on some packed glands, but mechanical seals should not drip. "
     "A steady leak means the seal faces are worn or damaged. Check for dry running, which destroys seals in minutes. "
     "Plan a seal replacement; do not overtighten anything to stop the leak."),
    ("AHU low airflow troubleshooting", "hvac", "HVAC-12",
     "Check the filter pressure differential first; replace filters above 250 Pa. Inspect the fan belt for slip, glazing "
     "or cracks and check tension. Confirm the VFD is not in a fault or manual reduced-speed mode. Check that fire/smoke "
     "dampers are open and not tripped."),
    ("CRAC unit high temperature alarm", "hvac", "HVAC-14",
     "Server room is critical: if supply air exceeds 27 C, notify the IT on-call immediately. Check for a compressor "
     "lockout on the unit display, verify the condenser fans are running, and clear any condensate pump alarm. "
     "Do not reset a high-pressure lockout more than once; call the refrigeration contractor."),
    ("Standby generator fails to start", "electrical", "GEN-02",
     "Check the controller for alarms. Most failed starts are caused by a flat starter battery (below 24 V on a 24 V "
     "system), low fuel, or the emergency stop being latched. Never work on the transfer switch while it is live; "
     "only an authorised electrician may operate the ATS in manual."),
    ("Boiler lockout reset procedure", "boiler", "BLR-01",
     "Note the fault code before resetting. A boiler may be reset once. If it locks out again, do not keep resetting: "
     "repeated ignition attempts can be dangerous. Check gas supply pressure and the condensate trap. If you smell gas, "
     "leave the area, do not operate switches, and call the gas emergency number."),
    ("Lift entrapment and fault response", "elevator", "ELEV-A",
     "If passengers are trapped, reassure them via the intercom and call the lift contractor's emergency line. "
     "Technicians must not attempt to open lift doors or hand-wind the car unless certified. Record the time and floor."),
    ("Lockout / tagout essentials", "safety", None,
     "Before any hands-on work: notify affected people, shut the equipment down, isolate every energy source "
     "(electrical, pneumatic, hydraulic, stored pressure), apply your personal lock and tag, and test that it cannot "
     "start. Never remove another person's lock."),
    ("Air compressor overheating", "compressor", "COMP-07",
     "Check the oil level and cooler fins for dust build-up. Make sure the room ventilation louvres are open. "
     "Shut the compressor down if the discharge temperature exceeds 110 C."),
]

TICKET_TEMPLATES = [
    ("PUMP-301", "Loud grinding noise from pump", "Grinding noise from the motor end, vibration getting worse through the day.", TicketPriority.HIGH, IssueCategory.MECHANICAL),
    ("PUMP-302", "Seal weeping on standby pump", "Small drip from the mechanical seal, puddle under the pump.", TicketPriority.MEDIUM, IssueCategory.PLUMBING),
    ("HVAC-12", "Low airflow on floor 5", "Occupants report stuffy air, supply diffusers barely blowing.", TicketPriority.MEDIUM, IssueCategory.HVAC),
    ("HVAC-12", "Squealing fan belt", "Belt squeal at start-up for about 30 seconds.", TicketPriority.LOW, IssueCategory.MECHANICAL),
    ("HVAC-14", "Server room temperature alarm", "High temperature alarm, supply air at 28 C.", TicketPriority.CRITICAL, IssueCategory.HVAC),
    ("GEN-02", "Generator failed weekly test", "Cranked but did not start during the Monday test run.", TicketPriority.HIGH, IssueCategory.ELECTRICAL),
    ("BLR-01", "Boiler lockout F28", "Boiler showing F28 ignition failure, heating off in east wing.", TicketPriority.HIGH, IssueCategory.MECHANICAL),
    ("ELEV-A", "Lift door slow to close", "Doors hesitate and reopen on floor 4.", TicketPriority.MEDIUM, IssueCategory.MECHANICAL),
    ("COMP-07", "Compressor tripping on temperature", "Trips after about 20 minutes of running.", TicketPriority.MEDIUM, IssueCategory.MECHANICAL),
    ("FIRE-P1", "Jockey pump short cycling", "Jockey pump starting every few minutes.", TicketPriority.HIGH, IssueCategory.SAFETY),
    ("DOOR-L3", "Roller door safety edge fault", "Door stops halfway and reverses with nothing in the way.", TicketPriority.MEDIUM, IssueCategory.SAFETY),
    ("PUMP-301", "Pump bearing running hot", "Bearing housing measured at 84 C.", TicketPriority.HIGH, IssueCategory.MECHANICAL),
]


def main() -> None:
    random.seed(7)
    with SessionLocal() as db:
        if db.scalar(select(Equipment).limit(1)):
            print("Database already has data, skipping seed.")
            return

        users = []
        for name, email, role in USERS:
            user = db.scalar(select(User).where(User.email == email)) or User(
                full_name=name, email=email, hashed_password=hash_password(PASSWORD), role=role
            )
            db.add(user)
            users.append(user)

        equipment = {}
        for code, name, location, category, description in EQUIPMENT:
            equipment[code] = Equipment(
                equipment_code=code, name=name, location=location, category=category, description=description
            )
            db.add(equipment[code])
        db.flush()

        for title, category, code, content in GUIDES:
            db.add(KnowledgeDocument(
                title=title, category=category, content=content,
                equipment_id=equipment[code].id if code else None,
            ))

        technicians = [u for u in users if u.role == UserRole.TECHNICIAN]
        now = datetime.now(UTC)
        statuses = [TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD, TicketStatus.RESOLVED, TicketStatus.CLOSED]
        for i in range(26):
            code, title, description, priority, category = TICKET_TEMPLATES[i % len(TICKET_TEMPLATES)]
            status = random.choices(statuses, weights=[4, 3, 1, 3, 2])[0]
            done = status in (TicketStatus.RESOLVED, TicketStatus.CLOSED)
            # Finished tickets were reported at least a day ago and fixed within 2-30 hours.
            created = now - timedelta(days=random.randint(1 if done else 0, 13), hours=random.randint(0, 9))
            updated = min(now - timedelta(hours=1), created + timedelta(hours=random.randint(2, 30))) if done else created
            ticket = MaintenanceTicket(
                ticket_number=f"TMP-{i}",
                equipment_id=equipment[code].id,
                created_by=random.choice(technicians).id,
                title=title,
                description=description,
                priority=priority,
                issue_category=category,
                status=status,
                location=equipment[code].location,
                created_at=created,
                updated_at=updated,
            )
            db.add(ticket)
        db.flush()

        for ticket in db.scalars(select(MaintenanceTicket).order_by(MaintenanceTicket.created_at)):
            ticket.ticket_number = f"FF-{ticket.id:05d}"

        equipment["HVAC-14"].status = EquipmentStatus.NEEDS_ATTENTION
        equipment["GEN-02"].status = EquipmentStatus.UNDER_MAINTENANCE
        db.commit()
        print(f"Seeded {len(users)} users, {len(equipment)} equipment, {len(GUIDES)} guides, 26 tickets.")
        print(f"Log in as priya@fieldflow.dev / {PASSWORD}")


if __name__ == "__main__":
    main()
