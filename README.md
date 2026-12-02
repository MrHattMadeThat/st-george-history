# St. George History

A 3D map of St. George, New Brunswick and the country around it, with old maps and records laid over
the real ground. Each dataset is a **module** with its own places, maps and dated events:

- **Granite Industry**: Gwen Martin, *The Granite Industry of Southwestern New Brunswick: A Historical
  Perspective* (NB Energy and Mines, 2013). Quarries 1-54, the granite sheds in town, company
  histories and dates; the book's Maps 2, 3 and 4.
- **Abandoned Settlements**: Llewellyn Spinney and Anita (Spinney) Grearson, "A History of Abandoned
  Settlements in Charlotte County" (Saint Croix Courier, 1984), from the RootsWeb transcription. Its
  four maps and 111 numbered sites.
- **Stone Medallion of Lake Utopia**: W. F. Ganong, "The Stone Medallion of Lake Utopia" (Royal
  Society of Canada, 1921; public domain). The find site, Laney's house, St. Croix Island and the
  reputed altar-temple, Ganong's own sketch map of the find site, and the paper's photograph.
- **Crown Land Grants**: reference plans No. 162 (St. George and Pennfield parishes) and No. 166
  (West Isles, Campobello, the Pennfield shore), NB Department of Lands & Mines.

The **Maps** tab lists every map from every module: turn on as many as eight at once, set each one's
strength and style (colour, see-through, or ink only in a colour of your choice), lift out the paper,
reorder them, and swipe between the top map and the ones under it. The **Timeline** slides a window
of years (5 to 100) along 1760-2020: places worked or dated in those years show, with that decade's
events.

**Live:** https://mrhattmadethat.github.io/st-george-history/ (every push to `main` deploys `web/`).

## Adding a module
1. Put the map image in `source/maps/` and give it control points and a mask in `tools/georef.py`
   (`MAPS`). Check it with `python tools/georef.py check ID` (draws today's OSM water and roads on
   it into `tmp/`). A map with only its corners known can be refined against today's shorelines
   with `python tools/chamfer.py ID`; a sketch map can use `model="tps"` (warped through its points).
2. Put its places and events in a data file like `tools/granite.py` and add a module block to
   `tools/bake.py`.
3. `python tools/bake.py` writes `web/data/modules.json` and the map images.

## Original article notes
A 3D map of Llewellyn Spinney and Anita (Spinney) Grearson's "A History of Abandoned Settlements in
Charlotte County" (Saint Croix Courier, 11 April 1984), from the RootsWeb transcription at
https://sites.rootsweb.com/~nbpstgeo/stge5g.htm. The article's four maps are fitted to real ground
and draped over terrain, with every numbered site linked to what the article says about it.


- `web/`: the viewer (`index.html`, three.js from jsDelivr) and its baked data. To run it locally,
  double-click `start-map.bat` (serves `web/` on http://localhost:5661); opening `index.html`
  straight from disk can't load its data.
- `mosaic/abandoned-settlements-mosaic.png`: the four maps stitched flat in their real positions.
- `source/maps/map1-4.png`: the article's maps, rebuilt pixel-for-pixel (pure black and white).
- `tools/`: everything that made the data. `python tools/fetch_data.py` downloads the elevation tiles
  and OSM data into `data/raw/` (not in git), then `python tools/bake.py` and `python tools/mosaic.py`.
  Needs `pip install numpy pyproj pillow`.

## How the maps were placed
- **Maps 3 and 4** (NTS 21G/7 West, NAD27): 1 km grid lines found by line projection
  (`refine_grid.py`), named from the grid numbers printed on them, converted with the NTv2 grid
  shift (`geo.py`). Checked against OSM rivers and lakes (`check_overlay.py`). About ±30 m.
- **Map 2** (NTS 21G/2 East and West): no readable grid numbers. A two-point rough fit (Trout Lake,
  Pennfield Corner) refined by a bounded chamfer search against OSM water and main roads
  (`fit_map2b.py`). About ±50 m. It is printed at 8.5 m/px, not the 12.7 m/px of maps 3 and 4.
  (`fit_map2.py` is the first, unbounded attempt; it drifts and is kept only for the record.)
- **Map 1**, the key map (a 19th-century county map): fitted from its three hand-drawn boxes to the
  real footprints of maps 2-4 (`fit_map1.py`). Approximate: 0.3 to 3 km off.
- **Sites**: positions read by eye from 1:1 captures (`sites_px.py`) and drawn back on the maps
  for checking (`check_sites.py`). Within about 100 m.

## Choices worth knowing
- Lee & Cox west bank: the transcription says to reverse the west-bank numbers, so map No. 1 is
  G. Lee and No. 10 is T. Beanie. `tools/article.py` says so on each site.
- Article text is summarised in our own words (`tools/article.py`), with short quotes only.
- Central Bonny River has no map in the article. It is placed at present-day Bonny River.
- Red Rock 12 and 13 are described but not mapped, so they have no pins.

Data: elevation from AWS Terrain Tiles (Terrarium z12); lakes, rivers and today's roads
(c) OpenStreetMap contributors, ODbL. The four map scans are from the 1984 article (Saint Croix
Courier / Charlotte County Historical Society) as posted on RootsWeb, reproduced with credit for
classroom use.
