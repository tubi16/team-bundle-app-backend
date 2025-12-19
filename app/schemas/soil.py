"""
Pydantic schemas for soil data API.
"""

from pydantic import BaseModel, Field
from typing import Optional, Any


class Coordinates(BaseModel):
    """Geographic coordinates model."""
    lat: float = Field(..., ge=-90, le=90, description="Latitude (-90 to 90)")
    lon: float = Field(..., ge=-180, le=180, description="Longitude (-180 to 180)")


class SoilLayerData(BaseModel):
    """Data for a specific soil layer/depth."""
    depth: str
    values: dict[str, Any]


class SoilPropertyResponse(BaseModel):
    """Response model for soil properties."""
    status: str = "success"
    coordinates: Coordinates
    data: dict[str, Any]
    cached: bool = False
    message: Optional[str] = None


class ErrorResponse(BaseModel):
    """Error response model."""
    status: str = "error"
    message: str
    coordinates: Optional[Coordinates] = None
