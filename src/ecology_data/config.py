"""What is downloaded, and why. The areas follow where the project's own photos and recordings were made (counted on 23 December 2026)."""
from pathlib import Path
R = Path(__file__).resolve().parents[2]
# The repository tracks a small file named DATASETS. Windows cannot hold a folder Datasets beside it, so the data then goes into Input_Datasets.
ROOT = R / ("Input_Datasets/Ecological" if (R / "Datasets").is_file() else "Datasets/Ecological"); RAW, PROCESSED, META = ROOT / "Raw", ROOT / "Processed", ROOT / "Metadata"
AGENT = "ecological-data-acquisition-script/1.0"   # generic on purpose: no personal or project details are sent
INDIA = (6, 37, 68, 98)      # south, north, west, east. 97% of the project's located files
FOCUS = (8, 16, 73, 79)      # southern Western Ghats. Two thirds of them
PAGE, PAGES, DEEPEST = 300, 5, 100_000   # GBIF search limits: 300 a page, offsets to 100,000. PAGES is this project's own cap per species and area
SOURCES = 60   # the largest source datasets asked for per species; a longer request is refused by GBIF
EBIRD = "4fa7b334-ce0d-4e88-aaae-2e0c138d049e"   # "EOD - eBird Observation Dataset" on GBIF
BIRDS = """Acridotheres fuscus|Acridotheres tristis|Acritillas indica|Aegithina tiphia|Argya affinis|Athene brama|Centropus sinensis|Copsychus saularis|Dendrocitta leucogastra|Dicrurus leucophaeus|Dicrurus macrocercus|Dicrurus paradiseus|Eudynamys scolopaceus|Eumyias albicaudatus|Ficedula nigrorufa|Gallus sonneratii|Gracula indica|Halcyon smyrnensis|Hypsipetes ganeesa|Leptocoma zeylonica|Montecincla cachinnans|Myophonus horsfieldii|Ocyceros griseus|Orthotomus sutorius|Pavo cristatus|Pellorneum ruficeps|Pomatorhinus horsfieldii|Psilopogon haemacephalus|Psilopogon malabaricus|Psilopogon viridis|Psittacula columboides|Psittacula krameri|Pycnonotus cafer|Pycnonotus jocosus|Spilopelia chinensis|Turdus simillimus""".split("|")
OTHERS = """Antilope cervicapra|Axis axis|Bos gaurus|Boselaphus tragocamelus|Calotes versicolor|Canis aureus|Canis lupus|Chamaeleo zeylanicus|Crocodylus palustris|Cuon alpinus|Daboia russelii|Draco dussumieri|Duttaphrynus melanostictus|Elephas maximus|Felis chaus|Funambulus palmarum|Funambulus pennantii|Funambulus tristriatus|Gazella bennettii|Hemidactylus frenatus|Hoolock hoolock|Hoplobatrachus tigerinus|Hypnale hypnale|Hystrix indica|Indopurana cheeveeda|Lepus nigricollis|Loris lydekkerianus|Lutrogale perspicillata|Macaca mulatta|Macaca radiata|Macaca silenus|Martes gwatkinsii|Melanochelys trijuga|Melursus ursinus|Muntiacus vaginalis|Naja naja|Nasikabatrachus sahyadrensis|Nilgiritragus hylocrius|Panthera leo|Panthera pardus|Panthera tigris|Paradoxurus hermaphroditus|Paradoxurus jerdoni|Petaurista philippensis|Prionailurus bengalensis|Psammophilus dorsalis|Pseudophilautus wynaadensis|Pteropus medius|Ptyas mucosa|Python molurus|Raorchestes signatus|Raorchestes tuberohumerus|Ratufa bicolor|Ratufa indica|Rhacophorus malabaricus|Rhinoceros unicornis|Rucervus duvaucelii|Rusa unicolor|Salea horsfieldii|Semnopithecus entellus|Semnopithecus johnii|Sus scrofa|Urva edwardsii|Urva vitticollis|Varanus bengalensis|Viverricula indica|Vulpes vulpes""".split("|")
SPECIES = BIRDS + OTHERS
WC, HANSEN = "https://geodata.ucdavis.edu/climate/worldclim/2_1/tiles/iso/IND_wc2.1_30s_{}.tif", "GFC-2025-v1.13"
WORLDCLIM = "WorldClim 2.1; free for academic and other non-commercial use, no redistribution without permission"
DEM = "https://copernicus-dem-90m.s3.amazonaws.com/{0}/{0}.tif"
def dem_name(lat, lon): return f"Copernicus_DSM_COG_30_N{lat:02d}_00_E{lon:03d}_00_DEM"
def files():
    """(folder, file name, address, licence, may be missing) for every single-file download."""
    out = [("Climate/WorldClim", f"IND_wc2.1_30s_{v}.tif", WC.format(v), WORLDCLIM, False) for v in ("tavg", "prec")] + [("Elevation/WorldClim", "IND_wc2.1_30s_elev.tif", WC.format("elev"), WORLDCLIM + "; heights from SRTM", False)]
    out += [("Elevation/Copernicus_GLO90", dem_name(a, o) + ".tif", DEM.format(dem_name(a, o)), "Copernicus DEM GLO-90; free with the Copernicus credit line", True) for a in range(FOCUS[0], FOCUS[1]) for o in range(FOCUS[2], FOCUS[3])]   # squares that are all sea have no file
    out += [("Habitat/ESA_WorldCover_2021", f"ESA_WorldCover_10m_2021_v200_{t}_Map.tif", f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{t}_Map.tif", "ESA WorldCover 2021 v200, CC BY 4.0", False) for t in ("N06E075", "N09E075", "N09E078", "N12E072", "N12E075", "N12E078", "N15E072", "N15E075", "N15E078")]
    return out + [("Habitat/Hansen_Forest", f"Hansen_{HANSEN}_{v}_{t}.tif", f"https://storage.googleapis.com/earthenginepartners-hansen/{HANSEN}/Hansen_{HANSEN}_{v}_{t}.tif", "Hansen/UMD/Google/USGS/NASA Global Forest Change, CC BY 4.0", False) for v in ("treecover2000", "lossyear") for t in ("20N_070E", "10N_070E")]
YEARS = (2000, 2025)
POWER_BOXES = [(a, b, c, c + 10) for a, b in ((6, 16), (16, 26), (26, 36), (35, 38)) for c in (68, 78, 88)]
