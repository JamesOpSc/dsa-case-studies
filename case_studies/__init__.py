"""Pluggable DSA Case Study modules."""

from case_studies.case_study_1_parking_garage import (
    CarRecord,
    PUPParkingGarage,
    ParkingGarageModule,
    TransactionResult,
    normalize_plate,
)

__all__ = [
    "CarRecord",
    "PUPParkingGarage",
    "ParkingGarageModule",
    "TransactionResult",
    "normalize_plate",
]
