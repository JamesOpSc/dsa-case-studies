"""Pluggable DSA Case Study modules."""

from case_studies.case_study_1_parking_garage import (
    CARD2_QUEUE_REFERENCE_TEXT,
    CASE_STUDIES_REFERENCE_TEXT,
    CarRecord,
    ManeuverEvent,
    PUPParkingGarage,
    ParkingGarageModule,
    TransactionResult,
    normalize_plate,
)
from case_studies.case_study_2_queue import (
    PUPQueueGarage,
    QueueModule,
)

__all__ = [
    "CARD2_QUEUE_REFERENCE_TEXT",
    "CASE_STUDIES_REFERENCE_TEXT",
    "CarRecord",
    "ManeuverEvent",
    "PUPParkingGarage",
    "PUPQueueGarage",
    "ParkingGarageModule",
    "QueueModule",
    "TransactionResult",
    "normalize_plate",
]
