# IND320LjosNorth Repo
- Version: 4.0
- Author: LjosNorth

:point_up: [This Git Repository](https://github.com/LjosNorth/IND320LjosNorth/tree/main)\
:spider_web: [Streamlit website](https://ind320ljosnorth.streamlit.app/)

### Folder structure:
```bash
.
├── .streamlit
│   └── config.toml
├── data
│   ├── regions
│   │   ├── electricity_areas.*
│   │   ├── precipitation_areas.*
│   │   ├── README.md
│   │   └── samples
│   │       ├── samples_NO*.csv
│   │       ├── samples_VASS*.csv
│   │       └── weather
│   │           ├── NO
│   │           ├── NO1 ... NO5
│   │           └── VASS1 ... VASS3
│   └── reservoirs.csv
├── notebooks
│   ├── Oblig1.ipynb
│   ├── Oblig2.ipynb
│   ├── Oblig3.ipynb
│   └── oblig4.ipynb
├── Oblig
│   ├── Oblig1
│   │   ├── Oblig1.html
│   │   └── Oblig1ScreenCast.mp4
│   ├── Oblig2
│   │   ├── 2026-10-20 ind320Oblig2.mp4
│   │   └── Oblig2.html
│   ├── Oblig3
│   │   └── Oblig3.html
│   └── Oblig4
│       ├── Oblig4.html
│       └── 2026-11-27 D2D oblig4 Screencast.mp4
├── pages
│   ├── home.py
│   ├── mapsPage.py
│   ├── correlation.py
│   ├── guide.py
│   ├── plotData.py
│   ├── reservoirAnalysis.py
│   ├── reservoirPred.py
│   ├── transmissionsPlot.py
│   └── weatherAnalysis.py
├── static
│   └── map_style.json
├── utils
│   ├── Analysis.py
│   ├── MapHelper.py
│   ├── areaSelect.py
│   ├── dataLoaders.py
│   ├── fillingsForecast.py
│   ├── fixit.py
│   ├── meteo.py
│   ├── plotTheme.py
│   ├── reservoirsSelect.py
│   └── timezone_check.py
├── CHANGELOG.md
├── pyproject.toml
├── README.md
├── streamlit_app.py
└── uv.lock
```

### Run Locally:
```bash
git clone https://github.com/LjosNorth/IND320LjosNorth.git
cd IND320LjosNorth
uv sync
uv run streamlit run streamlit_app.py
```
^note parts will not function as secrets will not be provided

The `Oblig/Oblig*/` HTML files reference their screencast `.mp4` by relative path, so open each HTML with the video file kept in the same folder (or clone the repo).

