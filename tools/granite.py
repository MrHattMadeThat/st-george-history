"""The granite industry of the St. George district, as data.

Source: Gwen Martin, "The Granite Industry of Southwestern New Brunswick: A Historical Perspective",
Popular Geology Paper 2013-1, New Brunswick Department of Energy and Mines (2013), which reprints
the quarry descriptions from Dr. Wright's 1934 manuscript and adds Martin's own history.
Everything here is summarised in our own words. Positions are read from the PDF's own vector
drawings (the quarry dots, hammer symbols and shed outlines), in PDF points on the map's page.

`years` are the spans the book gives or implies for when a place was worked. Many are approximate:
"about" in the note says so. A list of spans means the place was idle in between.
"""

SOURCE = {
    "title": "The Granite Industry of Southwestern New Brunswick: A Historical Perspective",
    "authors": "Gwen Martin",
    "published": "New Brunswick Department of Energy and Mines, Popular Geology Paper 2013-1",
    "url": None,
    "notes": [
        "Martin's book reprints the quarry descriptions from Dr. Wright's 1934 manuscript (field work in 1930 and 1932) and adds a history drawn from newspapers of the day and the Provincial Archives.",
        "Map 2 shows the main quarries of the greater St. George district, Map 3 the quarries around Lake Utopia and the Canal, Map 4 the granite sheds in the town.",
        "Quarry dots and numbers here come from the book's own maps. Map 3 is a sketch, so its quarries can be 100 to 200 m from where they really are; walk carefully if you go looking.",
    ],
}

# company colours for the map pins
COMPANIES = {
    "sgrg":   {"name": "Saint George Red Granite Co. / Charles Young", "color": "#b03a2e",
               "summary": ["Founded in March 1871 by the Saint John monument maker Peter Cormack with Isaac Burpee, James Fellows and other businessmen. It shipped its first schooner-load of St. George red granite in July 1872.",
                           "Its finishing shed by the Magaguadavic opened in February 1874 and burned that June. Reorganised by Fred Burpee as the New Brunswick Red Granite Co., it worked from Saint John and later Calais, Maine. Charles Young bought it out about 1898; its quarries were abandoned soon after 1932."]},
    "bofrg":  {"name": "Bay of Fundy Red Granite Co. / Milne, Coutts & Co.", "color": "#d35400",
               "summary": ["Organised by the painter Charles Caleb Ward with New York partners and the Aberdeen quarry manager George McGlashan. Its $75,000 mill at Magaguadavic Falls turned its first polished columns on 22 January 1874.",
                           "Badly run, it failed: strikes in 1875 and 1876, and a sheriff's sale in April 1879. Four of its Scots stonecutters, William Coutts, James Watt and the two Alexander Milnes, leased its quarries and mill in 1881 and, as Milne, Coutts & Co., outlasted every rival until 1953."]},
    "taylor": {"name": "St. George Granite Works / O'Brien & Baldwin", "color": "#7d3c98",
               "summary": ["Alexander Taylor, a stonecutter from Aberdeen, started his own firm in late 1875 and in 1880 cut six huge columns for the New York Stock Exchange. He built a mill on the east side of the falls in 1881.",
                           "After Taylor and his sons died, John C. O'Brien and Fred Baldwin bought the business in 1898. Tilley Moran managed it until it closed in 1946."]},
    "epps":   {"name": "Epps, Dodds & Co. / Meating, Epps Co.", "color": "#1f618d",
               "summary": ["Begun in 1883 by Charles Epps, James Dodds, Michael Coffey and Henry Meating, all under 25. They built a two-storey mill at the falls in 1890 and made monuments such as the Springhill Miners' Monument (1891) and the Champlain Monument in Saint John (1910).",
                           "It became Meating, Epps Co. in 1916 and carried on into the 1940s."]},
    "tayte":  {"name": "Tayte, Meating & Co.", "color": "#117a65",
               "summary": ["Formed in 1885 by Anthony Tayte with Nicholas W. and Joseph Meating Jr. Their mill in The Gulley was flooded when the pulp company took the falls in 1902, so they rebuilt on St. George Basin."]},
    "victoria": {"name": "Victoria Granite Co.", "color": "#a04000",
               "summary": ["A short-lived company of young St. George men, begun in 1895 and incorporated in April 1896. Its mill burned in 1899; Messenett and McDougall later took over the works."]},
    "mcgrattan": {"name": "H. McGrattan & Sons", "color": "#2e4053",
               "summary": ["Henry McGrattan came into granite in 1893. In 1900 he built the Utopia Granite Works on the west side of the river near the falls, and the family worked red, pink and black granite quarries until the charter ended in 1953."]},
    "other":  {"name": "Other quarries", "color": "#6e6259",
               "summary": ["Smaller operations around Bocabec, Bayside, Digdeguash and St. Stephen, mostly in black granite."]},
}

# Map 3 (page 24): quarry dots, PDF points. label: (x, y)
MAP3_PT = {
    1: (664.5, 94.5), 2: (625.3, 131.0), 3: (514.1, 164.1), 4: (509.8, 160.6), 5: (503.0, 155.4), 6: (497.8, 179.5),
    7: (467.4, 188.4), 8: (469.7, 193.1), 9: (457.7, 193.8), 10: (411.1, 206.4), 11: (400.6, 202.4), 12: (386.4, 201.7),
    13: (371.5, 204.9), 14: (365.1, 212.6), 15: (352.7, 226.8), 16: (350.4, 224.6), 17: (345.4, 226.6), 18: (335.6, 228.0),
    19: (319.5, 209.0), 20: (293.6, 187.1), 21: (238.3, 117.7), 22: (257.0, 90.5), 23: (300.1, 219.5), 24: (295.3, 226.1),
    25: (293.2, 224.2), 26: (283.0, 231.9), 27: (279.1, 228.1), 28: (279.6, 220.1), 29: (286.5, 242.0), 30: (186.3, 254.3),
    31: (181.8, 245.6), 32: (165.7, 241.5), 33: (170.9, 217.0), 34: (150.5, 227.1), 35: (113.0, 249.9), 36: (125.8, 235.0),
    37: (99.3, 195.6), 38: (94.5, 188.2), 39: (95.4, 179.5),
}
MAP3_SHED_X = (248.3, 295.8)        # yellow X: first Saint George Red Granite Co. shed
# Map 2 (page 13): quarry hammer symbols, PDF points
MAP2_PT = {
    40: (562.0, 314.9), 41: (563.5, 313.0), 42: (560.5, 316.8), 43: (545.6, 308.1), 44: (608.3, 256.6), 45: (558.9, 226.0),
    46: (639.9, 222.6), 47: (655.6, 221.6), 48: (546.0, 245.4), 49: (510.0, 231.8), 50: (465.7, 285.5), 51: (413.7, 299.5),
    52: (395.5, 301.4), 53: (331.6, 305.6), 54: (294.9, 310.2),
}
MAP2_RED_STORE = (594.2, 379.6)
MAP2_MESSENETT = (645.1, 361.5)
# Map 4 (page 27): shed outlines (centres), PDF points
MAP4_PT = {1: (322.0, 160.0), 2: (266.0, 154.0), 3: (286.9, 139.9), 4: (222.3, 303.9), 5: (449.6, 359.8), 6: (206.4, 146.2)}
MAP4_STORE = (332.1, 145.4)

M = "Milne, Coutts & Co."
QUARRIES = {
    # label: (company, name, years, note)
    1: ("bofrg", "Red Ledges Quarry", [[1881, 1932]], f"On the western shore of Lake Utopia. One of about twenty red and pink quarries worked by {M} between the lake and the Magaguadavic."),
    2: ("bofrg", "Quarry 2", [[1881, 1932]], "Also on the western shore of Lake Utopia, about 1,100 feet south of the Red Ledges."),
    3: ("bofrg", "Quarry 3", [[1928, 1953]], "About 3,000 feet west of the lake. A recent opening in 1934, about 75 by 30 feet; one of the four quarries then giving all of the company's stone."),
    4: ("bofrg", "Quarry 4", [[1928, 1953]], "Beside Quarry 3; a long narrow cut about 110 feet long. Working in 1934."),
    5: ("bofrg", "Quarry 5", [[1930, 1953]], "A small opening about 15 feet across, recently blasted out of a low knob of granite (1934)."),
    6: ("bofrg", "Quarry 6", [[1915, 1953]], "The largest quarry on the Milne, Coutts property, opened by Fred Baldwin about 1915. The power plant was moved here from the Old Bay of Fundy Quarry."),
    7: ("bofrg", "Quarry 7", [[1881, 1920]], "A small opening, not working by 1934 (dates about)."),
    8: ("bofrg", "Quarry 8", [[1881, 1920]], "A small opening, not working by 1934 (dates about)."),
    9: ("bofrg", "Quarry 9", [[1881, 1920]], "A small opening, not working by 1934 (dates about)."),
    10: ("bofrg", "Old Bay of Fundy Quarry", [[1872, 1915]], "The first quarry of the Bay of Fundy Red Granite Co., just north of the natural canal between Lake Utopia and the river, on the south slope of a cliff. Its stone went by scow through the Canal and down to the falls. Later used only now and then."),
    11: ("bofrg", "Quarry 11", [[1881, 1914]], "Worked along the cliff face for about 140 feet (dates about)."),
    12: ("bofrg", "Salmon Quarry", [[1881, 1914]], "Named for its salmon-coloured stone. Parks tested its granite in 1911."),
    13: ("bofrg", "Swamp Quarry", [[1881, 1914]], "On the west side of a swampy valley. Like every quarry west of Quarry 12, idle for eighteen years by 1932."),
    14: ("bofrg", "Quarry 14", [[1881, 1914]], "In the face of a south-sloping escarpment; idle by about 1914."),
    15: ("bofrg", "Quarry 15", [[1881, 1914]], "A face about 20 feet high on a south-sloping hill; idle by about 1914."),
    16: ("bofrg", "Quarry 16", [[1881, 1914]], "Next to Quarry 15; filled with water by 1934."),
    17: ("bofrg", "Quarry 17", [[1881, 1914]], "Just north of the Canal Road; abandoned by 1934 but had produced much good stone."),
    18: ("bofrg", "Quarry 18", [[1881, 1914]], "An abandoned quarry on a south slope, with a face about 18 feet high."),
    19: ("bofrg", "Big Dump Quarry", [[1881, 1914]], "East of the Canal Road on a steep slope facing the Magaguadavic River."),
    20: ("bofrg", "Quarry 20", [[1881, 1914]], "Farther northwest along the Canal Road; not worked for many years by 1934."),
    21: ("epps", "Mooreland Quarry (21)", [[1883, 1916]], "Just east of the Canal Road. Opened for big dimension stone; later furnished many monuments. Named for the Moreland family, who once owned the land."),
    22: ("epps", "Mooreland Quarry (22)", [[1892, 1916]], "First opened about 1892 by Thomas Colmer, then worked by Epps, Dodds & Co., which took out a column 16 feet long."),
    23: ("epps", "Quarry 23", [[1875, 1916]], "On the west side of the Canal Road, 1,500 feet north of the Quarry Road; about 100 feet long. One of six quarries first worked about 1875 by the brothers William and John Michael, bought by Charles Epps in 1882."),
    24: ("epps", "Quarry 24", [[1875, 1916]], "A round hole about 50 feet across. Epps, Dodds & Co. worked this cluster for about thirty-four years."),
    25: ("epps", "Quarry 25", [[1875, 1916]], "Much like Quarry 24. Its stone went mostly into ornamental work."),
    26: ("epps", "Quarry 26", [[1875, 1916]], "An oval opening about 100 feet long, said to be 30 feet deep."),
    27: ("epps", "Quarry 27", [[1875, 1916]], "An oval hole 150 by 75 feet, said to be 75 feet deep."),
    28: ("epps", "Quarry 28", [[1875, 1916]], "An oval hole about 65 by 35 feet."),
    29: ("victoria", "Victoria Granite Co. Quarry", [[1895, 1906]], "A red granite quarry on the John Thom property, just south of the Epps land. Abandoned by 1934."),
    30: ("tayte", "Tayte, Meating & Co. Quarry", [[1885, 1915]], "The company's oldest quarry, on 45 acres east of the river. About 100 by 50 feet, with a great pile of waste rock said to have supplied \"millions of tons\" for roads and bridge approaches. Overgrown with trees by 1934."),
    31: ("bofrg", "Quarry 31", [[1881, 1900]], "The first quarry Milne, Coutts & Co. worked, on a narrow strip west of the river between the Young and Tayte, Meating lands. Long abandoned by 1934 (end date about)."),
    32: ("sgrg", "Young's Front Quarry (32)", [[1883, 1932]], "Between Quarries 33 and 34, about 1,400 feet from the highway; opened by Epps, Dodds & Co. (dates about)."),
    33: ("sgrg", "Lower Front Quarry (Burpee)", [[1872, 1933]], "At the foot of a cliff about 100 feet high, facing the river. With Quarry 34 the source of the Saint George Red Granite Co.'s first shipment in July 1872. In 1934 stone was still lifted by a hand derrick."),
    34: ("sgrg", "Upper Front Quarry (Burpee)", [[1872, 1933]], "Near the top of the cliff, about 100 feet above Route 770. One of the two \"Burpee Quarries\" that started the industry."),
    35: ("sgrg", "Red River Quarry", [[1875, 1933]], "South of the Back Quarries, about three quarters of a mile from the highway along a hauling road (dates about)."),
    36: ("sgrg", "Back Quarry (36)", [[1875, 1910]], "A small opening, abandoned for many years by 1934 (dates about)."),
    37: ("sgrg", "Back Quarry (37)", [[1875, 1933]], "Two openings near the end of the Back Quarries Road; the larger about 50 by 100 feet (dates about)."),
    38: ("sgrg", "Back Quarry (38)", [[1932, 1933]], "A small quarry opened in 1932, just before the Young quarries were given up."),
    39: ("sgrg", "Back Quarry (39)", [[1875, 1933]], "At the end of the Back Quarries Road; the largest of the Back Quarries (dates about)."),
    40: ("taylor", "Taylor Quarry", [[1885, 1934]], "About four and a half miles west of St. George. Opened by Alexander Taylor in 1885 for large stones and worked about thirty years before passing to O'Brien & Baldwin; their main source until about 1930. The main hole is about 200 by 100 feet."),
    41: ("tayte", "Lily Lake South Quarry", [[1890, 1934]], "Dark to light red stone, much of it used in the Museum of Natural History in New York (dates about)."),
    42: ("tayte", "Lily Lake North Quarry", [[1890, 1934]], "The engines from the abandoned Young quarries were moved here (dates about)."),
    43: ("mcgrattan", "Roix Road Quarry", [[1893, 1910]], "Red granite on a 200-acre lot about six miles northwest of St. George. Henry McGrattan's first quarry (1893); closed about 1910 and filled with water."),
    44: ("mcgrattan", "Dawson Mountain Quarry", [[1880, 1881], [1923, 1936]], "Pink-mottled grey granite beside the railway north of Bonny River, sold as Canada Pink or Rose Pink. Opened in 1880 for Grand Southern Railway bridge piers; reopened by the McGrattans in 1923 for the Saint John drydock."),
    45: ("mcgrattan", "Digdeguash Lake Quarry", [[1918, 1953]], "Black granite a quarter mile east of Digdeguash Lake, opened by the McGrattans about 1918."),
    46: ("other", "George Maxwell Quarry", [[1925, 1934]], "Black granite about eight miles north of St. George, off the Red Rock Road. Worked by George Maxwell until his death in May 1932, then by Louis Stevens (start date about)."),
    47: ("other", "Frost Mountain Quarry", [[1925, 1934]], "Black granite beyond Quarry 46, owned in 1932 by the brothers Alexander and George Maxwell (start date about)."),
    48: ("other", "Spinney Quarry", [[1932, 1937], [1945, 1962]], "About 600 feet west of Digdeguash Lake. Taken up in 1932 by the Maxwell brothers with Lawrence Craig and Lewis Holt; quiet after 1937, reopened in the 1940s, and sold by Ken Fitzgerald to Nelson Monuments in 1962."),
    49: ("other", "Stillwater Quarry", [[1874, 1876], [1943, 1946]], "By the Digdeguash River near Stillwater Bridge. Opened in mid-1874 by Levi H. Young, who sold little; reopened in 1943 by the province for bridges such as the one at Moores Mills."),
    50: ("mcgrattan", "Charles Hanson Quarry", [[1906, 1934]], "Black granite near Bocabec, opened by the McGrattans in 1906 and sold as Egyptian Black Granite. A scow carried the stone to St. George."),
    51: ("other", "Stuart Quarry", [[1893, 1911]], "Black granite just northwest of Bocabec, found in the winter of 1892-93 when Sheriff Stuart went hunting. Its stone went into monuments for the St. George firms until at least 1911."),
    52: ("other", "Townsend Quarry", [[1908, 1911]], "Black granite off the South Glenelg Road. First mentioned in June 1908; abandoned by 1911."),
    53: ("other", "Mears Quarries (Bayside)", [[1912, 1940]], "At least eight openings in black granite about three miles north of Bayside on both sides of Route 127, worked since about 1912 and sold as Irish Black or Bayside Black."),
    54: ("other", "The Ledge (Browns Mountain)", [[1881, 1960]], "Grey granite near St. Stephen, first opened in 1881. Worked by the Price family, by Joseph McVay & Son, and in 1957 for the cladding of the Beaverbrook Art Gallery in Fredericton."),
}

SHEDS = {
    1: ("bofrg", "Bay of Fundy mill / Milne, Coutts & Co. shed", [[1874, 1953]], "The $75,000 mill on the east side of Magaguadavic Falls, run by water from the falls. Its polishing machine turned the first columns on 22 January 1874. Milne, Coutts & Co. took it over in 1881; it slowly fell apart until only the store was left."),
    2: ("taylor", "St. George Granite Works / O'Brien & Baldwin shed", [[1881, 1946]], "Alexander Taylor's mill of 1881, directly on the river on the east side of the falls; the narrow building on stilts in old photographs. Closed in 1946."),
    3: ("epps", "Epps, Dodds & Co. shed", [[1890, 1950]], "A two-storey mill squeezed in at the falls in 1890. Later the Meating, Epps Co."),
    4: ("tayte", "Tayte, Meating & Co. shed in The Gulley", [[1890, 1902]], "Built near the falls in 1890. Its workers crossed The Gorge on a wooden footbridge. The site went under water in 1902 when the pulp company dammed the falls."),
    5: ("tayte", "Tayte, Meating & Co. shed on the Basin", [[1902, 1932]], "Rebuilt on the edge of St. George Basin after the Gulley mill was removed, beside the main wharf where schooners loaded granite (end date about)."),
    6: ("mcgrattan", "H. McGrattan & Sons (Utopia Granite Works)", [[1900, 1953]], "Built in 1900 on the west side of the river by the falls; it ran on electricity and had a grist mill from about 1902."),
}

OTHER = [
    # (id, company, name, kind, map, pt, years, note)
    ("X", "sgrg", "First Saint George Red Granite Co. shed", "shed", 3, MAP3_SHED_X, [[1874, 1874]],
     "A $30,000 steam-powered finishing shed on twenty acres of intervale beside the Magaguadavic, half a mile south of the quarries, linked to them by a railway. Opened in February 1874, burned in June 1874. Its exact place is not known; this is Martin's estimate."),
    ("R", "sgrg", "The Red Store wharf", "wharf", 2, MAP2_RED_STORE, [[1873, 1880]],
     "The Saint George Red Granite Co. built a saltwater wharf here by September 1873 to ship its stone (end date about)."),
    ("M", "victoria", "Messenett and McDougall shed", "shed", 2, MAP2_MESSENETT, [[1906, 1912]],
     "Beside the railway just north of St. George. Messenett and McDougall took over the works of the Victoria Granite Co. late in 1906 (end date about)."),
    ("S", "bofrg", "Milne, Coutts & Co. store", "store", 4, MAP4_STORE, [[1886, 1953]],
     "In 1886 the company turned the roadside end of its huge shed into a general store."),
]

# events for the timeline; `at` is a feature id in this module (quarry number, "shed:N", or an OTHER id)
EVENTS = [
    (1868, "Peter Cormack tests St. George red granite", "The Saint John monument maker gathers samples in the summer and finds it polishes to a deep, glassy red.", None),
    (1871, "Two granite companies are formed", "Cormack's Saint George Red Granite Co. (March) and Charles Ward's Bay of Fundy Red Granite Co. of New York.", None),
    (1872, "First schooner-load of granite", "The Saint George Red Granite Co. ships its first stone from the Burpee Quarries in July.", 33),
    (1873, "The Great Granite Party", "In October James Fellows takes directors and reporters by steamer, tugboat and tramway to the quarries; everyone makes speeches and drinks toasts.", 33),
    (1874, "The first polished columns", "The Bay of Fundy mill at the falls turns its first columns on 22 January; the Saint George company's shed opens weeks later and burns in June.", "shed:1"),
    (1875, "Strike at the Bay of Fundy company", "After McGlashan leaves for Maine, pay days grow unreliable; the men strike in November for October's wages.", "shed:1"),
    (1879, "The Bay of Fundy company is sold off", "A sheriff's sale in April hands all its holdings to the St. Stephen's Bank.", 10),
    (1880, "The Grand Southern Railway opens", "Completed from Saint John through St. George to St. Stephen late in 1880, easing the way to market. Taylor's Stock Exchange columns ride it in December.", 44),
    (1881, "Milne, Coutts & Co. take over", "Four Scots stonecutters lease the old Bay of Fundy quarries and mill.", "shed:1"),
    (1888, "Freight rates double", "Some Toronto customers cancel a season of orders.", None),
    (1890, "US tariff on finished stone rises to 40%", "Only rough stone can now be sold to the United States at a profit. New mills go up at the falls.", "shed:3"),
    (1893, "Black granite found at Bocabec", "Sheriff Stuart, out hunting, finds the black granite of the Stuart Quarry.", 51),
    (1895, "Wages cut, general strike", "In April the owners cut all wages by ten per cent without warning; more workers leave for the United States.", None),
    (1898, "About three hundred people work in granite", "Output is worth $80,000 to $90,000 a year.", None),
    (1902, "The pulp mill takes the falls", "The St. George Pulp & Paper Co. gets all water rights at Magaguadavic Falls; the Gulley shed is flooded. The Granite Cutters Union organises.", "shed:4"),
    (1910, "The industry fades", "Output falls to $62,000; cheap European stone, freight rates, old machinery, silicosis and strikes take their toll.", None),
    (1932, "Dr. Wright surveys the quarries", "He finds many quarries worked by hand tools among the ruins of old machinery.", None),
    (1953, "Milne, Coutts & Co. closes", "The last of the original companies sells its lands to the pulp company.", "shed:1"),
]
