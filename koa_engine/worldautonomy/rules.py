"""Basic NPC action rules.

These values govern the recover/socialize/practice system. Other gameplay
systems require their own rules and are not inferred from this module.
"""

RULESET_VERSION = "demo-basic-autonomy-1"
ACTIVITY_DAYS = 24
REST_DAYS = 6
FATIGUE_RECOVERY_THRESHOLD = 60
RECOVERY_FATIGUE_REDUCTION = 20
SOCIAL_FAMILIARITY_GAIN = 1
SOCIAL_FATIGUE_GAIN = 3
PRACTICE_GAIN = 1
PRACTICE_FATIGUE_GAIN = 6
MAX_STAT = 100
ADULT_AGES = (18, 40, 25, 16, 18, 30, 50, 50)
LIFESPAN_YEARS = (90, 400, 215, 80, 110, 325, 550, 600)
