"""Business constants + regexes ported from constraints.sql. Edit only by group agreement."""

# --- regexes (from constraints.sql) ---
EMAIL_RE = r"^[^@ ]+@[^@ ]+[.][^@ ]{2,}$"
PHONE_RE = r"^[0-9]{12}$"
PLATE_RE = r"^[A-Z]{2}[0-9]{3}[A-Z]{2}$"      # case-sensitive; we upper-case before checking
VIN_RE = r"^[A-Z]{6}[0-9]{7}$"
POLICY_RE = r"^[A-Z]{5}[0-9]{4}$"
LICENCE_RE = r"^[0-9]{8}$"
LOCATION_RE = r".+,"                           # SQL: LIKE '%_%,%'  (some text, then a comma)

# --- business rules ---
MIN_AGE = 18                    # staff must be >= 18 at date of appointment
MIN_NONDRIVING_SALARY = 200_000  # salary > 199999
MAX_VIOLATIONS = 3              # PLACEHOLDER - agree in docs/assumptions.md
MAINTENANCE_DUE_SOON_DAYS = 30  # v_mech_due_soon window
DRIVER_WAGE_PER_KM = 500        # PLACEHOLDER (UGX) - agree in docs/assumptions.md
