"""
Soil data API router.
Provides endpoints for fetching soil properties from SoilGrids.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from app.schemas.soil import SoilPropertyResponse, Coordinates, ErrorResponse
from app.services.soilgrids import soilgrids_service, ALL_PROPERTIES, ALL_DEPTHS
from app.services.cache import cache_service

router = APIRouter()


@router.get(
    "",
    response_model=SoilPropertyResponse,
    responses={
        500: {"model": ErrorResponse, "description": "SoilGrids API error"},
    },
    summary="Toprak Verilerini Al",
    description="""
    Belirtilen koordinatlar için tüm toprak özelliklerini döndürür.
    
    **Dönen Özellikler:**
    - **clay**: Kil içeriği (g/kg)
    - **sand**: Kum içeriği (g/kg)
    - **silt**: Silt içeriği (g/kg)
    - **phh2o**: pH değeri (su ile)
    - **soc**: Organik karbon (g/kg)
    - **nitrogen**: Azot içeriği (g/kg)
    - **cec**: Katyon değişim kapasitesi (cmol(c)/kg)
    - **bdod**: Bulk density (kg/dm³)
    - **ocd**: Organik karbon yoğunluğu (kg/m³)
    - **cfvo**: Kaba parça hacim oranı (cm³/dm³)
    
    **Derinlikler:** 0-5cm, 5-15cm, 15-30cm, 30-60cm, 60-100cm, 100-200cm
    """,
)
async def get_soil_properties(
    lat: float = Query(
        ...,
        ge=-90,
        le=90,
        description="Latitude (enlem) değeri. -90 ile 90 arasında olmalıdır.",
        example=39.925,
    ),
    lon: float = Query(
        ...,
        ge=-180,
        le=180,
        description="Longitude (boylam) değeri. -180 ile 180 arasında olmalıdır.",
        example=32.837,
    ),
):
    """
    Koordinat bazlı toprak verilerini SoilGrids API'sinden çeker.
    
    Sonuçlar Redis'te önbelleğe alınır (24 saat).
    """
    # Check cache first
    cached_data = cache_service.get(lat, lon)
    if cached_data:
        # Validate cached data - if it contains errors, treat as cache miss
        has_errors = any("error" in str(val) for val in cached_data.values())
        if not has_errors:
            return SoilPropertyResponse(
                status="success",
                coordinates=Coordinates(lat=lat, lon=lon),
                data=cached_data,
                cached=True,
                message="Veri önbellekten alındı",
            )
    
    # Fetch from SoilGrids API
    try:
        soil_data = await soilgrids_service.get_all_properties(lat, lon)
        
        # Check if we got valid data before caching
        # Don't cache if all properties failed or if we got server errors
        has_errors = any("error" in str(val) for val in soil_data.values())
        if not has_errors:
            # Cache the result only if it's clean
            cache_service.set(lat, lon, soil_data)
        
        return SoilPropertyResponse(
            status="success",
            coordinates=Coordinates(lat=lat, lon=lon),
            data=soil_data,
            cached=False,
            message="Veri SoilGrids API'sinden alındı" if not has_errors else "SoilGrids API'sinden kısmi veri veya hata alındı",
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"SoilGrids API hatası: {str(e)}",
        )


@router.get(
    "/properties",
    summary="Mevcut Özellikleri Listele",
    description="SoilGrids API'sinden çekilebilecek tüm toprak özelliklerini listeler.",
)
async def list_available_properties():
    """List all available soil properties and depths."""
    return {
        "properties": [
            {"code": "bdod", "name": "Bulk Density", "unit": "kg/dm³", "description": "Toprak yoğunluğu"},
            {"code": "cec", "name": "Cation Exchange Capacity", "unit": "cmol(c)/kg", "description": "Katyon değişim kapasitesi"},
            {"code": "cfvo", "name": "Coarse Fragments", "unit": "cm³/dm³", "description": "Kaba parça hacim oranı"},
            {"code": "clay", "name": "Clay Content", "unit": "g/kg", "description": "Kil içeriği"},
            {"code": "nitrogen", "name": "Nitrogen", "unit": "g/kg", "description": "Azot içeriği"},
            {"code": "ocd", "name": "Organic Carbon Density", "unit": "kg/m³", "description": "Organik karbon yoğunluğu"},
            {"code": "phh2o", "name": "pH (H2O)", "unit": "-", "description": "pH değeri (su ile)"},
            {"code": "sand", "name": "Sand Content", "unit": "g/kg", "description": "Kum içeriği"},
            {"code": "silt", "name": "Silt Content", "unit": "g/kg", "description": "Silt içeriği"},
            {"code": "soc", "name": "Soil Organic Carbon", "unit": "g/kg", "description": "Organik karbon"},
        ],
        "depths": ALL_DEPTHS,
    }


@router.get(
    "/health",
    summary="Servis Durumu",
    description="SoilGrids API bağlantısı ve cache durumunu kontrol eder.",
)
async def service_health():
    """Check service health including cache connectivity."""
    return {
        "api": "SoilGrids REST API",
        "api_url": soilgrids_service.base_url,
        "cache_connected": cache_service.is_connected(),
    }
