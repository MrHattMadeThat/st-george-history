"""The Stone Medallion of Lake Utopia, as data.

Source: W. F. Ganong, "The Stone Medallion of Lake Utopia", Proceedings and Transactions of the
Royal Society of Canada, Third Series, Vol. XV, Section II (1921), pp. 83-102, read at the May 1921
meeting. Published 1921 and in the public domain; summarised here in our own words with short
quotes. The plate (p. 102 of the PDF) is the paper's photograph of the stone.

Positions: Ganong's own sketch map (p. 91, "W.F.G. del.") marks where the medallion was found and
the site of the reputed altar-temple; it is fitted to Lake Utopia's real outline by
tools/fit_ganong.py, and those two places are read from his marks (MAP_PX, pixels of
source/maps/ganong-map.png at 600 dpi). Laney's house is only "on the north side of the Canal".
"""

SOURCE = {
    "title": "The Stone Medallion of Lake Utopia",
    "authors": "W. F. Ganong",
    "published": "Proceedings and Transactions of the Royal Society of Canada, 1921, Section II, pp. 83-102",
    "url": None,
    "notes": [
        "Ganong gathered every printed account from 1864 on, wrote to the finder's daughter, interviewed St. George people who remembered the find, walked to the find site in 1915 with Captain Jesse Milliken, and had the Geological Survey of Canada compare thin sections of the stone.",
        "His conclusion: the medallion is genuine and old, and was probably carved from a slab of St. Croix Island granite by a stonecutter of the French colony that wintered there in 1604-05, perhaps as a portrait of de Monts or Champlain. Later it reached Lake Utopia, maybe carried there by the Passamaquoddy as an offering at an uncanny place.",
        "That is Ganong's argument, not settled fact. Others have thought it Indigenous work, a hoax, or a portrait of the Passamaquoddy chief Ouagimou; the stone is in the New Brunswick Museum (Martin 2013 gives its number as N597).",
    ],
}

GROUPS = {
    "find": {"name": "The find, 1863", "color": "#8e44ad",
             "summary": ["In November 1863 James Laney, a stone mason who built rough walls and lived near the Canal, went looking for a hearthstone among the broken granite under the cliffs on the west side of Lake Utopia. Under the moss on one oval slab was a carved human head in profile.",
                         "His wife said the face \"glowered\" at her, so he sold it to Colonel A. J. Wetmore, the customs collector at St. George, for a few dollars ($2, $4 or $5, depending on who told it). Sheriff Harding took it to Saint John, where it was shown in February 1864 and later went to the Natural History Society's museum."]},
    "theory": {"name": "Where it came from", "color": "#2471a3",
               "summary": ["Ganong weighed four ideas: Indigenous work, an extinct race, Norse visitors, or the early French. He found no support for the first three.",
                           "The Geological Survey of Canada found the medallion's granite matches both the Lake Utopia ledges and St. Croix (Dochet) Island, with a slight lean to the island. He argues a stonecutter of de Monts and Champlain's colony carved it in the idle winter of 1604-05."],
               "unplaced": "Not pinned: a stone head \"found\" in the lake in 1913, a few hundred feet from the medallion's place, which a granite-company manager admitted apprentice boys had carved years before as a joke."},
}

FEATURES = [
    # id, group, label, name, kind, lon, lat, years, note, approx
    ("find", "find", "1", "Where the medallion was found", "site", -66.79739, 45.18571, [[1863, 1863]],
     "On the west side of Lake Utopia, about halfway from the Canal to the head of the lake: from a stony cove between the Butterballs ledges and Gray's Point, 25 to 30 yards through the woods to a ledge of red granite at the foot of the cliffs of Porcupine Mountain. The stone leaned against the ledge, mossed over. Captain Milliken led Ganong here in 1915; by then fallen rock had changed the spot.",
     "From the mark on Ganong's 1921 sketch map, fitted to the real lake shore; within about 100 m."),
    ("laney", "find", "2", "James Laney's house", "house", -66.8197, 45.1640, [[1863, 1864]],
     "Laney lived on the north side of the Canal, the outlet of Lake Utopia. He rowed the stone home and kept it by his door until his wife objected. He later moved to Milltown and, about 1880, to Minneapolis, where he died in 1915 aged 93.",
     "General area only: Ganong says just \"the north side of the Canal\"."),
    ("wetmore", "find", "3", "St. George: Colonel Wetmore's", "town", -66.8270, 45.1276, [[1863, 1864]],
     "Colonel A. J. Wetmore, the customs collector at St. George, bought the stone from Laney. The artist C. C. Ward, his son-in-law, drew it for the London Illustrated News of 16 July 1864. One story says Wetmore, Ward and a Passamaquoddy guide, Sebattis, brought it down the lake in their boat.",
     "The town, not a known house."),
    ("altar", "theory", "5", "Site of the reputed altar-temple", "story", None, None, None,
     "Local writers from 1873 on told of a stone \"altar\" or \"temple\" on a bluff near the Canal: a huge rounded stone on three short columns, which ship carpenters once tumbled into the valley. Leith Adams searched in 1873 and found no trace. Ganong found no account before 1873 and thought the story grew from the area's great jointed granite blocks, such as the leaning rock called Cleopatra's Needle.",
     "From the mark on Ganong's sketch map, which he labelled \"site of reputed altar-temple\"."),
    ("dochet", "theory", "4", "St. Croix (Dochet) Island", "island", -67.13336, 45.12804, [[1604, 1605]],
     "Where de Monts, Champlain and about 75 French colonists spent the winter of 1604-05; half of them died. Ganong argues one of their stonecutters carved the medallion here from a natural slab of the island's granite, and that the stone, weathered on the beach, was later carried to Lake Utopia, 25 miles by water with one short portage at St. George.",
     None),
]

# marks on Ganong's map (600 dpi pixels): the "+" signs he drew
MAP_PX = {"find": (797, 590), "altar": (650, 833)}
# names on his map that today's maps have lost: (name, kind, map px, note)
LANDMARKS = [
    ("Porcupine Mountain", "nature", (775, 552), "An abrupt hill, nearly vertical towards the lake; the medallion lay at the foot of its cliffs. Named on Ganong's 1921 map."),
    ("Gray's Point", "place", (828, 484), "\"A very choice camp ground\" on the west shore, a little north of the find site. Named on Ganong's 1921 map."),
    ("The Butterballs", "nature", (866, 628), "Two smooth ledges off a little point on the west shore, just south of the find site. Named on Ganong's 1921 map."),
]

PHOTO = {"file": "utopia-medallion.jpg", "caption": "The Utopia Medallion, from the photograph in Ganong's 1921 paper. The stone is about 22 by 18 inches.",
         "credit": "W. F. Ganong, Royal Society of Canada, 1921 (public domain)"}

EVENTS = [
    (1604, "The French winter on St. Croix Island", "De Monts and Champlain's colony of about 75 people winters on the island; half die. Ganong's suggested time and place of the carving.", "dochet"),
    (1863, "James Laney finds the stone", "In November, looking for a hearthstone under the cliffs on the west shore of Lake Utopia.", "find"),
    (1864, "The medallion is shown in Saint John", "Exhibited at Chubb & Co. in February; Allen Jack reads letters about it to the Natural History Society, and the London Illustrated News prints C. C. Ward's drawing in July.", "wetmore"),
    (1868, "The Smithsonian takes an interest", "G. A. Boardman of Calais writes to the Smithsonian's Professor Baird about \"the stone profile\" from St. George.", None),
    (1873, "Stories of a stone \"temple\" begin", "Leith Adams searches the lake shore for a temple said to have stood on a bluff and finds no trace; Ganong later decides the story grew from the area's huge jointed granite blocks.", "find"),
    (1883, "I. Allen Jack's article", "The Smithsonian's annual report for 1881 (published 1883) prints Jack's account with a map of where the stone was found.", None),
    (1913, "A \"second head\" turns out to be a joke", "A stone head reported found in the lake near the same spot was carved years before by apprentice boys and dumped in the lake to fool a newspaperman.", "find"),
    (1915, "Ganong visits the find site", "Captain Jesse Milliken leads him to the ledge. The Geological Survey of Canada compares the stone with Utopia and Dochet Island granite.", "find"),
    (1921, "Ganong's paper", "Read to the Royal Society of Canada in May 1921.", None),
]
