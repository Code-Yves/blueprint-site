#!/usr/bin/env python3
"""Static site generator for Blueprint Construction Services.

Reads src/photos (the 1500px source set) and writes a dependency-free
site to site/. Images are resized and encoded as AVIF, WebP, and JPEG.
No network calls. Requires Pillow, cwebp, and avifenc.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
PHOTO_DIR = SRC / "photos"
FONT_DIR = SRC / "fonts"
OUT = ROOT / "site"
IMG_OUT = OUT / "assets" / "img"

ORIGIN = "https://blueprintottawa.com"
EMAIL = "Yves@BlueprintBuilds.com"
MAILTO = f"mailto:{EMAIL}"
WIDTHS = (640, 960, 1500)
LASTMOD = "2026-12-16"
LASTMOD_BY_PATH = {"/": "2026-12-31", "/services/": "2026-12-31", "/gallery/": "2026-12-31", "/gallery/residential-interior/": "2026-12-21", "/project-recovery/": "2026-12-31", "/investment-builds/": "2026-12-31", "/open-book-cost-plus/": "2026-12-31", "/contact/": "2026-12-31"}
# Old Squarespace paths. Folder target is relative to /name/index.html.
# File target is relative to /name.html. Canonical is the live page.
REDIRECTS = [
    ("about", "../", "./", "/"),
    ("blog", "../", "./", "/"),
    ("home", "../", "./", "/"),
    ("contact-us", "../contact/", "contact/", "/contact/"),
    ("projects", "../gallery/", "gallery/", "/gallery/"),
    ("portfolio", "../gallery/", "gallery/", "/gallery/"),
]

# Photos omitted on purpose:
# 30 is a byte-identical copy of 25 (Castle Heights semi).
# 32 is a byte-identical copy of 20 (the night-time semi).
# 12 is a near-duplicate of 14 (same rooftop lounge).
# 19 is a near-duplicate of the Beechwood stair (31).
IMAGES = {
    "hintonburg": {
        "file": "03_image-asset.jpeg",
        "title": "Rendering of a 10-unit low-rise in Hintonburg",
        "alt": "Architectural rendering of a narrow 10-unit low-rise on a residential street in Hintonburg, Ottawa, a project in progress.",
    },
    "westboro": {
        "file": "27_06_image-asset_jpeg.jpg",
        "title": "Rendering of a Westboro semi-detached house",
        "alt": "Architectural rendering of a modern semi-detached house in Westboro, Ottawa, with dark wood cladding and large windows, a project in progress.",
    },
    "heritage-ncc": {
        "file": "01_Heritage_Restoration__7C_NCC.jpg",
        "title": "Heritage stone house restored for the NCC",
        "alt": "Stone heritage house with decorative bargeboard and a white porch, restored for the National Capital Commission in Ottawa in 2024.",
    },
    "beechwood-living": {
        "file": "21_07_Semi-Detach___Beechwood.jpg",
        "title": "Beechwood semi living room",
        "alt": "Living and dining room in a Beechwood semi-detached home, with a light sofa, black chairs, a round coffee table, and a linear fireplace.",
    },
    "beechwood-exterior": {
        "file": "23_Semi-Detach__7C_Beechwood.jpg",
        "title": "Beechwood semi-detached homes at twilight",
        "alt": "Pair of modern semi-detached homes on Beechwood at twilight, with stone and stucco walls, lit windows, and garage doors in the snow.",
    },
    "beechwood-kitchen": {
        "file": "28_Semi-Detach__7C_Beechwood.jpg",
        "title": "Beechwood semi kitchen",
        "alt": "Kitchen in a Beechwood semi-detached home, with a walnut island, white counters, a wall oven, and three globe pendant lights.",
    },
    "beechwood-bath": {
        "file": "29_Semi-Detach__7C_Beechwood.jpg",
        "title": "Beechwood semi bathroom",
        "alt": "Bathroom in a Beechwood semi-detached home, with a freestanding tub, a wood vanity, and a walk-in shower.",
    },
    "beechwood-stair": {
        "file": "31_Semi-Detach__7C_Beechwood.jpg",
        "title": "Beechwood semi staircase",
        "alt": "Light wood staircase with metal balusters in a Beechwood semi-detached home, looking through to the living room.",
    },
    "beacon": {
        "file": "18_Commercial_Build__7C_Beacon_Lite.jpg",
        "title": "Beacon Lite commercial building at night",
        "alt": "Beacon Lite commercial building at night, brick above a stone base, with a lit sign and wet pavement, built in 2021.",
    },
    "navan": {
        "file": "02_02_Custom_Home___Navan.jpg",
        "title": "Custom home in Navan",
        "alt": "Custom two-storey home in Navan with pale stone cladding, black windows, and a covered entry, photographed at sunset in 2020.",
    },
    "castle-semi": {
        "file": "25_Semi-Detach__7C_Castle_Heights.jpg",
        "title": "Semi-detached home in Castle Heights",
        "alt": "Semi-detached home in Castle Heights, Ottawa, with stone, dark brick, a wood entry canopy, and garage doors, built in 2019.",
    },
    "dalhousie": {
        "file": "24_Heritage_Restoration__7C_Dalhousie.jpg",
        "title": "Heritage building restoration in Dalhousie",
        "alt": "Corner brick heritage building in Dalhousie, Ottawa, wrapped in scaffolding during a 2019 restoration.",
    },
    "orleans-exterior": {
        "file": "22_Commercial_Development__7C_Orleans.jpg",
        "title": "Commercial plaza in Orléans",
        "alt": "Single-storey commercial plaza in Orléans with a pale facade, black awnings, and a landscaped parking edge, finished in 2018.",
    },
    "orleans-reception": {
        "file": "11_Interior__7C_Orleans.jpg",
        "title": "Orléans commercial reception",
        "alt": "Reception and waiting area in an Orléans commercial interior, with a grey desk, a blue chair, and a backlit spine panel.",
    },
    "orleans-hall": {
        "file": "10_Interior__7C_Orleans.jpg",
        "title": "Orléans commercial hallway",
        "alt": "Waiting area and hallway in an Orléans commercial interior, with blue chairs, grey partitions, and a wall-mounted screen.",
    },
    "new-ed-multi": {
        "file": "04_FullSizeRender.jpg",
        "title": "Multi-unit building in New Edinburgh",
        "alt": "Narrow multi-unit residential building in New Edinburgh, stone and metal cladding, photographed at dusk in 2016.",
    },
    "castle-multi": {
        "file": "16_01_Multi-Unit___Castle_Heights.jpg",
        "title": "Multi-unit building in Castle Heights",
        "alt": "Four-storey multi-unit residential building in Castle Heights, Ottawa, with recessed balconies and metal cladding, photographed in snow in 2015.",
    },
    "vanier": {
        "file": "20_Custom_Semi-Detach__7C_Ottawa.jpg",
        "title": "Semi-detached homes in Vanier North",
        "alt": "Pair of semi-detached homes at night in Vanier North, Ottawa, with stone, red brick, and two garage doors, built in 2013.",
    },
    "rideau-living": {
        "file": "07_virtual-tour-42535-25.jpg",
        "title": "Rideau Gardens addition living space",
        "alt": "Open living space in a Rideau Gardens addition, with wide hardwood floors and black-framed sliding doors to a deck, 2009.",
    },
    "rideau-stair": {
        "file": "05_virtual-tour-42535-08.jpg",
        "title": "Rideau Gardens stair",
        "alt": "Open-riser staircase with wood treads and a black steel and glass rail in a Rideau Gardens home addition.",
    },
    "rideau-loft": {
        "file": "06_virtual-tour-42535-40.jpg",
        "title": "Rideau Gardens upper landing",
        "alt": "Upper landing in a Rideau Gardens addition, with a built-in desk under a large window and a glass guardrail.",
    },
    "rooftop-lounge": {
        "file": "14_04_IMG_0496_JPG.jpg",
        "title": "New Edinburgh rooftop lounge",
        "alt": "Rooftop lounge in New Edinburgh at dusk, with a fire pit, Adirondack chairs, a sofa, and a glazed pavilion.",
    },
    "rooftop-dining": {
        "file": "15_03_IMG_0498_JPG.jpg",
        "title": "New Edinburgh rooftop dining deck",
        "alt": "Rooftop dining deck in New Edinburgh at dusk, with string lights, a picnic table, lounge chairs, a hot tub, and a grill.",
    },
    "interior-kitchen": {
        "file": "08_virtual-tour-290211-08.jpg",
        "title": "Condo kitchen with a stone island",
        "alt": "White condo kitchen with a stone waterfall island, double wall ovens, and slim pendant lights.",
    },
    "interior-living": {
        "file": "09_virtual-tour-290211-02.jpg",
        "title": "Condo living room with a fireplace",
        "alt": "Unfurnished living room with pale wood floors, a stone fireplace wall, and sliding doors to a balcony.",
    },
    "living-room": {
        "file": "13_05_IMG_8005_jpg.jpg",
        "title": "Furnished residential living room",
        "alt": "Furnished living room with a grey sectional, a white coffee table, a fireplace, and light wood floors.",
    },
    "steel": {
        "file": "17_Steel_Building_Construction.png",
        "title": "Building under construction in green sheathing",
        "alt": "Two-storey building under construction, wrapped in green sheathing, beside a steel industrial bay.",
    },
    "basement-lounge": {
        "file": "33_Basement_lounge.jpg",
        "title": "Basement lounge",
        "alt": "Basement lounge with navy walls, a lit gold ceiling inset, two tan leather sofas, a black hexagon-tile coffee table, and a row of framed portraits.",
    },
    "framed-floor": {
        "file": "34_Framed_floor_with_I-joists.jpg",
        "title": "Open framed floor with I-joists",
        "alt": "Open framed floor under construction, with I-joist ceiling framing, steel posts, and a row of window openings along the far wall.",
    },
    "cedar-cladding": {
        "file": "35_Cedar_and_metal_cladding.jpg",
        "title": "Cedar and metal cladding",
        "alt": "Looking up the corner of a multi-storey building under construction, with cedar cladding, grey metal siding, weather wrap, and red scaffold rails against a blue sky.",
    },
    "wrapped-building-sunset": {
        "file": "36_Building_in_wrap_at_sunset.jpg",
        "title": "Building in wrap at sunset",
        "alt": "Multi-storey building wrapped for weather during construction, with a lift at the upper floors and a blue hoarding at street level, at sunset in winter.",
    },
    "green-wrap": {
        "file": "37_Green_wrapped_two-storey.jpg",
        "title": "Green-wrapped two-storey building",
        "alt": "Two-storey building framed and wrapped in bright green weather barrier at golden hour, with traffic cones along the site edge.",
    },
    "brick-stone-snow": {
        "file": "38_Brick_and_stone_four-storey_in_snow.jpg",
        "title": "Brick and stone four-storey in snow",
        "alt": "Four-storey brick and stone building with lit windows at dusk, beside a snowbank on a quiet Ottawa street.",
    },
    "twin-brick": {
        "file": "39_Twin_brick_three-storey_pair.jpg",
        "title": "Twin brick three-storey buildings",
        "alt": "Pair of matching three-storey brick buildings with lit windows at dusk, seen from across the street.",
    },
    "vessel-sink-bath": {
        "file": "40_Bathroom_with_vessel_sink.jpg",
        "title": "Bathroom with vessel sink",
        "alt": "Bathroom with a white vessel sink on a granite counter, a dark vanity, brown wall tile, and pendant lights.",
    },
    "sunroom": {
        "file": "41_Sunroom_with_cedar_screen.jpg",
        "title": "Sunroom with cedar screen",
        "alt": "Sunroom with a leather sling chair in strong sunlight, wood floors, large windows, and a cedar slat privacy screen.",
    },
    "gold-bath": {
        "file": "42_Black_and_gold_bathroom.jpg",
        "title": "Black and gold bathroom",
        "alt": "Bathroom with a black double vanity, two white vessel sinks, gold fixtures, tall vertical light bars, and a freestanding tub.",
    },
    "maple-stairs": {
        "file": "43_Floating_maple_stairs.jpg",
        "title": "Floating maple stairs",
        "alt": "Light maple staircase with open risers and metal balusters, with a bright hallway and kitchen beyond.",
    },
    "modern-dusk": {
        "file": "44_Modern_three-storey_at_dusk.jpg",
        "title": "Modern three-storey at dusk",
        "alt": "Modern three-storey home at dusk with glass balconies, lit windows, and a paved parking court.",
    },
    "footing-pour": {
        "file": "45_Footing_pour_with_pump_truck.jpg",
        "title": "Footing pour with a pump truck",
        "alt": "Concrete footing pour on a wooded site, with a pump truck and boom reaching over the formed footings on bare ground under a clear blue sky.",
    },
    "bungalow-wrap": {
        "file": "47_Bungalow_wrapped_under_open_trusses.jpg",
        "title": "Bungalow wrapped under open trusses",
        "alt": "Bungalow under construction with stone veneer on the lower wall, printed weather wrap above, a stucco section, and open roof trusses at the eaves.",
    },
    "old-house-stripped": {
        "file": "48_Old_house_stripped_back.jpg",
        "title": "Old house stripped back for renovation",
        "alt": "Old two-storey house stripped back to its frame during a renovation, with a new plywood subfloor in the foreground.",
    },
    "basement-waterproofing": {
        "file": "49_Basement_waterproofing.jpg",
        "title": "Basement during waterproofing",
        "alt": "Basement during waterproofing, with black dimple membrane on the walls, a gravel floor, exposed floor framing, and steel posts.",
    },
    "brick-commercial": {
        "file": "51_Brick_commercial_building.jpg",
        "title": "Brick commercial building",
        "alt": "Finished two-storey brick commercial building with large black-framed storefront windows and shop signs, with snow on the ground.",
    },
    "g-hintonburg": {
        "file": "gallery-tone-hintonburg.jpg",
        "title": "hintonburg",
        "alt": "",
    },
    "g-westboro": {
        "file": "gallery-tone-westboro.jpg",
        "title": "westboro",
        "alt": "",
    },
    "g-new-edinburgh-roof": {
        "file": "gallery-tone-new-edinburgh-roof.jpg",
        "title": "new-edinburgh-roof",
        "alt": "",
    },
    "g-heritage-ncc": {
        "file": "gallery-tone-heritage-ncc.jpg",
        "title": "heritage-ncc",
        "alt": "",
    },
    "g-beechwood": {
        "file": "gallery-tone-beechwood.jpg",
        "title": "beechwood",
        "alt": "",
    },
    "g-beacon": {
        "file": "gallery-tone-beacon.jpg",
        "title": "beacon",
        "alt": "",
    },
    "g-navan": {
        "file": "gallery-tone-navan.jpg",
        "title": "navan",
        "alt": "",
    },
    "g-castle-semi": {
        "file": "gallery-tone-castle-semi.jpg",
        "title": "castle-semi",
        "alt": "",
    },
    "g-dalhousie": {
        "file": "gallery-tone-dalhousie.jpg",
        "title": "dalhousie",
        "alt": "",
    },
    "g-orleans": {
        "file": "gallery-tone-orleans.jpg",
        "title": "orleans",
        "alt": "",
    },
    "g-new-ed-multi": {
        "file": "gallery-tone-new-ed-multi.jpg",
        "title": "new-ed-multi",
        "alt": "",
    },
    "g-castle-multi": {
        "file": "gallery-tone-castle-multi.jpg",
        "title": "castle-multi",
        "alt": "",
    },
    "g-vanier": {
        "file": "gallery-tone-vanier.jpg",
        "title": "vanier",
        "alt": "",
    },
    "g-rideau": {
        "file": "gallery-tone-rideau.jpg",
        "title": "rideau",
        "alt": "",
    },
    "g-residential-interior": {
        "file": "gallery-tone-residential-interior.jpg",
        "title": "residential-interior",
        "alt": "",
    },
    "g-living-room": {
        "file": "gallery-tone-living-room.jpg",
        "title": "living-room",
        "alt": "",
    },
    "g-basement-lounge": {
        "file": "gallery-tone-basement-lounge.jpg",
        "title": "basement-lounge",
        "alt": "",
    },
    "g-framed-floor": {
        "file": "gallery-tone-framed-floor.jpg",
        "title": "framed-floor",
        "alt": "",
    },
    "g-cedar-cladding": {
        "file": "gallery-tone-cedar-cladding.jpg",
        "title": "cedar-cladding",
        "alt": "",
    },
    "g-wrapped-building-sunset": {
        "file": "gallery-tone-wrapped-building-sunset.jpg",
        "title": "wrapped-building-sunset",
        "alt": "",
    },
    "g-green-wrap": {
        "file": "gallery-tone-green-wrap.jpg",
        "title": "green-wrap",
        "alt": "",
    },
    "g-brick-stone-snow": {
        "file": "gallery-tone-brick-stone-snow.jpg",
        "title": "brick-stone-snow",
        "alt": "",
    },
    "g-twin-brick": {
        "file": "gallery-tone-twin-brick.jpg",
        "title": "twin-brick",
        "alt": "",
    },
    "g-vessel-sink-bath": {
        "file": "gallery-tone-vessel-sink-bath.jpg",
        "title": "vessel-sink-bath",
        "alt": "",
    },
    "g-sunroom": {
        "file": "gallery-tone-sunroom.jpg",
        "title": "sunroom",
        "alt": "",
    },
    "g-gold-bath": {
        "file": "gallery-tone-gold-bath.jpg",
        "title": "gold-bath",
        "alt": "",
    },
    "g-maple-stairs": {
        "file": "gallery-tone-maple-stairs.jpg",
        "title": "maple-stairs",
        "alt": "",
    },
    "g-modern-dusk": {
        "file": "gallery-tone-modern-dusk.jpg",
        "title": "modern-dusk",
        "alt": "",
    },
    "g-footing-pour": {
        "file": "gallery-tone-footing-pour.jpg",
        "title": "footing-pour",
        "alt": "",
    },
    "g-old-house-stripped": {
        "file": "gallery-tone-old-house-stripped.jpg",
        "title": "old-house-stripped",
        "alt": "",
    },
    "g-basement-waterproofing": {
        "file": "gallery-tone-basement-waterproofing.jpg",
        "title": "basement-waterproofing",
        "alt": "",
    },
    "g-brick-commercial": {
        "file": "gallery-tone-brick-commercial.jpg",
        "title": "brick-commercial",
        "alt": "",
    },
    "forward-rendering": {
        "file": "forward-01-rendering-front.jpg",
        "title": "Rendering of the 10-unit low-rise on Forward Avenue in Hintonburg",
        "alt": "Architectural rendering of the front of the three-storey, 10-unit apartment building on Forward Avenue in Hintonburg, Ottawa, with light panels, dark vertical siding and large windows.",
    },
    "forward-framing": {
        "file": "forward-02-framing.jpg",
        "title": "Framing of the 10-unit low-rise in Hintonburg",
        "alt": "The 10-unit low-rise in Hintonburg during framing, with wood frame walls and a plywood sheathed upper floor above the concrete foundation.",
    },
    "forward-exterior": {
        "file": "forward-04-finished-exterior.jpg",
        "title": "Finished front exterior of 183 Forward Avenue in Hintonburg",
        "alt": "Finished front exterior of the 10-unit low-rise at 183 Forward Avenue in Hintonburg, with light and grey panels, dark vertical siding, a glazed entrance and cedar shrubs along the front.",
    },
    "forward-lobby": {
        "file": "forward-05-finished-lobby.jpg",
        "title": "Finished lobby and stair at 183 Forward Avenue",
        "alt": "Finished lobby and stair at 183 Forward Avenue in Hintonburg, with a glass and wood rail, a wall of vertical wood slats and a stone accent wall.",
    },
    "forward-kitchen": {
        "file": "forward-06-finished-kitchen.jpg",
        "title": "Finished kitchen and living area at 183 Forward Avenue",
        "alt": "Finished open-concept kitchen and living area in a suite at 183 Forward Avenue in Hintonburg, with a white island, grey lower cabinets and large windows.",
    },
    "yves": {
        "file": "26_Yves_Eggleston.jpg",
        "title": "Yves Eggleston",
        "alt": "Yves Eggleston, owner of Blueprint Construction Services in Ottawa.",
    },
}

STEMS = {
    "hintonburg": "hintonburg-10-unit-low-rise",
    "westboro": "westboro-semi-rendering",
    "heritage-ncc": "ncc-heritage-stone-house",
    "beechwood-living": "beechwood-semi-living-room",
    "beechwood-exterior": "beechwood-semi-exterior",
    "beechwood-kitchen": "beechwood-semi-kitchen",
    "beechwood-bath": "beechwood-semi-bathroom",
    "beechwood-stair": "beechwood-semi-staircase",
    "beacon": "beacon-lite-commercial-building",
    "navan": "navan-custom-home",
    "castle-semi": "castle-heights-semi",
    "dalhousie": "dalhousie-heritage-restoration",
    "orleans-exterior": "orleans-commercial-plaza",
    "orleans-reception": "orleans-commercial-reception",
    "orleans-hall": "orleans-commercial-hallway",
    "new-ed-multi": "new-edinburgh-multi-unit",
    "castle-multi": "castle-heights-multi-unit",
    "vanier": "vanier-north-semi",
    "rideau-living": "rideau-gardens-living-space",
    "rideau-stair": "rideau-gardens-staircase",
    "rideau-loft": "rideau-gardens-upper-landing",
    "rooftop-lounge": "new-edinburgh-rooftop-lounge",
    "rooftop-dining": "new-edinburgh-rooftop-dining",
    "interior-kitchen": "residential-kitchen-stone-island",
    "interior-living": "residential-living-fireplace",
    "living-room": "furnished-living-room",
    "steel": "building-under-construction",
    "basement-lounge": "basement-lounge",
    "framed-floor": "framed-floor",
    "cedar-cladding": "cedar-cladding",
    "wrapped-building-sunset": "wrapped-building-sunset",
    "green-wrap": "green-wrap",
    "brick-stone-snow": "brick-stone-snow",
    "twin-brick": "twin-brick",
    "vessel-sink-bath": "vessel-sink-bath",
    "sunroom": "sunroom",
    "gold-bath": "gold-bath",
    "maple-stairs": "maple-stairs",
    "modern-dusk": "modern-dusk",
    "footing-pour": "footing-pour",
    "bungalow-wrap": "bungalow-wrap",
    "old-house-stripped": "old-house-stripped",
    "basement-waterproofing": "basement-waterproofing",
    "brick-commercial": "brick-commercial",
    "g-hintonburg": "gallery-hintonburg",
    "g-westboro": "gallery-westboro",
    "g-new-edinburgh-roof": "gallery-new-edinburgh-roof",
    "g-heritage-ncc": "gallery-heritage-ncc",
    "g-beechwood": "gallery-beechwood",
    "g-beacon": "gallery-beacon",
    "g-navan": "gallery-navan",
    "g-castle-semi": "gallery-castle-semi",
    "g-dalhousie": "gallery-dalhousie",
    "g-orleans": "gallery-orleans",
    "g-new-ed-multi": "gallery-new-ed-multi",
    "g-castle-multi": "gallery-castle-multi",
    "g-vanier": "gallery-vanier",
    "g-rideau": "gallery-rideau",
    "g-residential-interior": "gallery-residential-interior",
    "g-living-room": "gallery-living-room",
    "g-basement-lounge": "gallery-basement-lounge",
    "g-framed-floor": "gallery-framed-floor",
    "g-cedar-cladding": "gallery-cedar-cladding",
    "g-wrapped-building-sunset": "gallery-wrapped-building-sunset",
    "g-green-wrap": "gallery-green-wrap",
    "g-brick-stone-snow": "gallery-brick-stone-snow",
    "g-twin-brick": "gallery-twin-brick",
    "g-vessel-sink-bath": "gallery-vessel-sink-bath",
    "g-sunroom": "gallery-sunroom",
    "g-gold-bath": "gallery-gold-bath",
    "g-maple-stairs": "gallery-maple-stairs",
    "g-modern-dusk": "gallery-modern-dusk",
    "g-footing-pour": "gallery-footing-pour",
    "g-old-house-stripped": "gallery-old-house-stripped",
    "g-basement-waterproofing": "gallery-basement-waterproofing",
    "g-brick-commercial": "gallery-brick-commercial",
    "yves": "yves-eggleston-portrait",
    "forward-rendering": "hintonburg-forward-rendering-front",
    "forward-framing": "hintonburg-forward-framing",
    "forward-exterior": "hintonburg-forward-finished-exterior",
    "forward-lobby": "hintonburg-forward-finished-lobby",
    "forward-kitchen": "hintonburg-forward-finished-kitchen",
}

# Gallery order. slug set means a project page.
PROJECTS = [
    {
        "id": "hintonburg",
        "slug": "hintonburg-10-unit-low-rise",
        "heading": "10-unit low-rise · Hintonburg",
        "meta": "In progress · Ottawa",
        "note": "Architectural rendering of a low-rise still in progress.",
        "cover": "hintonburg",
    },
    {
        "id": "westboro",
        "slug": None,
        "heading": "Semi-detach · Westboro",
        "meta": "In progress · Ottawa",
        "note": "Architectural rendering of a semi-detached house in progress.",
        "cover": "westboro",
    },
    {
        "id": "new-edinburgh-roof",
        "slug": "rooftop-new-edinburgh",
        "heading": "Rooftop terrace · New Edinburgh",
        "meta": "Residential · Ottawa",
        "note": "A finished rooftop lounge and dining deck.",
        "cover": "rooftop-lounge",
        "kicker": "Residential · Ottawa",
        "lede": "A rooftop terrace in New Edinburgh: a lounge with a fire pit and a glazed pavilion, and a dining deck with string lights, a hot tub, and a grill.",
        "description": "Rooftop terrace in New Edinburgh by Blueprint Construction: a lounge with a fire pit and a dining deck with string lights and a hot tub.",
        "images": [("rooftop-lounge", "wide"), ("rooftop-dining", "wide")],
    },
    {
        "id": "heritage-ncc",
        "slug": None,
        "heading": "Heritage · NCC",
        "meta": "Heritage restoration · Ottawa · 2024",
        "note": "Stone house restored for the National Capital Commission.",
        "cover": "heritage-ncc",
    },
    {
        "id": "beechwood",
        "slug": "semi-detach-beechwood",
        "heading": "Semi-Detach · Beechwood",
        "meta": "Residential · Ottawa · 2022",
        "note": "A pair of semis on Beechwood, from the envelope through the interiors.",
        "cover": "beechwood-exterior",
        "kicker": "Residential · Ottawa · 2022",
        "lede": "A pair of thoughtfully finished semis on Beechwood: solid envelope, refined interiors, and the day-to-day site oversight that keeps a neighbourhood build on track.",
        "description": "Semi-detached homes on Beechwood, Ottawa, built by Blueprint Construction in 2022. Exterior, living room, kitchen, bathroom, and stair.",
        "images": [
            ("beechwood-living", "wide"),
            ("beechwood-exterior", "cell"),
            ("beechwood-kitchen", "cell"),
            ("beechwood-bath", "cell"),
            ("beechwood-stair", "cell"),
        ],
    },
    {
        "id": "beacon",
        "slug": None,
        "heading": "Commercial · Beacon Lite",
        "meta": "Commercial · Ottawa · 2021",
        "note": "A two-storey commercial building, photographed at night.",
        "cover": "beacon",
    },
    {
        "id": "navan",
        "slug": None,
        "heading": "Custom home · Navan",
        "meta": "Residential · Navan · 2020",
        "note": "A two-storey custom home in pale stone and black windows.",
        "cover": "navan",
    },
    {
        "id": "castle-semi",
        "slug": None,
        "heading": "Semi-detach · Castle Heights",
        "meta": "Residential · Ottawa · 2019",
        "note": "Stone and dark brick, with a wood canopy at the entry.",
        "cover": "castle-semi",
    },
    {
        "id": "dalhousie",
        "slug": None,
        "heading": "Heritage · Dalhousie",
        "meta": "Heritage restoration · Ottawa · 2019",
        "note": "A corner brick building during restoration, under scaffolding.",
        "cover": "dalhousie",
    },
    {
        "id": "orleans",
        "slug": "commercial-orleans",
        "heading": "Commercial development · Orléans",
        "meta": "Commercial · Ottawa · 2018",
        "note": "A single-storey plaza and two of its tenant interiors.",
        "cover": "orleans-exterior",
        "kicker": "Commercial · Ottawa · 2018",
        "lede": "A commercial plaza in Orléans, finished in 2018, with tenant interiors that include a reception desk and a waiting hallway.",
        "description": "Commercial plaza in Orléans built by Blueprint Construction in 2018, including the exterior and two tenant interiors.",
        "images": [
            ("orleans-exterior", "wide"),
            ("orleans-reception", "cell"),
            ("orleans-hall", "cell"),
        ],
    },
    {
        "id": "new-ed-multi",
        "slug": None,
        "heading": "Multi-unit · New Edinburgh",
        "meta": "Multi-unit · Ottawa · 2016",
        "note": "A narrow multi-unit building in stone and metal cladding.",
        "cover": "new-ed-multi",
    },
    {
        "id": "castle-multi",
        "slug": None,
        "heading": "Multi-unit · Castle Heights",
        "meta": "Multi-unit · Ottawa · 2015",
        "note": "A four-storey residential building with recessed balconies.",
        "cover": "castle-multi",
    },
    {
        "id": "vanier",
        "slug": None,
        "heading": "Semi-detach · Vanier North",
        "meta": "Residential · Ottawa · 2013",
        "note": "A pair of semis in stone and red brick, photographed at night.",
        "cover": "vanier",
    },
    {
        "id": "rideau",
        "slug": "rideau-gardens",
        "heading": "Addition · Rideau Gardens",
        "meta": "Residential · Ottawa · 2009",
        "note": "An addition and renovation: living space, stair, and an upper landing.",
        "cover": "rideau-living",
        "kicker": "Residential · Ottawa · 2009",
        "lede": "An addition and renovation in Rideau Gardens from 2009: an open living space opening to a deck, a new stair, and an upper landing with a built-in desk.",
        "description": "Home addition and renovation in Rideau Gardens, Ottawa, by Blueprint Construction in 2009. Living space, staircase, and upper landing.",
        "images": [
            ("rideau-living", "wide"),
            ("rideau-stair", "cell"),
            ("rideau-loft", "cell"),
        ],
    },
    {
        "id": "residential-interior",
        "slug": "residential-interior",
        "heading": "Luxury condo building",
        "meta": "Condo · Ottawa",
        "note": "A white kitchen and an open living room from one of the suites.",
        "cover": "interior-kitchen",
        "kicker": "Condo",
        "lede": "A luxury condo suite: a white kitchen with a stone island, and an open living room with a fireplace and doors to a balcony.",
        "description": "Luxury condo building by Blueprint Construction: a white kitchen with a stone island and an open living room with a fireplace.",
        "images": [("interior-kitchen", "wide"), ("interior-living", "wide")],
    },
    {
        "id": "living-room",
        "slug": None,
        "heading": "Residential living room",
        "meta": "Residential · Ottawa",
        "note": "A furnished living room with a fireplace and light wood floors.",
        "cover": "living-room",
    },
]


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def url_for(depth: int, target: str) -> str:
    prefix = "../" * depth
    if target == "home":
        return prefix or "./"
    return f"{prefix}{target}/"


def asset(depth: int, path: str) -> str:
    return f"{'../' * depth}{path}"


def encode_one(task: tuple) -> dict:
    image_id, src, widths = task
    im = Image.open(src).convert("RGB")
    ow, oh = im.size
    made = {"avif": [], "webp": [], "jpg": []}
    for width in widths:
        if width > ow:
            continue
        height = round(oh * (width / ow))
        frame = im if width == ow else im.resize((width, height), Image.Resampling.LANCZOS)
        stem = IMG_OUT / f"{STEMS.get(image_id, image_id)}-{width}"
        png = stem.with_suffix(".tmp.png")
        frame.save(png, format="PNG", optimize=True)
        jpg = stem.with_suffix(".jpg")
        webp = stem.with_suffix(".webp")
        avif = stem.with_suffix(".avif")
        frame.save(jpg, format="JPEG", quality=76, optimize=True, progressive=True, subsampling=2)
        subprocess.run(
            ["cwebp", "-quiet", "-q", "74", "-m", "4", str(png), "-o", str(webp)],
            check=True,
        )
        subprocess.run(
            [
                "avifenc",
                "-s",
                "6",
                "--min",
                "26",
                "--max",
                "36",
                "-a",
                "cq-level=30",
                str(png),
                str(avif),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        png.unlink()
        rel_base = f"assets/img/{STEMS.get(image_id, image_id)}-{width}"
        made["jpg"].append((width, f"{rel_base}.jpg"))
        made["webp"].append((width, f"{rel_base}.webp"))
        made["avif"].append((width, f"{rel_base}.avif"))
    return {"id": image_id, "width": ow, "height": oh, "variants": made}


HERO_PHOTO_SIZES = "(max-width: 700px) calc(100vw - 32px), (max-width: 1023px) calc(100vw - 48px), (max-width: 1168px) 38vw, 420px"


def hero_photo(images: dict, image_id: str, depth: int) -> str:
    return f'<figure class="hero-split-photo">{picture(images[image_id], depth, HERO_PHOTO_SIZES, eager=True)}</figure>'


def hero_wireframe() -> str:
    # Geometric construction drawing for the Services hero. Decorative only.
    svg = (FOOTER_ART_DIR / "services-sketch.svg").read_text().strip()
    return f'<div class="hero-split-art" aria-hidden="true">{svg}</div>'


def related_block(items: list[tuple[str, str, str]]) -> str:
    rows = "\n".join(
        "        <li>"
        f'<a href="{href}">'
        f'<span class="related-title">{esc(title)}</span>'
        f'<span class="related-desc">{esc(desc)}</span>'
        "</a></li>"
        for href, title, desc in items
    )
    return (
        '      <nav class="related" aria-label="Related">\n'
        '        <h2 class="related-heading">Related</h2>\n'
        '        <ul class="related-list">\n'
        f"{rows}\n"
        "        </ul>\n"
        "      </nav>"
    )


def picture(image: dict, depth: int, sizes: str, eager: bool = False) -> str:
    prefix = "../" * depth

    def srcset(fmt: str) -> str:
        return ", ".join(f"{prefix}{path} {width}w" for width, path in image["variants"][fmt])

    jpgs = image["variants"]["jpg"]
    # A mid-size JPEG is the fallback src for browsers without srcset.
    fallback = jpgs[min(1, len(jpgs) - 1)][1]
    loading = "eager" if eager else "lazy"
    fetch = ' fetchpriority="high"' if eager else ""
    alt = esc(image["alt"])
    return (
        "<picture>"
        f'<source type="image/avif" srcset="{srcset("avif")}" sizes="{sizes}">'
        f'<source type="image/webp" srcset="{srcset("webp")}" sizes="{sizes}">'
        f'<img src="{prefix}{fallback}" srcset="{srcset("jpg")}" sizes="{sizes}" '
        f'alt="{alt}" width="{image["width"]}" height="{image["height"]}" '
        f'loading="{loading}" decoding="async"{fetch}>'
        "</picture>"
    )


def heading_html(text: str) -> str:
    """Keep the place name with the dot so it does not sit alone."""
    if " · " in text:
        left, right = text.split(" · ", 1)
        return f"{esc(left)}&nbsp;· {esc(right)}"
    return esc(text)


PHONE_LD = "+1-613-262-2442"
GOOGLE_PROFILE = "https://share.google/w80ayDMNAZxsPVIyC"


def org_payload() -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "GeneralContractor",
        "@id": f"{ORIGIN}/#business",
        "name": "Blueprint Construction Services",
        "description": (
            "Ottawa construction project management and general contracting since 2005. Owner Yves "
            "Eggleston plans and manages residential, multi-unit and commercial projects from "
            "feasibility and permits to handover, and helps recover stalled builds."
        ),
        "url": ORIGIN,
        "logo": f"{ORIGIN}/assets/logo.png",
        "image": f"{ORIGIN}/assets/logo.png",
        "email": EMAIL,
        "telephone": PHONE_LD,
        "foundingDate": "2005",
        "founder": {"@type": "Person", "name": "Yves Eggleston"},
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Ottawa",
            "addressRegion": "ON",
            "addressCountry": "CA",
        },
        "areaServed": [
            {"@type": "City", "name": "Ottawa"},
            {"@type": "AdministrativeArea", "name": "Ottawa and surrounding area"},
        ],
        "sameAs": [GOOGLE_PROFILE],
        "hasOfferCatalog": {
            "@type": "OfferCatalog",
            "name": "Construction services",
            "itemListElement": [
                {"@type": "Offer", "itemOffered": {"@type": "Service", "name": name}}
                for name in (
                    "Construction project management",
                    "Planning, feasibility and permits",
                    "Residential builds and additions",
                    "Multi-unit and infill buildings",
                    "Commercial construction and fit-outs",
                    "Basements and underpinning",
                    "Heritage restoration",
                    "Project recovery for stalled builds",
                )
            ],
        },
    }


def org_jsonld() -> str:
    return json.dumps(org_payload(), ensure_ascii=False, separators=(",", ":"))


def chrome(depth: int, current: str) -> str:
    home = url_for(depth, "home")
    gallery = url_for(depth, "gallery")
    contact = url_for(depth, "contact")

    def item(href: str, label: str, key: str) -> str:
        current_attr = ' aria-current="page"' if current == key else ""
        return f'<a href="{href}"{current_attr}>{label}</a>'

    track = url_for(depth, "project-recovery")
    track_current = ' aria-current="page"' if current == "track" else ""
    # Full name stays the accessible name. On the phone nav the visible label is Recovery.
    track_item = (
        f'<a href="{track}"{track_current} aria-label="Project Recovery">'
        f'<span class="nav-project">Project </span>Recovery</a>'
    )
    logo = asset(depth, "assets/logo.png")
    return f"""<a class="skip" href="#content">Skip to content</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="logo" href="{home}"><img src="{logo}" alt="Blueprint Construction Services" width="773" height="302"></a>
    <nav class="nav" aria-label="Primary">
      {item(home, "Home", "home")}
      {item(url_for(depth, "services"), "Services", "services")}
      {item(gallery, "Gallery", "projects")}
      {track_item}
      {item(contact, "Contact", "contact")}
    </nav>
  </div>
</header>"""


def footer(depth: int) -> str:
    return f"""<footer class="site-footer">
  <div class="wrap footer-bar">
    <div class="footer-id">Blueprint Construction Services · Building since 2005</div>
  </div>
</footer>"""


def lightbox_tag(depth: int) -> str:
    return f'<script src="{asset(depth, "assets/lightbox.js")}"></script>'


def zoomable(image: dict, depth: int, sizes: str, eager: bool = False, figure_class: str = "") -> str:
    full = image["variants"]["jpg"][-1][1]
    cls = f' class="{figure_class}"' if figure_class else ""
    return (
        f"<figure{cls}>"
        f'<button type="button" class="zoom" data-full="{esc(asset(depth, full))}">'
        f"{picture(image, depth, sizes, eager=eager)}"
        "</button></figure>"
    )


def icon_links(depth: int) -> str:
    return "\n".join(
        [
            f'<link rel="icon" href="{asset(depth, "favicon.svg")}" type="image/svg+xml">',
            f'<link rel="icon" href="{asset(depth, "favicon.ico")}" sizes="16x16 32x32 48x48">',
            f'<link rel="apple-touch-icon" href="{asset(depth, "apple-touch-icon.png")}" sizes="180x180">',
        ]
    )


def head(
    *,
    depth: int,
    title: str,
    description: str,
    canonical_path: str,
    og_image: dict,
    og_type: str = "website",
    noindex: bool = False,
    jsonld: str | None = None,
) -> str:
    if jsonld is None:
        jsonld = org_jsonld()
    canonical = ORIGIN + canonical_path
    jpg = og_image["variants"]["jpg"][-1][1]
    og_url = f"{ORIGIN}/{jpg}"
    robots = "noindex, follow" if noindex else "index, follow"
    preload = "\n".join(
        [
            f'<link rel="preload" href="{asset(depth, "assets/fonts/libre-baskerville-700.woff2")}" as="font" type="font/woff2" crossorigin>',
            f'<link rel="preload" href="{asset(depth, "assets/fonts/source-sans-3-400.woff2")}" as="font" type="font/woff2" crossorigin>',
        ]
    )
    ld = f'\n<script type="application/ld+json">{jsonld}</script>' if jsonld else ""
    verification = (
        '\n<meta name="google-site-verification" content="Xv-lHPkfTRGaFG7mP4c1S8lE4lHom6mED25lzqU74e4" />'
        if canonical_path == "/"
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">{verification}
<link rel="canonical" href="{canonical}">
<meta name="robots" content="{robots}">
<meta property="og:site_name" content="Blueprint Construction">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:type" content="{og_type}">
<meta property="og:image" content="{og_url}">
<meta property="og:image:alt" content="{esc(og_image["alt"])}">
<meta property="og:image:width" content="{og_image["width"]}">
<meta property="og:image:height" content="{og_image["height"]}">
<meta property="og:locale" content="en_CA">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{og_url}">
<meta name="twitter:image:alt" content="{esc(og_image["alt"])}">
<meta name="theme-color" content="#F5F0E6">
{icon_links(depth)}
{preload}
<link rel="stylesheet" href="{asset(depth, "assets/styles.css")}">{ld}
</head>"""


def signoff() -> str:
    return (
        f'<p class="cta-signoff">Blueprint Construction Services&nbsp;· '
        f'Building since 2005<span class="signoff-mail"><span class="signoff-sep">&nbsp;· </span>'
        f'<a href="{MAILTO}">{EMAIL}</a></span></p>'
    )


FOOTER_ART_DIR = SRC / "footer-art"


def footer_art(name: str, depth: int) -> str:
    # One decorative drawing per page type. Hidden from assistive tech, no raster images.
    svg = (FOOTER_ART_DIR / f"{name}.svg").read_text().strip()
    return (
        f'\n    <div class="cta-art" aria-hidden="true">{svg}</div>'
        f'\n    <script src="{asset(depth, "assets/footer-anim.js")}" defer></script>'
    )


def cta(art: str, depth: int) -> str:
    return f"""<section class="cta-band cta-fold">
  <div class="wrap">
    <h2>Every successful project starts with an honest&nbsp;conversation.</h2>
    <p>Let’s see if I’m the right fit.</p>
    <a class="btn" href="{MAILTO}" target="_blank" rel="noopener noreferrer">Start a conversation</a>
    {signoff()}{footer_art(art, depth)}
  </div>
</section>"""


def close_band(art: str | None, depth: int, extra_class: str = "") -> str:
    drawing = footer_art(art, depth) if art else ""
    classes = "cta-band cta-close cta-fold" + (f" {extra_class}" if extra_class else "")
    return f"""<section class="{classes}" aria-label="About Blueprint">
  <div class="wrap">
    {signoff()}{drawing}
  </div>
</section>"""


def render_slideshow(images: dict, depth: int) -> str:
    specs = [
        ("vanier", "gallery/#vanier"),
        ("beechwood-living", "gallery/semi-detach-beechwood/"),
        ("beechwood-exterior", "gallery/semi-detach-beechwood/"),
        ("heritage-ncc", "gallery/#heritage-ncc"),
        ("rooftop-lounge", "gallery/rooftop-new-edinburgh/"),
        ("orleans-exterior", "gallery/commercial-orleans/"),
        ("beacon", "gallery/#beacon"),
        ("dalhousie", "gallery/#dalhousie"),
        ("new-ed-multi", "gallery/#new-ed-multi"),
    ]
    payload = []
    for image_id, href in specs:
        image = images[image_id]
        src = asset(depth, image["variants"]["jpg"][-1][1])
        avif = asset(depth, image["variants"]["avif"][-1][1])
        payload.append({"src": src, "avif": avif, "alt": image["alt"], "href": href})
    first = payload[0]
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    return f"""<section class="section" data-slideshow tabindex="0" aria-roledescription="carousel" aria-label="Selected work">
  <div class="wrap">
    <div class="slide-frame">
      <a class="slide-link" href="{esc(first["href"])}">
        <picture><source type="image/avif" srcset="{esc(first["avif"])}"><img class="slide-photo is-active" src="{esc(first["src"])}" alt="{esc(first["alt"])}" width="1500" height="1000" decoding="async"></picture>
        <picture><source type="image/avif" srcset="{esc(first["avif"])}"><img class="slide-photo" src="{esc(first["src"])}" alt="{esc(first["alt"])}" aria-hidden="true" width="1500" height="1000" decoding="async"></picture>
      </a>
      <button type="button" class="slide-btn slide-prev" aria-label="Previous photo"><span aria-hidden="true">&#8249;</span></button>
      <button type="button" class="slide-btn slide-next" aria-label="Next photo"><span aria-hidden="true">&#8250;</span></button>
    </div>
    <script type="application/json" id="slide-data">{data}</script>
  </div>
</section>
<script src="{asset(depth, "assets/slideshow.js")}"></script>"""


def render_reviews() -> str:
    quotes = [
        (
            "Throughout the build, Yves coordinated the trades and contractors effectively and kept everything moving smoothly. … we are extremely happy with our new custom home.",
            "Brian E.",
            "custom home",
        ),
        (
            "He demonstrated integrity and trustworthiness at every stage of the project, qualities that are invaluable in construction.",
            "Pierre L.",
            "infill semi-detached build",
        ),
        (
            "After a year of working very closely with Yves on a number of large projects, we can say with confidence that he is 100% trustworthy, always professional, and delivers top quality product.",
            "Michelle V.",
            "multiple projects",
        ),
    ]
    cards = []
    for quote, name, kind in quotes:
        cards.append(
            "<figure class=\"review-card\">"
            f"<blockquote><p>{esc(quote)}</p></blockquote>"
            "<figcaption>"
            f"<span class=\"review-name\">{esc(name)}</span>"
            f"<span class=\"review-kind\">{esc(kind)}</span>"
            "</figcaption>"
            "</figure>"
        )
    link = "https://www.google.com/maps?cid=9445139106874514141"
    return f"""<section class="section" aria-labelledby="reviews-title">
  <div class="wrap">
    <p class="eyebrow">Google reviews</p>
    <h2 id="reviews-title" class="section-title">What clients say</h2>
    <p class="review-rating"><span class="stars" role="img" aria-label="5 out of 5 stars">★★★★★</span><span class="google-g" aria-hidden="true"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="24" height="24"><path fill="#FFC107" d="M43.611 20.083H42V20H24v8h11.303c-1.649 4.657-6.08 8-11.303 8-6.627 0-12-5.373-12-12s5.373-12 12-12c3.059 0 5.842 1.154 7.961 3.039l5.657-5.657C34.046 6.053 29.268 4 24 4 12.955 4 4 12.955 4 24s8.955 20 20 20 20-8.955 20-20c0-1.341-.138-2.65-.389-3.917z"/><path fill="#FF3D00" d="M6.306 14.691l6.571 4.819C14.655 15.108 18.961 12 24 12c3.059 0 5.842 1.154 7.961 3.039l5.657-5.657C34.046 6.053 29.268 4 24 4 16.318 4 9.656 8.337 6.306 14.691z"/><path fill="#4CAF50" d="M24 44c5.166 0 9.86-1.977 13.409-5.192l-6.19-5.238A11.91 11.91 0 0 1 24 36c-5.202 0-9.619-3.317-11.283-7.946l-6.522 5.025C9.505 39.556 16.227 44 24 44z"/><path fill="#1976D2" d="M43.611 20.083H42V20H24v8h11.303a12.04 12.04 0 0 1-4.087 5.571l.003-.002 6.19 5.238C36.971 39.205 44 34 44 24c0-1.341-.138-2.65-.389-3.917z"/></svg></span> 5.0 stars from 19 Google reviews</p>
    <div class="review-grid">
      {"".join(cards)}
    </div>
    <p class="review-more"><a href="{link}" target="_blank" rel="noopener">Read all reviews on Google</a></p>
  </div>
</section>"""


def render_home(images: dict) -> str:
    title = "Blueprint Construction Services | Ottawa Project Management"
    description = (
        "I plan and manage residential, multi-unit and commercial projects in Ottawa, "
        "from feasibility and permits to the build and stalled projects."
    )
    depth = 0
    body = f"""{chrome(depth, "home")}
<main id="content">
  <section class="hero">
    <div class="wrap">
      <p class="hero-kicker">Building since 2005</p>
      <h1>Built on transparency. Driven by integrity.</h1>
    </div>
  </section>

  {render_slideshow(images, depth)}

  <section class="section">
    <div class="wrap about">
      <figure class="portrait">{picture(images["yves"], depth, "(max-width: 699px) 160px, 224px")}</figure>
      <div class="prose">
        <p class="eyebrow">About</p>
        <h2 class="section-title">Hi, I’m Yves&nbsp;Eggleston</h2>
        <p>Whether it’s a home, a multi-unit building or a commercial space, I manage the whole project, including permits, engineering, City approvals and the trades.</p>
        <p>My journey in construction began in <strong>2005</strong>. I only take on a limited number of projects at a time and by staying small, I can focus on your project. I’m on-site in person to keep an eye on every detail, making sure what’s behind the walls is just as solid as what you see on the outside.</p>
        <p>Everything is out in the open. I share receipts, discounts, and quotes with you directly. Costs are billed at cost, with no hidden markups.</p>
        <p>I’ve lived in Ottawa my whole life. I’m a proud husband and a father of two, and I treat every project with the same care I’d put into my own home.</p>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="wrap about consistency">
      <div class="consistency-head">
        <p class="eyebrow">A reputation built on staying put</p>
        <h2 class="section-title">20 years<br class="hb">of consistency.</h2>
      </div>
      <div class="prose">
        <p>I have been building in Ottawa since 2005. I finish what I start. When an issue comes up, I sort it out directly with owners. I have had the same email address for over 20 years.</p>
        <p>Not every project goes exactly to plan. I stay until it’s done. Most of my jobs have come by word of mouth. No lawn signs, no social media. The finished homes speak for themselves.</p>
      </div>
    </div>
  </section>

  <section class="section process">
    <div class="wrap">
      <h2 class="section-title">How I work</h2>
      <p class="section-intro measure">An adaptable process. Step in for a roadblock, or manage the whole job.</p>
      <ol>
        <li><h3>Feasibility</h3><p>An honest first look at your site, budget and goals. It could be a new build, a large repair or a project that needs to get back on track.</p></li>
        <li><h3>Design &amp; permits</h3><p>I coordinate the designer and engineers so the drawings fit your budget and can actually be built. I take care of permits with the City and catch problems on paper, while they’re still easy to fix.</p></li>
        <li><h3>A working budget</h3><p>As the design wraps up, I gather real quotes from the trades. Then I put together a final budget you can rely on before anything gets built.</p><p class="step-link"><a href="open-book-cost-plus/">Open book, cost plus construction</a></p></li>
        <li><h3>Build &amp; timeline</h3><p>I run the site day to day, from trades and inspections to suppliers, and keep a timeline you can plan around.</p></li>
        <li><h3>After-care</h3><p>Small things come up after handover. That’s normal, and I’m still a phone call away to sort them out.</p></li>
        <li><h3>Financing</h3><p>Private lending can be a tough world to navigate. I know how it works, and I’m on your side to help you negotiate fair terms and avoid surprises.</p><p class="step-link"><a href="investment-builds/">Investment builds and private financing</a></p></li>
      </ol>
    </div>
  </section>

  {render_reviews()}

  {cta("folded", depth)}
</main>"""
    return head(
        depth=depth,
        title=title,
        description=description,
        canonical_path="/",
        og_image=images["beechwood-living"],
    ) + f"\n<body>\n{body}\n</body>\n</html>\n"


def project_photo_ids(project: dict) -> list[str]:
    if project.get("images"):
        return [image_id for image_id, _role in project["images"]]
    return [project["cover"]]


# Gallery mosaic, in grid order. The key is a project id or, for photos
# without a project page, an image id. Captions are shown exactly as written.
# (key, shape, caption, image focus)
MOSAIC = [
    ("beechwood", "hero", "Beechwood semis", "50% 50%"),
    ("navan", "hero", "Navan custom home", "50% 50%"),
    ("vanier", "wide", "Vanier North semi-detached", "50% 50%"),
    ("orleans", "hero", "Orléans commercial", "50% 50%"),
    ("brick-stone-snow", "one", "Multi-Unit Building · 2016", "50% 55%"),
    ("sunroom", "one", "Rooftop Access, Triplex", "45% 50%"),
    ("gold-bath", "one", "Primary Ensuite, Custom Home · Navan", "50% 50%"),
    ("basement-lounge", "one", "Basement Cigar Lounge · Orleans", "50% 50%"),
    ("vessel-sink-bath", "one", "Bathroom, Centretown Addition · 2012", "50% 50%"),
    ("dalhousie", "wide", "Dalhousie heritage restoration", "50% 50%"),
    ("rideau", "wide", "Rideau Gardens addition", "50% 50%"),
    ("hintonburg", "tall", "Hintonburg 10-unit low-rise", "42% 50%"),
    ("living-room", "wide", "Residential living room", "50% 50%"),
    ("castle-multi", "wide", "Castle Heights multi-unit", "60% 50%"),
    ("green-wrap", "one", "Commercial Building · Industrial Park", "45% 50%"),
    ("cedar-cladding", "one", "Triplex · 2014", "50% 50%"),
    ("castle-semi", "tall", "Castle Heights semi-detached", "50% 50%"),
    ("westboro", "tall", "Westboro semi-detached", "50% 50%"),
    ("beacon", "hero", "Beacon Lite commercial", "50% 50%"),
    ("modern-dusk", "one", "Small Condo Building · Beechwood", "50% 50%"),
    ("footing-pour", "one", "Foundation Pour, Custom Home", "40% 50%"),
    ("residential-interior", "wide", "Luxury condo building", "50% 50%"),
    ("maple-stairs", "one", "Open Staircase, Semi-Detached with Basement Apartments", "50% 50%"),
    ("new-edinburgh-roof", "tall", "New Edinburgh rooftop terrace", "50% 50%"),
    ("new-ed-multi", "wide", "New Edinburgh multi-unit", "50% 50%"),
    ("wrapped-building-sunset", "one", "Triplex Under Construction · 2014", "50% 50%"),
    ("heritage-ncc", "hero", "NCC heritage restoration", "50% 50%"),
    ("old-house-stripped", "one", "Restoration and Addition in Century Home · Glebe", "60% 45%"),
    ("framed-floor", "one", "10,000 sq ft Commercial Fit-Out · St-Joseph Blvd, Orleans", "50% 50%"),
    ("basement-waterproofing", "one", "Basement Underpinning and Lowering · Century Home", "50% 50%"),
    ("twin-brick", "one", "Multi-Family Building · Tremblay Rd", "50% 55%"),
    ("brick-commercial", "one", "Building Restoration · Rideau St", "50% 55%"),
]

GALLERY_ALT = {
    "beechwood": "Semi-detached homes on Beechwood in Ottawa at twilight by Blueprint Construction",
    "hintonburg": "Rendering of a 10-unit low-rise in Hintonburg, Ottawa by Blueprint Construction",
    "westboro": "Rendering of a semi-detached home in Westboro, Ottawa by Blueprint Construction",
    "new-edinburgh-roof": "Rooftop terrace lounge in New Edinburgh, Ottawa by Blueprint Construction",
    "heritage-ncc": "Heritage stone house restored for the NCC in Ottawa by Blueprint Construction",
    "beacon": "Beacon Lite commercial building at night in Ottawa by Blueprint Construction",
    "navan": "Custom home in Navan, Ottawa by Blueprint Construction",
    "castle-semi": "Semi-detached home in Castle Heights, Ottawa by Blueprint Construction",
    "dalhousie": "Heritage building restoration in Dalhousie, Ottawa by Blueprint Construction",
    "orleans": "Commercial plaza in Orléans, Ottawa by Blueprint Construction",
    "new-ed-multi": "Multi-unit building in New Edinburgh, Ottawa by Blueprint Construction",
    "castle-multi": "Multi-unit building in Castle Heights, Ottawa by Blueprint Construction",
    "vanier": "Semi-detached homes in Vanier North, Ottawa at night by Blueprint Construction",
    "rideau": "Living space in a Rideau Gardens addition in Ottawa by Blueprint Construction",
    "residential-interior": "White kitchen in a luxury condo building in Ottawa by Blueprint Construction",
    "living-room": "Furnished living room with a fireplace in Ottawa by Blueprint Construction",
    "basement-lounge": "Basement cigar lounge renovation in Orleans by Blueprint Construction",
    "framed-floor": "10,000 sq ft commercial fit-out on St-Joseph Blvd in Orleans by Blueprint Construction",
    "cedar-cladding": "Triplex in Ottawa built in 2014 by Blueprint Construction",
    "wrapped-building-sunset": "Triplex under construction in Ottawa in 2014 by Blueprint Construction",
    "green-wrap": "Commercial building in an Ottawa industrial park by Blueprint Construction",
    "brick-stone-snow": "Multi-unit building in Ottawa built in 2016 by Blueprint Construction",
    "twin-brick": "Multi-family building on Tremblay Rd in Ottawa by Blueprint Construction",
    "vessel-sink-bath": "Bathroom in a Centretown addition in Ottawa from 2012 by Blueprint Construction",
    "sunroom": "Rooftop access on a triplex in Ottawa by Blueprint Construction",
    "gold-bath": "Primary ensuite in a custom home in Navan by Blueprint Construction",
    "maple-stairs": "Open staircase in a semi-detached home with basement apartments in Ottawa by Blueprint Construction",
    "modern-dusk": "Small condo building on Beechwood in Ottawa by Blueprint Construction",
    "footing-pour": "Foundation pour for a custom home in Ottawa East by Blueprint Construction",
    "old-house-stripped": "Restoration and addition to a century home in the Glebe by Blueprint Construction",
    "basement-waterproofing": "Basement underpinning and lowering in a century home in Ottawa by Blueprint Construction",
    "brick-commercial": "Building restoration on Rideau St in Ottawa by Blueprint Construction",
}


def mosaic_image_id(key: str) -> str:
    return f"g-{key}"


def render_gallery(images: dict) -> str:
    depth = 1
    title = "Gallery of Ottawa builds | Blueprint Construction"
    description = (
        "Gallery of Ottawa builds by Blueprint Construction. Homes, semis, "
        "multi-unit buildings, heritage work, and commercial projects."
    )
    by_id = {project["id"]: project for project in PROJECTS}
    keys = [item[0] for item in MOSAIC]
    if len(set(keys)) != len(keys) or not set(by_id) <= set(keys):
        raise SystemExit("MOSAIC must list every project once and no key twice")
    column_sizes = "(max-width: 419px) 100vw, (max-width: 699px) 50vw, (max-width: 1099px) 34vw, 25vw"
    tiles = []
    for index, (project_id, shape, caption_text, focus) in enumerate(MOSAIC):
        project = by_id.get(project_id)
        orig = project is not None
        image = dict(images[mosaic_image_id(project_id)])
        image["alt"] = GALLERY_ALT[project_id]
        photo = picture(image, depth, column_sizes, eager=index == 0)
        name, _, loc = caption_text.partition(" · ")
        caption = (
            '<span class="tile-cap">'
            f'<span class="tile-name">{esc(name).replace("10-unit", "<span class=nb>10-unit</span>")}</span>'
            + (
                '<span class="tile-sep"> · </span>'
                f'<span class="tile-loc">{esc(loc)}</span>'
                if loc
                else ""
            )
            + "</span>"
        )
        if project and project["slug"]:
            href = f'{url_for(depth, "gallery")}{project["slug"]}/'
            inner = f'<a class="tile-link" href="{href}">{photo}{caption}</a>'
        else:
            full = esc(asset(depth, image["variants"]["jpg"][-1][1]))
            inner = f'<button type="button" class="zoom tile-link" data-full="{full}">{photo}{caption}</button>'
        cls = "tile" + (" tile-orig" if orig else "")
        tiles.append(f'<li class="{cls}" id="{project["id"] if project else project_id}">{inner}</li>')
    body = f"""{chrome(depth, "projects")}
<main id="content">
  <div class="mosaic-band">
    <section class="hero projects-hero">
      <div class="wrap">
        <p class="hero-kicker">Building since 2005</p>
        <h1>Gallery</h1>
        <p class="hero-lead">Homes, multi-unit buildings, heritage restorations and commercial projects I have built across Ottawa since 2005.</p>
      </div>
    </section>
    <ul class="mosaic" role="list" aria-label="Gallery">
      {"".join(tiles)}
    </ul>
  </div>
  {cta("rooflines", depth)}
</main>"""
    return head(
        depth=depth,
        title=title,
        description=description,
        canonical_path="/gallery/",
        og_image=images["beechwood-exterior"],
    ) + f"\n<body>\n{body}\n{lightbox_tag(depth)}</body>\n</html>\n"


PROJECT_PAGES = {
    "rooftop-new-edinburgh": {
        "title": "New Edinburgh rooftop | Blueprint Ottawa",
        "description": "A residential rooftop terrace in New Edinburgh, Ottawa, with a lounge, a fire pit, a dining deck, and a hot tub.",
        "story": [
            "I built a rooftop terrace on a home in New Edinburgh.",
            "One side is a lounge with a fire pit, chairs, a sofa, and a glazed pavilion.",
            "The dining deck has string lights, a table, lounge chairs, a hot tub, and a grill.",
        ],
    },
    "semi-detach-beechwood": {
        "title": "Beechwood semis in Ottawa | Blueprint",
        "description": "A pair of semi-detached homes on Beechwood in Ottawa, built in 2022, from the envelope through the interiors.",
        "story": [
            "I built this pair of semis on Beechwood in 2022. The work runs from the outside walls through the rooms you live in.",
            "The living room has a linear fireplace. The kitchen has a walnut island, white counters, and a wall oven.",
            "The bathroom has a freestanding tub and a walk-in shower. A light wood stair with metal balusters links the floors.",
        ],
    },
    "commercial-orleans": {
        "title": "Orléans commercial plaza | Blueprint",
        "description": "A single-storey commercial plaza in Orléans, Ottawa, finished in 2018, with tenant interiors.",
        "story": [
            "I finished this single-storey commercial plaza in Orléans in 2018.",
            "The outside is a pale facade with black awnings and a landscaped edge along the parking.",
            "Inside, one tenant space has a reception desk, and another has a waiting hallway with chairs.",
        ],
    },
    "rideau-gardens": {
        "title": "Rideau Gardens addition | Blueprint Ottawa",
        "description": "A home addition and renovation in Rideau Gardens, Ottawa, from 2009, with a new living space, stair, and upper landing.",
        "story": [
            "This is an addition and renovation I built in Rideau Gardens in 2009.",
            "The living space opens through black-framed sliding doors to a deck.",
            "I added a stair with wood treads and a steel and glass rail, plus an upper landing with a desk under a window.",
        ],
    },
    "residential-interior": {
        "title": "Ottawa luxury condo building | Blueprint",
        "description": "A luxury condo building in Ottawa, with a white kitchen, a stone island, and a living room with a fireplace.",
        "story": [
            "These photos are from one of the suites in a luxury condo building in Ottawa.",
            "The kitchen is white, with a stone island, double wall ovens, and slim pendant lights.",
            "The living room has pale wood floors, a stone fireplace wall, and sliding doors to a balcony.",
        ],
    },
}


# Footer drawing for each project page: a stair for homes, an elevation for commercial and multi unit work.
PROJECT_ART = {
    "semi-detach-beechwood": "stair",
    "rideau-gardens": "stair",
    "residential-interior": "stair",
    "commercial-orleans": "elevation",
    "rooftop-new-edinburgh": "elevation",
}


def render_project(project: dict, images: dict) -> str:
    depth = 2
    page = PROJECT_PAGES[project["slug"]]
    title = page["title"]
    description = page["description"]
    sizes = {
        "wide": "(max-width: 860px) 100vw, 1120px",
        "cell": "(max-width: 860px) 100vw, 540px",
    }
    figures = []
    for index, (image_id, role) in enumerate(project["images"]):
        figures.append(
            zoomable(images[image_id], depth, sizes[role], eager=index == 0, figure_class=role)
        )
    body = f"""{chrome(depth, "projects")}
<main id="content">
  <section class="project-hero">
    <div class="wrap">
      <a class="back-link" href="../">All projects</a>
      <p class="project-meta">{esc(project["kicker"])}</p>
      <h1>{heading_html(project["heading"])}</h1>
      <p class="project-lede">{esc(project["lede"])}</p>
      <div class="prose">{"".join(f"<p>{esc(paragraph)}</p>" for paragraph in page["story"])}</div>
      <div class="project-grid">
        {''.join(figures)}
      </div>
      <div class="prose follow"><p>Interested in a similar build? <a href="{MAILTO}">{EMAIL}</a></p></div>
    </div>
  </section>
</main>
{close_band(PROJECT_ART[project["slug"]], depth)}"""
    return head(
        depth=depth,
        title=title,
        description=description,
        canonical_path=f'/gallery/{project["slug"]}/',
        og_image=images[project["images"][0][0]],
        og_type="article",
    ) + f"\n<body>\n{body}\n{lightbox_tag(depth)}</body>\n</html>\n"


CASE_STUDY_SLUG = "hintonburg-10-unit-low-rise"
CASE_STUDY_TITLE = "10-Unit Low-Rise in Hintonburg | Blueprint Construction"
CASE_STUDY_DESCRIPTION = (
    "How I managed a 10-unit, three-storey apartment building on Forward Avenue in Hintonburg, "
    "from planning and approvals through to a finished building."
)
CASE_STUDY_PHOTOS = [
    ("forward-rendering", "case-wide"),
    ("forward-framing", "case-half"),
    ("forward-exterior", "case-half"),
    ("forward-lobby", "case-half"),
    ("forward-kitchen", "case-half"),
]


def render_case_study(images: dict) -> str:
    depth = 2
    sizes = {
        "case-wide": "(max-width: 700px) calc(100vw - 32px), (max-width: 1168px) calc(100vw - 48px), 1120px",
        "case-half": "(max-width: 700px) calc(100vw - 32px), (max-width: 1168px) calc(50vw - 32px), 552px",
    }
    figures = []
    for index, (image_id, role) in enumerate(CASE_STUDY_PHOTOS):
        figures.append(
            zoomable(images[image_id], depth, sizes[role], eager=index == 0, figure_class=role)
        )
    steps = [
        ("Approvals.", "I worked with the planner, architect and arborist on the minor variance application, which the Committee of Adjustment granted in 2023."),
        ("Permits and engineering.", "I coordinated the architectural drawings and the structural, civil, mechanical, electrical and fire alarm engineering, and answered the City’s permit review comments. The demolition permit for the existing four-unit building and the building permit for the new 10-unit building followed."),
        ("Construction.", "After demolition, construction began on the new building. Through the foundations, framing, insulation, fire separations and the mechanical and electrical rough-ins, I met the City inspector on site and followed up on outstanding items with photos before the walls were closed."),
        ("Trades.", "I scheduled and coordinated the trades, from excavation, foundations and framing to stucco and metal siding, fire-rated doors, drywall, plumbing, electrical, HVAC, kitchens and finishes."),
    ]
    steps_html = "".join(f"<li><strong>{esc(label)}</strong> {esc(text)}</li>" for label, text in steps)
    body = f"""{chrome(depth, "projects")}
<main id="content">
  <article class="project-hero case-study">
    <div class="wrap">
      <a class="back-link" href="../">All projects</a>
      <p class="project-meta">Multi-unit infill · Hintonburg, Ottawa</p>
      <h1>A 10-unit apartment building on Forward Avenue</h1>
      <p class="project-lede">In Hintonburg, an older two-storey building with four units made way for a new three-storey, 10-unit apartment building at 183 Forward Avenue. I first got involved in 2022, when I started preliminary discussions with the owner about what could be built on the site. From there, I managed the project through planning and approvals and on through construction, coordinating the designers, engineers, City permits, trades and inspections along the way.</p>
      <section class="prose case-section">
        <h2>The project</h2>
        <p>The building has three storeys above a full basement, with one- and two-bedroom units. The design is contemporary: large windows, light stucco panels, dark vertical metal siding and a glazed main entrance. The lot is a tight urban infill site with about 50 feet of frontage on Forward Avenue and a rear lane behind it.</p>
      </section>
      <section class="prose case-section">
        <h2>The challenge</h2>
        <p>The zoning allowed the use, but the design needed minor variances for a reduced rear yard setback and rear yard area. The application also had to deal with tree planting in the rear yard and keeping enough green space on the lot. Earlier planning work on the site, including a City pre-consultation, dated back to before I came on board.</p>
        <p>The ground conditions added another layer. Limestone bedrock sits close to the surface across the site, so the foundations were set on bedrock, and the building permit review asked for an engineered shoring detail for the excavation.</p>
        <p>The building permit review also brought comments on energy efficiency, structural details and accessibility, including a barrier-free entrance.</p>
      </section>
      <section class="prose case-section">
        <h2>What I did</h2>
        <ul class="case-list">{steps_html}</ul>
      </section>
      <section class="prose case-section">
        <h2>The result</h2>
        <p>The finished building closely follows the original design, with the light stucco panels and dark vertical metal siding from the renderings carried through to the street. Inside, the suites have open-concept living areas, contemporary kitchens with islands, large windows and high ceilings. The project turned a small older building on a tight infill lot into 10 new rental homes in Hintonburg.</p>
      </section>
      <div class="case-photos">
        {''.join(figures)}
      </div>
      <div class="prose follow"><p>Planning a multi-unit or infill project? Start a conversation: <a href="{MAILTO}">{EMAIL}</a></p></div>
    </div>
  </article>
</main>
{close_band("elevation", depth)}"""
    return head(
        depth=depth,
        title=CASE_STUDY_TITLE,
        description=CASE_STUDY_DESCRIPTION,
        canonical_path=f"/gallery/{CASE_STUDY_SLUG}/",
        og_image=images["forward-rendering"],
        og_type="article",
    ) + f"\n<body>\n{body}\n{lightbox_tag(depth)}</body>\n</html>\n"


def render_contact(images: dict) -> str:
    depth = 1
    steel_pic = picture(images["steel"], depth, "(max-width: 860px) 100vw, 520px")
    # Angled photo: the building seen through a 30-degree parallelogram, over a faint isometric grid.
    photo_col = (
        '      <div class="wide-photo contact-photo"><div class="contact-grid" aria-hidden="true"></div>'
        f"{steel_pic}"
        "</div>\n"
    )
    title = "Contact an Ottawa builder | Blueprint"
    description = (
        f"Write to Yves Eggleston at Blueprint Construction in Ottawa. "
        f"Email {EMAIL} about planning, managing or building a project in Ottawa."
    )
    body = f"""{chrome(depth, "contact")}
<main id="content">
  <section class="hero contact-hero">
    <div class="wrap">
      <p class="hero-kicker">Contact</p>
      <h1>Honest advice. Solid&nbsp;foundations.</h1>
    </div>
  </section>
  <section class="section flush-top">
    <div class="wrap about">
{photo_col}      <div class="prose">
        <h2 class="section-title">Why communication is everything</h2>
        <p>I’ve seen it happen too often in this industry: poor communication is where projects fall apart.</p>
        <p>When a contractor goes quiet, it creates a domino effect. Trades get the wrong instructions, suppliers miss delivery windows, and avoidable errors start piling up. I refuse to work that way. I limit the number of projects I take on so that I can be your point of contact. Because I’m not spread thin between a dozen sites, I have the time to oversee every trade, double-check every supplier order, and catch the small details before they become big delays.</p>
        <p>I make it a point to get back to you quickly, even on evenings and weekends, because a fast answer today prevents a costly mistake tomorrow. Being a trusted partner means more than doing the work. It means being available to talk about it.</p>
        <div class="contact-close">
          <p>Let’s see if I’m the right fit. Call or write.</p>
          <ul class="cd-a">
            <li><a class="cd-a-link" href="tel:+16132622442"><span class="eyebrow cd-label">Phone</span><span class="cd-value">613.262.2442</span></a></li>
            <li><a class="cd-a-link" href="{MAILTO}"><span class="eyebrow cd-label">Email</span><span class="cd-value">{EMAIL}</span></a></li>
          </ul>
        </div>
      </div>
    </div>
  </section>
</main>
{close_band(None, depth, "cta-close-tall")}"""
    return head(
        depth=depth,
        title=title,
        description=description,
        canonical_path="/contact/",
        og_image=images["steel"],
    ) + f'\n<body class="page-contact">\n{body}\n</body>\n</html>\n'


RECOVERY_FAQ = [
    (
        "Can you step in after a bad contractor situation and get my build back on track?",
        "Yes. Whether you need mediation to resolve incomplete work with an existing trade or a clean takeover after a contractor has left, I assess the work on site, document what needs to be fixed or finished, gather fresh trade quotes, and manage the job through to completion.",
    ),
    (
        "How do you charge when taking over a stalled project?",
        "The first look is free, and I agree the scope in writing before any paid work starts. During construction, I work on an open book, cost plus basis. Trade quotes, receipts and discounts are shared directly with you, and project costs are billed at cost with no hidden markups.",
    ),
    (
        "Can you help with both construction management and short term private financing?",
        "Yes. Alongside managing the feasibility, permits and remaining build, I can help facilitate short term private construction financing and help you navigate lender terms using a real cost to complete budget backed by trade quotes.",
    ),
    (
        "Do you work with banks, private lenders, and lawyers on stalled construction loans?",
        "Yes. If you hold a stalled construction loan or are navigating a buyout, takeover or power of sale, I review the work in place and prepare a practical cost to complete so you and your advisers can decide the next step. This review is a construction assessment, not a regulated appraisal or legal opinion.",
    ),
]


def render_project_recovery(images: dict) -> str:
    depth = 1
    title = "Stalled Construction Project Recovery in Ottawa | Blueprint"
    description = (
        "Stalled build or contractor walked away in Ottawa? Cost to complete, permits, trades at cost, "
        "private financing. Yves Eggleston, Blueprint, since 2005."
    )
    cards = [
        ("A mediator when things break down", "I sit down with you and the trade, look at the agreement and the work, and find a fix that gets the job moving again. Where there is a warranty, I help with that work too."),
        ("A clear plan to get unstuck", "I review the project, what went wrong and what it will honestly take to finish. The first look is on me. I agree the scope in writing before any paid work, and I can stay on as your person on site."),
        ("Money to finish the job", "I show you what finishing still costs, so you can talk to a lender or investor with real numbers."),
        ("Someone in your corner", "Your project stays yours. If a takeover or buyout comes up, I help you read the offers and push for fair terms."),
    ]
    more = [
        ("A written cost to complete", "An honest written cost for the work that is still left."),
        ("Replacing a builder or trade", "If someone has left, I scope what remains, gather quotes and help you choose who finishes."),
        ("Permit status", "I review the permit file with the City and list the steps still needed."),
        ("New home warranty", "I help you document concerns and prepare the warranty claims that fit your home."),
        ("Liens and holdbacks", "I organize the paperwork and bring in a construction lawyer when you need one."),
        ("Adjudication", "I organize the records, the payments and the proof of work done."),
        ("Damage on site", "After a fire, storm, theft or water damage, I document the damage and price the repair for your insurer."),
        ("Power of sale", "I assess the work still to do and share building and cost details with you and your lawyer or advisers."),
        ("Last steps to occupancy", "I coordinate the remaining work, the inspections and the signoffs that lead to move in."),
        ("For banks and other lenders", "Do you hold a stalled construction loan? I review the work in place and the cost still left, so you can decide your next step. This review is not an appraisal, a regulated certification or legal advice."),
    ]

    by_name = dict(more)
    groups = [
        ("The main ways", "the-main-ways", cards, True),
        ("Finishing the work", "finishing-the-work", [(n, by_name[n]) for n in ("A written cost to complete", "Replacing a builder or trade", "Last steps to occupancy", "Damage on site")], False),
        ("Permits and warranty", "permits-and-warranty", [(n, by_name[n]) for n in ("Permit status", "New home warranty")], False),
        ("Money and legal", "money-and-legal", [(n, by_name[n]) for n in ("Liens and holdbacks", "Adjudication", "Power of sale", "For banks and other lenders")], False),
    ]
    assert sum(len(g[2]) for g in groups) == len(cards) + len(more)

    def block_html(title: str, anchor: str, items: list, core: bool) -> str:
        rows = "\n".join(
            f"""          <div class="help-row">
            <h4>{esc(h)}</h4>
            <p>{esc(t)}</p>
          </div>"""
            for h, t in items
        )
        cls = "help-block help-core" if core else "help-block"
        return f"""        <div class="{cls}" id="{anchor}">
          <h3>{esc(title)}</h3>
{rows}
        </div>"""

    blocks_html = "\n".join(block_html(*g) for g in groups)
    jumps = "\n".join(f'            <li><a href="#{g[1]}">{esc(g[0])}</a></li>' for g in groups)

    portrait = picture(images["yves"], depth, "(max-width: 699px) 120px, 160px")
    mailto_project = f"{MAILTO}?subject=My%20project"
    faq_items = "\n".join(
        f"""        <div class="faq-item">
          <h3>{esc(q)}</h3>
          <p>{esc(a)}</p>
        </div>"""
        for q, a in RECOVERY_FAQ
    )
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in RECOVERY_FAQ
        ],
    }
    jsonld = json.dumps([org_payload(), faq_ld], ensure_ascii=False, separators=(",", ":"))
    photo = hero_photo(images, "forward-framing", depth)
    body = f"""{chrome(depth, "track")}
<main id="content">
  <section class="hero hero-split">
    <div class="wrap">
      <div class="hero-split-grid">
        <div class="hero-split-copy">
          <p class="hero-kicker">Project Recovery</p>
          <h1 class="recovery-h1">Stalled construction project? I step in, take over, and finish the build.</h1>
          <p class="hero-lead recovery-lead">If your contractor walked away, your City permits are stuck, or your build has stalled mid project, I step in as your construction project manager to assess what is left, price the remaining work honestly, and see the job through to occupancy. I am Yves Eggleston, owner of Blueprint Construction Services, and I have been doing construction work in Ottawa since 2005 (5.0 stars from 19 Google reviews).</p>
          <p class="hero-lead recovery-lead">Because I run a small company and take on a limited number of projects at a time, you deal directly with me from start to finish, not a salesperson, a rotating project manager and disconnected trades. Everything is open book. I share quotes, receipts and trade discounts with you directly, and costs are billed at cost with no hidden markups.</p>
        </div>
        {photo}
      </div>
    </div>
  </section>

  <section class="section flush-top">
    <div class="wrap">
      <h2 class="section-title">Who can take over a stalled or unfinished build?</h2>
      <p class="section-intro wide">Blueprint Construction Services takes over stalled residential builds, custom homes, infill and small multi unit projects, and commercial fit outs across the city, including the Glebe, Westboro, Hintonburg, New Edinburgh, Vanier, Centretown, Orléans and Navan. I work directly with homeowners, real estate investors, entrepreneurs, banks, private lenders, realtors and lawyers when a project needs an experienced set of hands on site.</p>
      <div class="who-cols">
        <div>
          <h3 class="who-label">Who this is for</h3>
          <ul class="plain-list">
            <li>Owners or investors whose builder or general contractor left mid job, went silent, or stopped showing up</li>
            <li>Projects stuck on City building permits, zoning issues, or failed inspections</li>
            <li>Builds where the budget ran off track and you need a real written cost to complete before spending another dollar</li>
            <li>Owners who need both someone to manage the remaining construction and help facilitating short term private construction financing to finish</li>
          </ul>
        </div>
        <div class="limits who-not">
          <h3 class="who-label">Who this is not for</h3>
          <p>Legal representation, formal appraisals, or insurance adjusting. I am not a lawyer, an appraiser or a licensed adjuster, and I do not give legal advice. When liens, adjudication or power of sale are involved, I organize the site records and cost details and work alongside your lawyer.</p>
        </div>
      </div>
    </div>
  </section>

  <section class="section flush-top">
    <div class="wrap">
      <h2 class="section-title">How does taking over a stalled construction project work?</h2>
      <ol class="takeover-steps">
        <li><h3>First look on site, no charge</h3><p>I walk the site, review what has been built, look at the drawings and permit status, and give you a plain assessment of where things stand. The first look is on me.</p></li>
        <li><h3>Written scope and cost to complete</h3><p>Before any paid work begins, I gather real quotes from local trades and put together an honest written cost to finish the remaining work, plus a clear scope agreed in writing.</p></li>
        <li><h3>Permits, zoning and City approvals</h3><p>I review the permit file with the City, coordinate engineers or designers where drawings need fixing, and map out the exact inspections and signoffs needed for occupancy.</p></li>
        <li><h3>Short term private financing, if needed</h3><p>If money ran short or a lender stepped back, I give you real numbers to bring to a lender and can help facilitate short term private construction financing so you have the funds to cross the finish line.</p></li>
        <li><h3>Day to day site management to handover</h3><p>I replace missing trades, run the site in person, manage inspections and timelines, and stay a phone call away for after care once you move in.</p></li>
      </ol>
      <div class="trust">
        <figure class="trust-photo">{portrait}</figure>
        <div class="trust-text">
          <p class="trust-me">I have been building since 2005. I finish what I start, and when something goes wrong I deal with it directly with the owner.</p>
          <blockquote class="trust-quote"><p>… he is 100% trustworthy, always professional, and delivers top quality product.</p></blockquote>
          <p class="trust-who"><span class="review-name">Michelle V.</span> Google review, multiple projects</p>
          <p class="trust-link"><a href="https://www.google.com/maps?cid=9445139106874514141" target="_blank" rel="noopener">Read my Google reviews</a></p>
        </div>
      </div>
    </div>
  </section>

  <section class="section flush-top">
    <div class="wrap help-layout">
      <div class="help-side">
        <h2 class="section-title">How I can help</h2>
        <p>Four main ways, then help for the situations people bring to me most.</p>
        <ul class="help-jumps">
{jumps}
        </ul>
      </div>
      <div class="help-main">
{blocks_html}
      </div>
    </div>
  </section>

  <section class="section faq recovery-faq" aria-labelledby="recovery-faq-title">
    <div class="wrap">
      <p class="eyebrow">FAQ</p>
      <h2 id="recovery-faq-title" class="section-title">Common questions about fixing a stalled build</h2>
      <div class="faq-list">
{faq_items}
      </div>
    </div>
  </section>

  <section class="cta-band cta-fold">
    <div class="wrap">
      <h2>Stalled build? Talk to me before your next move.</h2>
      <a class="btn" href="{mailto_project}">Email me about your project</a>
      {signoff()}{footer_art("framing", depth)}
    </div>
  </section>
</main>"""
    return head(
        depth=depth,
        title=title,
        description=description,
        canonical_path="/project-recovery/",
        og_image=images["forward-framing"],
        jsonld=jsonld,
    ) + f'\n<body class="page-split">\n{body}\n</body>\n</html>\n'


FAQ = [
    (
        "Who is Blueprint Construction Services?",
        "Blueprint Construction Services is my company. I’m Yves Eggleston, and I have been doing construction work in Ottawa since 2005. I plan, coordinate and manage residential, multi-unit and commercial projects, and I keep my workload small so I can stay hands-on.",
    ),
    (
        "Where do you work?",
        "Across Ottawa and the surrounding area, including the Glebe, Westboro, Hintonburg, New Edinburgh, Vanier and Centretown, as well as Orléans and Navan.",
    ),
    (
        "What services do you offer?",
        "Construction management from start to finish. That covers early feasibility, site reviews, designer and engineer coordination, City of Ottawa permits and real trade pricing before construction starts, then trades, schedules, inspections and budgets once the build is underway. Projects include residential builds, additions, renovations, heritage restorations, multi-unit infill, commercial fit-outs, structural work and extensive repairs. Stalled or troubled jobs are taken on through Project Recovery, and there is help for owners navigating private construction financing.",
    ),
    (
        "How long have you been in construction?",
        "Blueprint has been doing construction work in Ottawa since 2005. Most projects come by word of mouth, and the same email address has been in use for over 20 years.",
    ),
    (
        "How do you handle pricing and budgets?",
        "As the design wraps up, real quotes come in from the trades and go into a budget you can rely on before anything gets built. Quotes, receipts and trade discounts are shared openly, and construction costs are billed at cost with no hidden markups.",
    ),
    (
        "Do you take over stalled projects?",
        "Yes. If a build has stalled or a builder has left, Blueprint assesses what is done, sorts out what is left and carries the project to completion. The Project Recovery page has the details.",
    ),
]


INVESTMENT_STEPS = [
    ("Feasibility and site review", "Before you commit to a lot or a set of drawings, I take an honest look at the property, your budget, and your goals so you know whether the numbers make sense."),
    ("Design, zoning, and City permits", "I coordinate the designer and engineers so the plans fit your budget and can actually be built, then handle the City building permits and approvals while problems are still cheap to fix on paper."),
    ("Real trade quotes and a working budget", "As the drawings wrap up, I gather real quotes from local trades and build a working budget you can rely on before a shovel goes in the ground."),
    ("Short term private construction financing", "Private construction lending can be a tough world to navigate. Using your real trade backed budget, I help facilitate short term private construction financing and help you review terms so there are no surprises at draw time."),
    ("Open book build and day to day site management", "I run the site in person, coordinate trades, suppliers, schedules, and City inspections, and share receipts and discounts directly with you at cost."),
    ("Handover and after care", "Small things come up after completion. That is normal, and I am still a phone call away to sort them out."),
]

INVESTMENT_FOR = [
    "Successful entrepreneurs and investors putting capital into an infill, semi detached, triplex, or small multi unit property who do not have time to chase designers, City permits, and trades",
    "Owners who want true open book, cost plus construction management with receipts and trade quotes shared directly and zero hidden markups",
    "Builders and investors who need help facilitating short term private construction financing alongside hands on site management",
    "Homeowners building a custom home or major addition who want direct, owner led oversight from start to finish",
]

INVESTMENT_FAQ = [
    (
        "Who manages the whole process from feasibility and permits to construction?",
        "Blueprint Construction Services handles feasibility, designer and engineer coordination, zoning and City permits, trade pricing, and day to day construction management under one roof. You deal directly with Yves Eggleston as your single point of contact from start to finish.",
    ),
    (
        "How does open book, cost plus construction management work?",
        "Instead of burying markups inside a lump sum quote, I gather real quotes from the trades, share every quote, receipt, and trade discount with you directly, and bill project costs at cost with no hidden markups. You see exactly where every dollar goes.",
    ),
    (
        "Can you help with both construction management and short term private construction financing?",
        "Yes. I prepare the trade backed construction budget lenders want to see, help facilitate short term private construction financing, and stay on as your construction project manager through draws, inspections, and completion.",
    ),
    (
        "What types of investment properties do you build?",
        "I manage infill builds, semi detached homes, triplexes, small multi unit residential buildings, custom homes, and commercial fit outs across the city, including tight urban infill lots.",
    ),
]


def render_investment(images: dict) -> str:
    depth = 1
    title = "Infill, Multi Unit Builds & Private Financing | Blueprint"
    description = (
        "All in one Ottawa construction management for infill and multi unit investment builds: "
        "feasibility, zoning, permits, open book trades, private financing."
    )
    steps = "\n".join(
        f"        <li><h3>{esc(h)}</h3><p>{esc(t)}</p></li>" for h, t in INVESTMENT_STEPS
    )
    who = "\n".join(f"            <li>{esc(t)}</li>" for t in INVESTMENT_FOR)
    faq_items = "\n".join(
        f"""        <div class="faq-item">
          <h3>{esc(q)}</h3>
          <p>{esc(a)}</p>
        </div>"""
        for q, a in INVESTMENT_FAQ
    )
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in INVESTMENT_FAQ
        ],
    }
    jsonld = json.dumps([org_payload(), faq_ld], ensure_ascii=False, separators=(",", ":"))
    photo = hero_photo(images, "footing-pour", depth)
    body = f"""{chrome(depth, "")}
<main id="content">
  <section class="hero hero-split">
    <div class="wrap">
      <div class="hero-split-grid">
        <div class="hero-split-copy">
          <p class="hero-kicker">Investment Builds</p>
          <h1 class="recovery-h1">All in one construction management and short term financing for investment builds.</h1>
          <p class="hero-lead recovery-lead">If you are looking to invest in an infill lot, semi detached home, triplex, or small multi unit property, I manage the entire project from early feasibility, zoning, and City permits through construction and handover, and I can help facilitate short term private construction financing along the way. I am Yves Eggleston, owner of Blueprint Construction Services, and I have been doing construction work in Ottawa since 2005 (5.0 stars from 19 Google reviews).</p>
          <p class="hero-lead recovery-lead">Because I keep my company small and take on a limited number of projects at a time, you work directly with me at every stage instead of getting shuffled between a salesperson, a project manager, and the trades. Everything runs open book. I share every quote, receipt, and trade discount with you directly, and costs are billed at cost with no hidden markups. See <a href="{url_for(depth, "open-book-cost-plus")}">open book, cost plus construction</a>.</p>
        </div>
        {photo}
      </div>
    </div>
  </section>

  <section class="section flush-top">
    <div class="wrap">
      <h2 class="section-title">Who is this service built for?</h2>
      <p class="section-intro wide">I work with entrepreneurs, real estate investors, and homeowners across the city, including the Glebe, Westboro, Hintonburg, New Edinburgh, Vanier, Centretown, Orléans, and Navan, who want one trustworthy person overseeing the whole build.</p>
      <div class="who-cols">
        <div>
          <h3 class="who-label">Who this is for</h3>
          <ul class="plain-list">
{who}
          </ul>
        </div>
        <div class="limits who-not">
          <h3 class="who-label">Who this is not for</h3>
          <p>Large high volume tract developments or projects looking for a fixed price lump sum general contractor who bundles hidden markups into one number.</p>
          <p>Mortgage brokerage services or guaranteed loan approvals. I am not a licensed mortgage broker, and I cannot promise funding or terms. I help prepare real, trade backed construction budgets and facilitate introductions to short term private financing options so you can negotiate fair terms with clear numbers.</p>
        </div>
      </div>
    </div>
  </section>

  <section class="section flush-top">
    <div class="wrap">
      <h2 class="section-title">How the all in one process works, from feasibility to handover</h2>
      <ol class="takeover-steps">
{steps}
      </ol>
      <p class="service-more">Has a build stalled along the way? See <a href="{url_for(depth, "project-recovery")}">Project Recovery</a>. You can also see how I work on the <a href="{url_for(depth, "services")}">Services</a> page.</p>
    </div>
  </section>

  <section class="section faq" aria-labelledby="investment-faq-title">
    <div class="wrap">
      <p class="eyebrow">FAQ</p>
      <h2 id="investment-faq-title" class="section-title">Common questions about investment builds, open book pricing, and private financing</h2>
      <div class="faq-list">
{faq_items}
      </div>
    </div>
  </section>

  <section class="cta-band cta-fold">
    <div class="wrap">
      <h2>Planning an investment build? Let’s look at the numbers first.</h2>
      <a class="btn" href="{MAILTO}">Email me about your project</a>
      {signoff()}{footer_art("plan", depth)}
    </div>
  </section>
</main>"""
    return head(
        depth=depth,
        title=title,
        description=description,
        canonical_path="/investment-builds/",
        og_image=images["footing-pour"],
        jsonld=jsonld,
    ) + f'\n<body class="page-split">\n{body}\n</body>\n</html>\n'


OPEN_BOOK_STEPS = [
    ("Real trade quotes first", "As the design wraps up, I gather real quotes from the trades and put together a budget you can rely on before anything gets built."),
    ("Scope agreed in writing", "You know what is included before paid work begins."),
    ("Invoices in your name, receipts shared", "Trade invoices go directly in your name, and I share every quote, receipt and trade discount with you."),
    ("Flexible contracts, billed at cost", "Trade contracts can be under your name or Blueprint depending on the project, and project costs are billed at cost with no hidden markups."),
]

OPEN_BOOK_FOR = [
    "Homeowners building a custom home, addition or major renovation who want to see every cost",
    "Entrepreneurs and investors building an infill, semi detached, triplex or small multi unit property in Ottawa",
    "Owners who want one person, the owner of the company, managing feasibility, permits, trades and budget",
    "Owners who need a real, trade backed budget to bring to a lender, including for short term private construction financing",
]

OPEN_BOOK_FAQ = [
    (
        "What does open book construction mean?",
        "It means the costs are not hidden inside one price. Trade invoices go in your name, I share the trade quotes, receipts and discounts with you directly, and project costs are billed at cost with no hidden markups, so you can see where every dollar goes.",
    ),
    (
        "Whose name are the invoices and trade contracts in?",
        "Trade invoices are in your name so you see every real cost directly. Trade contracts can be set up under your name or under Blueprint depending on what makes the most sense for the project.",
    ),
    (
        "What does cost plus mean?",
        "Cost plus means you pay the actual cost of the work, plus the agreed amount for managing it. With Blueprint, project costs are billed at cost, invoices are in your name, and the quotes, receipts and discounts are shared with you directly.",
    ),
    (
        "Is an open book builder the same as a cost plus builder?",
        "People use both terms for the same idea: the real costs are shown to the owner instead of being bundled into a lump sum. I work on an open book, cost plus basis.",
    ),
    (
        "Who offers open book or cost plus construction management in Ottawa?",
        "Blueprint Construction Services manages residential, infill, multi unit and commercial projects in Ottawa on an open book, cost plus basis, from feasibility and permits through construction. You deal directly with Yves Eggleston from start to finish.",
    ),
    (
        "Can you manage the whole project, including permits and financing?",
        "Yes. I can take a project from feasibility, design coordination and City permits through construction and handover, and I can help facilitate short term private construction financing. See Investment builds and private financing.",
    ),
]


def open_book_faq_answer(answer: str, depth: int) -> str:
    needle = "Investment builds and private financing"
    if needle not in answer:
        return esc(answer)
    before, after = answer.split(needle, 1)
    href = url_for(depth, "investment-builds")
    return f'{esc(before)}<a href="{href}">{esc(needle)}</a>{esc(after)}'


def render_open_book(images: dict) -> str:
    depth = 1
    title = "Open Book, Cost Plus Construction in Ottawa | Blueprint"
    description = (
        "Hire a construction manager in Ottawa who bills at cost, no hidden markups. "
        "Invoices in your name, quotes and discounts shared. Yves Eggleston, since 2005."
    )
    steps = "\n".join(
        f"        <li><h3>{esc(h)}</h3><p>{esc(t)}</p></li>" for h, t in OPEN_BOOK_STEPS
    )
    who = "\n".join(f"            <li>{esc(t)}</li>" for t in OPEN_BOOK_FOR)
    faq_items = "\n".join(
        f"""        <div class="faq-item">
          <h3>{esc(q)}</h3>
          <p>{open_book_faq_answer(a, depth)}</p>
        </div>"""
        for q, a in OPEN_BOOK_FAQ
    )
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in OPEN_BOOK_FAQ
        ],
    }
    jsonld = json.dumps([org_payload(), faq_ld], ensure_ascii=False, separators=(",", ":"))
    photo = hero_photo(images, "framed-floor", depth)
    body = f"""{chrome(depth, "")}
<main id="content">
  <section class="hero hero-split">
    <div class="wrap">
      <div class="hero-split-grid">
        <div class="hero-split-copy">
          <p class="hero-kicker">Open Book, Cost Plus</p>
          <h1 class="recovery-h1">Open book, cost plus construction management in Ottawa.</h1>
          <p class="hero-lead recovery-lead">If you want a contractor in Ottawa who bills at cost with no hidden markups, that is how I work. I gather real quotes from the trades, put trade invoices directly in your name, share every quote, receipt and trade discount with you, and bill project costs at cost. I am Yves Eggleston, owner of Blueprint Construction Services, and I have been doing construction work in Ottawa since 2005 (5.0 stars from 19 Google reviews).</p>
          <p class="hero-lead recovery-lead">Because I keep my company small and take on a limited number of projects at a time, you deal directly with me from start to finish, not a salesperson, a project manager and the trades.</p>
        </div>
        {photo}
      </div>
    </div>
  </section>

  <section class="section flush-top">
    <div class="wrap">
      <h2 class="section-title">How do I hire a contractor in Ottawa who bills at cost with no hidden markups?</h2>
      <div class="open-copy">
        <p>Look for someone who will show you the trade quotes before the work starts, put invoices in your name, share receipts and supplier discounts as the job goes on, and agree in writing how they are paid before anything is built.</p>
        <p>With Blueprint, that works like this:</p>
      </div>
      <ol class="takeover-steps">
{steps}
      </ol>
    </div>
  </section>

  <section class="section flush-top">
    <div class="wrap">
      <h2 class="section-title">Cost plus construction project manager or traditional general contractor?</h2>
      <div class="open-copy">
        <p>A traditional general contractor usually gives you one price for the whole job, with their margin inside that price. You get a single number, but you do not always see what each trade actually costs.</p>
        <p>With open book, cost plus construction management, you see the real cost of each trade, invoices go in your name, contracts can sit under your name or Blueprint depending on the job, and costs are billed at cost. Changes are easier to judge because you can see what they actually cost.</p>
        <p><strong>A fixed price general contractor can suit you if</strong> the design is finished, the scope is unlikely to change, and one number matters more to you than seeing the costs behind it.</p>
        <p><strong>Open book suits you if</strong> you want to see where the money goes, expect the design to evolve, or are building an infill, multi unit or investment property where the budget has to hold up to a lender.</p>
      </div>
    </div>
  </section>

  <section class="section flush-top">
    <div class="wrap">
      <h2 class="section-title">Who is open book construction right for?</h2>
      <div class="who-cols">
        <div>
          <h3 class="who-label">Who this is for</h3>
          <ul class="plain-list">
{who}
          </ul>
        </div>
        <div class="limits who-not">
          <h3 class="who-label">Who this is not for</h3>
          <p>Projects that only want a single fixed price with the costs kept behind it.</p>
          <p>Large high volume tract developments.</p>
        </div>
      </div>
    </div>
  </section>

  <section class="section faq" aria-labelledby="open-book-faq-title">
    <div class="wrap">
      <p class="eyebrow">FAQ</p>
      <h2 id="open-book-faq-title" class="section-title">Common questions about open book and cost plus construction in Ottawa</h2>
      <div class="faq-list">
{faq_items}
      </div>
    </div>
  </section>

  <section class="cta-band cta-fold">
    <div class="wrap">
      <h2>Want to see the numbers before you commit?</h2>
      <a class="btn" href="{MAILTO}">Email me about your project</a>
      {signoff()}{footer_art("plan", depth)}
    </div>
  </section>
</main>"""
    return head(
        depth=depth,
        title=title,
        description=description,
        canonical_path="/open-book-cost-plus/",
        og_image=images["framed-floor"],
        jsonld=jsonld,
    ) + f'\n<body class="page-split">\n{body}\n</body>\n</html>\n'


def render_services(images: dict) -> str:
    depth = 1
    title = "Services | Ottawa Project Management | Blueprint"
    description = (
        "Construction project management in Ottawa for any kind of build, from planning, "
        "feasibility and permits to running the site and stalled projects."
    )
    faq_items = "\n".join(
        f"""        <div class="faq-item">
          <h3>{esc(q)}</h3>
          <p>{esc(a)}</p>
        </div>"""
        for q, a in FAQ
    )
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in FAQ
        ],
    }
    jsonld = json.dumps([org_payload(), faq_ld], ensure_ascii=False, separators=(",", ":"))
    related = related_block(
        [
            (
                f'{url_for(depth, "home")}gallery/hintonburg-10-unit-low-rise/',
                "See the 10-unit low-rise in Hintonburg",
                "A 10 unit low rise, from permits to occupancy.",
            ),
            (
                url_for(depth, "investment-builds"),
                "Investment builds and private financing",
                "Infill and multi unit builds with short term private financing.",
            ),
            (
                url_for(depth, "open-book-cost-plus"),
                "Open book, cost plus construction",
                "Billed at cost, invoices in your name.",
            ),
        ]
    )
    art = hero_wireframe()
    body = f"""{chrome(depth, "services")}
<main id="content">
  <section class="hero hero-split">
    <div class="wrap">
      <div class="hero-split-grid">
        <div class="hero-split-copy">
          <p class="hero-kicker">Services</p>
          <h1 class="recovery-h1">What Blueprint does.</h1>
          <div class="services-copy">
            <p>Blueprint handles construction management across Ottawa from early feasibility through to occupancy, taking on a limited number of projects at a time so every job stays hands-on. Before work starts, that means a practical review of the site, budget and goals, coordinating designers and engineers, clearing City of Ottawa permits and gathering real trade quotes upfront. Once underway, day-to-day site execution covers trades, suppliers, inspections and schedules, with quotes, receipts and trade discounts shared openly and construction costs billed at cost with no hidden markups.</p>
            <p>Projects span residential, multi-unit and commercial work. On the residential side, that includes custom homes, additions, renovations, heritage restorations, semi-detached homes, triplexes and small multi-unit infill buildings on tight Ottawa lots. Commercial work covers ground-up builds and tenant fit-outs, from a retail plaza in Orléans to a 10,000 sq ft fit-out on St-Joseph Blvd.</p>
            <p>Blueprint also takes on structural work and extensive repairs of every kind, from flood and damage rebuilds to major work on older homes. When a project has stalled mid-build or a builder has left, I step in to assess what is done, sort out what is left and carry it to completion.</p>
          </div>
        </div>
        {art}
      </div>
{related}
    </div>
  </section>
  <section class="section faq" aria-labelledby="faq-title">
    <div class="wrap">
      <p class="eyebrow">FAQ</p>
      <h2 id="faq-title" class="section-title">Questions people ask</h2>
      <div class="faq-list">
{faq_items}
      </div>
    </div>
  </section>

  {cta("plan", depth)}
</main>"""
    return head(
        depth=depth,
        title=title,
        description=description,
        canonical_path="/services/",
        og_image=images["beechwood-exterior"],
        jsonld=jsonld,
    ) + f'\n<body class="page-split">\n{body}\n</body>\n</html>\n'


LLMS_TXT = """# Blueprint Construction Services

> Blueprint Construction Services is a general contractor in Ottawa, Ontario, Canada, run by owner Yves Eggleston. I have been doing construction work in Ottawa since 2005. I plan and manage construction projects of all kinds, including residential builds and additions, multi-unit and commercial projects, from feasibility and permits to the trades and handover. I also help recover stalled builds.

Key facts

- Business name: Blueprint Construction Services
- Owner: Yves Eggleston
- Building since: 2005
- Area served: Ottawa, Ontario and the surrounding area
- Phone: 613.262.2442
- Email: Yves@BlueprintBuilds.com
- Website: https://blueprintottawa.com
- Google reviews: 5.0 stars from 19 reviews, https://share.google/w80ayDMNAZxsPVIyC
- Services: construction project management, planning, feasibility and permits, residential builds, additions and renovations, semi-detached and multi-unit buildings, commercial construction and fit-outs, structural work and extensive repairs, heritage restoration, project recovery for stalled builds
- How I work: I take on a small number of projects at a time and stay on site. I gather real quotes from the trades before anything gets built, and costs are billed at cost with no hidden markups.

## Pages

- [Home](https://blueprintottawa.com/): who I am and how I work
- [Services](https://blueprintottawa.com/services/): how I help plan, manage and finish projects, with answers to common questions
- [Gallery](https://blueprintottawa.com/gallery/): photos of Ottawa projects, with locations and years
- [Investment Builds](https://blueprintottawa.com/investment-builds/): all in one management of infill and multi unit investment builds, open book pricing, and help with short term private construction financing
- [Open Book, Cost Plus](https://blueprintottawa.com/open-book-cost-plus/): construction management billed at cost, with trade invoices in your name and quotes, receipts and discounts shared
- [Project Recovery](https://blueprintottawa.com/project-recovery/): help for stalled builds and builders who have left
- [Contact](https://blueprintottawa.com/contact/): phone and email
"""


def render_redirect(target: str, canonical_path: str, depth: int) -> str:
    href = esc(target)
    js_target = target.replace("\\", "\\\\").replace('"', '\\"')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blueprint Construction</title>
<link rel="canonical" href="{ORIGIN}{canonical_path}">
<meta name="robots" content="noindex, follow">
<meta http-equiv="refresh" content="0; url={href}">
<script>location.replace("{js_target}");</script>
{icon_links(depth)}
</head>
<body>
<p>This page has moved. <a href="{href}">Continue to Blueprint Construction</a>.</p>
</body>
</html>
"""


def render_not_found() -> str:
    # GitHub Pages serves this file for unknown URLs and keeps the requested path.
    # Only old /blog/ posts redirect. Every other missing path stays a real 404.
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found | Blueprint Construction</title>
<link rel="canonical" href="{ORIGIN}/404.html">
<meta name="robots" content="noindex, follow">
{icon_links(0)}
<link rel="stylesheet" href="assets/styles.css">
<script>
(function () {{
  var path = location.pathname;
  var mark = "/blog/";
  var at = path.indexOf(mark);
  if (at === -1) return;
  if (at !== 0 && path.slice(0, at).split("/").filter(Boolean).length !== 1) return;
  var root = path.slice(0, at);
  location.replace(root ? root + "/" : "/");
}})();
</script>
</head>
<body>
{chrome(0, "")}
<main id="content">
  <section class="hero">
    <div class="wrap">
      <p class="hero-kicker">404</p>
      <h1>Page not found</h1>
      <p class="hero-lead">That page is not on this site.</p>
      <a class="btn" href="./">Back to the homepage</a>
    </div>
  </section>
</main>
{close_band("plan", 0)}
</body>
</html>
"""


def sitemap(images: dict) -> str:
    mosaic_titles = {mosaic_image_id(key): caption for key, _shape, caption, _focus in MOSAIC}
    mosaic_alts = {mosaic_image_id(key): alt for key, alt in GALLERY_ALT.items()}

    def image_xml(image_id: str) -> str:
        image = images[image_id]
        loc = f'{ORIGIN}/{image["variants"]["jpg"][-1][1]}'
        title = mosaic_titles.get(image_id, image["title"]).replace(" · ", ", ")
        caption = mosaic_alts.get(image_id, image["alt"])
        if not title or not caption:
            raise SystemExit(f"sitemap image without title or caption: {image_id}")
        return (
            "    <image:image>\n"
            f"      <image:loc>{esc(loc)}</image:loc>\n"
            f"      <image:title>{esc(title)}</image:title>\n"
            f"      <image:caption>{esc(caption)}</image:caption>\n"
            "    </image:image>\n"
        )

    pages = [
        ("/", ["beechwood-living", "heritage-ncc", "beacon", "yves"]),
        ("/services/", []),
        ("/investment-builds/", ["footing-pour"]),
        ("/open-book-cost-plus/", ["framed-floor"]),
        ("/gallery/", [mosaic_image_id(key) for key, *_rest in MOSAIC]),
    ]
    for project in PROJECTS:
        if not project["slug"]:
            continue
        if project["slug"] == CASE_STUDY_SLUG:
            pages.append((f"/gallery/{CASE_STUDY_SLUG}/", [i for i, _r in CASE_STUDY_PHOTOS]))
            continue
        pages.append((f'/gallery/{project["slug"]}/', project_photo_ids(project)))
    pages.extend(
        [
            ("/project-recovery/", ["forward-framing"]),
            ("/contact/", ["steel"]),
        ]
    )
    urls = []
    for path, ids in pages:
        lastmod = LASTMOD_BY_PATH.get(path, LASTMOD)
        block = [f"  <url>\n    <loc>{ORIGIN}{path}</loc>\n    <lastmod>{lastmod}</lastmod>\n"]
        for image_id in ids:
            block.append(image_xml(image_id))
        block.append("  </url>")
        urls.append("".join(block))
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )


def write_favicon_copies() -> None:
    for name in ("favicon.svg", "favicon.ico", "apple-touch-icon.png"):
        shutil.copyfile(SRC / name, OUT / name)


def check_output() -> None:
    banned = [
        "Make it stand out",
        "maps.google",
        "<form",
        "CNAME",
        "Whatever it is, the way you tell your story",
    ]
    phone_terms = ["613-262-2442", "6132622442", "+1613", "tel:"]
    # Search Console verification files are not pages. Never delete them.
    html_files = [p for p in OUT.rglob("*.html") if not p.name.startswith("google")]
    blob = "\n".join(path.read_text() for path in html_files)
    blob += (OUT / "sitemap.xml").read_text()
    blob += (OUT / "robots.txt").read_text()
    for term in banned:
        if term.lower() in blob.lower():
            raise SystemExit(f"Forbidden string in output: {term}")
    if "info@" in blob.lower():
        raise SystemExit("old info@ address is still in the shipped site")
    for path in html_files:
        for href in re.findall(r'href="mailto:([^"]*)"', path.read_text()):
            address = href.split("?", 1)[0]
            if address != EMAIL:
                raise SystemExit(f"mailto is not {EMAIL} in {path}: {href}")
    plural = re.compile(r"\b(we|we're|we’re|our|ours|us)\b", re.I)
    for path in html_files:
        visible = path.read_text()
        visible = re.sub(r"<script[\s\S]*?</script>", " ", visible)
        visible = re.sub(r"<style[\s\S]*?</style>", " ", visible)
        spoken = re.sub(r"<blockquote[\s\S]*?</blockquote>", " ", visible)
        visible = html.unescape(re.sub(r"<[^>]+>", " ", visible))
        spoken = html.unescape(re.sub(r"<[^>]+>", " ", spoken))
        if ";" in visible:
            raise SystemExit(f"semicolon in visible copy: {path}")
        match = plural.search(spoken)
        if match:
            raise SystemExit(f"plural voice in {path}: {match.group(0)}")
        for mark, label in (("—", "em dash"), ("–", "en dash"), (" - ", "spaced hyphen")):
            if mark in visible:
                raise SystemExit(f"{label} in visible copy: {path}")
    for path in html_files:
        text = path.read_text()
        if path.parent.name == "project-recovery":
            visible = re.sub(r"<script[\s\S]*?</script>", " ", text)
            visible = re.sub(r"<style[\s\S]*?</style>", " ", visible)
            visible = re.sub(r"<[^>]+>", " ", visible)
            for mark in ("-", "–", "—"):
                if mark in visible:
                    raise SystemExit(f"visible dash in project recovery copy: {mark}")
            if EMAIL not in visible:
                raise SystemExit("project recovery contact block is incomplete")
            if "Call Yves" in visible or "tel:" in text or "613.262.2442" in visible:
                raise SystemExit("project recovery still asks for a phone call")
            if "same day" in visible.lower():
                raise SystemExit("project recovery promises a timeline")
            if "Back on Track" in visible or "back-on-track" in visible:
                raise SystemExit("stale previous page name in visible copy")
            if "bit off more than you can chew" in visible.lower():
                raise SystemExit("judgmental phrasing in project recovery copy")
            for phrase in (
                "Stalled construction project? I step in, take over, and finish the build.",
                "Who can take over a stalled or unfinished build?",
                "Who this is not for",
                "How does taking over a stalled construction project work?",
                "Common questions about fixing a stalled build",
                "How I can help",
            ):
                if phrase not in visible:
                    raise SystemExit(f"project recovery missing: {phrase}")
            if "Owners in Ottawa whose builds have stopped" in visible:
                raise SystemExit("project recovery audience is still owner only")
            continue
        # The phone may sit in structured data on every page. It is shown on the Contact page only.
        scrubbed = re.sub(r'<script type="application/ld\+json">[\s\S]*?<\/script>', " ", text)
        if path.parent.name == "contact":
            if 'href="tel:+16132622442"' not in text or "613.262.2442" not in text:
                raise SystemExit("contact page is missing the phone link")
            scrubbed = scrubbed.replace('href="tel:+16132622442"', "").replace("613.262.2442", "")
        for term in phone_terms:
            if term.lower() in scrubbed.lower():
                raise SystemExit(f"Forbidden string in {path}: {term}")
    sitemap_text = (OUT / "sitemap.xml").read_text()
    for name, _folder_target, _file_target, _canonical in REDIRECTS:
        if f"{ORIGIN}/{name}" in sitemap_text:
            raise SystemExit(f"sitemap lists redirect /{name}")
    if f"{ORIGIN}/404" in sitemap_text:
        raise SystemExit("sitemap lists 404")
    for path in ("/", "/services/", "/investment-builds/", "/open-book-cost-plus/", "/gallery/", "/project-recovery/", "/contact/"):
        if f"<loc>{ORIGIN}{path}</loc>" not in sitemap_text:
            raise SystemExit(f"sitemap missing {path}")
    for project in PROJECTS:
        if not project["slug"]:
            continue
        loc = f'{ORIGIN}/gallery/{project["slug"]}/'
        if f"<loc>{loc}</loc>" not in sitemap_text:
            raise SystemExit(f"sitemap missing {loc}")
    for block in sitemap_text.split("<url>")[1:]:
        path = block.split("<loc>", 1)[1].split("</loc>", 1)[0][len(ORIGIN):]
        want = LASTMOD_BY_PATH.get(path, LASTMOD)
        if f"<lastmod>{want}</lastmod>" not in block:
            raise SystemExit(f"sitemap lastmod is not the content date for {path}")
    for name, folder_target, file_target, canonical_path in REDIRECTS:
        for rel, target in ((f"{name}/index.html", folder_target), (f"{name}.html", file_target)):
            text = (OUT / rel).read_text()
            expected = [
                f'content="0; url={target}"',
                f'location.replace("{target}")',
                f'<link rel="canonical" href="{ORIGIN}{canonical_path}">',
                f'<a href="{target}">',
                "noindex",
            ]
            for piece in expected:
                if piece not in text:
                    raise SystemExit(f"redirect {rel} missing {piece}")
    not_found = (OUT / "404.html").read_text()
    if 'http-equiv="refresh"' in not_found or "Page not found" not in not_found:
        raise SystemExit("404 page is not a real not found page")
    if "/blog/" not in not_found or "location.replace" not in not_found:
        raise SystemExit("404 page does not redirect old blog posts")
    titles = set()
    descriptions = set()
    for path in html_files:
        text = path.read_text()
        if 'rel="canonical"' not in text:
            raise SystemExit(f"missing canonical: {path}")
        if 'http-equiv="refresh"' in text or path.name == "404.html":
            if "noindex" not in text:
                raise SystemExit(f"missing noindex: {path}")
            continue
        if "name=\"description\"" not in text:
            raise SystemExit(f"missing description: {path}")
        if "og:title" not in text:
            raise SystemExit(f"missing og:title: {path}")
        if "UA-26098310" in text or "googletagmanager" in text or "gtag(" in text:
            raise SystemExit(f"dead analytics tag in {path}")
        title = html.unescape(text.split("<title>", 1)[1].split("</title>", 1)[0])
        desc = text.split('name="description" content="', 1)[1].split('"', 1)[0]
        if len(title) > 60:
            raise SystemExit(f"title over 60 chars ({len(title)}): {title}")
        if len(desc) > 155:
            raise SystemExit(f"description over 155 chars ({len(desc)}): {desc}")
        if title in titles:
            raise SystemExit(f"duplicate title: {title}")
        if desc in descriptions:
            raise SystemExit(f"duplicate description: {desc}")
        titles.add(title)
        descriptions.add(desc)
        if 'alt=""' in text:
            raise SystemExit(f"empty alt in {path}")
    home = (OUT / "index.html").read_text()
    if "<title>Blueprint Construction Services | Ottawa Project Management</title>" not in home:
        raise SystemExit("home title mismatch")
    verify = '<meta name="google-site-verification" content="Xv-lHPkfTRGaFG7mP4c1S8lE4lHom6mED25lzqU74e4" />'
    if verify not in home:
        raise SystemExit("homepage is missing the Search Console tag")
    for path in html_files:
        if path == OUT / "index.html":
            continue
        if "google-site-verification" in path.read_text():
            raise SystemExit(f"Search Console tag leaked into {path}")
    if f'"email":"{EMAIL}"' not in home:
        raise SystemExit("home json-ld email mismatch")
    if "streetAddress" in home:
        raise SystemExit("json-ld includes a street address")
    if f'"telephone":"{PHONE_LD}"' not in home or GOOGLE_PROFILE not in home:
        raise SystemExit("json-ld is missing the phone or the Google profile")
    if "hero-lead" in home:
        raise SystemExit("homepage hero subtitle is back")
    if 'class="contact-edge"' in (OUT / "contact" / "index.html").read_text():
        raise SystemExit("contact photo outline is back")
    if "bungalow-wrap" in (OUT / "gallery" / "index.html").read_text() or "bungalow-wrap" in sitemap_text:
        raise SystemExit("masonry custom home photo is still in the gallery")
    if "<image:caption></image:caption>" in sitemap_text:
        raise SystemExit("sitemap has an empty image caption")
    for phrase in (
        "I finish what I start.",
        "No lawn signs, no social media. The finished homes speak for themselves.",
        "I sort it out directly with owners.",
        "Costs are billed at cost, with no hidden markups.",
        "Building since 2005",
    ):
        if phrase not in home:
            raise SystemExit(f"home missing softened claim: {phrase}")
    for phrase in (
        "within 5%",
        "never walked",
        "never been involved",
        "never had to shut",
        "i will always",
        "i've always",
        "i’ve always",
        "fixed management fee",
        "management fee",
        "open-book pricing",
        "budgets within",
    ):
        if phrase in home.lower():
            raise SystemExit(f"absolute claim still on home: {phrase}")
    if "My record speaks for itself" in home:
        raise SystemExit("repeated record line is still on the home page")
    if "aggregateRating" in home or '"@type":"Review"' in home:
        raise SystemExit("home includes review structured data")
    if 'href="https://www.google.com/maps?cid=9445139106874514141"' not in home:
        raise SystemExit("google reviews link missing")
    if 'aria-label="5 out of 5 stars"' not in home:
        raise SystemExit("star rating label missing")
    for gone in ("slide-caption", "slide-count", "See all projects", "1 / 8"):
        if gone in home:
            raise SystemExit(f"slideshow chrome still on the homepage: {gone}")
    svg = (SRC / "favicon.svg").read_text()
    if "#1E3A8A" not in svg or "#155A50" in svg:
        raise SystemExit("favicon is not the royal blue logo mark")
    for path in html_files:
        text = path.read_text()
        for needle in ("favicon.svg", "favicon.ico", "apple-touch-icon.png"):
            if needle not in text:
                raise SystemExit(f"missing icon link in {path}")
    recovery = (OUT / "project-recovery" / "index.html").read_text()
    if "How it works" in recovery:
        raise SystemExit("project recovery still has How it works")
    if "What I do not do" in recovery:
        raise SystemExit("project recovery still has the old What I do not do box")
    if '"@type":"FAQPage"' not in recovery:
        raise SystemExit("project recovery is missing FAQ structured data")
    gallery = (OUT / "gallery" / "index.html").read_text()
    if "View project" in gallery:
        raise SystemExit("gallery still links out with View project")
    if "Building in progress" in gallery or 'id="steel"' in gallery:
        raise SystemExit("building in progress is still on the projects page")
    cname = (OUT / "CNAME").read_text().strip()
    if cname != "blueprintottawa.com":
        raise SystemExit("published CNAME is not the apex domain")


def directory_size(path: Path, suffix: str | None = None) -> int:
    total = 0
    for file in path.rglob("*"):
        if file.is_file() and (suffix is None or file.suffix == suffix):
            total += file.stat().st_size
    return total


def main() -> None:
    for tool in ("cwebp", "avifenc"):
        if shutil.which(tool) is None:
            raise SystemExit(f"missing {tool}")
    if IMG_OUT.exists():
        shutil.rmtree(IMG_OUT)
    IMG_OUT.mkdir(parents=True)
    tasks = []
    for image_id, spec in IMAGES.items():
        src = PHOTO_DIR / spec["file"]
        if not src.exists():
            raise SystemExit(f"missing photo {src}")
        with Image.open(src) as im:
            width = im.size[0]
        widths = tuple(w for w in WIDTHS if w <= width) or (width,)
        if width not in widths:
            widths = widths + (width,)
        tasks.append((image_id, str(src), widths))
    encoded = {}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for result in pool.map(encode_one, tasks):
            spec = IMAGES[result["id"]]
            result["alt"] = spec["alt"]
            result["title"] = spec["title"]
            encoded[result["id"]] = result

    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC / "styles.css", OUT / "assets" / "styles.css")
    shutil.copyfile(SRC / "lightbox.js", OUT / "assets" / "lightbox.js")
    shutil.copyfile(SRC / "slideshow.js", OUT / "assets" / "slideshow.js")
    shutil.copyfile(SRC / "footer-anim.js", OUT / "assets" / "footer-anim.js")
    shutil.copyfile(SRC / "logo.png", OUT / "assets" / "logo.png")
    font_out = OUT / "assets" / "fonts"
    font_out.mkdir(parents=True, exist_ok=True)
    for font in FONT_DIR.glob("*.woff2"):
        shutil.copyfile(font, font_out / font.name)
    write_favicon_copies()
    (OUT / ".nojekyll").write_text("")
    (OUT / "index.html").write_text(render_home(encoded))
    gallery = OUT / "gallery"
    gallery.mkdir(exist_ok=True)
    (gallery / "index.html").write_text(render_gallery(encoded))
    for project in PROJECTS:
        if not project["slug"]:
            continue
        dest = gallery / project["slug"]
        dest.mkdir(exist_ok=True)
        if project["slug"] == CASE_STUDY_SLUG:
            (dest / "index.html").write_text(render_case_study(encoded))
            continue
        (dest / "index.html").write_text(render_project(project, encoded))
    contact = OUT / "contact"
    contact.mkdir(exist_ok=True)
    (contact / "index.html").write_text(render_contact(encoded))
    services_dir = OUT / "services"
    services_dir.mkdir(exist_ok=True)
    (services_dir / "index.html").write_text(render_services(encoded))
    (OUT / "services.html").write_text(render_redirect("services/", "/services/", 0))
    investment = OUT / "investment-builds"
    investment.mkdir(exist_ok=True)
    (investment / "index.html").write_text(render_investment(encoded))
    open_book = OUT / "open-book-cost-plus"
    open_book.mkdir(exist_ok=True)
    (open_book / "index.html").write_text(render_open_book(encoded))
    (OUT / "llms.txt").write_text(LLMS_TXT)
    track = OUT / "project-recovery"
    track.mkdir(exist_ok=True)
    (track / "index.html").write_text(render_project_recovery(encoded))
    for name, folder_target, file_target, canonical_path in REDIRECTS:
        folder = OUT / name
        folder.mkdir(exist_ok=True)
        (folder / "index.html").write_text(render_redirect(folder_target, canonical_path, 1))
        (OUT / f"{name}.html").write_text(render_redirect(file_target, canonical_path, 0))
    (OUT / "404.html").write_text(render_not_found())
    (OUT / "sitemap.xml").write_text(sitemap(encoded))
    (OUT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: https://blueprintottawa.com/sitemap.xml\n"
    )
    (OUT / "CNAME").write_text("blueprintottawa.com\n")
    check_output()

    original = sum(p.stat().st_size for p in PHOTO_DIR.iterdir() if p.is_file())
    shipped = directory_size(IMG_OUT)
    avif = directory_size(IMG_OUT, ".avif")
    webp = directory_size(IMG_OUT, ".webp")
    jpeg = directory_size(IMG_OUT, ".jpg")
    print(f"source photos: {original} bytes ({original/1024/1024:.2f} MiB) across {len(list(PHOTO_DIR.iterdir()))} files")
    print(f"shipped images: {shipped} bytes ({shipped/1024/1024:.2f} MiB)")
    print(f"  avif {avif} ({avif/1024:.0f} KiB)")
    print(f"  webp {webp} ({webp/1024:.0f} KiB)")
    print(f"  jpeg {jpeg} ({jpeg/1024:.0f} KiB)")
    print(f"encoded {len(encoded)} unique photographs")
    print(f"pages: {len(list(OUT.rglob('*.html')))}")


if __name__ == "__main__":
    main()
