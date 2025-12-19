"""
SoilGrids API client service.
Fetches soil property data from ISRIC SoilGrids REST API.
"""

import httpx
import random
from typing import Optional, Any
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.config import get_settings

settings = get_settings()

# All available soil properties from SoilGrids
ALL_PROPERTIES = [
    "bdod",    # Bulk density (kg/dm³)
    "cec",     # Cation exchange capacity (cmol(c)/kg)
    "cfvo",    # Coarse fragments volumetric (cm³/dm³)
    "clay",    # Clay content (g/kg)
    "nitrogen",# Nitrogen (g/kg)
    "ocd",     # Organic carbon density (kg/m³)
    "phh2o",   # pH water
    "sand",    # Sand content (g/kg)
    "silt",    # Silt content (g/kg)
    "soc",     # Soil organic carbon (g/kg)
]

# All available depths
ALL_DEPTHS = [
    "0-5cm",
    "5-15cm",
    "15-30cm",
    "30-60cm",
    "60-100cm",
    "100-200cm",
]


class SoilGridsService:
    """Client for SoilGrids REST API."""
    
    def __init__(self):
        self.base_url = settings.soilgrids_base_url
        self.timeout = settings.api_timeout
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.HTTPStatusError)),
        reraise=True,
    )
    async def _fetch_property(
        self,
        client: httpx.AsyncClient,
        lat: float,
        lon: float,
        prop: str,
    ) -> Optional[dict]:
        """Fetch a single property from SoilGrids API."""
        url = f"{self.base_url}/properties/query"
        params = {
            "lat": lat,
            "lon": lon,
            "property": prop,
            "depth": ALL_DEPTHS,
            "value": ["mean", "Q0.05", "Q0.95"],  # Mean and uncertainty
        }
        
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()
    
    def _generate_mock_data(self, prop: str) -> dict:
        """Generate plausible mock data for a property."""
        # Baseline ranges for different properties to look realistic
        ranges = {
            "clay": (100, 400),
            "sand": (200, 600),
            "silt": (100, 400),
            "phh2o": (55, 75),  # 5.5 - 7.5 (x10)
            "soc": (10, 80),
            "nitrogen": (1, 5),
            "cec": (10, 30),
            "bdod": (120, 160), # 1.2 - 1.6 (x100)
            "ocd": (10, 40),
            "cfvo": (50, 150)
        }
        
        base_min, base_max = ranges.get(prop, (10, 100))
        
        mock_depths = {}
        for depth in ALL_DEPTHS:
            mean = random.randint(base_min, base_max)
            # Decrease organic carbon/nitrogen with depth, increase density
            if prop in ["soc", "nitrogen", "ocd"]:
                mean = int(mean * 0.8)
            if prop in ["bdod"]:
                mean = int(mean * 1.1)
                
            mock_depths[depth] = {
                "range": {"top_depth": 0, "bottom_depth": 5, "unit_depth": "cm"},
                "mean": mean,
                "q5": int(mean * 0.9),
                "q95": int(mean * 1.1)
            }
            
        return {
            "name": prop,
            "unit": "mock_unit",
            "depths": mock_depths
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.HTTPStatusError)),
        reraise=True,
    )
    async def _fetch_classification(
        self,
        client: httpx.AsyncClient,
        lat: float,
        lon: float,
    ) -> Optional[dict]:
        """Fetch soil classification (WRB) from SoilGrids API."""
        # Handle base_url structure (remove /properties/query part if present or just use base)
        # base_url is ".../soilgrids/v2.0"
        url = f"{self.base_url}/classification/query"
        params = {
            "lat": lat,
            "lon": lon,
        }
        
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()

    def _generate_mock_classification(self) -> dict:
        """Generate mock soil classification."""
        classes = ["Cambisols", "Regosols", "Leptosols", "Luvisols", "Kastanozems"]
        chosen = random.choice(classes)
        return {
            "wrb_class_name": chosen,
            "wrb_class_probability": [[chosen, random.randint(20, 40)]]
        }

    async def get_all_properties(self, lat: float, lon: float) -> dict[str, Any]:
        """
        Fetch all soil properties and classification for given coordinates.
        Supports MOCK_MODE for development when API is down.
        """
        result = {}
        
        if settings.mock_mode:
            # Generate mock data purely
            for prop in ALL_PROPERTIES:
                result[prop] = self._generate_mock_data(prop)
            # Add mock classification
            result["wrb"] = self._generate_mock_classification()
            return result
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            # Fetch properties
            for prop in ALL_PROPERTIES:
                try:
                    data = await self._fetch_property(client, lat, lon, prop)
                    if data and "properties" in data:
                        layers = data["properties"].get("layers", [])
                        if layers:
                            result[prop] = self._parse_property_data(layers[0])
                except Exception as e:
                    result[prop] = {"error": str(e)}
            
            # Fetch classification
            try:
                class_data = await self._fetch_classification(client, lat, lon)
                if class_data:
                    result["wrb"] = {
                        "name": "wrb",
                        "unit": "class",
                        "type": class_data.get("wrb_class_name"),
                        "probabilities": class_data.get("wrb_class_probability")
                    }
            except Exception as e:
                result["wrb"] = {"error": str(e)}
        
        return result
    
    def _parse_property_data(self, layer_data: dict) -> dict:
        """Parse and simplify property data from API response."""
        parsed = {
            "name": layer_data.get("name", ""),
            "unit": layer_data.get("unit_measure", {}).get("mapped_units", ""),
            "depths": {}
        }
        
        depths = layer_data.get("depths", [])
        for depth in depths:
            depth_label = depth.get("label", "")
            depth_range = depth.get("range", {})
            values = depth.get("values", {})
            
            parsed["depths"][depth_label] = {
                "range": depth_range,
                "mean": values.get("mean"),
                "q5": values.get("Q0.05"),  # 5th percentile
                "q95": values.get("Q0.95"),  # 95th percentile
            }
        
        return parsed


# Singleton instance
soilgrids_service = SoilGridsService()
