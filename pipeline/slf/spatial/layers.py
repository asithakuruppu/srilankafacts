"""The raster layers behind the landscape indicators: what is read, and what it becomes.

One place holds the facts the build, the catalogue and the method note all need: which dataset
each indicator comes from, its unit, its time footprint and its information floor.
"""

from __future__ import annotations

from dataclasses import dataclass

HA = 10_000.0  # m² per hectare

# ESA WorldCover v200 class values -> our class slugs
WORLDCOVER_CLASSES: dict[int, tuple[str, str]] = {
    10: ("tree", "Tree cover"),
    20: ("shrubland", "Shrubland"),
    30: ("grassland", "Grassland"),
    40: ("cropland", "Cropland"),
    50: ("built_up", "Built-up"),
    60: ("bare", "Bare or sparse vegetation"),
    80: ("water", "Permanent water bodies"),
    90: ("wetland", "Herbaceous wetland"),
    95: ("mangrove", "Mangroves"),
}

# GHS-SMOD (degree of urbanisation, level 2) class values -> groups
SMOD_GROUPS: dict[int, str] = {
    30: "urban_centre",
    23: "urban_cluster",
    22: "urban_cluster",
    21: "urban_cluster",
    13: "rural",
    12: "rural",
    11: "rural",
    10: "water",
}

GHSL_EPOCHS = tuple(range(1975, 2021, 5))
LOSS_YEARS = tuple(range(2001, 2025))
RAIN_YEARS = tuple(range(1981, 2026))
RAIN_NORMAL = (1991, 2020)
GMW_YEARS = (1996, 2010, 2020)
WSF_YEARS = tuple(range(1985, 2016))
IO_YEARS = tuple(range(2017, 2025))
# Impact Observatory 10 m annual land use / land cover (v02) class values -> our class slugs.
# 0 is no data, 9 snow/ice (counted as mapped, reported in QA), 10 clouds (not mapped).
IO_CLASSES: dict[int, tuple[str, str]] = {
    1: ("water", "Water"),
    2: ("trees", "Trees"),
    4: ("flooded_vegetation", "Flooded vegetation"),
    5: ("crops", "Crops"),
    7: ("built", "Built area"),
    8: ("bare", "Bare ground"),
    11: ("rangeland", "Rangeland"),
}
SOIL_DEPTHS = ("0-5", "5-15", "15-30", "30-60", "60-100")  # centimetres; file suffix SL1..SL5
# slug -> (name, unit, decimals, map file prefix, error-map file prefix or None, what it is)
SOIL: dict[str, tuple[str, str, int, str, str | None, str]] = {
    "ph": ("Soil pH", "pH units", 2, "PHOX_OB", "PHOX_PEM_OB", "Soil acidity (pH)"),
    "bulk_density": (
        "Soil bulk density",
        "g/cm3",
        3,
        "BD_OB",
        "BD_PEM_OB",
        "Dry mass of soil per volume",
    ),
    "cec": (
        "Soil cation exchange capacity",
        "cmol+/kg",
        2,
        "CEC_OB",
        "CEC_PEM_OB",
        "Capacity of the soil to hold exchangeable cations",
    ),
    "organic_carbon": (
        "Soil organic carbon",
        "percent",
        3,
        "ORGCBN_OB",
        "ORGCBN_PEM_OB",
        "Organic carbon content by mass",
    ),
    "clay": ("Soil clay content", "percent", 2, "CLYPPT_OB", None, "Clay share by mass"),
    "sand": ("Soil sand content", "percent", 2, "SNDPPT_OB", None, "Sand share by mass"),
    "silt": ("Soil silt content", "percent", 2, "SLTPPT_OB", None, "Silt share by mass"),
    "moisture_dul": (
        "Soil moisture at drainage upper limit",
        "mm/mm",
        3,
        "VMC(DUL)_OB",
        "VMC(DUL)_PEM_OB",
        "Volumetric moisture content at 0.33 bar (drainage upper limit)",
    ),
    "moisture_wp": (
        "Soil moisture at wilting point",
        "mm/mm",
        3,
        "VMC(WP)_OB",
        None,  # the source's "error maps" for this property are copies of its value maps
        "Volumetric moisture content at 15 bar (wilting point)",
    ),
}
# canopy height thresholds in whole metres: (label metres, 'taller than' cut on integer values)
CANOPY_CLASSES = ((5, 4), (15, 14), (30, 29))


@dataclass(frozen=True)
class IndicatorSpec:
    id: str
    name: str
    dataset: str
    measure_type: str  # count | share | mean | ratio
    unit: str
    decimals: int
    definition: str
    topic: tuple[str, ...] = ("landscape",)
    numerator: str | None = None
    denominator: str | None = None
    aggregation: str = "sum"
    universe: str = "land_area_measured"
    higher_is: str = "neutral"
    distribution: str = "api"


def _area(id_: str, name: str, dataset: str, definition: str, **kw) -> IndicatorSpec:
    return IndicatorSpec(id_, name, dataset, "count", "hectares", 1, definition, **kw)


def _share(id_: str, name: str, dataset: str, num: str, den: str, definition: str, **kw):
    return IndicatorSpec(
        id_,
        name,
        dataset,
        "share",
        "percent",
        2,
        definition,
        numerator=num,
        denominator=den,
        aggregation="recompute_from_components",
        **kw,
    )


def indicator_specs() -> list[IndicatorSpec]:
    s: list[IndicatorSpec] = []
    dem = "copernicus-dem-glo30"
    s += [
        _area(
            "terrain_measured_area",
            "Area with elevation data",
            dem,
            "Ground area of the place covered by Copernicus DEM GLO-30 pixels whose centre falls "
            "inside its boundary. The denominator for terrain shares.",
        ),
        IndicatorSpec(
            "elevation_mean",
            "Mean elevation",
            dem,
            "mean",
            "metres",
            1,
            "Area-weighted mean height above the EGM2008 geoid of the 30 m surface-model pixels "
            "inside the place. A surface model includes buildings and tree canopy.",
            aggregation="none",
        ),
        IndicatorSpec(
            "elevation_min",
            "Lowest elevation",
            dem,
            "mean",
            "metres",
            1,
            "Lowest 30 m surface-model pixel inside the place.",
            aggregation="none",
        ),
        IndicatorSpec(
            "elevation_max",
            "Highest elevation",
            dem,
            "mean",
            "metres",
            1,
            "Highest 30 m surface-model pixel inside the place.",
            aggregation="none",
        ),
        IndicatorSpec(
            "slope_mean",
            "Mean slope",
            dem,
            "mean",
            "degrees",
            2,
            "Area-weighted mean slope of the 30 m surface model, from central differences "
            "between neighbouring pixels.",
            aggregation="none",
        ),
        _area(
            "steep_land_area",
            "Steep land (slope over 15°)",
            dem,
            "Ground area where the 30 m surface-model slope exceeds 15 degrees.",
        ),
        _share(
            "steep_land_share",
            "Steep land share (slope over 15°)",
            dem,
            "steep_land_area",
            "terrain_measured_area",
            "Share of the place's measured area where the 30 m surface-model slope exceeds "
            "15 degrees.",
        ),
    ]
    wc = "esa-worldcover-2021"
    s.append(
        _area(
            "land_cover_mapped_area",
            "Area with land-cover data",
            wc,
            "Ground area of the place covered by classified ESA WorldCover 2021 pixels. The "
            "denominator for land-cover shares.",
        )
    )
    for slug, label in WORLDCOVER_CLASSES.values():
        s.append(
            _area(
                f"land_cover_{slug}_area",
                f"Land cover: {label.lower()}",
                wc,
                f"Ground area classified as '{label}' in ESA WorldCover 2021 (10 m pixels, "
                "Sentinel-1 and Sentinel-2). A satellite classification, not a land-use survey.",
            )
        )
        s.append(
            _share(
                f"land_cover_{slug}_share",
                f"Land cover share: {label.lower()}",
                wc,
                f"land_cover_{slug}_area",
                "land_cover_mapped_area",
                f"Share of the place's mapped area classified as '{label}' in ESA WorldCover 2021.",
            )
        )
    gfc = "hansen-global-forest-change"
    s += [
        _area(
            "forest_measured_area",
            "Area with tree-cover data",
            gfc,
            "Ground area of the place covered by Global Forest Change pixels. The denominator "
            "for the tree-cover share.",
        ),
        _area(
            "tree_cover_2000_area",
            "Tree cover in 2000 (canopy 30% or more)",
            gfc,
            "Ground area of 30 m pixels with tree canopy cover of 30% or more in the year 2000 "
            "(vegetation taller than 5 m). Includes plantations such as rubber, coconut and "
            "shade trees; it is not a map of natural forest.",
            topic=("landscape", "change"),
        ),
        _share(
            "tree_cover_2000_share",
            "Tree cover share in 2000",
            gfc,
            "tree_cover_2000_area",
            "forest_measured_area",
            "Share of the place with tree canopy cover of 30% or more in 2000.",
            topic=("landscape", "change"),
        ),
        _area(
            "tree_cover_loss_area",
            "Tree cover loss in the year",
            gfc,
            "Ground area inside the year-2000 tree cover (canopy 30% or more) where a "
            "stand-replacement disturbance was detected in the year. Loss is not the same as "
            "deforestation: it includes plantation harvest and replanting, fire and storm "
            "damage. Regrowth is not subtracted.",
            topic=("landscape", "change"),
            universe="tree_cover_2000",
        ),
        _area(
            "tree_cover_loss_total_area",
            "Tree cover loss, 2001 to 2024",
            gfc,
            "Sum of yearly tree cover loss from 2001 to 2024 inside the year-2000 tree cover. "
            "Each pixel is counted once, in its first year of loss.",
            topic=("landscape", "change"),
            universe="tree_cover_2000",
        ),
        IndicatorSpec(
            "tree_cover_loss_total_share",
            "Share of year-2000 tree cover lost by 2024",
            gfc,
            "share",
            "percent",
            2,
            "Tree cover loss from 2001 to 2024 as a share of the year-2000 tree cover. Regrowth "
            "is not subtracted, so this is not net change.",
            topic=("landscape", "change"),
            numerator="tree_cover_loss_total_area",
            denominator="tree_cover_2000_area",
            aggregation="recompute_from_components",
            universe="tree_cover_2000",
        ),
    ]
    gsw = "jrc-global-surface-water"
    s += [
        _area(
            "surface_water_measured_area",
            "Area with surface-water data",
            gsw,
            "Ground area of the place with valid Global Surface Water observations. The "
            "denominator for surface-water shares.",
        ),
        _area(
            "surface_water_permanent_area",
            "Surface water present most of the time",
            gsw,
            "Ground area of 30 m pixels where Landsat detected open water in 75% or more of "
            "valid observations, 1984 to 2021.",
        ),
        _share(
            "surface_water_permanent_share",
            "Share under water most of the time",
            gsw,
            "surface_water_permanent_area",
            "surface_water_measured_area",
            "Share of the place where open water was detected in 75% or more of valid Landsat "
            "observations, 1984 to 2021.",
        ),
        _area(
            "surface_water_ever_area",
            "Surface water ever detected",
            gsw,
            "Ground area of 30 m pixels where Landsat detected open water at least once, 1984 "
            "to 2021. Includes seasonal tanks, paddy flooding and flood events.",
        ),
        _share(
            "surface_water_ever_share",
            "Share where water was ever detected",
            gsw,
            "surface_water_ever_area",
            "surface_water_measured_area",
            "Share of the place where open water was detected at least once by Landsat, 1984 to "
            "2021.",
        ),
    ]
    built = "ghsl-built-up"
    s += [
        _area(
            "built_up_measured_area",
            "Area with built-up surface data",
            built,
            "Ground area of the place covered by GHS-BUILT-S cells. The denominator for the "
            "built-up surface share.",
            topic=("landscape", "change"),
        ),
        _area(
            "built_up_surface_area",
            "Built-up surface",
            built,
            "Building footprint surface estimated by the Global Human Settlement Layer "
            "(GHS-BUILT-S R2023A) from Landsat and Sentinel-2 imagery, for the epoch. 100 m "
            "cells shared between places by area.",
            topic=("landscape", "change"),
        ),
        _share(
            "built_up_surface_share",
            "Built-up surface share",
            built,
            "built_up_surface_area",
            "built_up_measured_area",
            "Share of the place's area covered by building footprints, as estimated by "
            "GHS-BUILT-S R2023A for the epoch.",
            topic=("landscape", "change"),
        ),
    ]
    smod = "ghsl-settlement-model"
    s += [
        _area(
            "settlement_measured_area",
            "Area with settlement-type data",
            smod,
            "Ground area of the place covered by GHS-SMOD cells. The denominator for "
            "settlement-type shares.",
            topic=("landscape", "settlement"),
        ),
        _area(
            "settlement_urban_centre_area",
            "Area in an urban centre",
            smod,
            "Ground area in 1 km cells classed as 'urban centre' by the Degree of Urbanisation "
            "method (GHS-SMOD R2023A, 2020): contiguous cells of at least 1,500 inhabitants per "
            "km² with at least 50,000 inhabitants in total. This is a density rule, not Sri "
            "Lanka's administrative urban definition.",
            topic=("landscape", "settlement"),
        ),
        _share(
            "settlement_urban_centre_share",
            "Share in an urban centre",
            smod,
            "settlement_urban_centre_area",
            "settlement_measured_area",
            "Share of the place's area in 'urban centre' cells of GHS-SMOD 2020.",
            topic=("landscape", "settlement"),
        ),
        _area(
            "settlement_urban_area",
            "Area in an urban centre or urban cluster",
            smod,
            "Ground area in 1 km cells classed as urban centre, dense urban cluster, semi-dense "
            "urban cluster or suburban by the Degree of Urbanisation method (GHS-SMOD R2023A, "
            "2020). A density rule on a modelled population grid, not the administrative urban "
            "definition.",
            topic=("landscape", "settlement"),
        ),
        _share(
            "settlement_urban_share",
            "Share in an urban centre or urban cluster",
            smod,
            "settlement_urban_area",
            "settlement_measured_area",
            "Share of the place's area in urban centre or urban cluster cells of GHS-SMOD 2020.",
            topic=("landscape", "settlement"),
        ),
    ]
    rain = "chirps-v3-annual"
    s += [
        IndicatorSpec(
            "rainfall_annual_mean",
            "Annual rainfall",
            rain,
            "mean",
            "millimetres",
            0,
            "Area-weighted mean of the calendar-year rainfall total over the 0.05 degree (about "
            "5 km) CHIRPS v3.0 cells whose area falls inside the place. A satellite-and-gauge "
            "estimate; a cell is shared between the places it overlaps, so small places carry "
            "the information of the cell around them.",
            topic=("landscape", "climate"),
            aggregation="none",
        ),
        IndicatorSpec(
            "rainfall_normal_1991_2020",
            "Annual rainfall, 1991-2020 average",
            rain,
            "mean",
            "millimetres",
            0,
            "Average over 1991-2020 of the annual rainfall indicator (CHIRPS v3.0), the 30-year "
            "window used for climate normals.",
            topic=("landscape", "climate"),
            aggregation="none",
        ),
        _area(
            "mangrove_extent_area",
            "Mangrove extent (Global Mangrove Watch)",
            "global-mangrove-watch",
            "Ground area of 25 m pixels mapped as mangrove in Global Mangrove Watch v3.0 for the "
            "year (1996, 2010 or 2020), from radar and optical satellite data. Independent of the "
            "WorldCover mangrove class; the two are not expected to agree.",
            topic=("landscape", "forest"),
        ),
    ]
    canopy = "meta-wri-canopy-height-v2"
    s += [
        _area(
            "canopy_measured_area",
            "Area with canopy height data",
            canopy,
            "Ground area of the place covered by Meta/WRI canopy height pixels (about 1.2 m, "
            "Web Mercator) whose centre falls inside its boundary and that carry a value. The "
            "denominator for canopy height shares.",
            topic=("landscape", "forest"),
        ),
        IndicatorSpec(
            "canopy_height_mean",
            "Mean canopy height",
            canopy,
            "mean",
            "metres",
            2,
            "Area-weighted mean of the modelled height of vegetation above ground, over all land "
            "pixels of the place, bare and built ground counting as zero. A machine-learning "
            "estimate from satellite imagery of unstated capture years, not a field measurement; "
            "heights are whole metres.",
            topic=("landscape", "forest"),
            aggregation="none",
        ),
        _area(
            "canopy_5m_area",
            "Area with canopy 5 m or taller",
            canopy,
            "Ground area of pixels whose modelled canopy height is 5 m or more (Meta/WRI "
            "canopy height v2). A machine-learning estimate; it includes plantations, orchards "
            "and trees outside forests.",
            topic=("landscape", "forest"),
        ),
        _share(
            "canopy_5m_share",
            "Share with canopy 5 m or taller",
            canopy,
            "canopy_5m_area",
            "canopy_measured_area",
            "Share of the place's area whose modelled canopy height is 5 m or more.",
            topic=("landscape", "forest"),
        ),
        _area(
            "canopy_15m_area",
            "Area with canopy 15 m or taller",
            canopy,
            "Ground area of pixels whose modelled canopy height is 15 m or more (Meta/WRI "
            "canopy height v2). A machine-learning estimate; it includes plantations, orchards "
            "and trees outside forests.",
            topic=("landscape", "forest"),
        ),
        _share(
            "canopy_15m_share",
            "Share with canopy 15 m or taller",
            canopy,
            "canopy_15m_area",
            "canopy_measured_area",
            "Share of the place's area whose modelled canopy height is 15 m or more.",
            topic=("landscape", "forest"),
        ),
        _area(
            "canopy_30m_area",
            "Area with canopy 30 m or taller",
            canopy,
            "Ground area of pixels whose modelled canopy height is 30 m or more (Meta/WRI "
            "canopy height v2). A machine-learning estimate; it includes plantations, orchards "
            "and trees outside forests.",
            topic=("landscape", "forest"),
        ),
        _share(
            "canopy_30m_share",
            "Share with canopy 30 m or taller",
            canopy,
            "canopy_30m_area",
            "canopy_measured_area",
            "Share of the place's area whose modelled canopy height is 30 m or more.",
            topic=("landscape", "forest"),
        ),
    ]
    soil = "lk-soil-property-maps"
    for slug, (name, unit, decimals, _, error_prefix, what) in SOIL.items():
        s.append(
            IndicatorSpec(
                f"soil_{slug}",
                name,
                soil,
                "mean",
                unit,
                decimals,
                f"{what}, area-weighted mean of the 1 km interpolated map cells over the place, for "
                "each of five depth layers (0-5, 5-15, 15-30, 30-60, 60-100 cm; the layer is the "
                "breakdown `depth_cm`). Modelled from 122 sampling locations nationwide "
                "(Mapa et al., Data in Brief 2020): a smooth surface, not a measurement for the place.",
                topic=("landscape", "soil"),
                aggregation="none",
            )
        )
        if error_prefix:
            s.append(
                IndicatorSpec(
                    f"soil_{slug}_standard_error",
                    f"{name}: standard error of the map",
                    soil,
                    "mean",
                    unit,
                    decimals,
                    f"Area-weighted mean over the place of the published error map for "
                    f"{what.lower()}, in the same unit, by depth layer (breakdown `depth_cm`). "
                    "The source calls these standard error maps; how the error was computed is "
                    "not checked here.",
                    topic=("landscape", "soil"),
                    aggregation="none",
                )
            )
    wsf = "wsf-evolution"
    s += [
        _area(
            "wsf_measured_area",
            "Area with settlement footprint data (WSF Evolution)",
            wsf,
            "Ground area of the place covered by World Settlement Footprint Evolution pixels. "
            "The denominator for the WSF settlement share. WSF does not separate 'no settlement' "
            "from 'no data' (both are 0), so this is all area inside the tiles.",
            topic=("landscape", "change"),
        ),
        _area(
            "wsf_settlement_area",
            "Settlement extent (WSF Evolution)",
            wsf,
            "Ground area of 30 m pixels that DLR's World Settlement Footprint Evolution marks as "
            "settled by the end of the year (first detection in that year or earlier, 1985-2015), "
            "from Landsat-5/7 imagery. 1985 includes everything settled by 1985. A second "
            "built-up claim beside GHSL's built-up surface: WSF maps settled pixels, GHSL "
            "estimates building surface within 100 m cells, so the two are not expected to agree.",
            topic=("landscape", "change"),
        ),
        _share(
            "wsf_settlement_share",
            "Settlement extent share (WSF Evolution)",
            wsf,
            "wsf_settlement_area",
            "wsf_measured_area",
            "Share of the place's area in 30 m pixels marked as settled by the end of the year in "
            "World Settlement Footprint Evolution (1985-2015).",
            topic=("landscape", "change"),
        ),
    ]
    io = "io-lulc-annual-v02"
    io_note = (
        "Impact Observatory, Microsoft and Esri 10 m annual land use / land cover (v02), a "
        "deep-learning classification of each year's Sentinel-2 scenes. A yearly claim beside "
        "ESA WorldCover 2021 (D-019) with different classes; a satellite classification, not a "
        "land-use survey. The source gives an average accuracy of over 75%, so small year-to-year "
        "changes may be classification noise."
    )
    s.append(
        _area(
            "io_land_cover_mapped_area",
            "Area with yearly land-cover data (Impact Observatory)",
            io,
            "Ground area of the place covered by classified pixels of the year's map (not no "
            f"data and not cloud). The denominator for the yearly land-cover shares. {io_note}",
            topic=("landscape", "change"),
        )
    )
    for slug, label in IO_CLASSES.values():
        s.append(
            _area(
                f"io_land_cover_{slug}_area",
                f"Land cover, yearly: {label.lower()} (Impact Observatory)",
                io,
                f"Ground area classified as '{label}' in the year's map. {io_note}",
                topic=("landscape", "change"),
            )
        )
        s.append(
            _share(
                f"io_land_cover_{slug}_share",
                f"Land cover share, yearly: {label.lower()} (Impact Observatory)",
                io,
                f"io_land_cover_{slug}_area",
                "io_land_cover_mapped_area",
                f"Share of the place's mapped area classified as '{label}' in the year's map. "
                f"{io_note}",
                topic=("landscape", "change"),
            )
        )
    gsa = "global-solar-atlas-world"
    solar_note = (
        "Long-term yearly average from the Global Solar Atlas 2.0 world layer (Solargis model, "
        "updated 2026, period up to 2025), area-weighted over the cells inside the place. A "
        "model of the solar resource, not a measurement at the place."
    )
    s += [
        IndicatorSpec(
            "solar_pv_potential_mean",
            "Solar PV power potential",
            gsa,
            "mean",
            "kWh/kWp per day",
            2,
            "Electricity a ground-mounted PV system at optimum tilt would produce per kilowatt "
            f"of peak capacity, as a daily average. {solar_note}",
            topic=("landscape", "climate"),
            aggregation="none",
        ),
        IndicatorSpec(
            "air_temperature_mean",
            "Air temperature, long-term average",
            gsa,
            "mean",
            "degrees Celsius",
            1,
            "Average air temperature at 2 m above ground, from the meteorological model "
            f"behind the Global Solar Atlas. {solar_note}",
            topic=("landscape", "climate"),
            aggregation="none",
        ),
    ]
    return s


OVERTURE_CATEGORIES: dict[str, str] = {
    "services_and_business": "services and business",
    "shopping": "shopping",
    "lodging": "lodging",
    "education": "education",
    "food_and_drink": "food and drink",
    "travel_and_transportation": "travel and transportation",
    "cultural_and_historic": "cultural and historic",
    "lifestyle_services": "lifestyle services",
    "community_and_government": "community and government",
    "sports_and_recreation": "sports and recreation",
    "health_care": "health care",
    "arts_and_entertainment": "arts and entertainment",
    "geographic_entities": "geographic entities",
}
OVERTURE_MIN_CONFIDENCE = 0.5
HEALTH_AMENITIES = ("hospital", "clinic", "doctors")


def _count(id_: str, name: str, dataset: str, unit: str, definition: str, **kw) -> IndicatorSpec:
    return IndicatorSpec(
        id_,
        name,
        dataset,
        "count",
        unit,
        0,
        definition,
        topic=("features",),
        universe="mapped_features",
        **kw,
    )


def point_specs() -> list[IndicatorSpec]:
    giga, health, places, wd = (
        "giga-school-locations",
        "healthsites-lk",
        "overture-places",
        "wikidata-places-lk",
    )
    s = [
        _count(
            "schools_located",
            "Schools (located)",
            giga,
            "schools",
            "Schools whose published coordinates fall inside the place, from the Giga school "
            "location list (source named by Giga: Sri Lanka Ministry of Education). A count of "
            "listed locations, not an official school census count for the place.",
        ),
        _count(
            "schools_connected",
            "Schools recorded as connected to the internet",
            giga,
            "schools",
            "Located schools whose Giga record says connectivity is available ('Yes'), from "
            "government data and Giga's real-time mapping.",
        ),
        IndicatorSpec(
            "schools_connected_share",
            "Share of located schools recorded as connected",
            giga,
            "share",
            "percent",
            1,
            "Schools recorded as connected as a share of located schools.",
            topic=("features",),
            numerator="schools_connected",
            denominator="schools_located",
            aggregation="recompute_from_components",
            universe="mapped_features",
        ),
        IndicatorSpec(
            "nearest_school_distance",
            "Straight-line distance to the nearest located school",
            giga,
            "mean",
            "kilometres",
            2,
            "Straight-line distance from the GN division's label point to the nearest school in "
            "the Giga list, computed in EPSG:5235. Not a travel distance or travel time.",
            topic=("features", "access"),
            aggregation="none",
            universe="mapped_features",
        ),
        _count(
            "health_facilities_mapped",
            "Health facilities mapped in OpenStreetMap",
            health,
            "facilities",
            "Hospitals, clinics and doctors' practices mapped in OpenStreetMap (healthsites.io "
            "extract) that fall inside the place. A count of what volunteers have mapped; "
            "completeness is not measured, so a low count is not evidence of few facilities.",
        ),
        IndicatorSpec(
            "nearest_health_facility_distance",
            "Straight-line distance to the nearest mapped health facility",
            health,
            "mean",
            "kilometres",
            2,
            "Straight-line distance from the GN division's label point to the nearest hospital, "
            "clinic or doctors' practice mapped in OpenStreetMap, computed in EPSG:5235. Not a "
            "travel distance; unmapped facilities are not seen.",
            topic=("features", "access"),
            aggregation="none",
            universe="mapped_features",
        ),
        _count(
            "places_listed",
            "Places listed in Overture Maps",
            places,
            "places",
            "Businesses, institutions and points of interest in Overture Maps Places with "
            f"confidence of {OVERTURE_MIN_CONFIDENCE} or more that fall inside the place. Most "
            "records come from Meta; the list reflects online presence, not a business register.",
        ),
        _count(
            "wikidata_items",
            "Wikidata items with coordinates",
            wd,
            "items",
            "Wikidata items located in Sri Lanka whose coordinates fall inside the place "
            "(settlements, landmarks, natural features, institutions).",
        ),
    ]
    ob = "overture-buildings"
    s += [
        _count(
            "buildings_mapped",
            "Building footprints mapped",
            ob,
            "buildings",
            "Building footprints in Overture Maps (OpenStreetMap, Microsoft and Google footprints, "
            "merged by Overture) whose inside point falls in the place. Machine-detected "
            "footprints include sheds, outbuildings and some false detections, and miss some "
            "buildings under tree cover; this is not a count of houses or households.",
        ),
        IndicatorSpec(
            "building_footprint_area",
            "Building footprint area",
            ob,
            "count",
            "hectares",
            2,
            "Total ground area of the mapped building footprints in the place, computed in "
            "EPSG:5235.",
            topic=("features",),
            universe="mapped_features",
        ),
        IndicatorSpec(
            "building_footprint_mean",
            "Mean building footprint",
            ob,
            "ratio",
            "square metres",
            1,
            "Building footprint area divided by the number of mapped footprints.",
            topic=("features",),
            numerator="building_footprint_area",
            denominator="buildings_mapped",
            aggregation="recompute_from_components",
            universe="mapped_features",
        ),
    ]
    s += [
        _count(
            "buildings_small",
            "Small building footprints",
            ob,
            "buildings",
            "Mapped footprints under 20 m² (a chosen cut): mostly sheds, kiosks and outbuildings, "
            "plus some false detections.",
        ),
        _count(
            "buildings_large",
            "Large building footprints",
            ob,
            "buildings",
            "Mapped footprints of 250 m² or more (a chosen cut): halls, factories, schools, "
            "apartment blocks and large houses.",
        ),
        IndicatorSpec(
            "buildings_small_share",
            "Share of footprints under 20 m²",
            ob,
            "share",
            "percent",
            2,
            "Mapped footprints under 20 m² as a share of all mapped footprints in the place.",
            topic=("features",),
            numerator="buildings_small",
            denominator="buildings_mapped",
            aggregation="recompute_from_components",
            universe="mapped_features",
        ),
        IndicatorSpec(
            "buildings_large_share",
            "Share of footprints of 250 m² or more",
            ob,
            "share",
            "percent",
            2,
            "Mapped footprints of 250 m² or more as a share of all mapped footprints in the place.",
            topic=("features",),
            numerator="buildings_large",
            denominator="buildings_mapped",
            aggregation="recompute_from_components",
            universe="mapped_features",
        ),
        IndicatorSpec(
            "building_compactness_mean",
            "Mean building compactness",
            ob,
            "ratio",
            "index",
            3,
            "Mean of 4 pi x area / perimeter squared over the mapped footprints (Polsby-Popper, "
            "computed in EPSG:5235): 1 for a circle, about 0.79 for a square, near 0 for a "
            "sliver. Machine-detected outlines are smoothed or blocky depending on the source, "
            "so compare places, not buildings.",
            topic=("features",),
            aggregation="none",
            universe="mapped_features",
        ),
        IndicatorSpec(
            "buildings_per_km2",
            "Mapped footprints per square kilometre",
            ob,
            "ratio",
            "per square kilometre",
            1,
            "Mapped building footprints divided by the place's measured land area "
            "(land_cover_mapped_area, ESA WorldCover mapped area, which matches the spine area "
            "to 0.01% nationally). Not a count of houses; see buildings_mapped.",
            topic=("features",),
            numerator="buildings_mapped",
            denominator="land_cover_mapped_area",
            aggregation="recompute_from_components",
            universe="mapped_features",
        ),
        IndicatorSpec(
            "building_coverage_share",
            "Share of the place covered by mapped footprints",
            ob,
            "share",
            "percent",
            3,
            "Total mapped footprint area divided by the place's measured land area "
            "(land_cover_mapped_area). Footprint area is computed in EPSG:5235.",
            topic=("features",),
            numerator="building_footprint_area",
            denominator="land_cover_mapped_area",
            aggregation="recompute_from_components",
            universe="mapped_features",
        ),
    ]
    gb = "ghsl-building-height"
    s += [
        _area(
            "building_height_area",
            "Area with building height data",
            gb,
            "Ground area of 100 m cells with a modelled average net building height above zero "
            "(GHS-BUILT-H R2023A, 2018). The weight for the mean building height.",
            topic=("landscape", "form"),
            universe="built_cells",
        ),
        IndicatorSpec(
            "building_height_mean",
            "Mean building height (GHSL)",
            gb,
            "mean",
            "metres",
            2,
            "Mean of the modelled average net building height of 100 m cells (GHS-BUILT-H R2023A, "
            "2018), weighted by ground area, over cells where a height is modelled (above zero). "
            "A modelled estimate from the Global Human Settlement Layer, not a surveyed height; the "
            "Overture footprints carry a height for only 0.05% of buildings.",
            topic=("landscape", "form"),
            numerator=None,
            aggregation="none",
            universe="built_cells",
        ),
    ]
    cb = "ctrees-aboveground-biomass"
    s += [
        _area(
            "biomass_measured_area",
            "Area with biomass data",
            cb,
            "Ground area of the place covered by valid CTrees above-ground biomass pixels. The "
            "weight for the mean biomass.",
            topic=("landscape", "context"),
        ),
        IndicatorSpec(
            "biomass_agb_mean",
            "Mean above-ground biomass density",
            cb,
            "mean",
            "megagrams per hectare",
            2,
            "Area-weighted mean of CTrees' 2025 above-ground live biomass over the place's whole "
            "measured area, including non-forest land at low values. CTrees' product, modelled "
            "from NASA ICESat and GEDI lidar with satellite radar and optical imagery, 100 m; "
            "pixel values are stored times 10 and divided here. Modelled, not measured on the "
            "ground, and the per-pixel uncertainty is not published in this dataset.",
            topic=("landscape", "context"),
            aggregation="none",
        ),
        IndicatorSpec(
            "biomass_agb_total",
            "Above-ground biomass stock",
            cb,
            "count",
            "megagrams",
            0,
            "Mean biomass density times measured area, summed over the place: CTrees' modelled "
            "2025 above-ground live biomass stock in megagrams of dry matter. Not carbon: that "
            "needs a carbon fraction the source does not give here.",
            topic=("landscape", "context"),
        ),
    ]
    for slug, label in OVERTURE_CATEGORIES.items():
        s.append(
            _count(
                f"places_listed_{slug}",
                f"Places listed: {label}",
                places,
                "places",
                f"Overture Maps places in the top-level category '{slug}' with confidence of "
                f"{OVERTURE_MIN_CONFIDENCE} or more that fall inside the place.",
            )
        )
    return s


def sheet_specs() -> list[IndicatorSpec]:
    ds = "ceylon-one-inch-index"

    def sheets(id_: str, name: str, definition: str) -> IndicatorSpec:
        return IndicatorSpec(
            id_,
            name,
            ds,
            "count",
            "sheets",
            0,
            definition,
            topic=("landscape", "history"),
            universe="mapped_features",
            aggregation="none",
        )

    return [
        sheets(
            "map_sheets_one_inch",
            "Historical one-inch map sheets covering the place",
            "Number of sheets of the Survey Department of Ceylon one-inch map series (1:63,360, "
            "1958-1976) whose footprint overlaps at least 1% of the place's area. For a district "
            "or province it counts distinct sheets, not the sum over its divisions. From a sheet "
            "index, not from the maps.",
        ),
        sheets(
            "map_sheets_one_inch_scanned",
            "Of these, sheets with a scan listed by Stanford",
            "Number of those sheets that the Stanford Libraries index marks as available as a "
            "digital scan. Whether a scan is complete or usable is not checked.",
        ),
    ]


SPECS: dict[str, IndicatorSpec] = {
    spec.id: spec for spec in [*indicator_specs(), *point_specs(), *sheet_specs()]
}


def indicator_yaml(spec: IndicatorSpec) -> str:
    """The catalogue entry for an indicator, written from the same spec the build uses."""

    def q(text: str | None) -> str:
        return "null" if text is None else text

    wrapped: list[str] = []
    line = " "
    for word in spec.definition.split():
        if len(line) + len(word) + 1 > 98:
            wrapped.append(line.rstrip())
            line = " "
        line += " " + word
    wrapped.append(line.rstrip())
    return "\n".join(
        [
            f"id: {spec.id}",
            f'name: "{spec.name}"',
            f'short_name: "{spec.name}"',
            f"topic: [{', '.join(spec.topic)}]",
            f"measure_type: {spec.measure_type}",
            f"unit: {spec.unit}",
            f"universe: {spec.universe}",
            f"numerator: {q(spec.numerator)}",
            f"denominator: {q(spec.denominator)}",
            f"aggregation: {spec.aggregation}",
            f"higher_is: {spec.higher_is}",
            f"distribution: {spec.distribution}",
            f"decimals: {spec.decimals}",
            "sensitivity: public",
            "definition: >",
            *wrapped,
            f'source_definition_ref: "{spec.dataset} (catalog/datasets/{spec.dataset}.yaml)"',
            "methodology_notes: docs/methods/landscape.md",
            "",
        ]
    )
